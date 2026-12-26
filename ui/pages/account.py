"""Profile and messages. Students, Drivers and the Admin use the same code."""
from nicegui import run, ui

from backend.services import accounts, notifications
from ui import session
from ui.components.actions import day_and_time, run_action, show_success, success_after_reload
from ui.components.forms import PlacePicker, filled, password_field, text_field
from ui.components.layout import badge, card, empty_state, fact, portal_frame, section


def profile_page(role):
    account = session.account()
    with portal_frame("Profile", "Your name, your usual place and your password.", f"/{role.lower()}/profile"):
        with ui.element("div").classes("w-full grid grid-cols-1 md:grid-cols-2 gap-5 items-start"):
            with ui.column().classes("gap-5"):
                with card():
                    section("Account")
                    with ui.row().classes("gap-x-8 gap-y-3"):
                        fact("Email", account["email"])
                        fact("Portal", accounts.ROLE_NAMES[role])
                        if role != "ADMIN":
                            fact("Registration number", account["registration"])
                    badge(account["status"])
                    if role != "ADMIN":
                        ui.label("Only the Admin can change the email or the portal.").classes(
                            "text-sm text-slate-600")
                    name = text_field("Full name", account["full_name"], "name")
                    if role == "ADMIN":
                        async def save_name():
                            if filled(name) and (await run_action(
                                    button, accounts.update_profile, account["id"], role, name.value))[0]:
                                success_after_reload("Your name was saved.", "/admin/profile")
                        button = ui.button("Save name", on_click=save_name).props("unelevated no-caps")
                password_card(account, role)
            if role != "ADMIN":
                with ui.column().classes("gap-3"):
                    place = PlacePicker("Your usual place", account["home_junction_id"], account["home_label"])

                    async def save():
                        if not filled(name) or place.place is not None and not place.chosen():
                            return
                        if (await run_action(save_button, accounts.update_profile, account["id"], role, name.value,
                                             place.junction_id(), place.label.value))[0]:
                            success_after_reload("Your profile was saved.", f"/{role.lower()}/profile")
                    save_button = ui.button("Save name and place", icon="save", on_click=save).props(
                        "unelevated no-caps")


def password_card(account, role):
    with card():
        section("Change password")
        current = password_field("Current password", "current-password")
        new = password_field("New password", hint="At least 8 characters with a letter and a number")
        repeated = password_field("Repeat the new password")

        async def change():
            if filled(current, new, repeated) and (await run_action(
                    button, accounts.change_password, account["id"], role, current.value, new.value, repeated.value,
                    session.token()))[0]:
                for field in (current, new, repeated):
                    field.value = ""
                show_success("The password was changed. Other devices are signed out.")
        button = ui.button("Change password", on_click=change).props("outline no-caps")


async def messages_page(role):
    account = session.account()
    rows = await run.io_bound(notifications.newest, account["id"])
    await run.io_bound(notifications.mark_read, account["id"])
    account["unread"] = 0
    with portal_frame("Messages", "What happened to your rides and bookings.", f"/{role.lower()}/notifications"):
        message_list(rows)


def message_list(rows):
    if not rows:
        empty_state("notifications_none", "No messages yet", "You will see here when something changes.")
        return
    with card().classes("gap-0 p-0"):
        for row in rows:
            with ui.link(target=row["link"]).classes(
                    "no-underline text-slate-900 w-full flex items-start gap-3 px-4 py-3 border-b border-slate-100 "
                    "hover:bg-slate-50"):
                ui.icon("circle" if row["read_at"] is None else "check").classes(
                    "text-sm mt-1 " + ("text-accent" if row["read_at"] is None else "text-slate-400"))
                with ui.column().classes("gap-0"):
                    ui.label(row["message"]).classes("font-medium" if row["read_at"] is None else "")
                    ui.label(day_and_time(row["created_at"])).classes("text-sm text-slate-600")


@ui.page("/student/profile")
def student_profile_page():
    profile_page("STUDENT")


@ui.page("/driver/profile")
def driver_profile_page():
    profile_page("DRIVER")


@ui.page("/admin/profile")
def admin_profile_page():
    profile_page("ADMIN")


@ui.page("/student/notifications")
async def student_messages_page():
    await messages_page("STUDENT")


@ui.page("/driver/notifications")
async def driver_messages_page():
    await messages_page("DRIVER")
