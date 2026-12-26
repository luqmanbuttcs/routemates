"""Run an action from a button: show that it is busy, then show success or a clear error."""
import logging

from nicegui import run, ui

from backend.services.errors import UserError
from backend.storage.database import StorageError
from ui import session

log = logging.getLogger("routemates")


async def run_action(button, action, *values, **named):
    """Run action(*values) outside the page's own thread, so that the page stays responsive.

    Returns (True, result), or (False, None) after showing the error. The button is off meanwhile,
    so a double click cannot send the same thing twice. Inside a portal the session is checked first.
    """
    button.props("loading")
    button.disable()
    try:
        if session.is_portal_page() and not await session.still_signed_in():
            ui.notify("Your session has ended. Sign in again.", type="warning", position="top")
            ui.navigate.to(f"/{session.account()['role'].lower()}/login")
            return False, None
        return True, await run.io_bound(action, *values, **named)
    except (UserError, StorageError) as error:
        show_error(str(error))
    except Exception:   # an unexpected bug: details go to the terminal, never to the visitor
        log.exception("Unexpected problem")
        show_error("Something went wrong on our side. The change was not completed.")
    finally:
        button.props(remove="loading")
        button.enable()
    return False, None


def show_error(text):
    ui.notify(text, type="negative", position="top", close_button="Close", timeout=8000)


def show_success(text):
    ui.notify(text, type="positive", position="top")


def success_after_reload(text, address):
    """Open another page of the portal and show the message there."""
    from nicegui import app
    app.storage.user["message"] = text
    ui.navigate.to(address)


async def answer_of(dialog):
    """Open the dialog, wait for the answer and take the dialog away. None when the visitor left the page meanwhile."""
    answer = await dialog
    if not dialog.is_deleted:           # it is already gone when the visitor has left the page
        dialog.delete()
    return answer


async def confirm(title, text, button, danger=False, ask_reason=None):
    """Ask before a step that cannot be undone.

    Returns None when the person goes back, and otherwise the typed reason ("" when none was asked for).
    ask_reason is None, "optional" or "required".
    """
    with ui.dialog() as dialog, ui.card().classes("w-full max-w-md p-5 gap-4"):
        ui.label(title).classes("text-lg font-semibold").props("role=heading aria-level=2")
        ui.label(text).classes("text-slate-700")
        reason = None
        if ask_reason:
            reason = ui.input(f"Reason ({ask_reason})").props("outlined maxlength=200").classes("w-full")

        def go():
            if ask_reason == "required" and not (reason.value or "").strip():
                reason.error = "Enter a reason."
                return
            dialog.submit(reason.value or "" if reason else "")
        with ui.row().classes("w-full justify-end gap-2"):
            ui.button("Go back", on_click=lambda: dialog.submit(None)).props("flat no-caps")
            ui.button(button, on_click=go, color="negative" if danger else "primary").props("unelevated no-caps")
    return await answer_of(dialog)


def kilometres(metres):
    """Write metres as kilometres, for example 2.35 km."""
    return f"{metres / 1000:.2f} km"


def day_and_time(moment):
    """For example Mon 28 Dec, 08:15."""
    return f"{moment:%a %d %b, %H:%M}"
