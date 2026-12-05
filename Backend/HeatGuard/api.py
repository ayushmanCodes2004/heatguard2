import logging
import os
import secrets
from typing import Literal
from uuid import UUID

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field, StrictBool

from HeatGuard.heatstrain.iso7243 import RiskBand, Workload, classify_risk
from HeatGuard.heatstrain.rest_cycle import build_rest_plan
from HeatGuard.heatstrain.wbgt import estimate_wbgt
from HeatGuard.heatstrain.weather import get_hourly_weather
from Map.app.core.config import get_settings
from common.request_limit import RequestBodyLimitMiddleware
from Map.app.schemas.heat_safety import HeatSafetyPlan
from HeatGuard.telegram import (
    authenticate_supabase_user,
    create_telegram_link,
    get_telegram_status,
    process_telegram_update,
    send_heat_alert,
    unlink_telegram,
)


logger = logging.getLogger("heatguard.api")

_DEFAULT_CORS_ORIGINS = (
    "http://localhost:3000",
    "http://localhost:5173",
    "http://127.0.0.1:3000",
    "http://127.0.0.1:5173",
)
_cors_origins_setting = os.getenv("HEATGUARD_CORS_ORIGINS") or get_settings().heatguard_cors_origins
_cors_origins = [
    origin.strip()
    for origin in (
        _cors_origins_setting.split(",")
        if _cors_origins_setting
        else _DEFAULT_CORS_ORIGINS
    )
    if origin.strip()
]
if not _cors_origins or "*" in _cors_origins:
    raise RuntimeError("HEATGUARD_CORS_ORIGINS must contain explicit origins, not '*'.")

app = FastAPI(title="HeatGuard API", version="1.1.0")
app.add_middleware(
    RequestBodyLimitMiddleware,
    max_body_bytes=get_settings().max_request_bytes,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)


class HealthResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["ok"]
    service: Literal["HeatGuard API"]


class AssessmentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    latitude: float = Field(ge=-90, le=90, allow_inf_nan=False)
    longitude: float = Field(ge=-180, le=180, allow_inf_nan=False)
    workload: Workload
    acclimatized: StrictBool
    in_shade: StrictBool


class HeatSafetyPlanRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    risk_band: RiskBand
    worker_profile: Literal["gig_worker", "traffic_police", "construction_worker"]


class HeatSafetySearchRequest(HeatSafetyPlanRequest):
    latitude: float = Field(ge=-90, le=90, allow_inf_nan=False)
    longitude: float = Field(ge=-180, le=180, allow_inf_nan=False)
    query: str = Field(min_length=1, max_length=500)
    plan: HeatSafetyPlan


class TelegramAlertRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: UUID
    risk_band: Literal["HIGH", "EXTREME"]
    wbgt: float = Field(ge=0, le=100, allow_inf_nan=False)
    latitude: float = Field(ge=-90, le=90, allow_inf_nan=False)
    longitude: float = Field(ge=-180, le=180, allow_inf_nan=False)


class LocationResponse(BaseModel):
    latitude: float
    longitude: float


class WeatherResponse(BaseModel):
    temperature_c: float
    relative_humidity_percent: float
    wind_speed_m_s: float
    solar_radiation_w_m2: float
    pressure_hpa: float
    observation_time_utc: str


class AssessmentResponse(BaseModel):
    wbgt_sun_c: float
    wbgt_effective_c: float
    workload: Workload
    acclimatized: StrictBool
    in_shade: StrictBool
    risk_band: RiskBand
    threshold_c: float


class RecommendationResponse(BaseModel):
    work_minutes: int | None
    rest_minutes: int | None
    water_ml_per_hour: int | None
    label: Literal["Screening only"]
    note: str


class HeatRiskResponse(BaseModel):
    location: LocationResponse
    weather: WeatherResponse
    assessment: AssessmentResponse
    recommendation: RecommendationResponse
    disclaimer: str


_DISCLAIMER = ""


@app.middleware("http")
async def add_api_security_headers(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    return HealthResponse(status="ok", service="HeatGuard API")


@app.post("/api/v1/assess-heat-risk", response_model=HeatRiskResponse)
def assess_heat_risk(request: AssessmentRequest) -> HeatRiskResponse:
    try:
        weather = get_hourly_weather(request.latitude, request.longitude)
    except RuntimeError as exc:
        logger.warning("Weather provider request failed (%s).", type(exc).__name__)
        raise HTTPException(
            status_code=502,
            detail="Weather provider request failed or returned incomplete data.",
        ) from exc

    try:
        wbgt = estimate_wbgt(
            weather.temp_c,
            weather.rh_percent,
            wind_m_s=weather.wind_m_s,
            solar_w_m2=weather.solar_w_m2,
            pressure_hpa=weather.pressure_hpa,
            time=weather.time,
            lat=request.latitude,
            lon=request.longitude,
            in_shade=request.in_shade,
        )
        risk = classify_risk(
            wbgt.wbgt_effective_c,
            request.workload,
            request.acclimatized,
        )
        plan = build_rest_plan(risk)
    except ValueError as exc:
        logger.warning("Invalid weather data rejected (%s).", type(exc).__name__)
        raise HTTPException(
            status_code=502,
            detail="Weather provider returned invalid data for assessment.",
        ) from exc
    except Exception as exc:
        logger.exception("Unexpected heat-risk assessment failure.")
        raise HTTPException(
            status_code=500,
            detail="Heat-risk assessment failed.",
        ) from exc

    return HeatRiskResponse(
        location=LocationResponse(
            latitude=request.latitude,
            longitude=request.longitude,
        ),
        weather=WeatherResponse(
            temperature_c=weather.temp_c,
            relative_humidity_percent=weather.rh_percent,
            wind_speed_m_s=weather.wind_m_s,
            solar_radiation_w_m2=weather.solar_w_m2,
            pressure_hpa=weather.pressure_hpa,
            observation_time_utc=weather.time,
        ),
        assessment=AssessmentResponse(
            wbgt_sun_c=wbgt.wbgt_sun_c,
            wbgt_effective_c=wbgt.wbgt_effective_c,
            workload=request.workload,
            acclimatized=request.acclimatized,
            in_shade=request.in_shade,
            risk_band=risk.band,
            threshold_c=risk.threshold_c,
        ),
        recommendation=RecommendationResponse(
            work_minutes=plan.work_minutes,
            rest_minutes=plan.rest_minutes,
            water_ml_per_hour=plan.water_ml_per_hour,
            label="Screening only",
            note=plan.note,
        ),
        disclaimer=_DISCLAIMER,
    )


@app.get("/api/v1/map-config")
def map_config() -> dict[str, str]:
    return {"mapStyleUrl": get_settings().map_style_url}


@app.post("/api/v1/heat-safety-plan")
def heat_safety_plan(request: HeatSafetyPlanRequest) -> dict[str, object]:
    from Map.app.core.errors import SearchError
    from Map.app.services.heat_safety import create_heat_safety_plan

    try:
        return create_heat_safety_plan(request.model_dump(mode="json"))
    except SearchError as error:
        raise HTTPException(status_code=error.status_code, detail=str(error)) from error


@app.post("/api/v1/nearby-heat-safety-places")
def nearby_heat_safety_places(request: HeatSafetySearchRequest) -> dict[str, object]:
    from Map.app.core.errors import SearchError
    from Map.app.services.heat_safety import search_heat_safety_places

    try:
        return search_heat_safety_places(
            request.model_dump(mode="json", by_alias=True)
        )
    except SearchError as error:
        raise HTTPException(status_code=error.status_code, detail=str(error)) from error


@app.post("/api/v1/telegram/link")
def telegram_link(
    authorization: str | None = Header(default=None),
) -> dict[str, object]:
    user_id = authenticate_supabase_user(authorization)
    return create_telegram_link(user_id)


@app.get("/api/v1/telegram/status")
def telegram_status(
    authorization: str | None = Header(default=None),
) -> dict[str, bool]:
    user_id = authenticate_supabase_user(authorization)
    return get_telegram_status(user_id)


@app.delete("/api/v1/telegram/link")
def telegram_unlink(
    authorization: str | None = Header(default=None),
) -> dict[str, bool]:
    user_id = authenticate_supabase_user(authorization)
    return unlink_telegram(user_id)


@app.post("/api/v1/telegram/alert")
def telegram_alert(
    request: TelegramAlertRequest,
    authorization: str | None = Header(default=None),
) -> dict[str, object]:
    user_id = authenticate_supabase_user(authorization)
    return send_heat_alert(
        user_id,
        str(request.event_id),
        request.risk_band,
        request.wbgt,
        request.latitude,
        request.longitude,
    )


@app.post("/api/v1/telegram/webhook")
async def telegram_webhook(
    request: Request,
    secret_token: str | None = Header(default=None, alias="X-Telegram-Bot-Api-Secret-Token"),
) -> dict[str, bool]:
    configured_secret = get_settings().telegram_webhook_secret
    if not configured_secret:
        raise HTTPException(status_code=503, detail="Telegram webhook is not configured.")
    if not secret_token or not secrets.compare_digest(
        secret_token,
        configured_secret.get_secret_value(),
    ):
        raise HTTPException(status_code=403, detail="Invalid Telegram webhook secret.")
    try:
        update = await request.json()
    except ValueError as error:
        raise HTTPException(status_code=400, detail="Telegram update must be valid JSON.") from error
    if not isinstance(update, dict):
        raise HTTPException(status_code=400, detail="Telegram update must be a JSON object.")
    process_telegram_update(update)
    return {"ok": True}
