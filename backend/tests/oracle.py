"""The right answers, calculated with networkx and without any of our own algorithms.

Only tests may use this. The course rules forbid a graph library in core/, algorithms/ and matching/.
"""
import networkx

INFINITY = float("inf")


def distances_from(roads, source):
    """roads is a list of (start, end, metres). Returns a dict of vertex -> metres."""
    graph = networkx.DiGraph()
    graph.add_node(source)
    for start, end, metres in roads:
        if not graph.has_edge(start, end) or metres < graph[start][end]["weight"]:
            graph.add_edge(start, end, weight=metres)
    return networkx.single_source_dijkstra_path_length(graph, source)


def expected_matches(roads, uet, driver_vertex, riders, radius, detour_limit):
    """riders is a list of (registration, vertex).

    Returns the ranked matches as (registration, pickup, to_uet, detour), or None when the driver
    cannot reach UET.
    """
    from_driver = distances_from(roads, driver_vertex)
    to_uet = distances_from([(end, start, metres) for start, end, metres in roads], uet)
    if driver_vertex not in to_uet:
        return None
    found = []
    for registration, vertex in riders:
        if vertex in from_driver and vertex in to_uet:
            pickup = from_driver[vertex]
            detour = pickup + to_uet[vertex] - to_uet[driver_vertex]
            if pickup <= radius and detour <= detour_limit:
                found.append((registration, pickup, to_uet[vertex], detour))
    return sorted(found, key=lambda match: (match[3], match[1], match[0]))
