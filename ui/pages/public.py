"""The pages before the login: the landing page, two registrations and three logins."""
from functools import lru_cache

from nicegui import app, ui

from backend import config
from backend.services import accounts, map_service
from backend.services.app_state import state
from backend.services.errors import UserError
from backend.storage.database import StorageError
from ui import session
from ui.components.actions import run_action
from ui.components.forms import VehicleFields, filled, password_field, text_field
from ui.components.layout import LINK, card, empty_state, heading, public_frame, section

EMAIL_HINT = f"Like {config.STUDENT_EMAIL_EXAMPLE}"


@lru_cache(maxsize=1)
def road_picture():
    """The main roads of our own map as one SVG picture, with Gate 3 as a dot."""
    service = map_service.get()
    lines = service.main_roads()["geometry"]["coordinates"]
    west, east, south, north = 74.187, 74.487, 31.527, 31.627      # Gate 3 is right of the middle
    scale = 1000 / (east - west)
    height = (north - south) * scale / 0.8526          # a degree of longitude is shorter than one of latitude

    def place(longitude, latitude):
        return f"{(longitude - west) * scale:.0f} {(north - latitude) * scale / 0.8526:.0f}"
    path = "".join("M" + "L".join(place(*point) for point in line) for line in lines)
    latitude, longitude = service.position(service.road_map.uet)
    x, y = place(longitude, latitude).split()
    return (f'<svg viewBox="0 0 1000 {height:.0f}" preserveAspectRatio="xMidYMid slice" aria-hidden="true" '
            'style="position:absolute;inset:0;width:100%;height:100%">'
            f'<path d="{path}" fill="none" stroke="#9cc3e6" stroke-width="1.6" opacity="0.55"/>'
            f'<circle cx="{x}" cy="{y}" r="22" fill="#fb923c" opacity="0.35"/>'
            f'<circle cx="{x}" cy="{y}" r="8" fill="#fb923c"/></svg>')


@ui.page("/")
def landing_page():
    with public_frame("Share the ride to UET"):
        with ui.element("div").classes("relative w-full overflow-hidden rounded-lg bg-[#12324f] text-white"):
            if not state.map_problem:
                ui.html(road_picture(), sanitize=False)
                ui.element("div").classes("absolute inset-0 bg-gradient-to-r from-[#12324f] from-30% to-transparent")
            with ui.column().classes("relative p-6 md:p-12 gap-3 max-w-xl"):
                ui.label("Share the ride to UET Gate 3").classes(
                    "text-3xl md:text-4xl font-semibold leading-tight").props("role=heading aria-level=1")
                ui.label("RouteMates finds drivers and students of UET Computer Science whose roads to the "
                         "campus already fit together.").classes("text-lg text-sky-50")
        with ui.element("div").classes("w-full grid grid-cols-1 md:grid-cols-3 gap-4"):
            portal_card("Student Portal", "school", "Find a driver who passes near you and ask for a seat.",
                        "/student/login", "/student/register")
            portal_card("Driver Portal", "directions_car", "Offer free seats in your car or on your motorcycle.",
                        "/driver/login", "/driver/register")
            portal_card("Admin Portal", "admin_panel_settings", "Approve accounts and look after the rides.",
                        "/admin/login")
        section("How a ride is found")
        with ui.element("div").classes("w-full grid grid-cols-1 md:grid-cols-3 gap-4"):
            for title, text in [
                    ("Real roads", "Distances follow the mapped roads of Lahore, with their one-way directions."),
                    ("The driver's limits", "Each driver chooses how far a pickup may be and how much longer the trip "
                                            "may get."),
                    ("A small detour first", "Rides that fit are ordered by the extra distance for the driver.")]:
                with ui.column().classes("gap-1"):
                    ui.label(title).classes("font-semibold")
                    ui.label(text).classes("text-slate-700")
        ui.label("A student project for Data Structures and Algorithms. It is not an official UET service.").classes(
            "text-sm text-slate-600")


def error_page(error):
    """Shown when a page fails. The details go to the log of the server and never to the visitor."""
    known = isinstance(error, (UserError, StorageError))        # their texts are written for visitors
    with public_frame("Something went wrong"):
        empty_state("error_outline", "This page could not be shown",
                    str(error) if known else "Nothing was changed. Go back to the first page and try again.",
                    "First page", "/")


app.on_page_exception(error_page)


def portal_card(title, icon, text, login, register=None):
    with card().classes("justify-between"):
        with ui.column().classes("gap-2"):
            ui.icon(icon).classes("text-3xl text-primary")
            section(title)
            ui.label(text).classes("text-slate-700")
        with ui.row().classes("gap-2"):
            ui.button("Log in", on_click=lambda: ui.navigate.to(login)).props("unelevated no-caps")
            if register:
                ui.button("Create an account", on_click=lambda: ui.navigate.to(register)).props("outline no-caps")


# ---- login ----

def login_page(role, next_page):
    name = accounts.ROLE_NAMES[role]
    with public_frame(f"{name} login"):
        with ui.column().classes("w-full max-w-md mx-auto gap-4"):
            heading(f"{name} login")
            with card():
                email = text_field("Email", autocomplete="username", hint=EMAIL_HINT if role != "ADMIN" else None,
                                   longest=190)
                password = password_field("Password", "current-password")

                async def sign_in():
                    if not filled(email, password):
                        return
                    worked, token = await run_action(button, accounts.login, role, email.value, password.value,
                                                     session.visitor_address())
                    if worked:
                        session.sign_in(token, role, next_page)
                button = ui.button("Log in", on_click=sign_in).props("unelevated no-caps").classes("w-full")
                password.on("keydown.enter", sign_in)
            if role != "ADMIN":
                ui.link(f"Create a {name} account", f"/{role.lower()}/register").classes(LINK)
                ui.label("Forgot your password? Ask the Admin of the project. RouteMates sends no emails."
                         ).classes("text-sm text-slate-600")


@ui.page("/student/login")
def student_login_page(next: str = ""):
    login_page("STUDENT", next)


@ui.page("/driver/login")
def driver_login_page(next: str = ""):
    login_page("DRIVER", next)


@ui.page("/admin/login")
def admin_login_page(next: str = ""):
    login_page("ADMIN", next)


# ---- registration ----

def register_page(role):
    name = accounts.ROLE_NAMES[role]
    other = "Driver" if role == "STUDENT" else "Student"
    with public_frame(f"{name} registration"):
        with ui.column().classes("w-full max-w-2xl mx-auto gap-4") as page:
            heading(f"Create a {name} account",
                    f"One UET email can have one account: Student or Driver. If you need a {other} account, "
                    "register there instead.")
            with card():
                full_name = text_field("Full name", autocomplete="name")
                email = text_field("UET email", autocomplete="username", hint=EMAIL_HINT, longest=190)
                password = password_field("Password", hint="At least 8 characters with a letter and a number")
                repeated = password_field("Repeat the password")
            vehicle = None
            if role == "DRIVER":
                with card():
                    section("Your vehicle")
                    vehicle = VehicleFields()

            async def register():
                complete = filled(full_name, email, password, repeated)
                if vehicle and not vehicle.filled() or not complete:
                    return
                values = [full_name.value, email.value, password.value, repeated.value]
                if vehicle:
                    worked, _ = await run_action(button, accounts.register_driver, *values, vehicle.values())
                else:
                    worked, _ = await run_action(button, accounts.register_student, *values)
                if worked:
                    page.clear()
                    with page:
                        registered(role, email.value.strip().lower())
            button = ui.button("Create account", on_click=register).props("unelevated no-caps")
            ui.link(f"I already have a {name} account", f"/{role.lower()}/login").classes(LINK)


def registered(role, email):
    with card().classes("items-center text-center p-8"):
        ui.icon("hourglass_top").classes("text-4xl text-primary")
        section("Your account waits for approval")
        ui.label(f"The Admin checks {email}. You can log in as soon as the account is approved. "
                 "No email is sent, so please try again later.").classes("text-slate-700 max-w-md")
        ui.button("Go to the login", on_click=lambda: ui.navigate.to(f"/{role.lower()}/login")).props(
            "unelevated no-caps")


@ui.page("/student/register")
def student_register_page():
    register_page("STUDENT")


@ui.page("/driver/register")
def driver_register_page():
    register_page("DRIVER")
