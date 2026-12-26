"""Everything that is drawn on a Leaflet map."""
from nicegui import ui

from backend.services import map_service

TILES = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
CREDIT = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
UET_COLOUR = "#1f4e79"
DRIVER_COLOUR = "#15803d"
PASSENGER_COLOUR = "#c2410c"


def make_map(centre, zoom=12, height="h-96"):
    """Create a map with the OpenStreetMap background and its credit.

    The background needs the internet. Roads, pins and routes come from our own files.
    """
    view = ui.leaflet(center=tuple(centre), zoom=zoom, options={"preferCanvas": True})
    view.classes(f"w-full {height} rounded border border-slate-200 z-0")
    view.clear_layers()
    view.tile_layer(url_template=TILES, options={"attribution": CREDIT, "maxZoom": 19})
    return view


def add_pin(view, point, colour, label):
    """Draw a coloured dot with a name that appears on hover or tap."""
    pin = view.generic_layer(name="circleMarker", args=[
        point, {"radius": 9, "color": "white", "weight": 2, "fillColor": colour, "fillOpacity": 1}])
    pin.run_method("bindTooltip", escape(label))
    return pin


def escape(text):
    """Leaflet shows labels as HTML, so typed text must be made harmless first."""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def add_route(view, points, colour=PASSENGER_COLOUR, dashed=False):
    """Draw a route line. A route inside one junction has a single point and needs no line."""
    if len(points) < 2:
        return None
    options = {"color": colour, "weight": 5, "opacity": 0.85}
    if dashed:
        options["dashArray"] = "6 10"
    return view.generic_layer(name="polyline", args=[points, options])


def add_uet(view):
    """Draw the pin of Gate 3."""
    service = map_service.get()
    return add_pin(view, service.position(service.road_map.uet), UET_COLOUR, map_service.DESTINATION)


async def show_all(view, points):
    """Zoom so that every point is visible."""
    await view.initialized()
    latitudes = [point[0] for point in points]
    longitudes = [point[1] for point in points]
    view.run_map_method("fitBounds", [[min(latitudes), min(longitudes)], [max(latitudes), max(longitudes)]],
                        {"padding": [30, 30], "maxZoom": 16})


def legend(entries):
    """Explain the colours below a map. entries is a list of (colour, text)."""
    with ui.row().classes("gap-4 text-sm text-slate-700"):
        for colour, text in entries:
            with ui.row().classes("items-center gap-2"):
                ui.element("div").classes("w-3 h-3 rounded-full").style(f"background:{colour}")
                ui.label(text)
