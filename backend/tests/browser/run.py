"""Test every control of the website in a real browser.

    .venv\\Scripts\\python -m backend.tests.browser.run chrome        (or edge)

It empties the database that MYSQLDATABASE names, which must contain the word "test", starts its own copy of
RouteMates on port 8090 or 8091, and works like four people: a student, two drivers and the Admin. docs/testing/cases.txt
says which case needs which check. The result goes to docs/testing/evidence/browser-<name>.json.
AXE_FILE may name a copy of axe.min.js (npm pack axe-core); without it the accessibility rules are not run.
"""
import asyncio
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from datetime import timedelta
from pathlib import Path

from backend import config
from backend.clock import now
from backend.services import accounts, admin
from backend.storage import database
from backend.storage.database import transaction
from backend.tests.browser.devtools import Browser, Problem
from backend.tests.qa.reconcile import broken_rules

EVIDENCE = config.PROJECT_FOLDER / "docs" / "testing" / "evidence"
PASSWORD = "Only-for-tests-2026"
SIZES = [(360, 800), (390, 844), (768, 1024), (1024, 768), (1280, 720), (1366, 768), (1440, 900), (1920, 1080)]
STUDENT, OTHER, CAR, BIKE = "Sana Test", "Omar Test", "Danish Test", "Bilal Test"
PEOPLE = {STUDENT: "2099cs501", OTHER: "2099cs502", CAR: "2099cs601", BIKE: "2099cs602", "Rejected Test": "2099cs503",
          "<b>Bold</b> Test": "2099cs504"}
PAGES = {
    "open": ["/", "/student/login", "/student/register", "/driver/login", "/driver/register", "/admin/login"],
    "student": ["/student", "/student/find", "/student/requests", "/student/requests/{request}", "/student/profile",
                "/student/notifications"],
    "driver": ["/driver", "/driver/offer", "/driver/offers", "/driver/offers/{offer}", "/driver/offers/{offer}/edit",
               "/driver/bookings", "/driver/vehicle", "/driver/profile", "/driver/notifications"],
    "admin": ["/admin", "/admin/students", "/admin/drivers", "/admin/rides", "/admin/bookings", "/admin/audit", "/admin/lab",
              "/admin/benchmark", "/admin/map", "/admin/profile"]}


# How many things are drawn on the map. The lines are painted on a canvas, so the page has no element for them.
LAYERS = "Object.keys(getElement(document.querySelector('.leaflet-container')).map._layers).length"


def email(name):
    return PEOPLE[name] + "@student.uet.edu.pk"


def rows(sql, values=()):
    with transaction() as db:
        return db.all(sql, values)


def account_id(name):
    return rows("SELECT id FROM accounts WHERE email = %s", (email(name),))[0]["id"]


def prepare():
    """An empty database with only the Admin."""
    if "test" not in config.MYSQL_DATABASE:
        raise SystemExit("MYSQLDATABASE must name a database for tests, because it is emptied now.")
    database.migrate()
    with transaction() as db:
        for table in ("login_failures", "sessions", "notifications", "audit_logs", "bookings", "ride_requests", "ride_offers",
                      "vehicles", "accounts"):
            db.run(f"DELETE FROM {table}")
        accounts.insert_account(db, "admin@example.com", PASSWORD, "Test Admin", "ADMIN", "ACTIVE")


class Run:
    def __init__(self, browser):
        self.browser, self.results, self.name = browser, [], ""

    def note(self, title, good, detail=""):
        self.results.append({"title": title, "passed": bool(good), "detail": str(detail)[:600]})
        print("ok    " if good else "FAILED", title, "" if good else detail, flush=True)

    async def step(self, title, work):
        """Run one check. A failure is written down, and the next check goes on."""
        start = time.monotonic()
        try:
            detail = await work
            self.note(title, True, detail or f"{time.monotonic() - start:.1f} s")
            return True
        except Exception as error:
            self.note(title, False, f"{type(error).__name__}: {error}")
            return False


def expect(condition, detail=""):
    if not condition:
        raise Problem(f"expected something else: {detail}")


# ---- small journeys that many checks use ----

async def log_in(tab, role, address, password=PASSWORD):
    await tab.go(f"/{role}/login")
    await tab.fill("Email", address)
    await tab.fill("Password", password)
    await tab.click("Log in")


async def signed_in(tab, role, address, password=PASSWORD):
    await log_in(tab, role, address, password)
    await tab.at(f"/{role}")


async def confirm(tab, question, button, reason=None):
    await tab.see(question)
    if reason:
        await tab.fill("Reason (required)", reason)
    await tab.click(button)


async def choose_place(tab, area):
    await tab.choose("Area", area)
    await tab.see("km by road to Gate 3")


async def register(tab, role, name, address, plate=None, bike=False, password=PASSWORD, repeated=None):
    await tab.go(f"/{role}/register")
    await tab.fill("Full name", name)
    await tab.fill("UET email", address)
    await tab.fill("Password", password)
    await tab.fill("Repeat the password", password if repeated is None else repeated)
    if role == "driver":
        if bike:
            await tab.click("Motorcycle")
            expect("Passenger seats without the driver" not in await tab.text(), "a motorcycle has no seat field")
        for field, value in (("Make", "Honda" if bike else "Suzuki"), ("Model", "CG 125" if bike else "Alto"),
                             ("Color", "Red"), ("Vehicle registration number", plate or "")):
            await tab.fill(field, value)
        if not bike:
            await tab.fill("Passenger seats without the driver", "3")
    await tab.click("Create account")


async def manage(tab, page, search, button="Manage"):
    """Find one row in a table of the Admin and open it."""
    await tab.go(f"/admin/{page}")
    field = {"bookings": "Student, driver or email", "rides": "Driver, email or place"}.get(page, "Name or email")
    await tab.fill(field, search)
    await tab.see("1 found")
    await tab.click(button)


async def admin_action(tab, page, search, action, reason="Browser test", needs=True):
    await manage(tab, page, search)
    await tab.click(action)
    await tab.see(f"{action}?")
    await tab.fill("Reason (required)" if needs else "Reason (optional)", reason)
    await tab.click(action)
    if action != "Reset password":
        await tab.see(f"{action}: done.")


# ---- the checks ----

async def public_pages(run, tab):
    async def landing():
        await tab.go("/")
        for number, address in enumerate(["/student/login", "/driver/login", "/admin/login"]):
            await tab.click("Log in", nth=number)
            await tab.at(address)
            await tab.js("history.back()")
            await tab.at("/")
        for number, address in enumerate(["/student/register", "/driver/register"]):
            await tab.click("Create an account", nth=number)
            await tab.at(address)
            await tab.link("/")
            await tab.at("/")
    await run.step("every button of the first page opens the right portal", landing())

    async def links():
        for role in ("student", "driver"):
            await tab.go(f"/{role}/login")
            await tab.link(f"/{role}/register")
            await tab.at(f"/{role}/register")
            await tab.link(f"/{role}/login")
            await tab.at(f"/{role}/login")
        await tab.go("/admin/login")
        expect("Create" not in await tab.text(), "no way to register an Admin")
    await run.step("links between login and registration; no registration for the Admin", links())

    async def empty_login():
        for role in ("student", "driver", "admin"):
            await tab.go(f"/{role}/login")
            await tab.click("Log in")
            await tab.see("Enter email.")
            await tab.see("Enter password.")
            await tab.fill("Email", "2099cs001@student.uet.edu.pk")
            await tab.click("Log in")
            await tab.gone("Enter email.")
            expect(await tab.path() == f"/{role}/login")
        expect(rows("SELECT COUNT(*) AS n FROM login_failures")[0]["n"] == 0, "an empty form is not sent")
    await run.step("empty login fields show an error beside the field", empty_login())

    async def eye():
        await tab.go("/student/login")
        await tab.fill("Password", "secret-word-1")
        kind = "document.querySelector('input[aria-label=\"Password\"], label.q-field:nth-of-type(1) input[type=password]')"
        expect(await tab.js("document.querySelectorAll('input[type=password]').length") == 1)
        x, y = await tab.js("(() => { const e = document.querySelector('.q-field__append .q-icon, .q-field__append i'), r = "
                            "e.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2] })()")
        await tab.press_at(x, y)
        await asyncio.sleep(0.3)
        expect(await tab.js("document.querySelectorAll('input[type=password]').length") == 0, kind)
        await tab.press_at(x, y)
        await asyncio.sleep(0.3)
        expect(await tab.js("document.querySelectorAll('input[type=password]').length") == 1)
    await run.step("the eye shows and hides the password", eye())

    async def refused():
        before = rows("SELECT COUNT(*) AS n FROM accounts")[0]["n"]
        good = email(STUDENT)
        for name, address, password, repeated, text in [
                ("", good, PASSWORD, None, "Enter full name."), ("X", "2099ee501@student.uet.edu.pk", PASSWORD, None, "Use your UET"),
                ("X", "x@gmail.com", PASSWORD, None, "Use your UET"), ("X", good, "short1", None, "8 to 128"),
                ("X", good, "onlyletters", None, "one letter and one number"), ("X", good, PASSWORD, PASSWORD + "x", "not the same"),
                ("X", good, "2099cs501-word", None, "email name")]:
            await register(tab, "student", name, address, password=password, repeated=repeated)
            await tab.see(text)
        for plate, text in [("", "Enter vehicle registration number."), ("LEA_1", "letters and numbers")]:
            await register(tab, "driver", "X", email(CAR), plate)
            await tab.see(text)
        await tab.fill("Vehicle registration number", "OK-1")
        for seats in ("0", "8", "2.5", ""):
            await tab.fill("Passenger seats without the driver", seats)
            await tab.click("Create account")
            await tab.see("from 1 to 7")
            await asyncio.sleep(0.5)
        expect(rows("SELECT COUNT(*) AS n FROM accounts")[0]["n"] == before, "nothing was saved")
    await run.step("wrong registrations are refused with a reason", refused())

    async def good():
        await register(tab, "student", STUDENT, email(STUDENT))
        await tab.see("Your account waits for approval")
        await tab.click("Go to the login")
        await tab.at("/student/login")
        for role, name, plate, bike in [("student", OTHER, None, False), ("student", "Rejected Test", None, False),
                                        ("student", "<b>Bold</b> Test", None, False), ("driver", CAR, "BRT-100", False),
                                        ("driver", BIKE, "BRT-200", True)]:
            await register(tab, role, name, email(name), plate, bike)
            await tab.see("waits for approval")
        await tab.click("Go to the login")
        await tab.at("/driver/login")
        saved = rows("SELECT role, status FROM accounts WHERE role <> 'ADMIN'")
        expect(len(saved) == 6 and all(row["status"] == "PENDING_APPROVAL" for row in saved), saved)
    await run.step("six people register", good())

    async def twice():
        for role in ("student", "driver"):
            await register(tab, role, "Copy", email(STUDENT).upper(), "BRT-300")
            await tab.see("already has an account")
        await register(tab, "driver", "Copy", "2099cs699@student.uet.edu.pk", "BRT-100")
        await tab.see("Another driver already uses this")
        await tab.click("Close")
        await tab.gone("Another driver already uses this", 4)
    await run.step("an email or a number plate cannot be used twice", twice())


async def approval(run, tab, student):
    async def before():
        await log_in(student, "student", email(STUDENT))
        await student.see("waiting for approval")
        await log_in(student, "student", email(STUDENT), "wrong-word-1")
        await student.see("The email or the password is wrong.")
        await log_in(student, "driver", email(STUDENT))
        await student.see("Use the Student Portal")
        await student.go("/student")
        expect((await student.path()).startswith("/student/login"))
    await run.step("no login before the approval, with a wrong password or in the wrong portal", before())
    await run.step("the Admin logs in", signed_in(tab, "admin", "admin@example.com"))

    async def dialogs():
        await manage(tab, "students", email(STUDENT))
        await tab.click("Approve account")
        await tab.see("Approve account?")
        await tab.click("Go back")
        await tab.gone("Approve account?")
        await tab.click("Close")
        await tab.gone("Bookings so far")
        await tab.click("Manage")
        await tab.click("Reject account")
        await tab.click("Reject account")
        await tab.see("Enter a reason.")
        await tab.key("Escape")
        await tab.gone("Reject account?")
        await tab.key("Escape")
        await tab.gone("Bookings so far")
        expect(rows("SELECT status FROM accounts WHERE email = %s", (email(STUDENT),))[0]["status"] == "PENDING_APPROVAL")
        await manage(tab, "drivers", email(CAR))
        await tab.click("Reject account")
        await confirm(tab, "Reject account?", "Go back")
        await tab.click("Close")
    await run.step("dialogs close with Go back, Close and Escape, and then nothing changes", dialogs())

    async def decide():
        for page, name in [("students", STUDENT), ("students", OTHER), ("students", "<b>Bold</b> Test"), ("drivers", CAR), ("drivers", BIKE)]:
            await admin_action(tab, page, email(name), "Approve account", "", needs=False)
        await admin_action(tab, "students", email("Rejected Test"), "Reject account", "Unknown person")
        states = {row["email"][:9]: row["status"] for row in rows("SELECT email, status FROM accounts")}
        expect([states[PEOPLE[name]] for name in PEOPLE] == ["ACTIVE"] * 4 + ["REJECTED", "ACTIVE"], states)
        expect(rows("SELECT COUNT(*) AS n FROM vehicles WHERE status = 'ACTIVE'")[0]["n"] == 2)
        await log_in(student, "student", email("Rejected Test"))
        await student.see("did not approve")
    await run.step("the Admin approves five accounts and rejects one", decide())


async def admin_tables(run, tab):
    async def html():
        await tab.go("/admin/students")
        await tab.see("<b>Bold</b> Test")
        expect(await tab.js("![...document.querySelectorAll('b')].some(x => x.textContent == 'Bold')"))
    await run.step("a name with HTML is shown as plain text", html())

    async def tables():
        await tab.go("/admin/students")
        await tab.see("4 found")
        for column in ("Name", "Email", "Status", "Registered"):
            await tab.click(column, "sort")
        await tab.click("Name", "sort")
        names = await tab.js("[...document.querySelectorAll('tbody tr td:first-child')].map(x => x.innerText)")
        expect(names == sorted(names) or names == sorted(names, reverse=True), names)
        await tab.choose("Status", "Not accepted")
        await tab.see("1 found")
        await tab.choose("Status", "Suspended")
        await tab.see("Nothing found")
        await tab.choose("Status", "Every status")
        await tab.see("4 found")
        await tab.fill("Name or email", "no such person %")
        await tab.see("Nothing found")
        await tab.fill("Name or email", "")
        await tab.see("4 found")
        await tab.go("/admin/drivers")
        for column in ("Name", "Email", "Vehicle", "Status", "Registered"):
            await tab.click(column, "sort")
    await run.step("search, status filter and sorting of the account tables", tables())


async def driver_offers(run, car, bike):
    async def menu(tab, role, addresses):
        await signed_in(tab, role, email({"driver": CAR, "student": STUDENT}[role]))
        for address in addresses:
            await tab.link(address)
            await tab.at(address)
            expect(await tab.js("document.querySelector('[aria-current=page]').getAttribute('href')") == address)
        await tab.click("Menu")
        await asyncio.sleep(0.5)
        expect(not await tab.js(f"!!rm.find('link', '{addresses[0]}', 1)"), "the menu is closed")
        await tab.click("Menu")
        await asyncio.sleep(0.5)
        await tab.click("Messages")
        await tab.at(f"/{role}/notifications")
        await tab.see("Your account is active")
        await tab.link(f"/{role}")
        await tab.at(f"/{role}")
    run.menu = menu
    await run.step("every link of the Driver menu, the bell and the menu button", menu(
        car, "driver", ["/driver/offer", "/driver/offers", "/driver/bookings", "/driver/vehicle", "/driver/profile", "/driver"]))

    async def empty_lists():
        await car.go("/driver/offers")
        await car.click("Offer a Ride")
        await car.at("/driver/offer")
        await car.go("/driver/bookings")
        await car.see("No bookings yet")
        await car.go("/driver")
        await car.see("No ride planned")
        await car.click("Offer a Ride")
        await car.at("/driver/offer")
    await run.step("empty lists explain what to do", empty_lists())

    async def wrong_offers():
        await car.go("/driver/offer")
        await car.click("Review my offer")
        await car.see("Choose a place on the map or from the area list.")
        await choose_place(car, "Johar Town")
        await car.fill("Name of this place", "")
        await car.click("Review my offer")
        await car.see("Enter name of this place.")
        await car.fill("Name of this place", "Johar Town")
        await car.fill("Date", "")
        await car.click("Review my offer")
        await car.see("Choose a date and a time.")
        await car.fill("Date", f"{now() - timedelta(days=1):%Y-%m-%d}")
        for field, value, text in [("", "", "in the future"), ("Date", f"{now() + timedelta(days=60):%Y-%m-%d}", "within the next 30"),
                                   ("Date", f"{now() + timedelta(days=1):%Y-%m-%d}", ""), ("Free seats", "", "from 1 to 3"),
                                   ("Free seats", "2.5", "from 1 to 3"), ("Free seats", "2", ""),
                                   ("R: farthest pickup by road", "", "from 0 to 30 km")]:
            if field:
                await car.fill(field, value)
            if text:
                await car.click("Review my offer")
                await car.see("Check your offer")
                await car.click("Publish offer")
                await car.see(text)
                await asyncio.sleep(0.4)
        for field, value, corrected in [("Free seats", "4", "3"), ("Free seats", "0", "1"), ("R: farthest pickup by road", "31", "30"),
                                        ("L: longest detour", "-1", "0")]:
            await car.fill(field, value)
            await car.key("Tab")
            await asyncio.sleep(0.5)
            shown = await car.js(f"rm.find('field', {json.dumps(field)}, 0).value")
            expect(float(shown) == float(corrected), f"{field}: {value} became {shown}")
        expect(rows("SELECT COUNT(*) AS n FROM ride_offers")[0]["n"] == 0)
        return "a number outside its limits becomes the nearest allowed number, and the review shows it"
    await run.step("wrong offers are refused with a reason", wrong_offers())

    async def publish(tab, area, seats, radius, twice=False):
        await tab.go("/driver/offer")
        await choose_place(tab, area)
        await tab.fill("Departure time", "07:30")
        if seats:
            await tab.fill("Free seats", seats)
        await tab.fill("R: farthest pickup by road", radius)
        await tab.fill("L: longest detour", "6")
        await tab.click("Review my offer")
        await tab.see("Check your offer")
        await tab.click("Change something")
        await tab.gone("Check your offer")
        await tab.click("Review my offer")
        await tab.see("Check your offer")
        await tab.click("Publish offer", times=2 if twice else 1)
        await tab.see("The offer was saved.")
    await run.step("a car offer; a double click publishes only one", publish(car, "Johar Town", "1", "10", True))
    await signed_in(bike, "driver", email(BIKE))
    await run.step("a motorcycle offer", publish(bike, "Model Town", None, "10"))
    run.note("exactly two offers are in MySQL, the motorcycle with one seat",
             [row["seats_offered"] for row in rows("SELECT seats_offered FROM ride_offers ORDER BY id")] == [1, 1])


async def student_requests(run, tab):
    await run.step("every link of the Student menu, the bell and the menu button", run.menu(
        tab, "student", ["/student/find", "/student/requests", "/student/profile", "/student"]))

    async def counters():
        for number in range(4):
            await tab.go("/student")
            await tab.link("/student/requests", nth=number)
            await tab.at("/student/requests")
        await tab.click("Find a Ride")
        await tab.at("/student/find")
        await tab.go("/student")
        await tab.click("Find a Ride")
        await tab.at("/student/find")
    await run.step("the numbers and buttons of the dashboard open their pages", counters())

    async def wrong():
        await tab.go("/student/find")
        await tab.click("Review my request")
        await tab.see("Choose a place on the map or from the area list.")
        await tab.click("Zoom in", "map")
        await asyncio.sleep(0.6)
        await tab.click("Zoom out", "map")
        await asyncio.sleep(0.6)
        await tab.js("document.querySelector('.leaflet-container').scrollIntoView({block: 'center'})")
        await asyncio.sleep(0.4)
        x, y, width, height = await tab.js("(() => { const r = document.querySelector('.leaflet-container').getBoundingClientRect(); "
                                           "return [r.x, r.y, r.width, r.height] })()")
        await tab.press_at(x + width * 0.4, y + height * 0.6)
        await tab.see("km by road to Gate 3")
        first = await tab.js("document.querySelector('[aria-live=polite]').innerText")
        await asyncio.sleep(0.6)
        await tab.press_at(x + width * 0.7, y + height * 0.4)
        await tab.until(f"document.querySelector('[aria-live=polite]').innerText != {json.dumps(first)}")
        await tab.fill("Departure time", "")
        await tab.click("Review my request")
        await tab.see("Choose a date and a time.")
        expect(rows("SELECT COUNT(*) AS n FROM ride_requests")[0]["n"] == 0)
        return "map: " + first
    await run.step("a place by pressing the map; a missing place or time is refused", wrong())

    async def request():
        await tab.go("/student/find")
        await choose_place(tab, "Garden Town")
        await tab.fill("Name of this place", "My street")
        await tab.fill("Departure time", "07:40")
        await tab.click("Review my request")
        await tab.see("My street")
        await tab.click("Change something")
        await tab.gone("Check your request")
        await tab.click("Review my request")
        await tab.click("Find matching rides", times=2)
        await tab.see("2 matching rides")
        text = await tab.text()
        expect(CAR in text and BIKE in text and email(CAR) not in text, "names, but no emails yet")
        expect(rows("SELECT COUNT(*) AS n FROM ride_requests")[0]["n"] == 1, "one request after a double click")
        run.request = rows("SELECT id FROM ride_requests")[0]["id"]
        run.offers = {row["email"]: row["id"] for row in rows("SELECT o.id, a.email FROM ride_offers o JOIN accounts a ON a.id = o.driver_id")}
        shown = await tab.js("[...document.querySelectorAll('.text-lg.font-semibold')].map(x => x.innerText)")
        order = [name for name in shown if name in (CAR, BIKE)]
        run.first = order
        return "ranked: " + ", ".join(order)
    await run.step("a request finds both drivers", request())

    async def again():
        await tab.go("/student/find")
        await choose_place(tab, "Garden Town")
        await tab.fill("Departure time", "08:00")
        await tab.click("Review my request")
        await tab.click("Find matching rides")
        await tab.see("already have a trip")
    await run.step("a second trip at almost the same time is refused", again())


async def bookings(run, student, car, bike, other):
    page = f"/student/requests/{run.request}"

    async def ask():
        await student.go(page)
        for _ in range(2):
            await student.click("Ask for a seat")
            await student.see("was asked for a seat.")
            await asyncio.sleep(1)
        await student.click("Withdraw my question")
        await confirm(student, "Withdraw my question?", "Go back")
        await student.click("Withdraw my question")
        await confirm(student, "Withdraw my question?", "Withdraw my question")
        await student.see("The booking was cancelled.")
        await student.click("Ask for a seat")
        await student.see("was asked for a seat.")
        await student.click("Refresh")
        states = [row["status"] for row in rows("SELECT status FROM bookings ORDER BY id")]
        expect(sorted(states) == ["CANCELLED", "PENDING", "PENDING"], states)
    await run.step("ask both drivers, withdraw one question and ask again", ask())

    async def accept():
        await car.go("/driver/bookings")
        await car.see(STUDENT)
        expect(email(STUDENT) not in await car.text(), "no email before the answer")
        await car.click("Accept", times=2)
        await car.see("The seat is confirmed.")
        await car.see(email(STUDENT))
        await car.link("/driver/offers/#")
        await car.see("0 of 1")
        await student.go(page)
        await student.see("Your confirmed ride")
        await student.see("BRT-100")
        await student.see("the student got a seat in another ride")
        expect(broken_rules() == [], broken_rules())
    await run.step("the driver accepts: the ride is full, the other question ends, contacts appear", accept())

    async def release():
        await student.click("Cancel my seat")
        await confirm(student, "Cancel my seat?", "Cancel my seat")
        await student.see("The booking was cancelled.")
        await car.go("/driver/bookings")
        await car.see("Reason: the student cancelled the booking")
        offer = rows("SELECT seats_available, status FROM ride_offers WHERE id = %s", (run.offers[email(CAR)],))[0]
        expect(offer == {"seats_available": 1, "status": "ACTIVE"}, offer)
        await student.go(page)
        await student.click("Ask for a seat")
        await student.see("was asked for a seat.")
        await asyncio.sleep(1)
        await student.click("Ask for a seat")
        await student.see("was asked for a seat.")
    await run.step("the student gives the seat back and asks again", release())

    async def offer_page():
        await car.go(f"/driver/offers/{run.offers[email(CAR)]}")
        await car.see("1 matching passenger")
        before = await car.js(LAYERS)
        await car.click("Show this route")
        await car.until(f"{LAYERS} > {before}")
        await car.click("Refresh")
        await asyncio.sleep(0.6)
        await car.click("Reject")
        await confirm(car, "Reject this booking?", "Go back")
        await car.click("Reject")
        await confirm(car, "Reject this booking?", "Reject")
        await car.see("The student was told.")
        await student.go(page)
        await student.see("Not accepted")
        expect(len(await student.js("rm.list().filter(x => x[1] == 'Ask for a seat').map(x => x[1])")) == 0, "no second question")
    await run.step("the route on the map, and the driver rejects", offer_page())

    async def edit():
        await car.click("Edit")
        await car.see("Edit the offer")
        await car.fill("Free seats", "3")
        await car.click("Review my offer")
        await car.click("Save changes")
        await car.see("The offer was saved.")
        await car.see("3 of 3")
    await run.step("the driver changes the number of seats", edit())

    async def second_student():
        await signed_in(other, "student", email(OTHER))
        await other.go("/student/find")
        await choose_place(other, "Garden Town")
        await other.fill("Departure time", "07:45")
        await other.click("Review my request")
        await other.click("Find matching rides")
        await other.see("2 matching rides")
        number = run.first.index(CAR)
        await other.click("Ask for a seat", nth=number)
        await other.see(f"{CAR} was asked for a seat.")
        await car.go(f"/driver/offers/{run.offers[email(CAR)]}")
        await car.see("2 matching passengers")
        slider = await car.spot("slider", "Longest detour shown")
        await car.used("slider", "Longest detour shown")
        await car.press_at(*slider)
        for _ in range(80):
            await car.key("ArrowLeft")
        await car.see("Detour up to 0.0 km")
        await car.go(f"/driver/offers/{run.offers[email(CAR)]}")
        await car.click("Accept")
        await car.see("The seat is confirmed.")
        await car.see("2 of 3")
        await bike.go("/driver/bookings")
        await bike.click("Accept")
        await bike.see("The seat is confirmed.")
        expect(broken_rules() == [], broken_rules())
    await run.step("a second student; the slider; both drivers accept", second_student())

    async def driver_cancels():
        await car.click("Cancel this seat")
        await confirm(car, "Cancel this confirmed seat?", "Go back")
        await car.click("Cancel this seat")
        await confirm(car, "Cancel this confirmed seat?", "Cancel this seat")
        await car.see("The seat is free again.")
        await other.click("Messages")
        await other.see("The driver cancelled your seat")
        await other.link("/student/requests/#")
        await other.see("matching ride")
        await other.click("Ask for a seat")
        await other.see("was asked for a seat.")
        await car.click("Refresh")
        await car.click("Accept")
        await car.see("The seat is confirmed.")
    await run.step("the driver takes a confirmed seat back, and a message leads to the request", driver_cancels())

    async def complete():
        expect("Mark as completed" not in await car.text(), "not before the departure")
        with transaction() as db:
            db.run("UPDATE ride_offers SET departure_at = %s", (now() - timedelta(hours=1),))
            db.run("UPDATE ride_requests SET departure_at = %s", (now() - timedelta(hours=1),))
        for tab, address in ((car, email(CAR)), (bike, email(BIKE))):
            await tab.go("/driver")
            await tab.see("Open it to mark it as completed")
            await tab.link("/driver/offers/#")
            await tab.click("Mark as completed")
            await confirm(tab, "Mark this ride as completed?", "Go back")
            await tab.click("Mark as completed")
            await confirm(tab, "Mark this ride as completed?", "Mark as completed")
            await tab.see("The ride is completed.")
            expect(rows("SELECT status FROM ride_offers WHERE id = %s", (run.offers[address],))[0]["status"] == "COMPLETED")
        await student.go(page)
        await student.see("Your completed ride")
        expect("Cancel this request" not in await student.text())
        await car.go("/driver/offers")
        await car.see("Completed")
        await car.go(f"/driver/offers/{run.offers[email(CAR)]}/edit")
        await car.see("This offer cannot change any more")
        await car.click("Back to the offer")
        await car.at(f"/driver/offers/{run.offers[email(CAR)]}")
        expect(broken_rules() == [], broken_rules())
    await run.step("after the departure the drivers complete their rides", complete())


async def profiles(run, student, car):
    async def profile():
        await student.go("/student/profile")
        await student.fill("Full name", "")
        await student.click("Save name and place")
        await student.see("Enter full name.")
        await student.fill("Full name", STUDENT)
        await choose_place(student, "Gulberg")
        await student.click("Save name and place")
        await student.see("Your profile was saved.")
        await student.go("/student/find")
        await student.see("km by road to Gate 3")
        await student.go("/student/profile")
        for current, new, repeated, text in [("", "", "", "Enter current password."), ("wrong-word-1", "New-word-2027", "New-word-2027", "current password is wrong"),
                                             (PASSWORD, "New-word-2027", "New-word-2028", "not the same"), (PASSWORD, "New-word-2027", "New-word-2027", "The password was changed.")]:
            await student.fill("Current password", current)
            await student.fill("New password", new)
            await student.fill("Repeat the new password", repeated)
            await student.click("Change password")
            await student.see(text)
        await student.go("/student")
        expect(await student.path() == "/student", "this device stays signed in")
    await run.step("name, usual place and password of the student", profile())

    async def vehicle():
        await car.go("/driver/vehicle")
        await car.fill("Color", "Blue")
        await car.click("Send to the Admin")
        await confirm(car, "Replace your vehicle?", "Go back")
        await car.click("Send to the Admin")
        await confirm(car, "Replace your vehicle?", "Replace vehicle")
        await car.see("The vehicle was sent to the Admin.")
        await car.see("Earlier vehicles")
        await car.go("/driver/offer")
        await car.see("waits for approval")
        await car.click("Go to Vehicle")
        await car.at("/driver/vehicle")
    await run.step("a changed vehicle has to wait for the Admin", vehicle())


async def admin_work(run, tab, student, car):
    async def vehicles():
        await admin_action(tab, "drivers", email(CAR), "Reject vehicle", "Wrong color")
        await car.go("/driver/vehicle")
        await car.see("Register a vehicle")
        for field, value in (("Make", "Suzuki"), ("Model", "Alto"), ("Color", "Blue"), ("Vehicle registration number", "BRT-100")):
            await car.fill(field, value)
        await car.click("Car")
        await car.click("Send to the Admin")
        await car.see("The vehicle was sent to the Admin.")
        await admin_action(tab, "drivers", email(CAR), "Approve vehicle", "", needs=False)
        expect(rows("SELECT status FROM vehicles WHERE driver_id = %s ORDER BY id DESC LIMIT 1", (account_id(CAR),))[0]["status"] == "ACTIVE")
    await run.step("the Admin rejects and approves a vehicle", vehicles())

    async def reset():
        await admin_action(tab, "students", email(STUDENT), "Reset password", "Forgot it")
        await tab.see("Temporary password")
        password = await tab.js("document.querySelector('.font-mono').innerText")
        await tab.click("I have written it down")
        await tab.see("Reset password: done.")
        await student.go("/student")
        expect((await student.path()).startswith("/student/login"), "the old session has ended")
        await signed_in(student, "student", email(STUDENT), password)
        await student.go("/student/profile")
        await student.fill("Current password", password)
        await student.fill("New password", PASSWORD)
        await student.fill("Repeat the new password", PASSWORD)
        await student.click("Change password")
        await student.see("The password was changed.")
        log = str(rows("SELECT * FROM audit_logs"))
        expect(password not in log and "RESET_PASSWORD" in log)
    await run.step("the Admin gives a temporary password, which is not in the audit log", reset())

    async def suspend():
        await student.go("/student/profile")
        await admin_action(tab, "students", email(STUDENT), "Suspend account")
        await student.fill("Full name", "Changed Name")
        await student.click("Save name and place")
        await student.at("/student/login")
        expect(rows("SELECT full_name FROM accounts WHERE email = %s", (email(STUDENT),))[0]["full_name"] == STUDENT)
        await log_in(student, "student", email(STUDENT))
        await student.see("suspended")
        await admin_action(tab, "students", email(STUDENT), "Reactivate account", "", needs=False)
        await signed_in(student, "student", email(STUDENT))
        await admin_action(tab, "students", email("<b>Bold</b> Test"), "Deactivate account")
        await admin_action(tab, "students", email("Rejected Test"), "Approve account", "", needs=False)
        await admin_action(tab, "students", email("Rejected Test"), "Change to Driver")
        await admin_action(tab, "drivers", email("Rejected Test"), "Change to Student")
    await run.step("suspend, reactivate, close and change the role of accounts", suspend())

    async def dashboard():
        await tab.go("/admin")
        links = await tab.js("rm.list().filter(x => x[0] == 'link' && x[2].querySelector('.tabular-nums')).map(x => x[1])")
        expect(len(links) == 11, links)
        numbers = admin.dashboard(rows("SELECT id FROM accounts WHERE role = 'ADMIN'")[0]["id"])
        text = await tab.text()
        for name, key in [("Students", "students"), ("Active offers", "active_offers"), ("Completed rides", "completed_rides")]:
            expect(f"{numbers[key]}\n{name}" in text, (name, numbers[key]))
        for address in ["/admin/students", "/admin/drivers", "/admin/rides", "/admin/bookings", "/admin/audit", "/admin/lab",
                        "/admin/benchmark", "/admin/map", "/admin/profile", "/admin"]:
            await tab.link(address)
            await tab.at(address)
        await tab.click("Menu")
        await asyncio.sleep(0.4)
        await tab.click("Menu")
    await run.step("the numbers of the dashboard are those of MySQL; every link of the Admin menu", dashboard())


async def admin_rides(run, tab, car, student):
    async def new_ride():
        await car.go("/driver/offer")
        await choose_place(car, "Johar Town")
        await car.fill("Departure time", "09:00")
        await car.fill("R: farthest pickup by road", "10")
        await car.fill("L: longest detour", "6")
        await car.click("Review my offer")
        await car.click("Publish offer")
        await car.see("The offer was saved.")
        await student.go("/student/find")
        await choose_place(student, "Garden Town")
        await student.fill("Departure time", "09:10")
        await student.click("Review my request")
        await student.click("Find matching rides")
        await student.see("1 matching ride")
        await student.click("Ask for a seat")
        await student.see("was asked for a seat.")
    await run.step("a new offer and a new request for the Admin's checks", new_ride())
    run.request = rows("SELECT MAX(id) AS id FROM ride_requests")[0]["id"]
    run.offer = rows("SELECT MAX(id) AS id FROM ride_offers")[0]["id"]

    async def lab():
        await tab.go("/admin/lab")
        await tab.choose("Ride offer", await tab.js("document.querySelector('.q-select .q-field__native span').innerText"))
        await tab.click("Run the variants")
        await tab.see("The ranked answer")
        shown = await tab.js("[...document.querySelectorAll('table')][0].innerText")
        expect(shown.count("Yes") == 6 and "No" not in shown.split(), shown)
        expect(STUDENT in await tab.text())
    await run.step("the Matching Lab: all six variants give the same answer", lab())

    async def tables():
        await tab.go("/admin/rides")
        await tab.see("3 found")
        for column in ("No.", "Driver", "Start", "Leaves", "Seats free", "Status"):
            await tab.click(column, "sort")
        await tab.choose("Status", "Completed")
        await tab.see("2 found")
        await tab.click("Manage")
        await tab.see("Number plate")
        expect("Cancel offer" not in await tab.text(), "a completed offer cannot be cancelled")
        await tab.click("Close")
        await tab.fill("Driver, email or place", BIKE)
        await tab.see("1 found")
        await tab.click("Ride requests", "tab")
        await tab.see("3 found")
        for column in ("No.", "Student", "Pickup", "Leaves", "Status"):
            await tab.click(column, "sort")
        await tab.choose("Status", "Active")
        await tab.see("1 found")
        await tab.fill("Student, email or place", "Garden")
        await tab.see("1 found")
        await tab.click("Manage")
        await tab.see("Pickup")
        await tab.click("Close")
        await tab.click("Ride offers", "tab")
        await tab.go("/admin/bookings")
        for column in ("No.", "Student", "Driver", "Leaves", "Detour", "Status"):
            await tab.click(column, "sort")
        await tab.choose("Status", "Pending")
        await tab.see("1 found")
        await tab.fill("Student, driver or email", STUDENT)
        await tab.see("1 found")
        await tab.click("Manage")
        await tab.see("Pickup distance")
        await tab.click("Cancel booking")
        await confirm(tab, "Cancel booking?", "Cancel booking", "Browser test")
        await tab.see("Cancel booking: done.")
        expect(rows("SELECT status FROM bookings ORDER BY id DESC LIMIT 1")[0]["status"] == "CANCELLED")
    await run.step("tables of rides and bookings; the Admin cancels a booking", tables())

    async def cancel():
        await student.go(f"/student/requests/{run.request}")
        await student.click("Cancel this request")
        await confirm(student, "Cancel this request?", "Go back")
        await student.click("Cancel this request")
        await confirm(student, "Cancel this request?", "Cancel request")
        await student.see("The request was cancelled.")
        await car.go(f"/driver/offers/{run.offer}")
        await car.click("Cancel offer")
        await confirm(car, "Cancel this offer?", "Go back")
        await car.click("Cancel offer")
        await confirm(car, "Cancel this offer?", "Cancel offer")
        await car.see("The offer was cancelled.")
        expect("Edit" not in await car.js("rm.list().map(x => x[1])"))
    await run.step("the student cancels the request, and the driver the offer", cancel())
    await new_ride_again(run, new_ride)
    run.new_ride = new_ride

    async def admin_cancels():
        await tab.go("/admin/rides")
        await tab.choose("Status", "Active")
        await tab.see("1 found")
        await tab.click("Manage")
        await tab.click("Cancel offer")
        await confirm(tab, "Cancel offer?", "Cancel offer", "Browser test")
        await tab.see("Cancel offer: done.")
        await tab.click("Ride requests", "tab")
        await tab.choose("Status", "Active")
        await tab.see("1 found")
        await tab.click("Manage")
        await tab.click("Cancel request")
        await confirm(tab, "Cancel request?", "Cancel request", "Browser test")
        await tab.see("Cancel request: done.")
        await student.go("/student/notifications")
        await student.see("the Admin cancelled it (Browser test)")
        expect(broken_rules() == [], broken_rules())
    await run.step("the Admin cancels an offer and a request, and the people are told why", admin_cancels())

    async def rest():
        await tab.go("/admin/audit")
        for column in ("Time", "Admin", "Action", "Record", "Details", "Reason"):
            await tab.click(column, "sort")
        await tab.fill("Search the log", "SUSPEND_ACCOUNT")
        await tab.until("document.querySelectorAll('tbody tr').length == 1")
        await tab.fill("Search the log", "nothing like this")
        await tab.see("Nothing found")
        await tab.go("/admin/benchmark")
        for size in ("50 students", "200 students", "500 students"):
            await tab.click(size)
            await asyncio.sleep(0.4)
        await tab.see("41922.20")
        await tab.click("Export CSV")
        await tab.go("/admin/map")
        await tab.see("7,723")
        for _ in range(4):
            await tab.click("Zoom in", "map")
            await asyncio.sleep(0.8)
        await tab.gone("Zoom in to see the junctions.")
        await tab.until(f"{LAYERS} > 10")
        await tab.click("Zoom out", "map")
        await tab.go("/admin/profile")
        await tab.fill("Full name", "Test Admin")
        await tab.click("Save name")
        await tab.see("Your name was saved.")
        await tab.fill("Current password", PASSWORD)
        await tab.fill("New password", PASSWORD + "-b")
        await tab.fill("Repeat the new password", PASSWORD + "-b")
        await tab.click("Change password")
        await tab.see("The password was changed.")
        await tab.fill("Current password", PASSWORD + "-b")
        await tab.fill("New password", PASSWORD)
        await tab.fill("Repeat the new password", PASSWORD)
        await tab.click("Change password")
        await asyncio.sleep(1.5)
    await run.step("audit log, benchmark, road map and profile of the Admin", rest())


async def remaining(run, browser, tab, student, car):
    """Controls that the journeys above did not need."""
    async def driver_forms():
        await car.go("/driver/register")            # a signed-in person may open it too
        await car.click("Motorcycle")
        await car.click("Car")
        await car.see("Passenger seats without the driver")
        await car.go("/driver/vehicle")
        await car.click("Motorcycle")
        await car.gone("Passenger seats without the driver")
        await car.click("Car")
        await car.fill("Passenger seats without the driver", "4")
        await car.go("/driver/profile")
        await car.fill("Full name", CAR)
        await choose_place(car, "Johar Town")
        await car.fill("Name of this place", "Home")
        await car.click("Save name and place")
        await car.see("Your profile was saved.")
        expect(rows("SELECT home_label FROM accounts WHERE email = %s", (email(CAR),))[0]["home_label"] == "Home")
        await car.fill("Current password", PASSWORD)
        await car.fill("New password", PASSWORD + "-c")
        await car.fill("Repeat the new password", PASSWORD + "-c")
        await car.click("Change password")
        await car.see("The password was changed.")
        await signed_in(car, "driver", email(CAR), PASSWORD + "-c")
        accounts.change_password(account_id(CAR), "DRIVER", PASSWORD + "-c", PASSWORD, PASSWORD)
        await signed_in(car, "driver", email(CAR))
    await run.step("the profile and the vehicle form of the Driver", driver_forms())

    async def close_errors():
        """The red message at the top stays for 8 seconds. Its button Close takes it away at once."""
        async def closed(tab, text):
            await tab.see(text)
            await tab.click("Close")
            await tab.gone(text, 4)
        await student.go("/student/profile")
        await choose_place(student, "Garden Town")
        await student.fill("Name of this place", "Usual corner")
        await student.click("Save name and place")
        await student.see("Your profile was saved.")
        await student.fill("Current password", "not-the-password")
        await student.fill("New password", PASSWORD + "-d")
        await student.fill("Repeat the new password", PASSWORD + "-d")
        await student.click("Change password")
        await closed(student, "The current password is wrong.")
        for tab, address, button in ((student, "/student/find", "Review my request"), (car, "/driver/offer", "Review my offer")):
            await tab.go(address)                   # the usual place of the profile is already chosen here
            await tab.fill("Date", "")
            await tab.click(button)
            await closed(tab, "Choose a date and a time.")
    await run.step("the button Close takes an error message away", close_errors())

    await new_ride_again(run, run.new_ride)
    run.offer = rows("SELECT MAX(id) AS id FROM ride_offers")[0]["id"]

    async def edit_all():
        await student.click("Withdraw my question")
        await confirm(student, "Withdraw my question?", "Withdraw my question")
        await student.see("The booking was cancelled.")
        page = f"/driver/offers/{run.offer}/edit"
        await car.go(page)
        await choose_place(car, "Model Town")
        await car.fill("Name of this place", "New start")
        await car.fill("Date", f"{now() + timedelta(days=2):%Y-%m-%d}")
        await car.fill("Departure time", "10:15")
        await car.fill("R: farthest pickup by road", "12")
        await car.fill("L: longest detour", "7")
        await car.click("Review my offer")
        await car.click("Change something")
        await car.click("Review my offer")
        await car.click("Save changes")
        await car.see("The offer was saved.")
        saved = rows("SELECT * FROM ride_offers WHERE id = %s", (run.offer,))[0]
        expect((saved["start_label"], saved["radius_m"], saved["detour_m"], f"{saved['departure_at']:%d %H:%M}")
               == ("New start", 12000, 7000, f"{now() + timedelta(days=2):%d} 10:15"), saved)
    await run.step("every field of an offer can be edited while it has no passenger", edit_all())

    async def answers():
        await student.go("/student/find")
        await choose_place(student, "Garden Town")
        await student.fill("Name of this place", "Corner shop")
        await student.fill("Date", f"{now() + timedelta(days=2):%Y-%m-%d}")
        await student.fill("Departure time", "10:20")
        await student.click("Review my request")
        await student.click("Find matching rides")
        await student.see("1 matching ride")
        run.request = rows("SELECT MAX(id) AS id FROM ride_requests")[0]["id"]
        await student.click("Ask for a seat")
        await student.see("was asked for a seat.")
        await car.go("/driver/bookings")
        await car.click("Accept")
        await car.see("The seat is confirmed.")
        await car.click("Cancel this seat")
        await confirm(car, "Cancel this confirmed seat?", "Cancel this seat")
        await car.see("The seat is free again.")
        await student.go(f"/student/requests/{run.request}")
        await student.click("Ask for a seat")
        await student.see("was asked for a seat.")
        await tab.go("/admin/bookings")
        await tab.choose("Status", "Pending")
        await tab.see("1 found")
        await tab.click("Manage")
        await tab.click("Cancel booking")
        await confirm(tab, "Cancel booking?", "Go back")
        await tab.click("Close")
        await tab.go("/admin/rides")
        await tab.choose("Status", "Active")
        await tab.click("Manage")
        await tab.click("Cancel offer")
        await confirm(tab, "Cancel offer?", "Go back")
        await tab.click("Close")
        await car.go("/driver/bookings")
        await car.click("Reject")
        await confirm(car, "Reject this booking?", "Go back")
        await car.click("Reject")
        await confirm(car, "Reject this booking?", "Reject")
        await car.see("The student was told.")
    await run.step("the Driver answers on the Bookings page; the Admin looks and goes back", answers())

    async def admin_tables_rest():
        await tab.go("/admin/drivers")
        await tab.choose("Status", "Active")
        await tab.see("2 found")
        await tab.fill("Name or email", email(BIKE))
        await tab.see("1 found")
        await tab.click("Manage")
        await tab.click("Reset password")
        await confirm(tab, "Reset password?", "Go back")
        await tab.click("Close")
        await admin_action(tab, "drivers", email(BIKE), "Suspend account")
        await admin_action(tab, "drivers", email(BIKE), "Deactivate account")
        await admin_action(tab, "drivers", email(BIKE), "Reactivate account", "", needs=False)
        await tab.go("/admin/audit")
        await tab.click("Next page")
        await tab.until("document.querySelector('.q-table__bottom').innerText.includes('16\u2013')")
        await tab.click("Previous page")
        await tab.until("document.querySelector('.q-table__bottom').innerText.includes('1\u201315')")
        for page in ("/admin/audit", "/admin", "/admin/students", "/admin/drivers", "/admin/rides", "/admin/bookings"):
            await tab.go(page)
            await tab.choose("Records per page:", "5")
            await tab.until("document.querySelectorAll('tbody tr').length <= 5")
        await tab.go("/admin")
        for column in ("Time", "Admin", "Action", "Record", "Details", "Reason"):
            await tab.click(column, "sort")
    await run.step("the last steps of the Admin: driver accounts, pages of the tables", admin_tables_rest())


async def sweep(run, tabs):
    """Open each page and use every link, map and frame button that no test has used on this page yet."""
    count, wrong = 0, []

    async def portal(role, tab):
        nonlocal count
        for address in PAGES[role]:
            address = address.format(request=run.request, offer=run.offer)
            page = re.sub(r"\d+", "#", address)
            await tab.go(address)
            for kind, name in await tab.js("rm.list().map(x => [x[0], x[1]])"):
                if (page, kind, run.browser.common(name)) in run.browser.used:
                    continue
                try:
                    if kind == "link":
                        await tab.click(name, "link")
                        await tab.until(f"new RegExp('^{name.replace('#', '[0-9]+')}$').test(location.pathname)")
                        await tab.go(address)
                    elif kind == "map":
                        level = "getElement(document.querySelector('.leaflet-container')).map.getZoom()"
                        before = await tab.js(level)
                        await tab.click(name, "map")
                        await tab.until(f"{level} != {before}")
                    elif name == "Menu":
                        await tab.click(name)
                        await tab.click(name)
                    elif name == "Messages":
                        await tab.click(name)
                        await tab.at(f"/{role}/notifications")
                        await tab.go(address)
                    elif name in ("Date", "Departure time") and kind == "button":
                        await tab.click(name)
                        await tab.until("!!document.querySelector('.q-date, .q-time')")
                        await tab.key("Escape")
                        await tab.until("!document.querySelector('.q-date, .q-time')")
                    elif name == "Log out":
                        await tab.click(name)
                        await tab.at("/")
                        await signed_in(tab, role, {"student": email(STUDENT), "driver": email(CAR), "admin": "admin@example.com"}[role])
                        await tab.go(address)
                    else:
                        continue
                    count += 1
                except Problem as error:
                    wrong.append(f"{address} {kind} {name}: {str(error)[:150]}")
                    await tab.go(address)
    await asyncio.gather(*(portal(role, tab) for role, tab in tabs.items()))        # each portal has its own window
    run.note("every menu link, map button, picker and Log out works on every page", not wrong, wrong or f"{count} more controls used")


async def new_ride_again(run, make):
    await run.step("another ride for the next check", make())


async def browser_behaviour(run, browser, tab, student, car):
    async def keyboard():
        page = await browser.tab()
        await page.go("/student/login")
        await page.js("document.activeElement.blur()")
        order = []
        for _ in range(7):
            await page.key("Tab")
            order.append(await page.js("rm.name(document.activeElement)"))
        expect([name for name in order if name in ("Email", "Password", "Log in")] == ["Email", "Password", "Log in"], order)
        await page.js("rm.find('field', 'Email', 0).focus()")
        await page.call("Input.insertText", text=email(STUDENT))
        await page.key("Tab")
        await page.call("Input.insertText", text=PASSWORD)
        ring = await page.js("getComputedStyle(document.activeElement.closest('.q-field').querySelector('.q-field__control'), '::after').borderColor")
        await page.key("Enter")
        await page.at("/student")
        await page.js("rm.find('link', '/student/find', 0).focus()")
        await page.key("Enter")
        await page.at("/student/find")
        await page.close()
        return f"order: {order}; border of the field in focus: {ring}"
    await run.step("login and menu with the keyboard only", keyboard())

    async def dialog_keys():
        await student.go("/student/find")
        await choose_place(student, "Garden Town")
        await student.click("Review my request")
        await student.see("Check your request")
        for _ in range(6):
            await student.key("Tab")
            expect(await student.js("!!document.activeElement.closest('.q-dialog') || document.activeElement == document.body"),
                   await student.js("document.activeElement.outerHTML.slice(0, 200)"))
        await student.key("Escape")
        await student.gone("Check your request")
    await run.step("the keyboard stays inside an open dialog, and Escape closes it", dialog_keys())

    async def tabs():
        first = await browser.tab()
        await signed_in(first, "student", email(OTHER))
        second = await browser.tab(same_as=first)
        await second.go("/student/profile")
        expect(await second.path() == "/student/profile")
        await first.click("Log out")
        await first.at("/")
        await second.fill("Full name", "After the logout")
        await second.click("Save name and place")
        await second.at("/student/login")
        await first.js("history.back()")
        await asyncio.sleep(1.5)
        expect((await first.path()).startswith("/student/login"), await first.path())
        expect(rows("SELECT full_name FROM accounts WHERE email = %s", (email(OTHER),))[0]["full_name"] == OTHER)
        await first.close()
        await second.close()
    await run.step("logout in one tab ends the other tab too, also after the Back button", tabs())

    async def return_page():
        page = await browser.tab()
        await page.go("/student/requests")
        expect(await page.path() == "/student/login?next=/student/requests", await page.path())
        await page.fill("Email", email(STUDENT))
        await page.fill("Password", PASSWORD)
        await page.click("Log in")
        await page.at("/student/requests")
        await page.js("location.reload()")
        await asyncio.sleep(1)
        await page.at("/student/requests")
        for address in ("https://example.com", "//example.com", "/admin", "javascript:alert(1)"):
            fresh = await browser.tab()
            await fresh.go(f"/student/login?next={address}")
            await fresh.fill("Email", email(STUDENT))
            await fresh.fill("Password", PASSWORD)
            await fresh.click("Log in")
            await fresh.at("/student")
            await fresh.close()
        await page.close()
    await run.step("after the login the wanted page opens, but never another website", return_page())

    async def cookies():
        page = await browser.tab()
        await page.go("/student/login")
        before = (await page.call("Network.getCookies"))["cookies"][0]
        await page.fill("Email", email(STUDENT))
        await page.fill("Password", PASSWORD)
        await page.click("Log in")
        await page.at("/student")
        after = (await page.call("Network.getCookies"))["cookies"]
        expect(len(after) == 1 and after[0]["httpOnly"] and after[0].get("sameSite") == "Lax", after)
        expect(after[0]["value"] != before["value"] and await page.js("document.cookie") == "")
        thief = await browser.tab()
        await thief.call("Network.setCookie", name=before["name"], value=before["value"], url=browser.address)
        await thief.go("/student")
        expect((await thief.path()).startswith("/student/login"), "the cookie from before the login is worth nothing")
        for tab_ in (page, thief):
            await tab_.close()
        status, headers = next(value for url, value in page.requests.items() if url.endswith("/student"))
        headers = {name.lower(): value for name, value in headers.items()}
        expect(headers["x-frame-options"] == "DENY" and headers["cache-control"] == "no-store" and
               headers["x-content-type-options"] == "nosniff", headers)
    await run.step("the cookie is hidden from scripts and changes at the login; security headers", cookies())

    async def other_portals():
        for person, addresses in [(student, ["/driver", "/admin", "/admin/students", "/driver/offers/1"]),
                                  (car, ["/student", "/admin", "/student/find"]), (tab, ["/student", "/driver/vehicle"])]:
            home = "/" + ("student" if person is student else "driver" if person is car else "admin")
            for address in addresses:
                await person.go(address)
                expect(await person.path() == home, (address, await person.path()))
        await student.go("/student/requests/999999")
        await student.see("This request does not exist")
        await student.click("My Ride Requests")
        await student.at("/student/requests")
        await car.go("/driver/offers/999999")
        await car.see("This offer does not exist")
        await car.click("My Ride Offers")
        await car.at("/driver/offers")
        await student.call("Page.navigate", url=browser.address + "/student/requests/abc")
        await asyncio.sleep(1)
        expect("Traceback" not in await student.text())
        await student.call("Page.navigate", url=browser.address + "/no/such/page")
        await asyncio.sleep(1)
        expect("Traceback" not in await student.text())
    await run.step("typed addresses of other portals, missing records and wrong addresses", other_portals())

    async def time_zone():
        page = await browser.tab()
        await page.call("Emulation.setTimezoneOverride", timezoneId="America/New_York")
        await signed_in(page, "student", email(OTHER))
        await page.go("/student/find")
        await choose_place(page, "Garden Town")
        day = now() + timedelta(days=3)
        await page.fill("Date", f"{day:%Y-%m-%d}")
        await page.fill("Departure time", "00:10")
        await page.click("Review my request")
        await page.click("Find matching rides")
        await page.see("Your request was saved.")
        await page.see(f"{day:%a %d %b}, 00:10")
        saved = rows("SELECT departure_at FROM ride_requests ORDER BY id DESC LIMIT 1")[0]["departure_at"]
        expect(saved == day.replace(hour=0, minute=10, second=0, microsecond=0), saved)
        await page.close()
    await run.step("a browser in New York still books in Lahore time", time_zone())

    async def network():
        page = await browser.tab()
        await signed_in(page, "student", email(STUDENT))
        await page.go("/student/profile")
        await page.call("Network.emulateNetworkConditions", offline=True, latency=0, downloadThroughput=-1, uploadThroughput=-1)
        await page.js("window.socket.disconnect(); true")
        await asyncio.sleep(1.5)
        text = await page.text()
        await page.call("Network.emulateNetworkConditions", offline=False, latency=400, downloadThroughput=200_000, uploadThroughput=100_000)
        await page.go("/student/profile")
        await page.fill("Full name", STUDENT)
        await page.click("Save name and place")
        await page.see("Your profile was saved.", 30)
        await page.close()
        return "message while offline: " + str("onnection" in text)
    await run.step("a lost connection and a slow network", network())


async def sizes(run, browser, tabs):
    """Each page at eight sizes: nothing may be wider than the window, and the main controls must be inside."""
    folder = EVIDENCE / "screens"
    wide = []
    for tab in tabs.values():
        await tab.call("Network.setBlockedURLs", urls=["*tile.openstreetmap.org*"])      # do not load the map pictures again and again
    for role, tab in tabs.items():
        for address in PAGES[role]:
            address = address.format(request=run.request, offer=run.offer)
            await tab.go(address)
            for width, height in SIZES:
                await tab.size(width, height)
                await asyncio.sleep(0.35)
                found = await tab.js("""(() => { const w = document.documentElement.clientWidth, bad = [];
                    if (document.documentElement.scrollWidth > w + 1) bad.push('page is ' + document.documentElement.scrollWidth);
                    for (const [kind, name, e] of rm.list()) { const r = e.getBoundingClientRect();
                      if ((r.right > w + 1 || r.left < -1) && !e.closest('.q-table__middle') && !e.closest('.q-drawer') && !e.closest('.leaflet-container')) bad.push(kind + ' ' + name) }
                    return bad })()""")
                if found:
                    wide.append((address, width, found[:4]))
                if run.name == "chrome" and (width, height) in ((360, 800), (768, 1024)) or address in ("/", "/student/find", "/admin/drivers"):
                    await tab.picture(folder / f"{run.name}-{width}-{address.strip('/').replace('/', '-') or 'first-page'}.png")
        await tab.size(1280)
    run.note("31 pages at 8 sizes (248 views): nothing is cut off or wider than the window", not wide, wide)

    async def phone_menu():
        tab = tabs["student"]
        await tab.size(360, 800)
        await tab.go("/student")
        await tab.click("Menu")
        await asyncio.sleep(0.6)
        await tab.link("/student/find", nth=0)
        await tab.at("/student/find")
        await tab.size(1280)
    await run.step("the menu of a phone opens and leads to a page", phone_menu())


async def accessibility(run, tabs):
    file = os.environ.get("AXE_FILE")
    if not file:
        return
    code, found = Path(file).read_text(encoding="utf-8"), {}
    for role, tab in tabs.items():
        for address in PAGES[role]:
            address = address.format(request=run.request, offer=run.offer)
            await tab.go(address)
            await tab.js(code + "; true")
            problems = await tab.js("""axe.run(document, {runOnly: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa']}).then(r => r.violations.map(
                v => [v.id, v.impact, v.help, v.nodes.length, v.nodes[0].html.slice(0, 160), v.nodes[0].target.join(' ')]))""")
            for name, impact, text, count, html, _ in problems:
                entry = found.setdefault(name, {"impact": impact, "rule": text, "pages": [], "places": 0, "example": html})
                entry["pages"].append(address)
                entry["places"] += count
    run.axe = found
    bad = {name: value for name, value in found.items() if value["impact"] in ("serious", "critical")}
    run.note("WCAG 2.1 A and AA rules of axe-core on 31 pages: no serious or critical problem", not bad, json.dumps(bad))


async def test(name):
    port = 8090 + (name == "edge")
    prepare()
    environment = {**os.environ, "PORT": str(port), "APP_HOST": "127.0.0.1"}
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    with open(EVIDENCE / f"browser-{name}-server.txt", "w", encoding="utf-8") as output:
        server = subprocess.Popen([sys.executable, "-m", "backend.tests.browser.server"], cwd=config.PROJECT_FOLDER, env=environment,
                                  stdin=subprocess.PIPE, stdout=output, stderr=output)
        try:
            for _ in range(120):
                try:
                    urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=2).read()
                    break
                except OSError:
                    await asyncio.sleep(0.5)
            async with Browser(name, f"http://127.0.0.1:{port}", port + 1300, sorted(PEOPLE, key=len, reverse=True)) as browser:
                run = Run(browser)
                run.name = name
                guest, student, other, car, bike, boss = [await browser.tab() for _ in range(6)]
                every = [guest, student, other, car, bike, boss]
                await public_pages(run, guest)
                await approval(run, boss, student)
                await admin_tables(run, boss)
                await driver_offers(run, car, bike)
                await student_requests(run, student)
                await bookings(run, student, car, bike, other)
                await profiles(run, student, car)
                await admin_work(run, boss, student, car)
                await admin_rides(run, boss, car, student)
                await remaining(run, browser, boss, student, car)
                await browser_behaviour(run, browser, boss, student, car)
                with transaction() as db:       # an open request and offer again, so that these pages are full
                    db.run("UPDATE ride_requests SET status = 'ACTIVE' WHERE id = %s", (run.request,))
                    db.run("UPDATE ride_offers SET status = 'ACTIVE' WHERE id = %s", (run.offer,))
                portals = {"open": guest, "student": student, "driver": car, "admin": boss}
                await sweep(run, portals)
                await accessibility(run, portals)
                await sizes(run, browser, portals)
                errors = [error for tab in every for error in tab.errors]
                run.note("no error in the browser console during the whole test", not errors, errors)
                run.note("all rules between the tables hold after the whole test", not broken_rules(), broken_rules())
                report = {"browser": browser.version, "finished": f"{now():%Y-%m-%d %H:%M}", "results": run.results,
                          "controls": sorted([*key, key in browser.used] for key in browser.seen | browser.used),
                          "axe": getattr(run, "axe", None)}
        finally:
            server.stdin.close()
            server.wait(60)
    log = (EVIDENCE / f"browser-{name}-server.txt").read_text(encoding="utf-8")
    secret = [word for word in (PASSWORD, "$argon2", "@student.uet.edu.pk", "admin@example.com") if word in log]
    report["results"].append({"title": "the log of the server has no email, password or traceback",
                              "passed": not secret and "Traceback" not in log, "detail": f"{secret} {log.count('Traceback')} tracebacks"})
    (EVIDENCE / f"browser-{name}.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    failed = [result for result in report["results"] if not result["passed"]]
    unused = [control[:3] for control in report["controls"] if not control[3]]
    print(f"{report['browser']}: {len(report['results'])} checks, {len(failed)} failed. {len(report['controls'])} controls, "
          f"{len(unused)} not used:")
    for control in unused:
        print("   ", *control)


if __name__ == "__main__":
    asyncio.run(test(sys.argv[1] if len(sys.argv) > 1 else "chrome"))
