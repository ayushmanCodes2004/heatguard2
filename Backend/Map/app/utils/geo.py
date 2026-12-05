import math
from typing import Mapping


EARTH_RADIUS_METERS = 6_371_000


def haversine_distance_meters(
    origin: Mapping[str, float],
    destination: Mapping[str, float],
) -> float:
    radians = math.radians
    lat1 = radians(origin["latitude"])
    lat2 = radians(destination["latitude"])
    lat_delta = radians(destination["latitude"] - origin["latitude"])
    lon_delta = radians(destination["longitude"] - origin["longitude"])
    value = (
        math.sin(lat_delta / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin(lon_delta / 2) ** 2
    )
    return EARTH_RADIUS_METERS * 2 * math.atan2(math.sqrt(value), math.sqrt(1 - value))
