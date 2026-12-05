from typing import Any

from fastapi import APIRouter, Depends

from Map.app.api.dependencies import read_json_body
from Map.app.services.search import search_nearby


router = APIRouter()


@router.post("/search")
def search_route(payload: Any = Depends(read_json_body)) -> dict[str, object]:
    return search_nearby(payload)
