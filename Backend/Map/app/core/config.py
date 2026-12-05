from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "HeatGuard Nearby Search"
    host: str = "127.0.0.1"
    heatguard_cors_origins: str | None = None
    port: int = Field(default=3000, ge=1, le=65535)
    max_request_bytes: int = Field(default=16_384, gt=0)

    groq_api_key: SecretStr | None = None
    groq_model: str = "openai/gpt-oss-120b"
    groq_temperature: float = Field(default=0, ge=0, le=2)
    groq_timeout_seconds: float = Field(default=30, gt=0)
    groq_max_retries: int = Field(default=2, ge=0)
    plan_signing_secret: SecretStr | None = None
    plan_token_ttl_seconds: int = Field(default=900, ge=60, le=86_400)
    supabase_url: str | None = None
    supabase_anon_key: SecretStr | None = None
    supabase_service_role_key: SecretStr | None = None
    telegram_bot_token: SecretStr | None = None
    telegram_bot_username: str | None = None
    telegram_webhook_secret: SecretStr | None = None

    weather_cache_ttl_seconds: int = Field(default=600, ge=0, le=3600)
    weather_cache_max_entries: int = Field(default=128, ge=0, le=2048)
    overpass_cache_ttl_seconds: int = Field(default=180, ge=0, le=3600)
    overpass_cache_max_entries: int = Field(default=256, ge=0, le=4096)

    search_max_query_length: int = Field(default=500, gt=0)
    search_default_result_count: int = Field(default=10, ge=1, le=20)
    search_min_radius_meters: int = Field(default=100, ge=100, le=10_000)
    search_max_radius_meters: int = Field(default=10_000, ge=100, le=10_000)
    search_max_result_count: int = Field(default=20, ge=1, le=20)
    search_max_categories: int = Field(default=5, ge=1, le=5)

    overpass_url: str = "https://overpass-api.de/api/interpreter"
    overpass_timeout_seconds: float = Field(default=45, gt=0)
    overpass_query_timeout_seconds: int = Field(default=25, gt=0)
    overpass_user_agent: str = "HeatGuardNearbySearch/1.1 (local app)"

    nominatim_lookup_url: str = "https://nominatim.openstreetmap.org/lookup"
    nominatim_timeout_seconds: float = Field(default=20, gt=0)
    nominatim_request_interval_seconds: float = Field(default=1.1, ge=0)
    nominatim_cache_size: int = Field(default=500, ge=0)
    nominatim_user_agent: str = "HeatGuardNearbySearch/1.1 (local app)"

    map_style_url: str = "https://tiles.openfreemap.org/styles/liberty"


    @field_validator("plan_signing_secret")
    @classmethod
    def validate_plan_signing_secret(cls, value: SecretStr | None) -> SecretStr | None:
        if value is not None and len(value.get_secret_value().strip()) < 32:
            raise ValueError("HEATGUARD_PLAN_SIGNING_SECRET must contain at least 32 non-padding characters.")
        return value

    @field_validator("map_style_url")
    @classmethod
    def validate_public_map_style_url(cls, value: str) -> str:
        parsed = urlsplit(value)
        if (
            parsed.scheme != "https"
            or not parsed.netloc
            or parsed.username
            or parsed.password
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError("MAP_STYLE_URL must be HTTPS and must not contain credentials or query parameters.")
        return value

    @model_validator(mode="after")
    def validate_search_radius_bounds(self) -> "Settings":
        if self.search_min_radius_meters > self.search_max_radius_meters:
            raise ValueError("SEARCH_MIN_RADIUS_METERS cannot exceed SEARCH_MAX_RADIUS_METERS.")
        if self.search_default_result_count > self.search_max_result_count:
            raise ValueError(
                "SEARCH_DEFAULT_RESULT_COUNT cannot exceed SEARCH_MAX_RESULT_COUNT."
            )
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
