"""The Student Portal: dashboard, Find a Ride, My Ride Requests, and one request with its matching rides."""
from nicegui import run, ui

from backend import config
from backend.clock import now
from backend.services import map_service, notifications, rides
from backend.services.errors import AccessError
from ui import session
from ui.components import road_view
from ui.components.actions import confirm, day_and_time, kilometres, run_action, show_error, show_success, \
    success_after_reload
from ui.components.forms import DepartureFields, PlacePicker
from ui.components.layout import badge, card, counters, empty_state, fact, notice, portal_frame, section
from ui.components.rides_view import ask_review, booking_facts, is_open, ride_row, shown_status, vehicle_line
from ui.pages.account import message_list


@ui.page("/student")
async def dashboard_page():
    account = session.account()
    requests = await run.io_bound(rides.requests_of, account["id"])
    bookings = await run.io_bound(rides.bookings_of_student, account["id"])
    messages = await run.io_bound(notifications.newest, account["id"], 5)
    coming = [row for row in requests if is_open(row)]
    with portal_frame(f"Welcome, {account['full_name']}", "Your rides to UET Gate 3.", "/student"):
        counters([
            ("Open requests", len(coming), "/student/requests"),
            ("Waiting for a driver's answer", count(bookings, "PENDING"), "/student/requests"),
            ("Confirmed seats", count(bookings, "ACCEPTED"), "/student/requests"),
            ("Completed rides", count(bookings, "COMPLETED"), "/student/requests")])
        ui.button("Find a Ride", icon="search", on_click=lambda: ui.navigate.to("/student/find")).props(
            "unelevated no-caps")
        section("Next ride")
        if coming:
            request_row(coming[-1], bookings)
        else:
            empty_state("event_available", "No ride planned", "Tell us where and when you want to leave.")
        section("Latest messages")
        message_list(messages)


def count(bookings, status):
    return len([row for row in bookings if row["status"] == status])


def request_row(request, bookings):
    waiting = count([row for row in bookings if row["request_id"] == request["id"]], "PENDING")
    details = f"{waiting} waiting for an answer." if waiting else ""
    ride_row(f"/student/requests/{request['id']}", f"{request['pickup_label']} to UET Gate 3", request, details)


@ui.page("/student/find")
def find_page():
    account = session.account()
    with portal_frame("Find a Ride", "Tell us where and when. Then we show the drivers who fit.", "/student/find"):
        place = PlacePicker("1. Where should a driver pick you up?", account["home_junction_id"], account["home_label"])
        with card():
            section("2. When do you want to leave?")
            departure = DepartureFields()
            ui.label(f"We look for rides that leave at most {config.TIME_WINDOW_MINUTES} minutes earlier or later."
                     ).classes("text-sm text-slate-600")
        with card():
            section("3. Where to?")
            with ui.row().classes("items-center gap-2"):
                ui.icon("place").classes("text-xl text-primary")
                ui.label(map_service.DESTINATION).classes("font-medium")

        async def submit():
            moment = departure.value()
            if not place.chosen():
                return
            if moment is None:
                show_error("Choose a date and a time.")
                return
            agreed = await ask_review("Check your request", [
                ("Pickup", place.label.value), ("Leaves", day_and_time(moment)), ("To", map_service.DESTINATION),
                ("Distance by road", kilometres(map_service.get().metres_to_uet(place.junction_id())))],
                "Find matching rides")
            if not agreed:
                return
            worked, request_id = await run_action(button, rides.create_request, account["id"], place.junction_id(),
                                                  place.label.value, moment)
            if worked:
                success_after_reload("Your request was saved.", f"/student/requests/{request_id}")
        button = ui.button("Review my request", icon="arrow_forward", on_click=submit).props("unelevated no-caps")


@ui.page("/student/requests")
async def requests_page():
    account = session.account()
    requests = await run.io_bound(rides.requests_of, account["id"])
    bookings = await run.io_bound(rides.bookings_of_student, account["id"])
    with portal_frame("My Ride Requests", "Open a request to see matching rides and bookings.", "/student/requests"):
        if not requests:
            empty_state("list_alt", "No requests yet", "Your ride requests will be listed here.",
                        "Find a Ride", "/student/find")
            return
        for title, rows in [("Open", [row for row in requests if is_open(row)]),
                            ("History", [row for row in requests if not is_open(row)])]:
            if rows:
                section(title)
                for row in rows:
                    request_row(row, bookings)


@ui.page("/student/requests/{request_id}")
async def request_page(request_id: int):
    account = session.account()
    try:
        await run.io_bound(rides.request_of, account["id"], request_id)
    except AccessError:
        with portal_frame("Request not found", "", "/student/requests"):
            empty_state("search_off", "This request does not exist", "It may belong to somebody else.",
                        "My Ride Requests", "/student/requests")
        return
    view = RequestView(account["id"], request_id)
    with portal_frame("Matching rides", "Rides are ordered by the extra distance for the driver.",
                      "/student/requests", on_news=view.draw.refresh):
        await view.draw()


class RequestView:
    """One request: its state, the confirmed ride, the matching offers and earlier answers."""

    def __init__(self, student_id, request_id):
        self.student_id = student_id
        self.request_id = request_id

    @ui.refreshable_method
    async def draw(self):
        request = await run.io_bound(rides.request_of, self.student_id, self.request_id)
        bookings = [row for row in await run.io_bound(rides.bookings_of_student, self.student_id)
                    if row["request_id"] == self.request_id]
        matches = await run.io_bound(rides.matches_for_request, self.student_id, self.request_id)
        self.draw_request(request)
        confirmed = [row for row in bookings if row["status"] in ("ACCEPTED", "COMPLETED")]
        for booking in confirmed:
            self.draw_confirmed(booking)
        if request["status"] == "ACTIVE" and request["departure_at"] > now():
            self.draw_offers(matches, bookings)
        earlier = [row for row in bookings if row["status"] in ("REJECTED", "CANCELLED")]
        if earlier:
            section("Earlier answers")
            for booking in earlier:
                with card().classes("flex-row items-center justify-between"):
                    ui.label(f"{booking['driver_name']}, {day_and_time(booking['departure_at'])}"
                             + (f": {booking['reason']}" if booking["reason"] else "")).classes("text-slate-700")
                    badge(booking["status"])

    def draw_request(self, request):
        service = map_service.get()
        with card():
            with ui.row().classes("w-full items-start justify-between gap-4"):
                with ui.row().classes("gap-x-8 gap-y-3"):
                    fact("Pickup", request["pickup_label"])
                    fact("Leaves", day_and_time(request["departure_at"]))
                    if service.vertex(request["pickup_junction_id"]) is not None:
                        fact("By road to Gate 3", kilometres(service.metres_to_uet(request["pickup_junction_id"])))
                badge(shown_status(request))
            route_map(request["pickup_junction_id"], "Your pickup")
            if is_open(request):
                button = ui.button("Cancel this request", icon="close", color="negative").props("flat no-caps")
                button.on_click(lambda: self.act(
                    button, rides.cancel_request, self.request_id, "The request was cancelled.",
                    ("Cancel this request?", "Open bookings of this request are cancelled too.", "Cancel request")))

    def draw_confirmed(self, booking):
        with card().classes("border-green-600"):
            with ui.row().classes("w-full items-center justify-between"):
                section("Your confirmed ride" if booking["status"] == "ACCEPTED" else "Your completed ride")
                badge(booking["status"])
            vehicle_line(booking)
            booking_facts(booking, for_student=True)
            if booking["status"] == "ACCEPTED" and booking["departure_at"] > now():
                self.cancel_button(booking["id"], "Cancel my seat")

    def draw_offers(self, matches, bookings):
        waiting = {row["offer_id"]: row for row in bookings if row["status"] == "PENDING"}
        with ui.row().classes("w-full items-center justify-between"):
            section(f"{len(matches)} matching {'ride' if len(matches) == 1 else 'rides'}")
            ui.button("Refresh", icon="refresh", on_click=self.draw.refresh).props("flat no-caps")
        shown = [match.offer["id"] for match in matches]
        for booking in waiting.values():
            if booking["offer_id"] not in shown:
                notice(f"Your question to {booking['driver_name']} is still open, but the last seat of that ride "
                       "is taken now.")
                self.cancel_button(booking["id"], "Withdraw my question")
        if not matches:
            empty_state("directions_car", "No ride fits yet",
                        "Your request stays open. New offers appear here, so look again later.")
        for match in matches:
            self.draw_offer(match, waiting.get(match.offer["id"]))

    def draw_offer(self, match, booking):
        offer = match.offer
        with card():
            with ui.row().classes("w-full items-start justify-between gap-3"):
                with ui.column().classes("gap-1"):
                    ui.label(offer["driver_name"]).classes("text-lg font-semibold")
                    vehicle_line(offer)
                if match.booking_status:
                    badge(match.booking_status)
            with ui.row().classes("gap-x-8 gap-y-3"):
                fact("Leaves", day_and_time(offer["departure_at"]))
                fact("Comes from", offer["start_label"])
                fact("Free seats", offer["seats_available"])
                fact("Driver to you, by road", kilometres(match.pickup_metres))
                fact("Extra distance for the driver", kilometres(match.detour_metres))
            if booking:
                ui.label("The driver has not answered yet. You can ask other drivers too.").classes("text-slate-700")
                self.cancel_button(booking["id"], "Withdraw my question")
            elif match.booking_status != "REJECTED":
                button = ui.button("Ask for a seat", icon="event_seat").props("unelevated no-caps")

                async def ask():
                    if (await run_action(button, rides.book, self.student_id, self.request_id, offer["id"]))[0]:
                        show_success(f"{offer['driver_name']} was asked for a seat.")
                    await self.draw.refresh()
                button.on_click(ask)

    def cancel_button(self, booking_id, text):
        button = ui.button(text, icon="close", color="negative").props("flat no-caps")

        def cancel(student_id, chosen):
            rides.cancel_booking(student_id, "STUDENT", chosen)
        button.on_click(lambda: self.act(button, cancel, booking_id, "The booking was cancelled.", (
            f"{text}?", "The driver is told. You can ask again while seats are free.", text)))

    async def act(self, button, action, record_id, success, question):
        if await confirm(*question, danger=True) is None:
            return
        if (await run_action(button, action, self.student_id, record_id))[0]:
            show_success(success)
        await self.draw.refresh()


def route_map(junction_id, name, colour=road_view.PASSENGER_COLOUR):
    """The road from one junction to Gate 3."""
    service = map_service.get()
    vertex = service.vertex(junction_id)
    if vertex is None:
        notice("This place is not on the current road map.", "map")
        return None
    points = service.route_points(junction_id)
    view = road_view.make_map(service.position(vertex), height="h-72")
    road_view.add_route(view, points, colour)
    road_view.add_uet(view)
    road_view.add_pin(view, points[0], colour, name)
    road_view.legend([(colour, f"{name} and the road from there"), (road_view.UET_COLOUR, map_service.DESTINATION)])
    ui.timer(0.1, lambda: road_view.show_all(view, points), once=True)
    return view
