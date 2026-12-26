"""Six ways to find the same passengers. Each must return the same matches as A.

Each returns (matches, visited_count). matches is ranked by detour, then pickup distance,
then registration number. radius and detour_limit are whole metres, and both limits are included.

What the parameters hold (the classes are in backend/models.py):
    road_map.graph, road_map.reversed_graph    your Graph, and the same graph with every road turned
    road_map.uet                               the junction number of UET
    road_map.to_uet[v]                         distance from v to UET, or float("inf"). Already
                                               calculated once at the start. A must not use it
    road_map.latitudes[v], .longitudes[v]      position of junction v, for the straight line in C0
    road_map.grid                              your GridIndex with every rider, for D
    driver, passengers                         a Student and a list of Student. student.vertex is
                                               the number of the home junction
Each match in the result is a Match(student, pickup_metres, to_uet_metres, detour_metres).
The driver's seats, and a driver who cannot reach UET, are checked before a variant is called.
"""


def match_a(road_map, driver, passengers, radius, detour_limit):
    """Brute force: full Dijkstra from every student, every pair checked. The correctness reference."""
    raise NotImplementedError("Phase 6")


def match_b(road_map, driver, passengers, radius, detour_limit):
    """One reverse Dijkstra from UET, plus one full Dijkstra per driver."""
    raise NotImplementedError("Phase 6")


def match_c0(road_map, driver, passengers, radius, detour_limit):
    """B with a straight-line filter before the graph search."""
    raise NotImplementedError("Phase 6")


def match_c1(road_map, driver, passengers, radius, detour_limit):
    """Stop the driver search once the heap gives a distance above R."""
    raise NotImplementedError("Phase 6")


def match_c2(road_map, driver, passengers, radius, detour_limit):
    """C1, and do not continue through a junction whose own detour is above L."""
    raise NotImplementedError("Phase 6")


def match_d(road_map, driver, passengers, radius, detour_limit):
    """C2 with the grid shortlist and an early stop."""
    raise NotImplementedError("Phase 6")
