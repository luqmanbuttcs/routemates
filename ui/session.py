"""Who is signed in. The guard protects every page of a portal, also when somebody types the address.

The secret token of a session is in the browser's cookie, which is signed and hidden from scripts. A page of
NiceGUI talks over a web socket and cannot change a cookie, so the login ends with a visit to /enter.
"""
import secrets
import time
from urllib.parse import quote

from nicegui import app, run, ui
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import RedirectResponse

from backend import config
from backend.services import accounts
from backend.services.app_state import state
from backend.storage.database import StorageError

PORTALS = {"student": "STUDENT", "driver": "DRIVER", "admin": "ADMIN"}      # first part of the address -> role
OPEN_PAGES = ["/student/login", "/student/register", "/driver/login", "/driver/register", "/admin/login"]
HEADERS = {
    "X-Frame-Options": "DENY",                    # no other website can show RouteMates inside its own page
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",      # OpenStreetMap needs to see the origin
}
ENTER_SECONDS = 60
entering = {}       # one-time code -> (browser id, token, page to open, time limit)


def home_of(role):
    return f"/{role.lower()}"


class PortalGuard(BaseHTTPMiddleware):
    """Runs before every page. Only an account with the right role gets past it into a portal."""

    async def dispatch(self, request, call_next):
        response = await self.answer(request, call_next)
        for name, value in HEADERS.items():
            response.headers[name] = value
        return response

    async def answer(self, request, call_next):
        path = request.scope["path"]
        role = PORTALS.get(path.strip("/").split("/")[0].lower())
        if role is None or path in OPEN_PAGES:
            return await call_next(request)
        if state.map_problem:
            return RedirectResponse("/", 303)       # the first page shows the problem; no portal works without a map
        try:
            account = await run.io_bound(accounts.account_of_session, request.session.get("token"))
        except StorageError as error:
            state.database_problem = str(error)
            return RedirectResponse("/", 303)
        if state.database_problem:
            await run.io_bound(state.connect_database)      # MySQL answers again, so the old message must go
        if account is None:
            return RedirectResponse(f"{home_of(role)}/login?next={quote(path)}", 303)
        if account["role"] != role:
            return RedirectResponse(home_of(account["role"]), 303)
        request.state.account = account
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"      # the Back button must not show a portal after the logout
        return response


app.add_middleware(PortalGuard)


def account():
    """The signed-in account of this page. The guard has already checked it."""
    return ui.context.client.request.state.account


def token():
    """The secret token with which this page was opened."""
    return ui.context.client.request.session.get("token")


def is_portal_page():
    return hasattr(ui.context.client.request.state, "account")


async def still_signed_in():
    """Check the session again before an action, because a page can stay open for a long time."""
    current = await run.io_bound(accounts.account_of_session, token())
    return current is not None and current["id"] == account()["id"] and current["role"] == account()["role"]


def visitor_address():
    """The visitor's IP address, for the login limit. Behind a proxy it is in the configured header."""
    request = ui.context.client.request
    if config.CLIENT_IP_HEADER:
        return request.headers.get(config.CLIENT_IP_HEADER, "unknown")
    return request.client.host if request.client else "unknown"


# ---- login and logout ----

def sign_in(new_token, role, next_page=""):
    """Send this browser to /enter, where it gets the token. next_page is used only inside the same portal."""
    for code in [code for code, ticket in entering.items() if ticket[3] < time.monotonic()]:
        del entering[code]
    home = home_of(role)
    code = secrets.token_urlsafe(24)
    entering[code] = (app.storage.browser["id"], new_token, next_page if next_page.startswith(home + "/") else home,
                      time.monotonic() + ENTER_SECONDS)
    ui.navigate.to(f"/enter?code={code}")


@app.get("/enter", include_in_schema=False)
def enter(request: Request, code: str = ""):
    """Put the token into the cookie. The code works once, for a minute, and only in the browser that logged in.

    The browser also gets a new id, so a cookie that somebody planted before the login is worth nothing after it.
    """
    browser, new_token, page, until = entering.pop(code, (None, None, "/", 0))
    if browser is None or browser != request.session.get("id") or until < time.monotonic():
        return RedirectResponse("/", 303)
    request.session.clear()
    request.session.update(id=secrets.token_urlsafe(24), token=new_token)
    return RedirectResponse(page, 303)


@app.get("/leave", include_in_schema=False)
def leave(request: Request):
    """Forget the token in this browser. sign_out has already ended the session in MySQL."""
    request.session.clear()
    return RedirectResponse("/", 303)


async def sign_out():
    try:
        await run.io_bound(accounts.logout, token())
    except StorageError:
        pass            # the browser forgets the token now, and the session ends by itself
    ui.navigate.to("/leave")
