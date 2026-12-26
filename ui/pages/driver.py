"""The Driver Portal: dashboard, vehicle, Offer a Ride, My Ride Offers, one offer, and all bookings."""
from nicegui import run, ui

from backend import config
from backend.algorithms.binary_search import count_up_to
from backend.clock import now
from backend.services import map_service, notifications, rides, vehicles
from backend.services.errors import AccessError
from ui import session
from ui.components import road_view
from ui.components.actions import confirm, day_and_time, kilometres, run_action, show_error, show_success, \
    success_after_reload
from ui.components.forms import DepartureFields, PlacePicker, VehicleFields, number_field
from ui.components.layout import LINK, badge, card, counters, empty_state, fact, notice, portal_frame, section
from ui.components.rides_view import ask_review, booking_facts, is_open, ride_row, shown_status, vehicle_line
from ui.pages.account import message_list
from ui.pages.student import count, route_map


@ui.page("/driver")
async def dashboard_page():
    account = session.account()
    offers = await run.io_bound(rides.offers_of, account["id"])
    bookings = await run.io_bound(rides.bookings_of_driver, account["id"])
    vehicle = await run.io_bound(vehicles.current_vehicle, account["id"])
    messages = await run.io_bound(notifications.newest, account["id"], 5)
    coming = [row for row in offers if is_open(row)]
    to_close = [row for row in offers if row["status"] in ("ACTIVE", "FULL") and row["departure_at"] <= now()]
    with portal_frame(f"Welcome, {account['full_name']}", "Your rides to UET Gate 3.", "/driver"):
        vehicle_notice(vehicle)
        for offer in to_close:
            notice(f"Your ride of {day_and_time(offer['departure_at'])} has left. Open it to mark it as completed.")
        counters([
            ("Open offers", len(coming), "/driver/offers"),
            ("Bookings to answer", count(bookings, "PENDING"), "/driver/bookings"),
            ("Confirmed passengers", count(bookings, "ACCEPTED"), "/driver/bookings"),
            ("Completed rides", len([row for row in offers if row["status"] == "COMPLETED"]), "/driver/offers")])
        ui.button("Offer a Ride", icon="add_road", on_click=lambda: ui.navigate.to("/driver/offer")).props(
            "unelevated no-caps")
        section("Next rides")
        for offer in to_close + coming[::-1]:
            offer_row(offer)
        if not coming and not to_close:
            empty_state("add_road", "No ride planned", "Offer your free seats, and students can ask for them.")
        section("Latest messages")
        message_list(messages)


def vehicle_notice(vehicle):
    if vehicle is None:
        notice("You have no approved vehicle. Register one on the Vehicle page.", "directions_car")
    elif vehicle["status"] == "PENDING":
        notice("Your vehicle waits for approval by the Admin. After that you can offer rides.", "hourglass_empty")


def offer_row(offer):
    seats = f"{offer['seats_available']} of {offer['seats_offered']} seats free"
    ride_row(f"/driver/offers/{offer['id']}", f"{offer['start_label']} to UET Gate 3", offer, seats)


# ---- vehicle ----

@ui.page("/driver/vehicle")
async def vehicle_page():
    account = session.account()
    rows = await run.io_bound(vehicles.vehicles_of, account["id"])
    current = next((row for row in rows if row["status"] in ("ACTIVE", "PENDING")), None)
    with portal_frame("Vehicle", "The car or motorcycle you use for your rides.", "/driver/vehicle"):
        if current:
            with card():
                with ui.row().classes("w-full items-center justify-between"):
                    vehicle_line(current)
                    badge(current["status"])
                with ui.row().classes("gap-x-8 gap-y-3"):
                    fact("Number plate", current["registration_number"])
                    fact("Passenger seats", current["passenger_capacity"])
        vehicle_notice(current)
        with card():
            section("Change or replace the vehicle" if current else "Register a vehicle")
            ui.label("The Admin checks every new or changed vehicle. Until then you cannot offer a ride. "
                     "Earlier rides keep the vehicle they were made with.").classes("text-slate-700")
            fields = VehicleFields(current)

            async def save():
                if not fields.filled():
                    return
                if current and await confirm("Replace your vehicle?", "You cannot offer rides until the Admin has "
                                             "approved it.", "Replace vehicle") is None:
                    return
                if (await run_action(button, vehicles.replace_vehicle, account["id"], **fields.values()))[0]:
                    success_after_reload("The vehicle was sent to the Admin.", "/driver/vehicle")
            button = ui.button("Send to the Admin", icon="send", on_click=save).props("unelevated no-caps")
        earlier = [row for row in rows if row is not current]
        if earlier:
            section("Earlier vehicles")
            for row in earlier:
                with card().classes("flex-row items-center justify-between"):
                    vehicle_line(row)
                    ui.label(row["registration_number"])
                    badge(row["status"])


# ---- offer a ride, and edit an offer ----

@ui.page("/driver/offer")
async def new_offer_page():
    account = session.account()
    vehicle = await run.io_bound(vehicles.current_vehicle, account["id"])
    with portal_frame("Offer a Ride", "Your trip from home to UET Gate 3.", "/driver/offer"):
        vehicle_notice(vehicle)
        if vehicle is None or vehicle["status"] != "ACTIVE":
            ui.button("Go to Vehicle", on_click=lambda: ui.navigate.to("/driver/vehicle")).props("unelevated no-caps")
            return
        start = {"start_junction_id": account["home_junction_id"], "start_label": account["home_label"]}
        OfferForm(account["id"], vehicle, start)


@ui.page("/driver/offers/{offer_id}/edit")
async def edit_offer_page(offer_id: int):
    account = session.account()
    offer = await find_offer(account["id"], offer_id)
    with portal_frame("Edit the offer", "While students have chosen this ride, only the seats can change.",
                      "/driver/offers"):
        if offer is None:
            offer_missing()
        elif not is_open(offer):
            empty_state("lock_clock", "This offer cannot change any more", "The ride has left or is closed.",
                        "Back to the offer", f"/driver/offers/{offer_id}")
        else:
            OfferForm(account["id"], offer, offer, offer_id)


class OfferForm:
    """All values of an offer. offer_id is None for a new one."""

    def __init__(self, driver_id, vehicle, values, offer_id=None):
        self.driver_id = driver_id
        self.offer_id = offer_id
        with card():
            section("Vehicle")
            vehicle_line(vehicle)
        self.place = PlacePicker("Where do you start?", values["start_junction_id"], values["start_label"])
        with card():
            section("When do you leave?")
            self.departure = DepartureFields(values.get("departure_at"))
        with card():
            section("Seats and limits")
            capacity = vehicle["passenger_capacity"]
            with ui.element("div").classes("w-full grid grid-cols-1 sm:grid-cols-3 gap-4"):
                self.seats = number_field("Free seats", values.get("seats_offered", capacity), 1, capacity)
                self.radius = number_field("R: farthest pickup by road", values.get(
                    "radius_m", config.DEFAULT_RADIUS_METRES) / 1000, 0, config.MAX_RADIUS_METRES // 1000, "km", 0.5)
                self.detour = number_field("L: longest detour", values.get(
                    "detour_m", config.DEFAULT_DETOUR_METRES) / 1000, 0, config.MAX_DETOUR_METRES // 1000, "km", 0.5)
            ui.label("Detour is the extra distance of the whole trip when you pick up one student."
                     ).classes("text-sm text-slate-600")
        self.button = ui.button("Review my offer", icon="arrow_forward", on_click=self.save).props("unelevated no-caps")

    async def save(self):
        moment = self.departure.value()
        if not self.place.chosen():
            return
        if moment is None:
            show_error("Choose a date and a time.")
            return
        agreed = await ask_review("Check your offer", [
            ("Start", self.place.label.value), ("Leaves", day_and_time(moment)), ("To", map_service.DESTINATION),
            ("Free seats", number_text(self.seats.value)), ("R, farthest pickup", number_text(self.radius.value, " km")),
            ("L, longest detour", number_text(self.detour.value, " km"))],
            "Publish offer" if self.offer_id is None else "Save changes")
        if not agreed:
            return
        values = [self.place.junction_id(), self.place.label.value, moment, self.seats.value, self.radius.value,
                  self.detour.value]
        if self.offer_id is None:
            worked, offer_id = await run_action(self.button, rides.publish_offer, self.driver_id, *values)
        else:
            offer_id = self.offer_id
            worked, _ = await run_action(self.button, rides.edit_offer, self.driver_id, offer_id, *values)
        if worked:
            success_after_reload("The offer was saved.", f"/driver/offers/{offer_id}")


def number_text(value, unit=""):
    return "missing" if value is None else f"{value:g}{unit}"


# ---- my offers ----

@ui.page("/driver/offers")
async def offers_page():
    account = session.account()
    offers = await run.io_bound(rides.offers_of, account["id"])
    with portal_frame("My Ride Offers", "Open an offer to see matching passengers and bookings.", "/driver/offers"):
        if not offers:
            empty_state("list_alt", "No offers yet", "Your ride offers will be listed here.",
                        "Offer a Ride", "/driver/offer")
            return
        for title, rows in [("Open", [row for row in offers if row["status"] in ("ACTIVE", "FULL")]),
                            ("Completed", [row for row in offers if row["status"] == "COMPLETED"]),
                            ("Cancelled", [row for row in offers if row["status"] == "CANCELLED"])]:
            if rows:
                section(title)
                for row in rows:
                    offer_row(row)


async def find_offer(driver_id, offer_id):
    try:
        return await run.io_bound(rides.offer_of, driver_id, offer_id)
    except AccessError:
        return None


def offer_missing():
    empty_state("search_off", "This offer does not exist", "It may belong to somebody else.",
                "My Ride Offers", "/driver/offers")


@ui.page("/driver/offers/{offer_id}")
async def offer_page(offer_id: int):
    account = session.account()
    if await find_offer(account["id"], offer_id) is None:
        with portal_frame("Offer not found", "", "/driver/offers"):
            offer_missing()
        return
    view = OfferView(account["id"], offer_id)
    with portal_frame("Ride offer", "Bookings, matching passengers and the route.", "/driver/offers",
                      on_news=view.draw.refresh):
        await view.draw()


class OfferView:
    """One offer: its state, its bookings, and every student the matching engine finds for it."""

    def __init__(self, driver_id, offer_id):
        self.driver_id = driver_id
        self.offer_id = offer_id
        self.map = None
        self.route = []

    @ui.refreshable_method
    async def draw(self):
        offer = await run.io_bound(rides.offer_of, self.driver_id, self.offer_id)
        bookings = [row for row in await run.io_bound(rides.bookings_of_driver, self.driver_id)
                    if row["offer_id"] == self.offer_id]
        matches = await run.io_bound(rides.matches_for_offer, self.driver_id, self.offer_id)
        self.offer = offer
        self.route = []
        self.draw_offer(offer)
        section("Bookings")
        if not bookings:
            empty_state("event_seat", "No bookings yet", "A student has to ask for a seat first.")
        for booking in bookings:
            booking_card(self.driver_id, booking, self.draw.refresh)
        if offer["status"] == "ACTIVE" and offer["departure_at"] > now():
            self.draw_matches(matches)

    def draw_offer(self, offer):
        with card():
            with ui.row().classes("w-full items-start justify-between gap-4"):
                with ui.row().classes("gap-x-8 gap-y-3"):
                    fact("Start", offer["start_label"])
                    fact("Leaves", day_and_time(offer["departure_at"]))
                    fact("Seats free", f"{offer['seats_available']} of {offer['seats_offered']}")
                    fact("R, farthest pickup", kilometres(offer["radius_m"]))
                    fact("L, longest detour", kilometres(offer["detour_m"]))
                badge(shown_status(offer))
            vehicle_line(offer)
            self.map = route_map(offer["start_junction_id"], "Your start", road_view.DRIVER_COLOUR)
            if offer["status"] not in ("ACTIVE", "FULL"):
                return
            with ui.row().classes("gap-2"):
                if offer["departure_at"] > now():
                    ui.button("Edit", icon="edit", on_click=lambda: ui.navigate.to(
                        f"/driver/offers/{self.offer_id}/edit")).props("outline no-caps")
                else:
                    done = ui.button("Mark as completed", icon="flag").props("unelevated no-caps")
                    done.on_click(lambda: self.act(done, rides.complete_offer, "The ride is completed.", (
                        "Mark this ride as completed?", "Confirmed passengers get a completed ride in their history.",
                        "Mark as completed")))
                cancel = ui.button("Cancel offer", icon="close", color="negative").props("flat no-caps")
                cancel.on_click(lambda: self.act(cancel, rides.cancel_offer, "The offer was cancelled.", (
                    "Cancel this offer?", "All its bookings are cancelled and the students are told.",
                    "Cancel offer"), danger=True))

    async def act(self, button, action, success, question, danger=False):
        if await confirm(*question, danger=danger) is None:
            return
        if (await run_action(button, action, self.driver_id, self.offer_id))[0]:
            show_success(success)
        await self.draw.refresh()

    def draw_matches(self, matches):
        with ui.row().classes("w-full items-center justify-between"):
            section(f"{len(matches)} matching {'passenger' if len(matches) == 1 else 'passengers'}")
            ui.button("Refresh", icon="refresh", on_click=self.draw.refresh).props("flat no-caps")
        if not matches:
            empty_state("group", "No student fits yet", "New requests with a fitting time and place appear here.")
            return
        ui.label("Ordered by detour, then by pickup distance. Students ask for a seat themselves.").classes(
            "text-slate-600")
        largest = self.offer["detour_m"] / 1000
        if len(matches) > 1 and largest > 0:
            with ui.row().classes("w-full items-center gap-4"):
                text = ui.label().classes("text-sm text-slate-700")
                slider = ui.slider(min=0, max=largest, step=0.1, value=largest).classes("max-w-sm").props(
                    'aria-label="Longest detour shown"')
            holder = ui.column().classes("w-full gap-3")

            def filter_matches():
                """The list is sorted by detour, so binary search finds how many to show."""
                shown = count_up_to(matches, round(slider.value * 1000), key=lambda match: match.detour_metres)
                text.set_text(f"Detour up to {slider.value:.1f} km: {shown} of {len(matches)}")
                self.fill(holder, matches[:shown])
            slider.on_value_change(filter_matches)
            filter_matches()
        else:
            self.fill(ui.column().classes("w-full gap-3"), matches)

    def fill(self, holder, matches):
        holder.clear()
        with holder:
            for match in matches:
                self.match_card(match)

    def match_card(self, match):
        request = match.student.row
        with card():
            with ui.row().classes("w-full items-center justify-between"):
                ui.label(request["student_name"]).classes("font-semibold")
                if match.booking_status:
                    badge(match.booking_status)
            with ui.row().classes("gap-x-8 gap-y-3"):
                fact("Pickup", request["pickup_label"])
                fact("Wants to leave", day_and_time(request["departure_at"]))
                fact("You to the student", kilometres(match.pickup_metres))
                fact("Student to Gate 3", kilometres(match.to_uet_metres))
                fact("Detour", kilometres(match.detour_metres))
            ui.button("Show this route", icon="route", on_click=lambda: self.show_route(request)).props(
                "flat no-caps")

    async def show_route(self, request):
        """Draw driver, student, Gate 3 over the direct route on the map above."""
        service = map_service.get()
        for layer in self.route:
            self.map.remove_layer(layer)
        first = await run.io_bound(service.route_points, self.offer["start_junction_id"], request["pickup_junction_id"])
        second = await run.io_bound(service.route_points, request["pickup_junction_id"])
        with self.map:
            self.route = [layer for layer in (
                road_view.add_route(self.map, first + second, road_view.PASSENGER_COLOUR, dashed=True),
                road_view.add_pin(self.map, second[0], road_view.PASSENGER_COLOUR, request["student_name"])) if layer]
        await road_view.show_all(self.map, first + second)
        ui.run_javascript(f'getElement({self.map.id}).$el.scrollIntoView({{block: "center"}})')


# ---- bookings ----

def booking_card(driver_id, booking, refresh):
    """One booking with the steps that are possible now."""
    with card():
        with ui.row().classes("w-full items-center justify-between"):
            ui.label(booking["student_name"]).classes("font-semibold")
            badge(booking["status"])
        booking_facts(booking, for_student=False)
        if booking["reason"]:
            ui.label(f"Reason: {booking['reason']}").classes("text-slate-600")
        if booking["departure_at"] <= now():
            return
        with ui.row().classes("gap-2"):
            if booking["status"] == "PENDING":
                step_button("Accept", "check", booking, rides.accept_booking, driver_id, refresh,
                            "The seat is confirmed.")
                step_button("Reject", "block", booking, rides.reject_booking, driver_id, refresh,
                            "The student was told.", "Reject this booking?",
                            "The student cannot ask for this ride again.")
            elif booking["status"] == "ACCEPTED":
                step_button("Cancel this seat", "close", booking,
                            lambda account_id, booking_id: rides.cancel_booking(account_id, "DRIVER", booking_id),
                            driver_id, refresh, "The seat is free again.", "Cancel this confirmed seat?",
                            "The student is told and has to find another ride.")


def step_button(text, icon, booking, action, driver_id, refresh, success, question=None, explanation=None):
    button = ui.button(text, icon=icon, color="negative" if question else "primary")
    button.props("flat no-caps" if question else "unelevated no-caps")

    async def step():
        if question and await confirm(question, explanation, text, danger=True) is None:
            return
        if (await run_action(button, action, driver_id, booking["id"]))[0]:
            show_success(success)
        await refresh()
    button.on_click(step)


@ui.page("/driver/bookings")
async def bookings_page():
    account = session.account()

    @ui.refreshable
    async def draw():
        rows = await run.io_bound(rides.bookings_of_driver, account["id"])
        if not rows:
            empty_state("event_seat", "No bookings yet", "Bookings of all your offers are listed here.")
        for title, statuses in [("To answer", ["PENDING"]), ("Confirmed", ["ACCEPTED"]),
                                ("History", ["COMPLETED", "REJECTED", "CANCELLED"])]:
            chosen = [row for row in rows if row["status"] in statuses]
            if chosen:
                section(title)
                for row in chosen:
                    ui.link(f"{row['start_label']}, {day_and_time(row['departure_at'])}",
                            f"/driver/offers/{row['offer_id']}").classes(LINK)
                    booking_card(account["id"], row, draw.refresh)
    with portal_frame("Bookings", "Answer students who asked for a seat.", "/driver/bookings", on_news=draw.refresh):
        await draw()
