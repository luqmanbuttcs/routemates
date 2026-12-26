"""How rides, vehicles and bookings look. Students and drivers share these parts."""
from nicegui import ui

from backend.clock import now
from backend.services.vehicles import CATEGORY_NAMES
from ui.components.actions import answer_of, day_and_time
from ui.components.layout import badge, fact, section


def shown_status(row):
    """An open ride whose time has passed gets its own name, although MySQL still says ACTIVE."""
    if row["departure_at"] <= now():
        if row["status"] in ("FULL", "BOOKED") or row.get("seats_available", 0) < row.get("seats_offered", 0):
            return "DEPARTED" if row["status"] in ("ACTIVE", "FULL", "BOOKED") else row["status"]
        if row["status"] == "ACTIVE":
            return "EXPIRED"
    return row["status"]


def is_open(row):
    return row["status"] in ("ACTIVE", "FULL", "BOOKED") and row["departure_at"] > now()


def vehicle_name(row):
    """For example Car, white Suzuki Alto."""
    return f"{CATEGORY_NAMES[row['category']]}, {row['color'].lower()} {row['make']} {row['model']}"


def vehicle_line(row):
    with ui.row().classes("items-center gap-2 no-wrap text-slate-700"):
        ui.icon("directions_car" if row["category"] == "CAR" else "two_wheeler").classes("text-xl")
        ui.label(vehicle_name(row))


def ride_row(address, title, row, details):
    """One line in a list of rides, which opens the ride."""
    with ui.link(target=address).classes(
            "no-underline text-slate-900 w-full flex flex-wrap items-center justify-between gap-3 rounded border "
            "border-slate-200 bg-white px-4 py-3 hover:border-primary"):
        with ui.column().classes("gap-0"):
            ui.label(title).classes("font-medium")
            ui.label(f"{day_and_time(row['departure_at'])}. {details}").classes("text-sm text-slate-600")
        badge(shown_status(row))


def booking_facts(booking, for_student):
    """The agreed ride. The other person's email is shown only after the driver has accepted."""
    with ui.row().classes("gap-x-8 gap-y-3"):
        if for_student:
            fact("Driver", booking["driver_name"])
            fact("Leaves", day_and_time(booking["departure_at"]))
        else:
            fact("Student", booking["student_name"])
            fact("Pickup", booking["pickup_label"])
            fact("Wants to leave", day_and_time(booking["wanted_at"]))
        fact("Driver to pickup", f"{booking['pickup_m'] / 1000:.2f} km")
        fact("Extra distance for the driver", f"{booking['detour_m'] / 1000:.2f} km")
        if booking["status"] in ("ACCEPTED", "COMPLETED"):
            fact("Email", booking["driver_email"] if for_student else booking["student_email"])
            if for_student:
                fact("Number plate", booking["plate"])


def review(title, facts):
    """A dialog body that repeats every choice before it is saved. facts is a list of (name, value)."""
    section(title)
    with ui.element("div").classes("w-full grid grid-cols-2 gap-4"):
        for name, value in facts:
            fact(name, value)


async def ask_review(title, facts, button):
    """Show the review and return True when the person agrees."""
    with ui.dialog() as dialog, ui.card().classes("w-full max-w-lg p-5 gap-4"):
        review(title, facts)
        with ui.row().classes("w-full justify-end gap-2"):
            ui.button("Change something", on_click=lambda: dialog.submit(False)).props("flat no-caps")
            ui.button(button, on_click=lambda: dialog.submit(True)).props("unelevated no-caps")
    return bool(await answer_of(dialog))
