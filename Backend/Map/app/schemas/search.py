from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from Map.app.core.config import Settings, get_settings
from Map.app.core.errors import SearchError


OSMTagKey = Literal[
    "amenity",
    "craft",
    "drinking_water",
    "highway",
    "healthcare",
    "historic",
    "leisure",
    "natural",
    "office",
    "public_transport",
    "shop",
    "sport",
    "tourism",
]


class OSMCategory(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    key: OSMTagKey = Field(description="An OpenStreetMap tag key.")
    value: str = Field(
        pattern=r"^[a-z0-9][a-z0-9:_-]*$",
        description="A common OpenStreetMap tag value relevant to the request.",
    )


class SearchPlan(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    categories: list[OSMCategory] = Field(min_length=1, max_length=5)
    radius: int = Field(ge=100, le=10_000, description="Search radius in meters.")
    max_result_count: int = Field(
        alias="maxResultCount",
        ge=1,
        le=20,
        description="Maximum nearby places to return.",
    )


def validate_search_filters(
    filters: object,
    settings: Settings | None = None,
) -> dict[str, object]:
    settings = settings or get_settings()
    try:
        plan = filters if isinstance(filters, SearchPlan) else SearchPlan.model_validate(filters)
    except ValidationError as error:
        fields = {
            str(item["loc"][0])
            for item in error.errors()
            if item["loc"]
        }
        if "categories" in fields:
            message = "Groq returned invalid OpenStreetMap categories."
        elif "radius" in fields:
            message = (
                "Groq returned an invalid search radius "
                f"({settings.search_min_radius_meters}–"
                f"{settings.search_max_radius_meters} meters)."
            )
        elif "maxResultCount" in fields or "max_result_count" in fields:
            message = "Groq returned an invalid result count."
        else:
            message = "Groq returned invalid search filters."
        raise SearchError(message) from error

    if not settings.search_min_radius_meters <= plan.radius <= settings.search_max_radius_meters:
        raise SearchError(
            "Groq returned an invalid search radius "
            f"({settings.search_min_radius_meters}–"
            f"{settings.search_max_radius_meters} meters)."
        )
    if plan.max_result_count > settings.search_max_result_count:
        raise SearchError("Groq returned an invalid result count.")
    if len(plan.categories) > settings.search_max_categories:
        raise SearchError("Groq returned invalid OpenStreetMap categories.")

    categories = []
    seen = set()
    for category in plan.categories:
        pair = (category.key, category.value)
        if pair not in seen:
            seen.add(pair)
            categories.append({"key": pair[0], "value": pair[1]})

    return {
        "categories": categories,
        "radius": plan.radius,
        "maxResultCount": plan.max_result_count,
    }
