import hashlib
import logging
from typing import Mapping
from urllib.parse import urlencode

from Map.app.core.config import Settings, get_settings
from common.ttl_cache import TTLCache
from Map.app.core.errors import SearchError
from Map.app.schemas.search import validate_search_filters
from Map.app.services.http import request_json
from Map.app.utils.coordinates import parse_coordinates
from Map.app.utils.geo import haversine_distance_meters


logger = logging.getLogger(__name__)
_overpass_cache = TTLCache()


UNNAMED_PLACE_LABELS = {
    "amenity=drinking_water": "Drinking water point",
    "drinking_water=yes": "Drinking water available",
    "amenity=toilets": "Public toilet",
    "amenity=shelter": "Rest shelter",
    "amenity=library": "Library",
    "amenity=community_centre": "Community centre",
    "amenity=clinic": "Clinic",
    "amenity=hospital": "Hospital",
    "amenity=pharmacy": "Pharmacy",
    "leisure=park": "Park",
    "highway=rest_area": "Roadside rest area",
}


def build_overpass_query(
    center: Mapping[str, float],
    filters: object,
    settings: Settings | None = None,
) -> str:
    settings = settings or get_settings()
    coordinates = parse_coordinates(center.get("latitude"), center.get("longitude"))
    validated = validate_search_filters(filters, settings)
    searches = []
    for category in validated["categories"]:
        key = category["key"]
        value = category["value"]
        for element_type in ("node", "way", "relation"):
            searches.append(
                f'{element_type}["{key}"="{value}"]'
                f'(around:{validated["radius"]},{coordinates["latitude"]},'
                f'{coordinates["longitude"]});'
            )
    return (
        f"[out:json][timeout:{settings.overpass_query_timeout_seconds}];"
        f"({''.join(searches)});out center tags;"
    )


def place_display_name(tags: Mapping[str, str], categories: list[dict[str, str]]) -> str:
    known_name = tags.get("name") or tags.get("brand") or tags.get("operator")
    if known_name:
        return known_name
    for category in categories:
        if tags.get(category["key"]) == category["value"]:
            category_key = f'{category["key"]}={category["value"]}'
            return UNNAMED_PLACE_LABELS.get(
                category_key,
                category["value"].replace("_", " "),
            )
    return "Nearby place"


def format_address(tags: Mapping[str, str], coordinates: Mapping[str, float]) -> str:
    full_address = tags.get("addr:full")
    if full_address:
        return full_address
    street_address = " ".join(
        part
        for part in (tags.get("addr:housenumber"), tags.get("addr:street"))
        if part
    )
    parts = [
        street_address,
        tags.get("addr:suburb"),
        tags.get("addr:city"),
        tags.get("addr:postcode"),
    ]
    address = ", ".join(part for part in parts if part)
    if address:
        return address
    return f'Near {coordinates["latitude"]:.5f}, {coordinates["longitude"]:.5f}'


def nearby_search(
    center: Mapping[str, float],
    filters: object,
    settings: Settings | None = None,
) -> list[dict[str, object]]:
    settings = settings or get_settings()
    coordinates = parse_coordinates(center.get("latitude"), center.get("longitude"))
    validated = validate_search_filters(filters, settings)
    query = build_overpass_query(coordinates, validated, settings)
    cache_key = hashlib.sha256(query.encode("utf-8")).hexdigest()
    cached = _overpass_cache.get(cache_key)
    if cached is not None:
        return cached
    try:
        payload = request_json(
            settings.overpass_url,
            method="POST",
            headers={
                "Accept": "application/json",
                "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                "User-Agent": settings.overpass_user_agent,
            },
            body=urlencode({"data": query}).encode("utf-8"),
            timeout=settings.overpass_timeout_seconds,
        )
    except SearchError as error:
        logger.warning("Overpass request failed (%s).", type(error).__name__)
        message = (
            "OpenStreetMap rejected the search request (HTTP 406). Please retry shortly."
            if "HTTP 406" in str(error)
            else "OpenStreetMap nearby search failed. The public search service may be busy; try again shortly."
        )
        raise SearchError(message, 502) from error

    if not isinstance(payload, dict):
        raise SearchError("OpenStreetMap returned an invalid nearby-search response.", 502)
    if payload.get("remark"):
        logger.warning("Overpass API returned an upstream remark.")
        raise SearchError("OpenStreetMap nearby search is busy. Please try again shortly.", 503)

    places = []
    seen_ids = set()
    for element in payload.get("elements", []):
        if not isinstance(element, dict):
            continue
        tags = element.get("tags") or {}
        center_tags = element.get("center")
        try:
            place_coordinates = (
                parse_coordinates(center_tags.get("lat"), center_tags.get("lon"))
                if center_tags
                else parse_coordinates(element.get("lat"), element.get("lon"))
            )
        except SearchError:
            continue

        element_type = element.get("type")
        element_id = element.get("id")
        if (
            element_type not in ("node", "way", "relation")
            or isinstance(element_id, bool)
            or not isinstance(element_id, int)
        ):
            continue
        place_id = f"{element_type}/{element_id}"
        if place_id in seen_ids:
            continue
        seen_ids.add(place_id)
        matched_categories = [
            f'{category["key"]}={category["value"]}'
            for category in validated["categories"]
            if tags.get(category["key"]) == category["value"]
        ]
        exact_distance = haversine_distance_meters(coordinates, place_coordinates)
        places.append(
            {
                "id": place_id,
                "osmType": element_type,
                "osmId": element_id,
                "name": place_display_name(tags, validated["categories"]),
                "address": format_address(tags, place_coordinates),
                "categories": matched_categories,
                "latitude": place_coordinates["latitude"],
                "longitude": place_coordinates["longitude"],
                "distanceMeters": round(exact_distance),
                "_distanceRank": exact_distance,
                "osmUrl": f"https://www.openstreetmap.org/{element_type}/{element_id}",
            }
        )

    places.sort(key=lambda place: place["_distanceRank"])
    results = places[: validated["maxResultCount"]]
    for place in results:
        del place["_distanceRank"]
    _overpass_cache.set(
        cache_key,
        results,
        ttl_seconds=settings.overpass_cache_ttl_seconds,
        max_entries=settings.overpass_cache_max_entries,
    )
    return results


def clear_overpass_cache() -> None:
    """Clear cached successful search results (primarily useful for tests)."""
    _overpass_cache.clear()
