from typing import Any

from Map.app.core.config import Settings, get_settings
from Map.app.core.errors import SearchError
from Map.app.core.profiles import validate_worker_profile
from Map.app.llm.heat_safety_planner import plan_heat_safety
from Map.app.schemas.heat_safety import validate_heat_safety_plan
from Map.app.services.overpass import nearby_search
from Map.app.services.plan_tokens import create_plan_token, verify_plan_token
from Map.app.utils.coordinates import parse_coordinates


def create_heat_safety_plan(
    payload: Any,
    settings: Settings | None = None,
) -> dict[str, object]:
    settings = settings or get_settings()
    if not isinstance(payload, dict):
        raise SearchError("Request body must be a JSON object.", 400)
    risk_band = payload.get("risk_band")
    worker_profile = payload.get("worker_profile")
    plan = plan_heat_safety(
        risk_band,
        worker_profile,
        settings=settings,
    )
    token = create_plan_token(plan, risk_band, worker_profile, settings)
    if token:
        plan["planToken"] = token
    return plan


def search_heat_safety_places(
    payload: Any,
    settings: Settings | None = None,
) -> dict[str, object]:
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
            f"Search query is required and must be at most "
            f"{settings.search_max_query_length} characters.",
            400,
        )
    center = parse_coordinates(payload.get("latitude"), payload.get("longitude"))
    profile_key = payload.get("worker_profile")
    profile = validate_worker_profile(profile_key)
    risk_band = payload.get("risk_band")
    if risk_band not in ("LOW", "CAUTION", "HIGH", "EXTREME"):
        raise SearchError("Choose a valid HeatGuard risk band.", 400)

    submitted_plan = validate_heat_safety_plan(
        payload.get("plan"),
        settings,
        risk_band=risk_band,
    )
    token_is_valid = verify_plan_token(
        submitted_plan.get("planToken"),
        submitted_plan,
        risk_band,
        profile_key,
        settings,
    )
    if query.strip() != submitted_plan["query"] or not token_is_valid:
        plan = plan_heat_safety(
            risk_band,
            profile_key,
            requested_query=query.strip(),
            settings=settings,
        )
        token = create_plan_token(plan, risk_band, profile_key, settings)
        if token:
            plan["planToken"] = token
    else:
        plan = submitted_plan

    filters = {
        "categories": plan["categories"],
        "radius": plan["radius"],
        "maxResultCount": plan["maxResultCount"],
    }
    # If the first radius has no tagged OSM candidates, broaden the search in
    # bounded steps. The client plan/token remains unchanged; only the server's
    # execution radius expands. This reduces repeated empty searches without
    # creating an unbounded request loop against public Overpass infrastructure.
    search_radius = int(filters["radius"])
    search_attempts = 1
    places = nearby_search(center, filters, settings)
    while (
        not places
        and search_attempts < 4
        and search_radius < settings.search_max_radius_meters
    ):
        next_radius = min(
            settings.search_max_radius_meters,
            max(search_radius + 500, search_radius * 2),
        )
        if next_radius <= search_radius:
            break
        search_radius = next_radius
        search_attempts += 1
        expanded_filters = {**filters, "radius": search_radius}
        places = nearby_search(center, expanded_filters, settings)

    return {
        "query": query.strip(),
        "location": f'{center["latitude"]}, {center["longitude"]}',
        "searchCenter": center,
        "workerProfile": profile["label"],
        "filters": filters,
        "searchRadiusMeters": search_radius,
        "searchAttempts": search_attempts,
        "planningMode": plan.get("planningMode", "rules"),
        "places": places,
    }
