"""Small classes that carry data between the storage, the algorithms and the pages.

They hold values only. All searching, sorting and matching is in core/, algorithms/ and matching/.
"""


class Traveller:
    """A driver or a passenger, as the matching engine sees them."""

    def __init__(self, vertex, registration_number="", row=None):
        self.vertex = vertex                             # the number of the home junction in the graph
        self.registration_number = registration_number   # decides between equal detours and distances
        self.row = row                                   # the offer or request in MySQL that it came from


class Road:
    """One row of edges.csv: a road in one direction."""

    def __init__(self, from_id, to_id, metres, name, kind, points):
        self.from_id = from_id
        self.to_id = to_id
        self.metres = metres
        self.name = name
        self.kind = kind
        self.points = points   # list of [latitude, longitude], in the direction of travel


class RoadMap:
    """Everything the matching variants need to know about the map.

    Junctions are numbered 0, 1, 2 ... in the order of nodes.csv. That number is the "vertex".
    """

    def __init__(self):
        self.junction_ids = []       # junction_ids[vertex] is the OpenStreetMap id
        self.latitudes = []          # latitudes[vertex]
        self.longitudes = []         # longitudes[vertex]
        self.roads = []              # roads[number] is a Road; the graph stores this number
        self.vertex_of_id = None     # our HashTable: OpenStreetMap id -> vertex
        self.graph = None            # our Graph
        self.reversed_graph = None   # graph.reversed()
        self.uet = None              # the vertex of the UET junction
        self.to_uet = None           # to_uet[vertex]: road metres to UET, or infinity (reverse Dijkstra)
        self.can_reach_uet = None    # can_reach_uet[vertex]: True or False (BFS)
        self.grid = None             # our GridIndex with every passenger, for variant D


class Match:
    """One suitable passenger for a driver. All distances are whole metres."""

    def __init__(self, student, pickup_metres, to_uet_metres, detour_metres):
        self.student = student                 # a Traveller
        self.pickup_metres = pickup_metres   # dist(driver, passenger)
        self.to_uet_metres = to_uet_metres   # dist(passenger, UET)
        self.detour_metres = detour_metres
