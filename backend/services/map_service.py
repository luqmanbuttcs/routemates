"""The road map in memory: our own graph, BFS, Dijkstra and hash tables, filled from the CSV files."""
from backend import config
from backend.algorithms.bfs import reachable_from
from backend.algorithms.dijkstra import build_path, shortest_distances
from backend.algorithms.haversine import haversine_metres
from backend.core.graph import Graph
from backend.core.hash_table import HashTable
from backend.models import RoadMap
from backend.services.errors import UserError
from backend.storage import map_files

INFINITY = float("inf")
MAIN_KINDS = ["motorway", "trunk", "primary", "secondary", "tertiary"]
DESTINATION = "UET Lahore, Gate 3"


class Place:
    """A chosen place and the road junction that stands for it."""

    def __init__(self, junction_id, position, chosen, metres, road):
        self.junction_id = junction_id
        self.position = position     # [latitude, longitude] of the junction
        self.chosen = chosen         # the point that was pressed
        self.metres = metres         # straight distance between the two
        self.road = road             # name of a road at the junction, may be empty


class MapService:
    """Answers questions about junctions, roads and routes."""

    def __init__(self, files):
        """Build both graphs, then run BFS and reverse Dijkstra once from UET. O((V + E) log V)."""
        self.info = files.info
        self.areas = files.areas
        self.area_table = HashTable()
        for name, latitude, longitude in files.areas:
            self.area_table.put(name, (latitude, longitude))
        road_map = RoadMap()
        self.road_map = road_map
        road_map.roads = files.roads
        road_map.vertex_of_id = HashTable()
        for vertex, (junction_id, latitude, longitude) in enumerate(files.junctions):
            road_map.junction_ids.append(junction_id)
            road_map.latitudes.append(latitude)
            road_map.longitudes.append(longitude)
            road_map.vertex_of_id.put(junction_id, vertex)
        road_map.uet = road_map.vertex_of_id.get(int(self.info["uet_id"]))
        road_map.graph = Graph(len(road_map.junction_ids))
        for number, road in enumerate(road_map.roads):
            start = road_map.vertex_of_id.get(road.from_id)
            end = road_map.vertex_of_id.get(road.to_id)
            road_map.graph.add_edge(start, end, road.metres, number)
        road_map.reversed_graph = road_map.graph.reversed()
        road_map.can_reach_uet = reachable_from(road_map.reversed_graph, road_map.uet)
        road_map.to_uet = shortest_distances(road_map.reversed_graph, road_map.uet)[0]
        self.check_against_export()

    def check_against_export(self):
        """BFS must find as many cut-off junctions as the export script did."""
        cut_off = 0
        for can_reach in self.road_map.can_reach_uet:
            if not can_reach:
                cut_off += 1
        expected = self.info.get("junctions_that_cannot_reach_uet")
        if expected != str(cut_off):
            raise map_files.MapFileError(
                f"BFS found {cut_off} junctions that cannot reach UET, but map_info.csv says {expected}.")

    # ---- junctions ----

    def vertex(self, junction_id):
        """Return the graph number of a junction id, or None. O(1) on average with our hash table."""
        return self.road_map.vertex_of_id.get(junction_id)

    def usable_vertex(self, junction_id):
        """The graph number of a place where a trip can start, or UserError."""
        vertex = self.vertex(junction_id) if isinstance(junction_id, int) else None
        if vertex is None:
            raise UserError("Choose a place on the map or from the area list.")
        if vertex == self.road_map.uet:
            raise UserError("This place is already at UET Gate 3. Choose where the trip starts.")
        if not self.can_reach_uet(vertex):
            raise UserError("No road leads from this place to UET on our map. Choose another place nearby.")
        return vertex

    def position(self, vertex):
        """Return [latitude, longitude] of a junction."""
        return [self.road_map.latitudes[vertex], self.road_map.longitudes[vertex]]

    def can_reach_uet(self, vertex):
        """The answer of BFS."""
        return self.road_map.can_reach_uet[vertex]

    def metres_to_uet(self, junction_id):
        """Road metres to Gate 3 from the reverse Dijkstra."""
        return self.road_map.to_uet[self.vertex(junction_id)]

    def area_position(self, name):
        """The middle of an area, or None. O(1) on average with our hash table."""
        return self.area_table.get(name)

    def snap(self, latitude, longitude):
        """Find the junction closest to a point, among those with a road to UET. Linear scan, O(V)."""
        best = None
        best_metres = INFINITY
        for vertex in range(len(self.road_map.junction_ids)):
            if not self.can_reach_uet(vertex) or vertex == self.road_map.uet:
                continue
            metres = haversine_metres(latitude, longitude,
                                      self.road_map.latitudes[vertex], self.road_map.longitudes[vertex])
            if metres < best_metres:
                best_metres = metres
                best = vertex
        if best is None or best_metres > config.MAX_HOME_OFFSET_METRES:
            raise UserError("No mapped road is within 1 km of this place. Choose a place closer to a main road.")
        return Place(self.road_map.junction_ids[best], self.position(best), [latitude, longitude],
                     round(best_metres), self.road_name(best))

    def road_name(self, vertex):
        """The name of a road that leaves this junction, or an empty text."""
        for _, _, number in self.road_map.graph.neighbours(vertex):
            if self.road_map.roads[number].name:
                return self.road_map.roads[number].name
        return ""

    # ---- routes ----

    def route_points(self, start_id, end_id=None):
        """The drawn shape of the shortest route, as [latitude, longitude] points. end_id None is UET."""
        start = self.vertex(start_id)
        end = self.road_map.uet if end_id is None else self.vertex(end_id)
        previous = shortest_distances(self.road_map.graph, start)[1]
        points = []
        for number in build_path(previous, end):
            points.extend(self.road_map.roads[number].points)
        if not points:   # start and end are the same junction
            points = [self.position(start)]
        return points

    def main_roads(self):
        """The larger roads as one GeoJSON layer for the overview map. A two-way road is drawn once."""
        shapes = []
        drawn = set()
        for road in self.road_map.roads:
            kind = road.kind.split(" / ")[0].removesuffix("_link")
            both_ways = (min(road.from_id, road.to_id), max(road.from_id, road.to_id), road.metres)
            if kind in MAIN_KINDS and both_ways not in drawn:
                drawn.add(both_ways)
                # GeoJSON wants longitude first. Five decimals are about one metre.
                shapes.append([[round(longitude, 5), round(latitude, 5)] for latitude, longitude in road.points])
        return {"type": "Feature", "properties": {},
                "geometry": {"type": "MultiLineString", "coordinates": shapes}}


_loaded = None


def load():
    """Read the files and build the graph. Done once when the application starts."""
    global _loaded
    _loaded = MapService(map_files.read_map_files())
    return _loaded


def get():
    """The loaded map. Without one there is nothing to match, so every action stops with a clear message."""
    try:
        return _loaded if _loaded is not None else load()
    except map_files.MapFileError as error:
        raise UserError(f"The road map is not available. {error}") from error
