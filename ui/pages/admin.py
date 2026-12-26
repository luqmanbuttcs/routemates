"""The Admin Portal: numbers, accounts, rides, bookings and the audit log."""
from nicegui import run, ui

from backend.services import admin
from backend.services.accounts import ROLE_NAMES
from ui import session
from ui.components.actions import answer_of, confirm, day_and_time, kilometres, run_action, show_success
from ui.components.layout import (STATUSES, badge, counters, data_table, empty_state, fact, portal_frame,
                                  section)
from ui.components.rides_view import vehicle_line, vehicle_name

# status of the account -> actions of the service that are possible now
POSSIBLE = {
    "PENDING_APPROVAL": ["approve", "reject"], "REJECTED": ["approve"], "ACTIVE": ["suspend", "deactivate"],
    "SUSPENDED": ["reactivate", "deactivate"], "DEACTIVATED": ["reactivate"],
}
EXPLANATIONS = {
    "approve": "The person can log in. The waiting vehicle of a driver is approved too.",
    "reject": "The person cannot log in.",
    "suspend": "The person is signed out now, and open rides are cancelled. You can reactivate the account later.",
    "reactivate": "The person can log in again. Cancelled rides do not come back.",
    "deactivate": "The account is closed and open rides are cancelled. All history stays.",
}


@ui.page("/admin")
async def dashboard_page():
    account = session.account()
    numbers = await run.io_bound(admin.dashboard, account["id"])
    log = await run.io_bound(admin.audit_log, account["id"])
    with portal_frame("Dashboard", "Everything is counted in the database at this moment.", "/admin"):
        section("Waiting for you")
        counters([("Students to approve", numbers["pending_students"], "/admin/students"),
                  ("Drivers to approve", numbers["pending_drivers"], "/admin/drivers"),
                  ("Vehicles to approve", numbers["pending_vehicles"], "/admin/drivers")])
        section("People")
        counters([("Students", numbers["students"], "/admin/students"), ("Drivers", numbers["drivers"], "/admin/drivers"),
                  ("Suspended accounts", numbers["suspended_accounts"], "/admin/students")])
        section("Rides")
        counters([("Active offers", numbers["active_offers"], "/admin/rides"),
                  ("Active requests", numbers["active_requests"], "/admin/rides"),
                  ("Pending bookings", numbers["pending_bookings"], "/admin/bookings"),
                  ("Confirmed bookings", numbers["confirmed_bookings"], "/admin/bookings"),
                  ("Completed rides", numbers["completed_rides"], "/admin/rides")])
        section("Latest actions")
        if log:
            log_table(log[:5])
        else:
            empty_state("history", "No actions yet", "What you change is written to the audit log.")


class ListView:
    """A search field, a status filter and a table. load(status, search) returns the rows of MySQL."""

    def __init__(self, statuses, load, columns, make_row, open_row, placeholder):
        self.load = load
        self.columns = columns
        self.make_row = make_row
        self.open_row = open_row
        with ui.row().classes("w-full items-center gap-3"):
            self.search = ui.input(placeholder=placeholder, on_change=self.draw.refresh).props(
                f'outlined dense clearable debounce=300 aria-label="{placeholder}"').classes("w-72 max-w-full")
            choices = {"": "Every status", **{status: STATUSES[status][0] for status in statuses}}
            self.status = ui.select(choices, value="", on_change=self.draw.refresh).props(
                'outlined dense aria-label="Status"').classes("w-52")

    @ui.refreshable_method
    async def draw(self):
        rows = await run.io_bound(self.load, self.status.value or "", self.search.value or "")
        if not rows:
            empty_state("search_off", "Nothing found", "Change the search or the status.")
            return
        ui.label(f"{len(rows)} found" + (". Only the newest are shown." if len(rows) >= admin.ROW_LIMIT else "")
                 ).classes("text-sm text-slate-600")
        found = {row["id"]: row for row in rows}

        async def open_row(record_id):
            if await self.open_row(found[record_id]):
                await self.draw.refresh()
        data_table(self.columns, [self.make_row(row) for row in rows], open_row)


def status_text(status):
    return STATUSES[status][0]


# ---- accounts ----

async def accounts_page(role):
    account = session.account()
    name = ROLE_NAMES[role]
    columns = [("full_name", "Name"), ("email", "Email"), ("status", "Status"), ("created_at", "Registered")]
    if role == "DRIVER":
        columns.insert(2, ("vehicle", "Vehicle"))

    def make_row(row):
        vehicle = "None"
        if row["vehicle_id"]:
            vehicle = vehicle_name(row) + (" (to approve)" if row["vehicle_status"] == "PENDING" else "")
        return {"id": row["id"], "full_name": row["full_name"], "email": row["email"], "vehicle": vehicle,
                "status": status_text(row["status"]), "created_at": f"{row['created_at']:%Y-%m-%d %H:%M}"}
    with portal_frame(f"{name}s", "Approve, search and look after accounts.", f"/admin/{role.lower()}s"):
        view = ListView(list(POSSIBLE), lambda status, search: admin.list_accounts(account["id"], role, status, search),
                        columns, make_row, lambda row: manage_account(account["id"], row), "Name or email")
        await view.draw()


@ui.page("/admin/students")
async def students_page():
    await accounts_page("STUDENT")


@ui.page("/admin/drivers")
async def drivers_page():
    await accounts_page("DRIVER")


async def manage_account(admin_id, row):
    """Everything about one account. Returns True when something was changed."""
    history = await run.io_bound(admin.activity, admin_id, row["id"])
    with ui.dialog() as dialog, ui.card().classes("w-full max-w-xl p-5 gap-4"):
        with ui.row().classes("w-full items-start justify-between"):
            with ui.column().classes("gap-0"):
                section(row["full_name"])
                ui.label(f"{row['email']}, {ROLE_NAMES[row['role']]}").classes("text-slate-600")
            badge(row["status"])
        if row["vehicle_id"]:
            with ui.row().classes("items-center gap-4"):
                vehicle_line(row)
                fact("Number plate", row["plate"])
                fact("Passenger seats", row["passenger_capacity"])
                badge(row["vehicle_status"])
        booked = ", ".join(f"{status_text(line['status']).lower()}: {line['how_many']}" for line in history)
        fact("Bookings so far", booked or "none")
        with ui.row().classes("gap-2"):
            for action in POSSIBLE[row["status"]]:
                needs_reason = admin.ACCOUNT_ACTIONS[action][2]
                action_button(dialog, f"{action.capitalize()} account", EXPLANATIONS[action], needs_reason,
                              admin.change_status, admin_id, row["id"], action)
            if row["status"] == "ACTIVE" and row["vehicle_id"] and row["vehicle_status"] == "PENDING":
                action_button(dialog, "Approve vehicle", "The driver can offer rides with it.", False,
                              admin.decide_vehicle, admin_id, row["vehicle_id"], True)
                action_button(dialog, "Reject vehicle", "The driver has to register another one.", True,
                              admin.decide_vehicle, admin_id, row["vehicle_id"], False)
            action_button(dialog, "Reset password", "Do this only when you are sure who asks. The person is signed out.",
                          True, admin.reset_password, admin_id, row["id"], show_result=show_password)
            other = "Driver" if row["role"] == "STUDENT" else "Student"
            action_button(dialog, f"Change to {other}", "Only possible without open rides. The old history stays.", True,
                          admin.change_role, admin_id, row["id"])
        ui.button("Close", on_click=lambda: dialog.submit(False)).props("flat no-caps").classes("self-end")
    return await answer_of(dialog)


async def show_password(password):
    """The only moment when the temporary password can be read."""
    with ui.dialog().props("persistent") as dialog, ui.card().classes("p-5 gap-4 max-w-md"):
        section("Temporary password")
        ui.label(password).classes("text-xl font-mono select-all")
        ui.label("Give it to the person directly. It is shown only now. The person should change it under Profile.")
        ui.button("I have written it down", on_click=lambda: dialog.submit(True)).props("unelevated no-caps")
    await answer_of(dialog)


def action_button(dialog, text, explanation, needs_reason, action, *values, show_result=None):
    """A button that asks first, sends the reason as the last value, and closes the dialog after success."""
    button = ui.button(text, color="negative" if needs_reason else "primary")
    button.props("outline no-caps" if needs_reason else "unelevated no-caps")

    async def go():
        reason = await confirm(f"{text}?", explanation, text, danger=needs_reason,
                               ask_reason="required" if needs_reason else "optional")
        if reason is None:
            return
        worked, result = await run_action(button, action, *values, reason)
        if worked:
            if show_result:
                await show_result(result)
            show_success(f"{text}: done.")
            dialog.submit(True)
    button.on_click(go)


# ---- rides and bookings ----

async def cancel_dialog(admin_id, kind, title, facts, status, open_statuses, record_id):
    """The details of an offer, a request or a booking, with a way to cancel it."""
    with ui.dialog() as dialog, ui.card().classes("w-full max-w-xl p-5 gap-4"):
        with ui.row().classes("w-full items-start justify-between"):
            section(title)
            badge(status)
        with ui.element("div").classes("w-full grid grid-cols-2 gap-4"):
            for name, value in facts:
                fact(name, value)
        if status in open_statuses:
            action_button(dialog, f"Cancel {kind}", "Everything that depends on it is cancelled, and the people are "
                          "told your reason.", True, admin.cancel_record, admin_id, kind, record_id)
        ui.button("Close", on_click=lambda: dialog.submit(False)).props("flat no-caps").classes("self-end")
    return await answer_of(dialog)


@ui.page("/admin/rides")
async def rides_page():
    account = session.account()

    def offer_line(row):
        return {"id": row["id"], "driver": row["driver_name"], "start": row["start_label"],
                "time": f"{row['departure_at']:%Y-%m-%d %H:%M}",
                "seats": f"{row['seats_available']} of {row['seats_offered']}", "status": status_text(row["status"])}

    def request_line(row):
        return {"id": row["id"], "student": row["student_name"], "pickup": row["pickup_label"],
                "time": f"{row['departure_at']:%Y-%m-%d %H:%M}", "status": status_text(row["status"])}

    async def open_offer(row):
        return await cancel_dialog(account["id"], "offer", f"Offer {row['id']}", [
            ("Driver", row["driver_name"]), ("Email", row["driver_email"]), ("Vehicle", vehicle_name(row)),
            ("Number plate", row["plate"]), ("Start", row["start_label"]), ("Leaves", day_and_time(row["departure_at"])),
            ("Seats free", f"{row['seats_available']} of {row['seats_offered']}"),
            ("R and L", f"{kilometres(row['radius_m'])} and {kilometres(row['detour_m'])}")],
            row["status"], ("ACTIVE", "FULL"), row["id"])

    async def open_request(row):
        return await cancel_dialog(account["id"], "request", f"Request {row['id']}", [
            ("Student", row["student_name"]), ("Email", row["email"]), ("Pickup", row["pickup_label"]),
            ("Leaves", day_and_time(row["departure_at"]))], row["status"], ("ACTIVE", "BOOKED"), row["id"])
    with portal_frame("Rides", "All ride offers and ride requests.", "/admin/rides"):
        with ui.tabs().props("no-caps align=left") as tabs:
            offers = ui.tab("Ride offers")
            requests = ui.tab("Ride requests")
        with ui.tab_panels(tabs, value=offers).classes("w-full bg-transparent"):
            with ui.tab_panel(offers).classes("p-0 pt-4"):
                await ListView(["ACTIVE", "FULL", "CANCELLED", "COMPLETED"],
                               lambda status, search: admin.list_offers(account["id"], status, search),
                               [("id", "No."), ("driver", "Driver"), ("start", "Start"), ("time", "Leaves"),
                                ("seats", "Seats free"), ("status", "Status")],
                               offer_line, open_offer, "Driver, email or place").draw()
            with ui.tab_panel(requests).classes("p-0 pt-4"):
                await ListView(["ACTIVE", "BOOKED", "CANCELLED", "COMPLETED"],
                               lambda status, search: admin.list_requests(account["id"], status, search),
                               [("id", "No."), ("student", "Student"), ("pickup", "Pickup"), ("time", "Leaves"),
                                ("status", "Status")],
                               request_line, open_request, "Student, email or place").draw()


@ui.page("/admin/bookings")
async def bookings_page():
    account = session.account()

    def line(row):
        return {"id": row["id"], "student": row["student_name"], "driver": row["driver_name"],
                "time": f"{row['departure_at']:%Y-%m-%d %H:%M}", "detour": kilometres(row["detour_m"]),
                "status": status_text(row["status"])}

    async def open_booking(row):
        return await cancel_dialog(account["id"], "booking", f"Booking {row['id']}", [
            ("Student", f"{row['student_name']}, {row['student_email']}"),
            ("Driver", f"{row['driver_name']}, {row['driver_email']}"),
            ("Pickup", row["pickup_label"]), ("Start", row["start_label"]), ("Leaves", day_and_time(row["departure_at"])),
            ("Vehicle", f"{vehicle_name(row)}, {row['plate']}"),
            ("Pickup distance", kilometres(row["pickup_m"])), ("Detour", kilometres(row["detour_m"])),
            ("Asked", day_and_time(row["created_at"])), ("Last change", day_and_time(row["updated_at"])),
            ("Reason", row["reason"] or "none")], row["status"], ("PENDING", "ACCEPTED"), row["id"])
    with portal_frame("Bookings", "Check and settle bookings.", "/admin/bookings"):
        await ListView(["PENDING", "ACCEPTED", "REJECTED", "CANCELLED", "COMPLETED"],
                       lambda status, search: admin.list_bookings(account["id"], status, search),
                       [("id", "No."), ("student", "Student"), ("driver", "Driver"), ("time", "Leaves"),
                        ("detour", "Detour"), ("status", "Status")],
                       line, open_booking, "Student, driver or email").draw()


# ---- audit log ----

def log_table(rows):
    data_table([("time", "Time"), ("admin", "Admin"), ("action", "Action"), ("record", "Record"),
                ("details", "Details"), ("reason", "Reason")],
               [{"id": row["id"], "time": f"{row['created_at']:%Y-%m-%d %H:%M}", "admin": row["admin_email"],
                 "action": row["action"].replace("_", " ").capitalize(),
                 "record": f"{row['record_type'].capitalize()} {row['record_id']}", "details": row["details"],
                 "reason": row["reason"] or "-"} for row in rows])


@ui.page("/admin/audit")
async def audit_page():
    account = session.account()

    @ui.refreshable
    async def draw():
        rows = await run.io_bound(admin.audit_log, account["id"], search.value or "")
        if rows:
            log_table(rows)
        else:
            empty_state("history", "Nothing found", "Every action of the Admin is written here.")
    with portal_frame("Audit Log", "Who changed what, when and why. The application never edits or removes a line.",
                      "/admin/audit"):
        search = ui.input(placeholder="Action, record or reason", on_change=draw.refresh).props(
            'outlined dense clearable debounce=300 aria-label="Search the log"').classes("w-72 max-w-full")
        await draw()

