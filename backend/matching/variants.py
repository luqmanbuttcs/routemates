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
    driver, passengers                         a Traveller and a list of Traveller. vertex is
                                               the number of the home junction
Each match in the result is a Match(student, pickup_metres, to_uet_metres, detour_metres).
The driver's seats, and a driver who cannot reach UET, are checked before a variant is called.

These six variants are the project's own work. The textbook parts they stand on are Dijkstra
(section 22.3), the triangle inequality (section 22.5) and merge sort (section 2.3).
"""
from backend.algorithms.dijkstra import shortest_distances
from backend.algorithms.haversine import haversine_metres
from backend.algorithms.merge_sort import merge_sort
from backend.matching.detour import detour
from backend.models import Match

INFINITY = float("inf")
ROUNDING_METRES = 10     # the straight line may be this much above R, so rounding never loses a rider


def check(passenger, pickup, onward, driver_to_uet, radius, detour_limit):
    """Return a Match if the passenger is within both limits, else None. O(1)."""
    if pickup == INFINITY or onward == INFINITY:
        return None
    extra = detour(pickup, onward, driver_to_uet)
    if pickup > radius or extra > detour_limit:
        return None
    return Match(passenger, pickup, onward, extra)


def ranking_key(match):
    """Smallest detour first, then the nearest pickup, then the registration number as text."""
    return match.detour_metres, match.pickup_metres, match.student.registration_number


def ranked_matches(road_map, driver, passengers, distances, radius, detour_limit):
    """Check each passenger with the known distances, then rank the matches. O(n + k log k)."""
    matches = []
    for passenger in passengers:
        match = check(passenger, distances[passenger.vertex], road_map.to_uet[passenger.vertex],
                      road_map.to_uet[driver.vertex], radius, detour_limit)
        if match is not None:
            matches.append(match)
    return merge_sort(matches, ranking_key)


def match_a(road_map, driver, passengers, radius, detour_limit):
    """Brute force: full Dijkstra from every student, every pair checked. The correctness reference.

    O(n (V + E) log V) for one driver and n passengers.
    """
    from_driver, _, visited = shortest_distances(road_map.graph, driver.vertex)
    matches = []
    for passenger in passengers:
        from_passenger, _, visited_here = shortest_distances(road_map.graph, passenger.vertex)
        visited += visited_here
        match = check(passenger, from_driver[passenger.vertex], from_passenger[road_map.uet],
                      from_driver[road_map.uet], radius, detour_limit)
        if match is not None:
            matches.append(match)
    return merge_sort(matches, ranking_key), visited


def match_b(road_map, driver, passengers, radius, detour_limit):
    """One reverse Dijkstra from UET, plus one full Dijkstra per driver. O((V + E) log V + n + k log k).

    The reverse search ran once at the start (road_map.to_uet), so it is not counted here.
    """
    distances, _, visited = shortest_distances(road_map.graph, driver.vertex)
    return ranked_matches(road_map, driver, passengers, distances, radius, detour_limit), visited


def match_c0(road_map, driver, passengers, radius, detour_limit):
    """B with a straight-line filter before the graph search. The worst case is the same as B.

    No road is shorter than the straight line, so a home beyond R in a straight line is beyond R by road.
    """
    near = []
    for passenger in passengers:
        straight = haversine_metres(
            road_map.latitudes[driver.vertex], road_map.longitudes[driver.vertex],
            road_map.latitudes[passenger.vertex], road_map.longitudes[passenger.vertex])
        if straight <= radius + ROUNDING_METRES:
            near.append(passenger)
    if len(near) == 0:
        return [], 0                 # nobody is close enough, so no search is needed
    return match_b(road_map, driver, near, radius, detour_limit)


def match_c1(road_map, driver, passengers, radius, detour_limit):
    """Stop the driver search once the heap gives a distance above R.

    Dijkstra settles junctions in order of distance, so all later ones are beyond R too.
    """
    distances, _, visited = shortest_distances(road_map.graph, driver.vertex, radius=radius)
    return ranked_matches(road_map, driver, passengers, distances, radius, detour_limit), visited


def match_c2(road_map, driver, passengers, radius, detour_limit):
    """C1, and do not continue through a junction whose own detour is above L.

    If the shortest road to p goes through x, then x to p to UET is at least x to UET. So the detour of
    p is at least the detour of x, and no match is lost.
    """
    distances, _, visited = shortest_distances(road_map.graph, driver.vertex, radius=radius,
                                               to_uet=road_map.to_uet, detour_limit=detour_limit)
    return ranked_matches(road_map, driver, passengers, distances, radius, detour_limit), visited


def match_d(road_map, driver, passengers, radius, detour_limit):
    """C2 with the grid shortlist and an early stop.

    The passengers come from road_map.grid, which holds every rider. The search stops when each
    junction with a listed rider is settled. Settled distances are final, so stopping is safe.
    """
    near = road_map.grid.near(road_map.latitudes[driver.vertex], road_map.longitudes[driver.vertex],
                              radius + ROUNDING_METRES)
    wanted = [False] * len(road_map.graph)       # marks junctions, not people: riders can share one
    anyone = False
    for passenger in near:
        if road_map.to_uet[passenger.vertex] != INFINITY:
            wanted[passenger.vertex] = True
            anyone = True
    if not anyone:
        return [], 0
    distances, _, visited = shortest_distances(road_map.graph, driver.vertex, radius=radius,
                                               to_uet=road_map.to_uet, detour_limit=detour_limit, wanted=wanted)
    return ranked_matches(road_map, driver, near, distances, radius, detour_limit), visited
