from typing import TypedDict

from Map.app.core.errors import SearchError


class WorkerProfile(TypedDict):
    label: str
    focus: str


WORKER_PROFILES = {
    "gig_worker": {
        "label": "Delivery partner / gig worker",
        "focus": (
            "Delivery and rideshare workers spend long periods moving or waiting outdoors. "
            "For broad heat-safety searches, prioritize drinking-water points "
            "(amenity=drinking_water), possible rest or shade locations "
            "(amenity=shelter, leisure=park, highway=rest_area), public toilets, and "
            "potential indoor public break places (amenity=library, "
            "amenity=community_centre) when relevant. Only include food or other "
            "services if the user asks."
        ),
    },
    "traffic_police": {
        "label": "Traffic police",
        "focus": (
            "Traffic police may stand at exposed intersections for long periods. For "
            "broad heat-safety searches, prioritize drinking-water points "
            "(amenity=drinking_water), possible nearby rest or shade "
            "(amenity=shelter, leisure=park, highway=rest_area), public toilets, and "
            "potential indoor public break places (amenity=library, "
            "amenity=community_centre) when relevant. Include pharmacies, clinics, or "
            "hospitals when requested. Do not assume a place is designated for officers "
            "or that entry is permitted."
        ),
    },
    "construction_worker": {
        "label": "Construction worker",
        "focus": (
            "Construction workers do physically demanding work around exposed sites and "
            "surfaces. For broad heat-safety searches, prioritize drinking-water points "
            "(amenity=drinking_water), possible rest or shade "
            "(amenity=shelter, leisure=park, highway=rest_area), public toilets, and "
            "potential indoor public break places (amenity=library, "
            "amenity=community_centre) when relevant. Include nearby clinics or "
            "hospitals when requested. Do not assume a listed place is on the worksite "
            "or that access is permitted."
        ),
    },
}


def validate_worker_profile(profile: object) -> WorkerProfile:
    if not isinstance(profile, str) or profile not in WORKER_PROFILES:
        raise SearchError("Choose a valid worker profile.", 400)
    return WORKER_PROFILES[profile]
