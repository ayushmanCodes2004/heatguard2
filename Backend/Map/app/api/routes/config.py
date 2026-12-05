from fastapi import APIRouter

from Map.app.core.config import get_settings


router = APIRouter()


@router.get("/config")
def public_config() -> dict[str, str]:
    return {"mapStyleUrl": get_settings().map_style_url}
