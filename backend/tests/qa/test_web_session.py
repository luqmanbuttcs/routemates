"""Sections A, S and V: cookies, the one-time login code, security headers, broken map or database, and the log."""
import logging
import time

import pytest
from nicegui import ui

from backend.services import accounts, admin
from backend.services.errors import AccessError, UserError
from backend.storage.database import StorageError, transaction
from backend.tests.app.conftest import PASSWORD
from backend.tests.app.test_pages import ADMIN_PAGES, DRIVER_PAGES, STUDENT_PAGES, sign_in, user  # noqa: F401


def ui_session():
    """The module of the website that runs now. The fixture `user` loads it again for every test."""
    from ui import session
    return session


async def cookies_after(user, address):
    answer = await user.http_client.get(address, follow_redirects=False)
    return answer, answer.headers.get("set-cookie", "")


async def test_s020_every_answer_has_the_security_headers(user, world):
    for address in ("/", "/student/login", "/student", "/admin/students", "/health", "/no/such/page"):
        headers = (await user.http_client.get(address, follow_redirects=False)).headers
        assert headers["x-frame-options"] == "DENY", address
        assert headers["x-content-type-options"] == "nosniff", address
        assert headers["referrer-policy"] == "strict-origin-when-cross-origin", address


@pytest.mark.parametrize("role, page", [("STUDENT", "/student"), ("DRIVER", "/driver"), ("ADMIN", "/admin")])
async def test_v016_portal_pages_are_not_kept_by_the_browser(user, world, role, page):
    await sign_in(user, world, role)
    assert (await user.http_client.get(page)).headers["cache-control"] == "no-store"


async def test_s018_cookie_is_hidden_from_scripts_and_other_websites(user, world):
    _, cookie = await cookies_after(user, "/")
    assert "httponly" in cookie.lower() and "samesite=lax" in cookie.lower()


async def test_s019_login_changes_the_browser_id_and_logout_forgets_the_token(user, world):
    await user.open("/student/login")
    before = user.http_client.cookies["session"]
    await sign_in(user, world, "STUDENT")
    during = user.http_client.cookies["session"]
    assert during != before
    user.find("Log out").click()
    await user.should_see("Share the ride to UET", retries=40)
    assert (await user.http_client.get("/student", follow_redirects=False)).status_code == 303
    user.http_client.cookies.set("session", during)         # somebody copied the cookie before the logout
    answer = await user.http_client.get("/student", follow_redirects=False)
    assert answer.headers["location"].startswith("/student/login")


@pytest.mark.parametrize("change", ["", "x", "eyJ0b2tlbiI6ICJ4In0=.x.y"])
async def test_s021_changed_cookie_is_worth_nothing(user, world, change):
    await sign_in(user, world, "STUDENT")
    cookie = user.http_client.cookies["session"]
    user.http_client.cookies.clear()
    user.http_client.cookies.set("session", change + (cookie[:-4] if change != "" else ""))
    assert (await user.http_client.get("/student", follow_redirects=False)).status_code == 303


async def ticket(user, world, browser=None, until=60):
    """Put a login code into the module as sign_in does. Returns the code."""
    session = ui_session()
    student = world.student()
    token = accounts.login("STUDENT", world.row("accounts", student)["email"], PASSWORD, "test")
    await user.open("/student/login")
    if browser is None:
        from nicegui import app
        with user.client:
            browser = app.storage.browser["id"]
    session.entering["code-1"] = (browser, token, "/student/profile", time.monotonic() + until)
    return "code-1"


async def test_s021_login_code_works_once(user, world):
    code = await ticket(user, world)
    answer = await user.http_client.get(f"/enter?code={code}", follow_redirects=False)
    assert answer.headers["location"] == "/student/profile"
    assert (await user.http_client.get("/student", follow_redirects=False)).status_code == 200
    await user.http_client.get("/leave", follow_redirects=False)
    assert (await user.http_client.get(f"/enter?code={code}", follow_redirects=False)).headers["location"] == "/"
    assert (await user.http_client.get("/student", follow_redirects=False)).status_code == 303


@pytest.mark.parametrize("values", [{"browser": "another browser"}, {"until": -1}])
async def test_s021_login_code_of_another_browser_or_an_old_one_is_refused(user, world, values):
    code = await ticket(user, world, **values)
    assert (await user.http_client.get(f"/enter?code={code}", follow_redirects=False)).headers["location"] == "/"
    assert (await user.http_client.get("/student", follow_redirects=False)).status_code == 303


@pytest.mark.parametrize("address", ["/enter", "/enter?code=", "/enter?code=guess", "/enter?code=%00%ff"])
async def test_s021_guessed_login_code_leads_to_the_first_page(user, world, address):
    assert (await user.http_client.get(address, follow_redirects=False)).headers["location"] == "/"


async def test_k_broken_map_shows_its_reason_and_closes_the_portals(user, world):
    from backend.services.app_state import state
    await sign_in(user, world, "STUDENT")
    state.map_problem = "nodes.csv could not be read"
    try:
        for page in (STUDENT_PAGES + DRIVER_PAGES + ADMIN_PAGES):
            answer = await user.http_client.get(page, follow_redirects=False)
            assert (answer.status_code, answer.headers["location"]) == (303, "/"), page
        await user.open("/")
        await user.should_see("nodes.csv could not be read", retries=40)
    finally:
        state.map_problem = None


async def test_r020_database_that_is_away_leads_to_the_first_page(user, world, monkeypatch):
    from backend.services.app_state import state
    await sign_in(user, world, "STUDENT")

    def away(token):
        raise StorageError("The database cannot be reached.")
    with monkeypatch.context() as change:
        change.setattr(accounts, "account_of_session", away)
        answer = await user.http_client.get("/student", follow_redirects=False)
        assert answer.headers["location"] == "/"
        assert state.database_problem == "The database cannot be reached."
    try:                                            # nobody pressed Try again, and the old message is gone all the same
        page = await user.http_client.get("/student", follow_redirects=False)
        assert page.status_code == 200 and "The database cannot be reached." not in page.text
        assert state.database_problem is None
    finally:
        state.database_problem = None


async def test_d_open_page_of_a_suspended_student_cannot_act(user, world):
    """The page stays open in the browser, but its buttons must not work any more."""
    world.offer(world.driver("Kind Driver"))
    student = await sign_in(user, world, "STUDENT")
    await user.open(f"/student/requests/{world.request(student)}")
    await user.should_see("Ask for a seat", retries=40)
    admin.change_status(world.admin, student, "suspend", "Test")
    user.find("Ask for a seat").click()
    await user.should_not_see("was asked for a seat", retries=5)
    with transaction() as db:
        assert db.one("SELECT COUNT(*) AS n FROM bookings")["n"] == 0


def test_s033_log_names_events_but_no_person_and_no_secret(world, caplog):
    caplog.set_level(logging.INFO, "routemates")
    driver = world.driver()
    offer = world.offer(driver)
    student, _, _ = world.booking(driver, offer, accepted=True)
    email = world.row("accounts", student)["email"]
    token = accounts.login("STUDENT", email, PASSWORD, "10.1.2.3")
    for role, address, password in [("STUDENT", email, "wrong-word-7"), ("STUDENT", "2099cs999@student.uet.edu.pk", "wrong-word-7"),
                                    ("DRIVER", email, PASSWORD)]:
        with pytest.raises(UserError):
            accounts.login(role, address, password, "10.1.2.3")
    with pytest.raises(AccessError):
        admin.dashboard(student)
    new_password = admin.reset_password(world.admin, student, "Asked in person")
    text = caplog.text
    for expected in (f"offer {offer}: published", "PENDING to ACCEPTED", f"account {student} logged in as STUDENT", "unknown email",
                     f"wrong password for account {student}", "is not a DRIVER", "access denied", "RESET_PASSWORD"):
        assert expected in text, expected
    for secret in (email, "2099cs999", PASSWORD, "wrong-word-7", token, accounts.token_hash(token), new_password, "$argon2"):
        assert secret not in text, secret


def test_s033_a_step_that_was_rolled_back_is_not_in_the_log(world, caplog):
    caplog.set_level(logging.INFO, "routemates")
    with pytest.raises(RuntimeError):
        with transaction() as db:
            db.event("offer 1: never happened")
            raise RuntimeError
    assert "never happened" not in caplog.text


async def test_a_login_button_with_a_page_of_another_website(user, world):
    """?next= is used only inside the same portal."""
    email = world.row("accounts", world.student())["email"]
    for wanted in ("https://example.com/", "//example.com", "/admin", "/studentx", "\\\\example.com"):
        await user.open(f"/student/login?next={wanted}")
        user.find("Email").type(email)
        user.find("Password").type(PASSWORD)
        user.find(kind=ui.button, content="Log in").click()
        await user.should_see("Log out", retries=40)
        assert user.back_history[-1].startswith(("/student", "/enter")), user.back_history
        await user.http_client.get("/leave")


@pytest.mark.parametrize("error, shown", [
    (RuntimeError("secret detail of the code"), "Nothing was changed."), (StorageError("MySQL cannot be reached."), "MySQL cannot be reached.")],
    ids=["unexpected", "database"])
async def test_s039_an_error_inside_a_page_shows_no_details(user, world, monkeypatch, caplog, error, shown):
    from backend.services import rides
    await sign_in(user, world, "STUDENT")

    def fail(*values):
        raise error
    monkeypatch.setattr(rides, "requests_of", fail)
    answer = await user.http_client.get("/student/requests")
    assert answer.status_code == 500
    assert "This page could not be shown" in answer.text and shown in answer.text
    assert "secret detail" not in answer.text and "Traceback" not in answer.text and "RuntimeError" not in answer.text
    assert str(error) in caplog.text                # the log of the server has them
    caplog.clear()
