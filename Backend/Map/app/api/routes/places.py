from typing import Any

from fastapi import APIRouter, Depends

from Map.app.api.dependencies import read_json_body
from Map.app.services.nominatim import nominatim_lookup


router = APIRouter()


@router.post("/place-coordinates")
def place_coordinates_route(payload: Any = Depends(read_json_body)) -> dict[str, float]:
    return nominatim_lookup.resolve(payload)
