from typing import Any

from Map.app.core.config import Settings, get_settings
from Map.app.core.errors import SearchError
from Map.app.core.profiles import validate_worker_profile
from Map.app.llm.planner import plan_search
from Map.app.services.overpass import nearby_search
from Map.app.utils.coordinates import parse_coordinates


def search_nearby(payload: Any, settings: Settings | None = None) -> dict[str, object]:
    settings = settings or get_settings()
    if not isinstance(payload, dict):
        raise SearchError("Request body must be a JSON object.", 400)
    query = payload.get("query")
    if (
        not isinstance(query, str)
        or not query.strip()
        or len(query.strip()) > settings.search_max_query_length
    ):
        raise SearchError(
            "Search query is required and must be at most "
            f"{settings.search_max_query_length} characters.",
            400,
        )
    center = parse_coordinates(payload.get("latitude"), payload.get("longitude"))
    profile = validate_worker_profile(payload.get("workerProfile"))
    clean_query = query.strip()
    coordinate_label = f'{center["latitude"]}, {center["longitude"]}'
    filters = plan_search(clean_query, center, profile, settings)
    places = nearby_search(center, filters, settings)
    return {
        "query": clean_query,
        "location": coordinate_label,
        "searchCenter": center,
        "workerProfile": profile["label"],
        "filters": filters,
        "places": places,
    }
