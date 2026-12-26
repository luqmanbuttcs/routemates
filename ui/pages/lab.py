"""Admin pages about the algorithms: the Matching Lab, the saved benchmark and the road map."""
import csv

from nicegui import run, ui

from backend import config
from backend.services import admin, map_service
from backend.services.matching import VARIANTS
from ui import session
from ui.components import road_view
from ui.components.actions import day_and_time, kilometres, run_action
from ui.components.layout import card, empty_state, fact, notice, portal_frame, section

MAX_JUNCTION_DOTS = 400
JUNCTION_ZOOM = 15
BENCHMARK_COLUMNS = [
    ("variant", "Variant"), ("median_ms", "Median time per driver (ms)"),
    ("visited", "Junctions visited per driver"), ("matches", "Matches"), ("same_as_a", "Same answer as A"),
    ("setup_ms", "One-time setup (ms)")]


# ---- Matching Lab ----

@ui.page("/admin/lab")
async def lab_page():
    account = session.account()
    offers = [row for row in await run.io_bound(admin.list_offers, account["id"])
              if map_service.get().vertex(row["start_junction_id"]) is not None]
    with portal_frame("Matching Lab", "Run all six variants on one real offer. They must agree.", "/admin/lab"):
        if not offers:
            empty_state("science", "No offers yet", "A driver has to publish an offer first.")
            return
        choices = {row["id"]: f"{row['id']}: {row['driver_name']}, {row['start_label']}, "
                              f"{day_and_time(row['departure_at'])}" for row in offers}
        offer = ui.select(choices, value=offers[0]["id"], label="Ride offer").props("outlined").classes(
            "w-full max-w-xl")
        results = ui.column().classes("w-full gap-4")

        async def compare():
            worked, found = await run_action(button, admin.compare_variants, account["id"], offer.value)
            if worked:
                results.clear()
                with results:
                    show_comparison(*found)
        button = ui.button("Run the variants", icon="play_arrow", on_click=compare).props("unelevated no-caps")
        results.move()


def show_comparison(offer, request_count, results):
    names = {name: text for name, text, _ in VARIANTS}
    with card():
        with ui.row().classes("gap-x-8 gap-y-3"):
            fact("Requests with a fitting time", request_count)
            fact("R", kilometres(offer["radius_m"]))
            fact("L", kilometres(offer["detour_m"]))
        if results[0]["variant"] != "A":
            notice("Variant A is left out, because it would take long with this many requests. "
                   "The others are compared with B.")
        table([("variant", "Variant"), ("time", "Time (ms)"), ("visited", "Junctions visited"),
               ("matches", "Matches"), ("same", "Same answer")],
              [{"variant": names[row["variant"]], "time": f"{row['milliseconds']:.2f}",
                "visited": f"{row['visited']:,}", "matches": len(row["matches"]),
                "same": "Yes" if row["same"] else "No"} for row in results], "variant")
        ui.label("One run on this computer. The Benchmark page has the careful measurement.").classes(
            "text-sm text-slate-600")
    matches = results[-1]["matches"]
    section("The ranked answer")
    if not matches:
        empty_state("group", "No request fits", "Try an offer with a larger R or L.")
        return
    with card():
        table([("rank", "Rank"), ("student", "Student"), ("pickup", "Pickup"), ("driver", "Driver to pickup"),
               ("uet", "Pickup to Gate 3"), ("detour", "Detour")],
              [{"rank": number, "student": match.student.row["student_name"],
                "pickup": match.student.row["pickup_label"], "driver": kilometres(match.pickup_metres),
                "uet": kilometres(match.to_uet_metres), "detour": kilometres(match.detour_metres)}
               for number, match in enumerate(matches, 1)], "rank")


def table(columns, rows, key):
    ui.table(columns=[{"name": field, "label": label, "field": field, "align": "left"} for field, label in columns],
             rows=rows, row_key=key).props("flat wrap-cells").classes("w-full")


# ---- the saved benchmark. The page never runs it; backend/benchmark/run_benchmark.py does. ----

def benchmark_file():
    return config.DATA_FOLDER / "benchmark.csv"


def read_benchmark():
    """Return the rows of the saved file, or an empty list."""
    if not benchmark_file().exists():
        return []
    with open(benchmark_file(), newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def bar_chart(title, rows, column):
    """Horizontal bars in one colour, because the bars show one measure and not a group each."""
    with card():
        section(title)
        ui.echart({
            "grid": {"left": 8, "right": 90, "top": 8, "bottom": 8, "containLabel": True},
            "tooltip": {"trigger": "item"},
            "xAxis": {"type": "value", "axisLabel": {"show": False}, "splitLine": {"show": False}},
            "yAxis": {"type": "category", "data": [row["variant"] for row in rows], "inverse": True,
                      "axisTick": {"show": False}, "axisLabel": {"color": "#334155", "fontSize": 13}},
            "series": [{"type": "bar", "data": [float(row[column]) for row in rows], "barMaxWidth": 20,
                        "itemStyle": {"color": "#1f4e79", "borderRadius": [0, 4, 4, 0]},
                        "label": {"show": True, "position": "right", "color": "#334155"}}],
        }).classes("w-full h-64")


@ui.page("/admin/benchmark")
def benchmark_page():
    with portal_frame("Benchmark", "The six variants on the same drivers, riders and limits.", "/admin/benchmark"):
        rows = read_benchmark()
        if not rows:
            empty_state("insights", "No benchmark has been saved yet",
                        "Run python -m backend.benchmark.run_benchmark on the laptop.")
            return
        sizes = list(dict.fromkeys(row["students"] for row in rows))

        @ui.refreshable
        def view(size):
            chosen = [row for row in rows if row["students"] == size]
            first = chosen[0]
            ui.label(f"{first['drivers']} drivers, R = {int(first['radius_m']) / 1000:g} km, "
                     f"L = {int(first['detour_m']) / 1000:g} km, seed {first['seed']}, "
                     f"median of {first['runs']} runs").classes("text-slate-700")
            if any(row["same_as_a"] != "Yes" for row in chosen):
                notice("At least one variant disagrees with A. Its speed does not count until that is fixed.", "error")
            with ui.element("div").classes("w-full grid grid-cols-1 md:grid-cols-2 gap-5"):
                bar_chart("Time per driver (ms)", chosen, "median_ms")
                bar_chart("Junctions visited per driver", chosen, "visited")
            with card():
                table(BENCHMARK_COLUMNS, chosen, "variant")

        with ui.row().classes("items-center gap-4"):
            ui.toggle({size: f"{size} students" for size in sizes}, value=sizes[0],
                      on_change=lambda event: view.refresh(event.value)).props("no-caps unelevated")
            ui.button("Export CSV", icon="download",
                      on_click=lambda: ui.download(benchmark_file())).props("outline no-caps")
        view(sizes[0])


# ---- road map ----

@ui.page("/admin/map")
def road_map_page():
    with portal_frame("Road Map", "The roads that every distance in RouteMates is measured on.", "/admin/map"):
        RoadMapView()


class RoadMapView:
    """The main roads and Gate 3, and the junctions once you zoom in."""

    def __init__(self):
        self.service = map_service.get()
        info = self.service.info
        self.junction_dots = []
        with ui.row().classes("gap-x-8 gap-y-3"):
            fact("Junctions", f"{int(info['junctions']):,}")
            fact("One-direction roads", f"{int(info['directed_edges']):,}")
            fact("Junctions with no road to UET", f"{int(info['junctions_that_cannot_reach_uet']):,}")
            fact("Exported", info["export_date"])
        with card():
            self.hint = ui.label("Zoom in to see the junctions.").classes("text-sm text-slate-600")
            self.map = road_view.make_map(self.service.position(self.service.road_map.uet), height="h-[34rem]")
            self.map.generic_layer(name="geoJSON", args=[
                self.service.main_roads(), {"style": {"color": "#1f4e79", "weight": 2, "opacity": 0.6}}])
            road_view.add_uet(self.map)
            self.map.on("map-moveend", self.draw_junctions)
            road_view.legend([(road_view.UET_COLOUR, "Gate 3 and main roads"), ("#64748b", "Junctions")])

    def draw_junctions(self, event):
        """Show the junctions in view, but only when zoomed in. The full map has thousands."""
        for dot in self.junction_dots:
            self.map.remove_layer(dot)
        self.junction_dots = []
        self.hint.set_visibility(event.args["zoom"] < JUNCTION_ZOOM)
        if event.args["zoom"] < JUNCTION_ZOOM:
            return
        latitude, longitude = event.args["center"]
        road_map = self.service.road_map
        for vertex in range(len(road_map.junction_ids)):
            near = (abs(road_map.latitudes[vertex] - latitude) < 0.012
                    and abs(road_map.longitudes[vertex] - longitude) < 0.025)
            if near and len(self.junction_dots) < MAX_JUNCTION_DOTS:
                self.junction_dots.append(self.map.generic_layer(name="circleMarker", args=[
                    self.service.position(vertex),
                    {"radius": 4, "color": "white", "weight": 1, "fillColor": "#64748b", "fillOpacity": 1}]))
