from typing import Literal
import re

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from Map.app.core.config import Settings, get_settings
from Map.app.core.errors import SearchError
from Map.app.schemas.search import OSMCategory, validate_search_filters


RiskBandValue = Literal["LOW", "CAUTION", "HIGH", "EXTREME"]
ALLOWED_HEAT_SAFETY_CATEGORIES = {
    ("amenity", "drinking_water"),
    ("drinking_water", "yes"),
    ("amenity", "shelter"),
    ("amenity", "toilets"),
    ("amenity", "library"),
    ("amenity", "community_centre"),
    ("amenity", "clinic"),
    ("amenity", "hospital"),
    ("amenity", "pharmacy"),
    ("healthcare", "clinic"),
    ("healthcare", "hospital"),
    ("leisure", "park"),
    ("highway", "rest_area"),
}


class HeatSafetySearchPlan(BaseModel):
    """The only fields the LLM is allowed to choose for heat-safety search."""

    model_config = ConfigDict(extra="forbid", strict=True)

    recommendation: str = Field(min_length=8, max_length=160)
    query: str = Field(min_length=1, max_length=500)
    categories: list[OSMCategory] = Field(min_length=1, max_length=5)
    radius: int = Field(ge=100, le=10_000)
    max_result_count: int = Field(alias="maxResultCount", ge=1, le=20)

    @field_validator("recommendation")
    @classmethod
    def validate_short_recommendation(cls, value: str) -> str:
        cleaned = " ".join(value.split()).strip()
        if len(cleaned.split()) > 22 or re.search(r"[.!?]\s+\S", cleaned):
            raise ValueError("Recommendation must be a single short sentence.")
        if re.search(r"\d", cleaned) or re.search(
            r"\b(ml|millilit(?:er|re)s?|lit(?:er|re)s?|minutes?|mins?|hours?|work/rest)\b",
            cleaned,
            flags=re.IGNORECASE,
        ):
            raise ValueError("Recommendation must not prescribe quantities or schedules.")
        return cleaned

    @field_validator("query")
    @classmethod
    def require_nonempty_query(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Query must not be blank.")
        return cleaned


class HeatSafetyPlan(BaseModel):
    """Client-visible plan shape retained for API compatibility.

    Recommendation is concise model-generated text, validated against a
    risk-specific action intent and quantity/schedule restrictions. A fixed
    backend recommendation is used whenever the output does not pass checks.
    """

    model_config = ConfigDict(extra="forbid", strict=True)

    recommendation: str = Field(min_length=1, max_length=180)
    query: str = Field(min_length=1, max_length=500)
    explanation: str = Field(default="", max_length=180)
    categories: list[OSMCategory] = Field(min_length=1, max_length=5)
    radius: int = Field(ge=100, le=10_000)
    max_result_count: int = Field(alias="maxResultCount", ge=1, le=20)
    planning_mode: Literal["llm", "rules"] | None = Field(default=None, alias="planningMode")
    plan_token: str | None = Field(default=None, alias="planToken", max_length=4096)

    @field_validator("recommendation", "query")
    @classmethod
    def require_nonempty_text(cls, value: str) -> str:
        cleaned = " ".join(value.split()).strip()
        if not cleaned:
            raise ValueError("Text must not be blank.")
        return cleaned

    @field_validator("explanation")
    @classmethod
    def normalize_explanation(cls, value: str) -> str:
        return " ".join(value.split()).strip()

    @field_validator("recommendation")
    @classmethod
    def keep_recommendation_concise(cls, value: str) -> str:
        cleaned = " ".join(value.split()).strip()
        if len(cleaned.split()) > 22 or re.search(r"[.!?]\s+\S", cleaned):
            raise ValueError("Recommendation must be a single short sentence.")
        if re.search(r"\d|\b(ml|millilit(?:er|re)s?|lit(?:er|re)s?|minutes?|mins?|hours?|work/rest)\b", cleaned, re.IGNORECASE):
            raise ValueError("Recommendation must not prescribe quantities or schedules.")
        return cleaned


def default_heat_recommendation(risk_band: str | None) -> str:
    """Safe one-line fallback when the optional LLM is unavailable or unsuitable."""
    return {
        "LOW": "Keep water nearby and use shade during your usual breaks.",
        "CAUTION": "Keep water close and choose a shaded or cool place for your next break.",
        "HIGH": "Take a break in a cool, shaded place and let your supervisor know.",
        "EXTREME": "Pause strenuous activity, move to a cool place now, and alert your supervisor.",
    }.get(risk_band or "", "Keep water nearby, use shade, and follow your workplace heat-safety plan.")


def _recommendation_matches_risk(value: str, risk_band: str | None) -> bool:
    text = value.casefold()
    if risk_band == "LOW":
        return any(word in text for word in ("water", "hydration")) and any(word in text for word in ("shade", "break", "cool"))
    if risk_band == "CAUTION":
        return any(word in text for word in ("water", "hydration")) and any(word in text for word in ("shade", "break", "cool"))
    if risk_band == "HIGH":
        return any(word in text for word in ("break", "rest", "pause")) and any(word in text for word in ("shade", "cool"))
    if risk_band == "EXTREME":
        return any(word in text for word in ("pause", "stop", "stop work")) and any(word in text for word in ("cool", "shade"))
    return True


def validate_heat_safety_plan(
    plan: object,
    settings: Settings | None = None,
    *,
    risk_band: str | None = None,
) -> dict[str, object]:
    settings = settings or get_settings()
    try:
        parsed = plan if isinstance(plan, HeatSafetyPlan) else HeatSafetyPlan.model_validate(plan)
    except ValidationError as error:
        raise SearchError("The heat-safety planner returned an invalid plan.") from error

    filters = validate_search_filters(
        {
            "categories": [category.model_dump() for category in parsed.categories],
            "radius": parsed.radius,
            "maxResultCount": parsed.max_result_count,
        },
        settings,
    )
    if any(
        (category["key"], category["value"]) not in ALLOWED_HEAT_SAFETY_CATEGORIES
        for category in filters["categories"]
    ):
        raise SearchError("The heat-safety planner returned an unsupported place category.")

    recommendation = parsed.recommendation
    if not _recommendation_matches_risk(recommendation, risk_band):
        recommendation = default_heat_recommendation(risk_band)
    return {
        "recommendation": recommendation,
        "query": parsed.query,
        "explanation": "",
        **filters,
        "planningMode": parsed.planning_mode or "rules",
        "planToken": parsed.plan_token,
    }
