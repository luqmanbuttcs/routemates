"""Straight-line distance on the Earth. Not in the textbook: this is the standard haversine formula."""
import math

EARTH_RADIUS_METRES = 6371009    # the same value as OSMnx, which made the map


def haversine_metres(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Return the straight-line distance in metres. O(1)."""
    first = math.radians(lat1)
    second = math.radians(lat2)
    half_height = math.sin((second - first) / 2)
    half_width = math.sin(math.radians(lon2 - lon1) / 2)
    part = half_height ** 2 + math.cos(first) * math.cos(second) * half_width ** 2
    return 2 * EARTH_RADIUS_METRES * math.asin(math.sqrt(min(1.0, part)))   # rounding could pass 1
