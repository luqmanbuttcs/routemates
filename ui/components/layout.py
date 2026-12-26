"""The frame around every page, and the small parts that all pages share."""
from contextlib import contextmanager

from nicegui import app, run, ui

from backend.services import notifications
from backend.services.accounts import ROLE_NAMES
from backend.services.app_state import state
from backend.storage.database import StorageError
from ui import session

NAVIGATION = {
    "STUDENT": [
        ("Dashboard", "/student", "home"), ("Find a Ride", "/student/find", "search"),
        ("My Ride Requests", "/student/requests", "list_alt"), ("Profile", "/student/profile", "person")],
    "DRIVER": [
        ("Dashboard", "/driver", "home"), ("Offer a Ride", "/driver/offer", "add_road"),
        ("My Ride Offers", "/driver/offers", "list_alt"), ("Bookings", "/driver/bookings", "event_seat"),
        ("Vehicle", "/driver/vehicle", "directions_car"), ("Profile", "/driver/profile", "person")],
    "ADMIN": [
        ("Dashboard", "/admin", "home"), ("Students", "/admin/students", "school"),
        ("Drivers", "/admin/drivers", "directions_car"), ("Rides", "/admin/rides", "alt_route"),
        ("Bookings", "/admin/bookings", "event_seat"), ("Audit Log", "/admin/audit", "history"),
        ("Matching Lab", "/admin/lab", "science"), ("Benchmark", "/admin/benchmark", "insights"),
        ("Road Map", "/admin/map", "map"), ("Profile", "/admin/profile", "person")],
}

# status: (text, icon, colours). The text and the icon carry the meaning, not only the colour.
STATUSES = {
    "PENDING_APPROVAL": ("Waiting for approval", "hourglass_empty", "bg-amber-100 text-amber-900"),
    "PENDING": ("Pending", "hourglass_empty", "bg-amber-100 text-amber-900"),
    "ACTIVE": ("Active", "check_circle", "bg-green-100 text-green-900"),
    "ACCEPTED": ("Confirmed", "check_circle", "bg-green-100 text-green-900"),
    "BOOKED": ("Seat confirmed", "check_circle", "bg-green-100 text-green-900"),
    "FULL": ("Full", "event_seat", "bg-sky-100 text-sky-900"),
    "COMPLETED": ("Completed", "flag", "bg-slate-200 text-slate-800"),
    "CANCELLED": ("Cancelled", "cancel", "bg-slate-200 text-slate-800"),
    "RETIRED": ("Earlier vehicle", "history", "bg-slate-200 text-slate-800"),
    "EXPIRED": ("Time has passed", "schedule", "bg-slate-200 text-slate-800"),
    "DEPARTED": ("Has left", "schedule", "bg-sky-100 text-sky-900"),
    "REJECTED": ("Not accepted", "block", "bg-red-100 text-red-900"),
    "SUSPENDED": ("Suspended", "block", "bg-red-100 text-red-900"),
    "DEACTIVATED": ("Closed", "block", "bg-red-100 text-red-900"),
}


LINK = "!text-sky-900 underline"         # the light blue of NiceGUI is too pale on white


def page_style(title):
    ui.colors(primary="#1f4e79", secondary="#475569", accent="#c2410c", positive="#15803d", negative="#b91c1c")
    ui.query("body").classes("bg-slate-50 text-slate-900")
    ui.page_title(f"{title} | RouteMates")


def brand(address):
    with ui.link(target=address).classes("no-underline text-white flex items-center gap-2 mr-4"):
        ui.icon("alt_route").classes("text-2xl")
        ui.label("RouteMates").classes("text-lg font-semibold")


def heading(title, description=""):
    with ui.column().classes("gap-1"):
        ui.label(title).classes("text-2xl font-semibold").props("role=heading aria-level=1")
        if description:
            ui.label(description).classes("text-slate-600")


@contextmanager
def public_frame(title):
    """The frame of the pages that need no login."""
    page_style(title)
    with ui.header().classes("items-center px-4 py-2 bg-primary"):
        brand("/")
    with ui.column().classes("w-full max-w-6xl mx-auto p-4 md:p-6 gap-6"):
        problems()
        yield


@contextmanager
def portal_frame(title, description, current, on_news=None):
    """The frame of a portal: its own navigation, the messages and the way out.

    on_news is called when a new message has arrived, so that the page can show the latest state.
    """
    page_style(title)
    account = session.account()
    role = account["role"]
    pages = NAVIGATION[role]
    drawer = ui.left_drawer(value=None).props("width=230 breakpoint=1000 bordered").classes("bg-white p-3 gap-1")
    with ui.header().classes("items-center gap-1 px-3 py-2 bg-primary"):
        ui.button(icon="menu", on_click=drawer.toggle).props("flat dense text-color=white aria-label=Menu")
        brand(session.home_of(role))
        ui.label(f"{ROLE_NAMES[role]} Portal").classes("text-sm text-white/90 max-sm:hidden")
        ui.space()
        if role != "ADMIN":
            message_bell(account, on_news)
        ui.label(account["full_name"]).classes("text-sm max-w-48 truncate max-sm:hidden")
        ui.button("Log out", icon="logout", on_click=session.sign_out).props("flat dense no-caps text-color=white")
    with drawer:
        for name, address, icon in pages:
            link = ui.link(target=address).classes(
                "no-underline flex items-center gap-3 w-full rounded px-3 py-2 text-slate-800 hover:bg-slate-100")
            if address == current:
                link.classes("bg-sky-100 text-primary font-semibold").props("aria-current=page")
            with link:
                ui.icon(icon).classes("text-xl")
                ui.label(name)
    with ui.column().classes("w-full max-w-6xl mx-auto p-4 md:p-6 gap-5"):
        problems()
        heading(title, description)
        yield
    message = app.storage.user.pop("message", None)
    if message:
        ui.notify(message, type="positive", position="top")


def message_bell(account, on_news):
    """The bell with the number of unread messages. It asks MySQL again every 20 seconds."""
    address = f"{session.home_of(account['role'])}/notifications"
    seen = {"count": account["unread"]}
    with ui.button(icon="notifications", on_click=lambda: ui.navigate.to(address)) as bell:
        bell.props("flat dense text-color=white").classes("mr-2")
        badge = ui.badge(str(seen["count"])).props("floating color=accent")
        badge.set_visibility(seen["count"] > 0)
    name_bell(bell, seen["count"])

    async def look():
        try:
            count = await run.io_bound(notifications.unread_count, account["id"])
        except StorageError:
            return
        if count > seen["count"]:
            ui.notify("You have a new message.", type="info", position="top")
            if on_news:
                await on_news()
        seen["count"] = count
        badge.set_text(str(count))
        badge.set_visibility(count > 0)
        name_bell(bell, count)
    ui.timer(20, look, immediate=False)


def name_bell(bell, count):
    """The name that a screen reader says. It holds the number that is shown on the bell."""
    bell.props(f'aria-label="Messages{f", {count} unread" if count else ""}"')


def problems():
    """Tell the visitor when the map or MySQL is not available, instead of showing a broken page."""
    if state.map_problem:
        notice(state.map_problem, "map")
    if state.database_problem:
        notice(state.database_problem, "storage")

        async def try_again():
            await run.io_bound(state.connect_database)
            ui.navigate.reload()
        ui.button("Try again", icon="refresh", on_click=try_again).props("outline no-caps")


def notice(text, icon="info"):
    """A short message inside the page."""
    with ui.row().classes("w-full items-center gap-3 no-wrap rounded border border-amber-300 bg-amber-50 p-3"):
        ui.icon(icon).classes("text-xl text-amber-800")
        ui.label(text).classes("text-amber-950")


def empty_state(icon, title, text, button=None, address=None):
    """Shown instead of an empty list."""
    with card():
        with ui.column().classes("w-full items-center gap-2 py-8 text-center"):
            ui.icon(icon).classes("text-4xl text-slate-400")
            ui.label(title).classes("text-lg font-medium")
            ui.label(text).classes("text-slate-600 max-w-md")
            if button:
                ui.button(button, on_click=lambda: ui.navigate.to(address)).props("unelevated no-caps").classes("mt-2")


def card():
    """A white box with a thin border."""
    return ui.card().props("flat bordered").classes("w-full p-4 gap-3")


def section(title):
    return ui.label(title).classes("text-lg font-semibold").props("role=heading aria-level=2")


def badge(status):
    """The state of an account, a vehicle, a ride or a booking."""
    text, icon, colours = STATUSES[status]
    with ui.row().classes(f"items-center gap-1 no-wrap rounded-full px-2.5 py-0.5 text-sm {colours}"):
        ui.icon(icon).classes("text-base")
        ui.label(text).classes("whitespace-nowrap")


def fact(name, value):
    """A small name with its value below."""
    with ui.column().classes("gap-0"):
        ui.label(name).classes("text-sm text-slate-600")
        ui.label(str(value)).classes("font-medium break-words")


def counters(entries):
    """Numbers at the top of a dashboard. entries is a list of (name, number, address)."""
    with ui.element("div").classes("w-full grid grid-cols-2 md:grid-cols-4 gap-3"):
        for name, number, address in entries:
            with ui.link(target=address).classes(
                    "no-underline text-slate-900 rounded border border-slate-200 bg-white p-4 hover:border-primary"):
                ui.label(f"{number:,}").classes("text-2xl font-semibold tabular-nums")
                ui.label(name).classes("text-sm text-slate-600")


def data_table(columns, rows, on_open=None, open_label="Manage"):
    """A table with 15 rows per page. columns is a list of (field, label). on_open gets the id of a row."""
    shown = [{"name": field, "label": label, "field": field, "align": "left", "sortable": True}
             for field, label in columns]
    if on_open:
        shown.append({"name": "open", "label": "", "field": "id", "align": "right"})
    table = ui.table(columns=shown, rows=rows, row_key="id", pagination=15).props("flat bordered wrap-cells")
    table.classes("w-full")
    if on_open:
        table.add_slot("body-cell-open", f"""<q-td :props="props"><q-btn flat dense no-caps color="primary"
            label="{open_label}" @click="() => $parent.$emit('open', props.row.id)" /></q-td>""")
        table.on("open", lambda event: on_open(event.args))
    return table
