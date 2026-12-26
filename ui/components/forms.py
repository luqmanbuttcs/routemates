"""Fields that several pages share. The services check every value again."""
from datetime import datetime, timedelta

from nicegui import run, ui

from backend import config
from backend.clock import now
from backend.services import map_service
from backend.services.errors import UserError
from backend.services.map_service import Place
from backend.services.vehicles import CATEGORY_NAMES
from ui.components import road_view
from ui.components.actions import show_error
from ui.components.layout import card, section


def text_field(label, value="", autocomplete="off", hint=None, longest=100):
    """A text field that must not stay empty."""
    field = ui.input(label, value=value,
                     validation={f"Enter {label.lower()}.": lambda typed: bool((typed or "").strip())})
    field.props(f'outlined autocomplete="{autocomplete}" maxlength={longest}').classes("w-full").without_auto_validation()
    if hint:
        field.props(f'hint="{hint}"')
    return field


def password_field(label, autocomplete="new-password", hint=None):
    field = ui.input(label, password=True, password_toggle_button=True,
                     validation={f"Enter {label.lower()}.": bool})
    field.props(f'outlined autocomplete="{autocomplete}" maxlength=128').classes("w-full").without_auto_validation()
    if hint:
        field.props(f'hint="{hint}"')
    return field


def number_field(label, value, smallest, largest, suffix="", step=1):
    field = ui.number(label, value=value, min=smallest, max=largest, step=step)
    return field.props(f'outlined suffix="{suffix}"').classes("w-full")


def filled(*fields):
    """Show the errors of all fields at once. Returns True when every field is filled."""
    return all([field.validate() for field in fields])


class VehicleFields:
    """Category and details of a car or motorcycle. A motorcycle always has one passenger seat."""

    def __init__(self, vehicle=None):
        vehicle = vehicle or {}
        ui.label("Vehicle category").classes("text-sm text-slate-700")
        self.category = ui.toggle(CATEGORY_NAMES, value=vehicle.get("category", "CAR"))
        self.category.props("no-caps unelevated")
        with ui.element("div").classes("w-full grid grid-cols-1 sm:grid-cols-2 gap-4"):
            self.make = text_field("Make", vehicle.get("make", ""), hint="Like Suzuki or Honda", longest=40)
            self.model = text_field("Model", vehicle.get("model", ""), hint="Like Alto or CD 70", longest=40)
            self.color = text_field("Color", vehicle.get("color", ""), longest=30)
            self.plate = text_field("Vehicle registration number", vehicle.get("registration_number", ""),
                                    hint="Like LEA-1234", longest=20)
        capacity = vehicle.get("passenger_capacity", 3) if vehicle.get("category") != "MOTORCYCLE" else 3
        self.capacity = number_field("Passenger seats without the driver", capacity, 1, config.MAX_CAR_PASSENGERS)
        self.capacity.bind_visibility_from(self.category, "value", value="CAR")
        ui.label("A motorcycle takes one passenger.").classes("text-sm text-slate-600").bind_visibility_from(
            self.category, "value", value="MOTORCYCLE")

    def filled(self):
        return filled(self.make, self.model, self.color, self.plate)

    def values(self):
        """The arguments of checks.vehicle."""
        capacity = self.capacity.value if self.category.value == "CAR" else 1
        return {"category": self.category.value, "make": self.make.value, "model": self.model.value,
                "color": self.color.value, "plate": self.plate.value, "capacity": capacity}


class DepartureFields:
    """A date and a time in Lahore."""

    def __init__(self, departure=None):
        departure = departure or (now() + timedelta(days=1)).replace(hour=7, minute=30)
        with ui.element("div").classes("w-full grid grid-cols-1 sm:grid-cols-2 gap-4"):
            self.date = ui.date_input("Date", value=f"{departure:%Y-%m-%d}").props("outlined").classes("w-full")
            self.time = ui.time_input("Departure time", value=f"{departure:%H:%M}").props("outlined").classes("w-full")

    def value(self):
        """The chosen moment, or None when it is not complete."""
        try:
            return datetime.strptime(f"{self.date.value} {self.time.value}", "%Y-%m-%d %H:%M")
        except ValueError:
            return None


class PlacePicker:
    """Choose a place from the area list or on the map. It is moved to the nearest road junction."""

    def __init__(self, title, junction_id=None, label="", on_change=None):
        self.service = map_service.get()
        self.place = None
        self.pin = None
        self.on_change = on_change
        self.areas = {name: (latitude, longitude) for name, latitude, longitude in self.service.areas}
        vertex = self.service.vertex(junction_id) if junction_id is not None else None
        if vertex is not None and self.service.can_reach_uet(vertex):
            point = self.service.position(vertex)
            self.place = Place(junction_id, point, point, 0, self.service.road_name(vertex))
        with card():
            section(title)
            ui.label("Choose an area, or press the exact place on the map. We use the nearest road junction."
                     ).classes("text-sm text-slate-600")
            self.area = ui.select(sorted(self.areas), label="Area", with_input=True, clearable=True,
                                  on_change=self.choose_area).props("outlined").classes("w-full")
            centre = self.place.position if self.place else self.service.position(self.service.road_map.uet)
            self.map = road_view.make_map(centre, zoom=14 if self.place else 12, height="h-80")
            road_view.add_uet(self.map)
            self.map.on("map-click", self.choose_point)
            road_view.legend([(road_view.UET_COLOUR, map_service.DESTINATION),
                              (road_view.PASSENGER_COLOUR, "Your place")])
            self.text = ui.label().classes("text-sm text-slate-700").props("aria-live=polite")
            self.label = text_field("Name of this place", label or "", hint="Others see this name", longest=120)
        self.show()

    async def choose_area(self, event):
        if event.value:
            await self.choose(*self.areas[event.value], name=event.value)

    async def choose_point(self, event):
        point = event.args["latlng"]
        await self.choose(point["lat"], point["lng"])

    async def choose(self, latitude, longitude, name=""):
        """Snap the point to a junction and show how far that is."""
        try:
            self.place = await run.io_bound(self.service.snap, latitude, longitude)
        except UserError as error:
            show_error(str(error))
            return
        self.label.value = name or self.place.road or "Chosen place"
        self.show()
        self.map.set_center(tuple(self.place.position))
        if self.on_change:
            self.on_change()

    def show(self):
        if self.pin is not None:
            self.map.remove_layer(self.pin)
            self.pin = None
        if self.place is None:
            self.text.set_text("No place chosen yet.")
            return
        self.pin = road_view.add_pin(self.map, self.place.position, road_view.PASSENGER_COLOUR, "Your place")
        road = f" on {self.place.road}" if self.place.road else ""
        moved = f"{self.place.metres} m from the point you chose. " if self.place.metres else ""
        metres = self.service.metres_to_uet(self.place.junction_id)
        self.text.set_text(f"Junction{road}. {moved}{metres / 1000:.2f} km by road to Gate 3.")

    def junction_id(self):
        return self.place.junction_id if self.place else None

    def chosen(self):
        """Show what is missing. Returns True when a place with a name is chosen."""
        if self.place is None:
            show_error("Choose a place on the map or from the area list.")
            return False
        return filled(self.label)
