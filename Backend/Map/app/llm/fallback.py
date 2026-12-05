"""Deterministic search planning used when the optional LLM is unavailable."""

from __future__ import annotations

from Map.app.core.config import Settings
from Map.app.core.profiles import WorkerProfile


HEAT_SAFETY_DEFAULTS = {
    "gig_worker": [
        {"key": "amenity", "value": "drinking_water"},
        {"key": "amenity", "value": "shelter"},
        {"key": "leisure", "value": "park"},
        {"key": "amenity", "value": "toilets"},
    ],
    "traffic_police": [
        {"key": "amenity", "value": "drinking_water"},
        {"key": "amenity", "value": "shelter"},
        {"key": "amenity", "value": "toilets"},
        {"key": "leisure", "value": "park"},
    ],
    "construction_worker": [
        {"key": "amenity", "value": "drinking_water"},
        {"key": "amenity", "value": "shelter"},
        {"key": "highway", "value": "rest_area"},
        {"key": "amenity", "value": "clinic"},
    ],
}


def infer_heat_safety_categories(query: str, profile_key: str) -> list[dict[str, str]]:
    text = query.casefold()
    selected: list[dict[str, str]] = []

    def add(key: str, value: str) -> None:
        item = {"key": key, "value": value}
        if item not in selected:
            selected.append(item)

    if any(word in text for word in ("water", "drink", "refill", "hydration")):
        add("amenity", "drinking_water")
        add("drinking_water", "yes")
    if any(word in text for word in ("shade", "shelter", "rest", "cool", "break")):
        add("amenity", "shelter")
        add("leisure", "park")
        add("highway", "rest_area")
    if any(word in text for word in ("toilet", "washroom", "restroom", "bathroom")):
        add("amenity", "toilets")
    if any(word in text for word in ("clinic", "hospital", "medical", "health")):
        add("amenity", "clinic")
        add("amenity", "hospital")
        add("healthcare", "clinic")
    if any(word in text for word in ("pharmacy", "medicine", "chemist")):
        add("amenity", "pharmacy")
    if any(word in text for word in ("library", "indoor", "community centre", "community center")):
        add("amenity", "library")
        add("amenity", "community_centre")

    if not selected:
        selected = list(HEAT_SAFETY_DEFAULTS.get(profile_key, HEAT_SAFETY_DEFAULTS["gig_worker"]))
    return selected[:5]


def build_heat_safety_fallback(
    *,
    requested_query: str | None,
    profile_key: str,
    settings: Settings,
    risk_band: str | None = None,
) -> dict[str, object]:
    from Map.app.schemas.heat_safety import default_heat_recommendation
    query = (requested_query or "Nearby public drinking water and rest places").strip()
    return {
        "recommendation": default_heat_recommendation(risk_band),
        "query": query,
        "categories": infer_heat_safety_categories(query, profile_key)[:settings.search_max_categories],
        "radius": max(
            settings.search_min_radius_meters,
            min(1500, settings.search_max_radius_meters),
        ),
        "maxResultCount": min(
            settings.search_default_result_count,
            settings.search_max_result_count,
        ),
    }


def infer_generic_categories(query: str, profile: WorkerProfile) -> list[dict[str, str]]:
    del profile  # Profile remains part of the interface for future tuning.
    text = query.casefold()
    categories: list[tuple[str, str]] = []
    keyword_map = (
        (("water", "drink", "refill"), "amenity", "drinking_water"),
        (("toilet", "washroom", "restroom"), "amenity", "toilets"),
        (("hospital", "clinic", "medical"), "amenity", "hospital"),
        (("pharmacy", "chemist", "medicine"), "amenity", "pharmacy"),
        (("park", "garden"), "leisure", "park"),
        (("shelter", "rest area", "shade"), "amenity", "shelter"),
        (("library",), "amenity", "library"),
        (("community centre", "community center"), "amenity", "community_centre"),
        (("cafe", "coffee"), "amenity", "cafe"),
        (("restaurant", "food", "eat"), "amenity", "restaurant"),
        (("supermarket", "grocery", "store"), "shop", "supermarket"),
        (("bus stop", "bus station"), "highway", "bus_stop"),
    )
    for keywords, key, value in keyword_map:
        if any(word in text for word in keywords):
            categories.append((key, value))
    if not categories:
        categories = [("amenity", "drinking_water"), ("leisure", "park")]
    return [{"key": key, "value": value} for key, value in categories[:5]]
