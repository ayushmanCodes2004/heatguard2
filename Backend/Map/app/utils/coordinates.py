import math
import re
from typing import Any

from Map.app.core.errors import SearchError


def parse_coordinate(value: Any, label: str, minimum: float, maximum: float) -> float:
    if isinstance(value, bool):
        text = ""
    elif isinstance(value, (int, float)):
        text = str(value)
    elif isinstance(value, str):
        text = value.strip()
    else:
        text = ""

    if not re.fullmatch(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)", text):
        raise SearchError(
            f"{label} must be a decimal number between {minimum} and {maximum}.",
            400,
        )
    coordinate = float(text)
    if not math.isfinite(coordinate) or coordinate < minimum or coordinate > maximum:
        raise SearchError(
            f"{label} must be a decimal number between {minimum} and {maximum}.",
            400,
        )
    return coordinate


def parse_coordinates(latitude: Any, longitude: Any) -> dict[str, float]:
    return {
        "latitude": parse_coordinate(latitude, "Latitude", -90, 90),
        "longitude": parse_coordinate(longitude, "Longitude", -180, 180),
    }


def parse_nominatim_coordinates(place: object) -> dict[str, float]:
    if not isinstance(place, dict):
        raise SearchError("Nominatim returned invalid place coordinates.", 502)
    try:
        latitude = float(place["lat"])
        longitude = float(place["lon"])
    except (KeyError, TypeError, ValueError) as error:
        raise SearchError("Nominatim returned invalid place coordinates.", 502) from error
    if (
        not math.isfinite(latitude)
        or not -90 <= latitude <= 90
        or not math.isfinite(longitude)
        or not -180 <= longitude <= 180
    ):
        raise SearchError("Nominatim returned invalid place coordinates.", 502)
    return {"latitude": latitude, "longitude": longitude}
