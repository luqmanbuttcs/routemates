"""Dijkstra shortest paths. Run it on graph.reversed() from UET for reverse Dijkstra."""


def shortest_distances(graph, source):
    """Return (distances, previous, visited_count) for a full search. O((V + E) log V).

    previous holds, for each junction, the junction and the road it was reached from.
    Later you add an optional radius, detour pruning and early stop for C1, C2 and D.
    """
    raise NotImplementedError("Phase 6")


def build_path(previous, target):
    """Follow previous back from target and return the roads used, in travel order."""
    raise NotImplementedError("Phase 6")
