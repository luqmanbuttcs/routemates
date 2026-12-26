"""The website itself: who may open which address, and the login through the real pages.

NiceGUI simulates the browser here. The services behind the pages have their own tests.
"""
import sys

import pytest
from nicegui import ui
from nicegui.testing import user_simulation

from backend import config
from backend.services import accounts, admin
from backend.services.app_state import AppState
from backend.tests.app.conftest import PASSWORD

STUDENT_PAGES = ["/student", "/student/find", "/student/requests", "/student/requests/1", "/student/profile",
                 "/student/notifications"]
DRIVER_PAGES = ["/driver", "/driver/offer", "/driver/offers", "/driver/offers/1", "/driver/offers/1/edit",
                "/driver/bookings", "/driver/vehicle", "/driver/profile", "/driver/notifications"]
ADMIN_PAGES = ["/admin", "/admin/students", "/admin/drivers", "/admin/rides", "/admin/bookings", "/admin/audit",
               "/admin/lab", "/admin/benchmark", "/admin/map", "/admin/profile"]
PAGES = {"STUDENT": STUDENT_PAGES, "DRIVER": DRIVER_PAGES, "ADMIN": ADMIN_PAGES}
OPEN_PAGES = ["/", "/student/login", "/student/register", "/driver/login", "/driver/register", "/admin/login"]


@pytest.fixture
async def user(world, monkeypatch):
    """A simulated browser on a fresh copy of the website, with the small map and the test database."""
    for name in list(sys.modules):
        if name == "ui" or name.startswith("ui."):
            del sys.modules[name]           # so that main.py adds all pages again
    monkeypatch.setattr(config, "STORAGE_SECRET", "only-for-the-tests-" + "x" * 32)
    monkeypatch.setattr(AppState, "start", lambda self: None)
    async with user_simulation(main_file=config.PROJECT_FOLDER / "main.py") as simulated:
        yield simulated


async def sign_in(user, world, role):
    """Log in through the page of the portal. Returns the id of the account."""
    if role == "ADMIN":
        account_id = world.admin
    else:
        account_id = world.student() if role == "STUDENT" else world.driver()
    await user.open(f"/{role.lower()}/login")
    user.find("Email").type(world.row("accounts", account_id)["email"])
    user.find("Password").type(PASSWORD)
    user.find(kind=ui.button, content="Log in").click()
    await user.should_see("Log out", retries=40)
    return account_id


async def test_every_page_is_listed_here(user):
    """A new page must be added to the lists above, so that its protection is tested too."""
    from nicegui import app
    found = {route.path.replace("{request_id}", "1").replace("{offer_id}", "1") for route in app.routes
             if getattr(route, "path", "").startswith(("/student", "/driver", "/admin"))}
    assert found == set(STUDENT_PAGES + DRIVER_PAGES + ADMIN_PAGES + OPEN_PAGES) - {"/"}


async def test_open_pages(user, world):
    for path in OPEN_PAGES:
        await user.open(path)
        await user.should_see("RouteMates", retries=40)
        await user.should_not_see("Log out")


async def test_without_login_every_portal_page_leads_to_the_login(user, world):
    for role, paths in PAGES.items():
        for path in paths + [paths[0] + "/"]:
            answer = await user.http_client.get(path, follow_redirects=False)
            assert answer.status_code == 303, path
            assert answer.headers["location"].startswith(f"/{role.lower()}/login"), path


@pytest.mark.parametrize("role", ["STUDENT", "DRIVER", "ADMIN"])
async def test_a_role_opens_only_its_own_pages(user, world, role):
    await sign_in(user, world, role)
    for owner, paths in PAGES.items():
        for path in paths:
            answer = await user.http_client.get(path, follow_redirects=False)
            if owner == role:
                assert answer.status_code == 200, path
            else:
                assert (answer.status_code, answer.headers["location"]) == (303, f"/{role.lower()}"), path


async def test_wrong_login_stays_outside(user, world):
    email = world.row("accounts", world.student())["email"]
    await user.open("/student/login")
    user.find("Email").type(email)
    user.find("Password").type("wrong-password-1")
    user.find(kind=ui.button, content="Log in").click()
    await user.should_see(accounts.WRONG_LOGIN, retries=40)
    assert (await user.http_client.get("/student", follow_redirects=False)).status_code == 303


async def test_suspended_student_loses_the_open_portal(user, world):
    student = await sign_in(user, world, "STUDENT")
    admin.change_status(world.admin, student, "suspend", "Test")
    answer = await user.http_client.get("/student", follow_redirects=False)
    assert answer.headers["location"].startswith("/student/login")


async def test_records_of_others_look_missing(user, world):
    offer = world.offer(world.driver())
    _, request, _ = world.booking(None, offer, accepted=False)      # another student's request
    await sign_in(user, world, "STUDENT")
    await user.open(f"/student/requests/{request}")
    await user.should_see("This request does not exist", retries=40)


async def test_student_books_through_the_page(user, world):
    driver = world.driver("Kind Driver")
    offer = world.offer(driver)
    student = await sign_in(user, world, "STUDENT")
    request = world.request(student)
    await user.open(f"/student/requests/{request}")
    await user.should_see("Kind Driver", retries=40)
    user.find("Ask for a seat").click()
    await user.should_see("Kind Driver was asked for a seat.", retries=40)
    await user.should_see("Withdraw my question", retries=40)
    assert world.row("ride_offers", offer)["seats_available"] == 3


async def test_typed_html_is_shown_as_text(user, world):
    driver = world.driver("<img src=x onerror=alert(1)>")
    world.offer(driver)
    student = await sign_in(user, world, "STUDENT")
    await user.open(f"/student/requests/{world.request(student)}")
    await user.should_see("<img src=x onerror=alert(1)>", retries=40)


async def test_health(user):
    assert (await user.http_client.get("/health")).json() == {"status": "ok"}
