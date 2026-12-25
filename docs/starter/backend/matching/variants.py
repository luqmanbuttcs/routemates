"""Six ways to find the same passengers. Each must return the same matches as A.

Each returns (matches, visited_count). matches is ranked by detour, then pickup distance,
then registration number. radius and detour_limit are whole metres, and both limits are included.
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
