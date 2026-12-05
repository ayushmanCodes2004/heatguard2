import logging
from typing import Mapping

from Map.app.core.config import Settings, get_settings
from Map.app.core.profiles import WorkerProfile
from Map.app.llm.fallback import infer_generic_categories
from Map.app.llm.groq import create_chat_model
from Map.app.llm.prompts import build_system_prompt
from Map.app.schemas.search import SearchPlan, validate_search_filters

logger = logging.getLogger(__name__)


def plan_search(
    query: str,
    coordinates: Mapping[str, float],
    profile: WorkerProfile,
    settings: Settings | None = None,
) -> dict[str, object]:
    """Plan OSM filters with LangChain, falling back to deterministic rules.

    Coordinates are deliberately never added to the LLM prompt.
    """
    del coordinates  # Location belongs exclusively to the map-data provider.
    settings = settings or get_settings()
    try:
        from langchain_core.prompts import ChatPromptTemplate

        model = create_chat_model(settings)
        prompt = ChatPromptTemplate.from_messages(
            [
                ("system", build_system_prompt(profile, settings)),
                ("human", "Search request: {query}"),
            ]
        )
        structured_model = model.with_structured_output(
            SearchPlan,
            method="function_calling",
        )
        planner_chain = prompt | structured_model
        result = planner_chain.invoke({"query": query})
        if isinstance(result, SearchPlan):
            return validate_search_filters(result, settings)
        return validate_search_filters(result, settings)
    except Exception as error:
        logger.warning(
            "Generic search LLM planning unavailable; using deterministic rules (%s).",
            type(error).__name__,
        )
        fallback = {
            "categories": infer_generic_categories(query, profile)[:settings.search_max_categories],
            "radius": max(
                settings.search_min_radius_meters,
                min(1500, settings.search_max_radius_meters),
            ),
            "maxResultCount": min(
                settings.search_default_result_count,
                settings.search_max_result_count,
            ),
        }
        return validate_search_filters(fallback, settings)
