"""Dijkstra shortest paths. Run it on graph.reversed() from UET for reverse Dijkstra."""


def shortest_distances(graph, source):
    """Return (distances, previous, visited_count) for a full search. O((V + E) log V).

    distances[v] is the shortest distance in whole metres, or float("inf") if v cannot be reached.
    previous holds, for each junction, the junction and the road it was reached from.
    visited_count counts settled junctions once. Skipped old heap entries do not count.
    Later you add an optional radius, detour pruning and early stop for C1, C2 and D.
    """
    raise NotImplementedError("Phase 6")


def build_path(previous, target):
    """Follow previous back from target and return the roads used, in travel order.

    The result is a list of road numbers. It is empty when target is the start itself.
    """
    raise NotImplementedError("Phase 6")
