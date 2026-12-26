"""Connect offers and requests from MySQL with the matching engine in backend/matching/.

The engine works on roads only: distances, R, L and the ranking. The rules of the application are
separate and come first: open status, a departure at about the same time, and a free seat.
"""
import copy
import time
from datetime import timedelta

from backend import config
from backend.algorithms.merge_sort import merge_sort
from backend.matching import variants
from backend.matching.grid import GridIndex
from backend.models import Traveller
from backend.services import checks, map_service

VARIANTS = [
    ("D", "D: grid shortlist and early stop", variants.match_d),
    ("C2", "C2: detour pruning", variants.match_c2),
    ("C1", "C1: stop at the radius", variants.match_c1),
    ("C0", "C0: straight-line filter", variants.match_c0),
    ("B", "B: reverse Dijkstra", variants.match_b),
    ("A", "A: brute force (slow)", variants.match_a),
]


class OfferMatch:
    """An offer that suits one request."""

    def __init__(self, offer, match):
        self.offer = offer
        self.pickup_metres = match.pickup_metres
        self.to_uet_metres = match.to_uet_metres
        self.detour_metres = match.detour_metres


def times_fit(first, second):
    """Both leave at most TIME_WINDOW_MINUTES apart. This is a rule of the application, not of the engine."""
    return abs(first - second) <= timedelta(minutes=config.TIME_WINDOW_MINUTES)


def driver_of(offer):
    return Traveller(map_service.get().vertex(offer["start_junction_id"]), row=offer)


def passengers_of(requests):
    """Travellers for the requests whose pickup junction is on this map."""
    found = []
    for request in requests:
        vertex = map_service.get().vertex(request["pickup_junction_id"])
        if vertex is not None:
            found.append(Traveller(vertex, checks.registration_of(request["email"]), request))
    return found


def run_variant(name, offer, requests):
    """Run one variant for one offer. Returns (matches, visited junctions, milliseconds)."""
    service = map_service.get()
    driver = driver_of(offer)
    if driver.vertex is None or not service.can_reach_uet(driver.vertex):
        return [], 0, 0
    passengers = passengers_of(requests)
    road_map = service.road_map
    if name == "D":
        road_map = copy.copy(road_map)      # the same graph, but a grid of its own for this search
        road_map.grid = GridIndex()
        for passenger in passengers:
            road_map.grid.add(passenger, *service.position(passenger.vertex))
    function = next(function for variant, _, function in VARIANTS if variant == name)
    start = time.perf_counter()
    matches, visited = function(road_map, driver, passengers, offer["radius_m"], offer["detour_m"])
    return matches, visited, (time.perf_counter() - start) * 1000


def passengers_for_offer(offer, requests, variant="D"):
    """The ranked matches of an offer among requests with a fitting time."""
    if offer["seats_available"] < 1:
        return []
    fitting = [request for request in requests if times_fit(offer["departure_at"], request["departure_at"])]
    return run_variant(variant, offer, fitting)[0]


def match_pair(offer, request):
    """The Match of one offer with one request, or None. Used again just before a booking is saved."""
    if offer["seats_available"] < 1 or not times_fit(offer["departure_at"], request["departure_at"]):
        return None
    matches = run_variant("C2", offer, [request])[0]
    return matches[0] if matches else None


def offer_order(found):
    """The ranking of the project, turned around: the smallest detour, then the nearest driver."""
    return found.detour_metres, found.pickup_metres, found.offer["id"]


def offers_for_request(request, offers):
    """Every offer that suits this request, the best first. Each offer has its own R and L."""
    found = []
    for offer in offers:
        match = match_pair(offer, request)
        if match is not None:
            found.append(OfferMatch(offer, match))
    return merge_sort(found, offer_order)
