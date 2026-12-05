import math
from dataclasses import dataclass

from common.ttl_cache import TTLCache

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"
_weather_cache = TTLCache()


@dataclass(frozen=True)
class WeatherReading:
    temp_c: float
    rh_percent: float
    wind_m_s: float
    solar_w_m2: float
    pressure_hpa: float
    time: str
    lat: float
    lon: float
    source: str = "open-meteo"


def _finite_number(value: object, field: str) -> float:
    if isinstance(value, bool):
        raise ValueError(f"Open-Meteo returned an invalid {field} value.")
    try:
        number = float(value)
    except (TypeError, ValueError) as error:
        raise ValueError(f"Open-Meteo returned an invalid {field} value.") from error
    if not math.isfinite(number):
        raise ValueError(f"Open-Meteo returned a non-finite {field} value.")
    return number


def get_hourly_weather(lat: float, lon: float) -> WeatherReading:
    """Fetch current-hour Open-Meteo inputs, using a short in-process cache."""
    try:
        import requests
    except ImportError as error:
        raise RuntimeError("requests package is not installed.") from error

    from Map.app.core.config import get_settings

    settings = get_settings()
    cache_key = (round(float(lat), 3), round(float(lon), 3))
    cached = _weather_cache.get(cache_key)
    if cached is not None:
        return cached

    params = {
        "latitude": lat,
        "longitude": lon,
        "current": (
            "temperature_2m,relative_humidity_2m,wind_speed_10m,"
            "shortwave_radiation,surface_pressure"
        ),
        "wind_speed_unit": "ms",
        "timezone": "UTC",
    }

    try:
        response = requests.get(OPEN_METEO_URL, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        current = data.get("current") if isinstance(data, dict) else None
        if not isinstance(current, dict):
            raise ValueError("Open-Meteo response does not contain current weather.")
        required = (
            "temperature_2m",
            "relative_humidity_2m",
            "wind_speed_10m",
            "shortwave_radiation",
            "surface_pressure",
            "time",
        )
        missing = [field for field in required if current.get(field) is None]
        if missing:
            raise ValueError(
                "Open-Meteo response is missing required fields: " + ", ".join(missing)
            )

        observation_time = current["time"]
        if not isinstance(observation_time, str) or not observation_time.strip():
            raise ValueError("Open-Meteo returned an invalid observation time.")
        reading = WeatherReading(
            temp_c=_finite_number(current["temperature_2m"], "temperature"),
            rh_percent=_finite_number(current["relative_humidity_2m"], "humidity"),
            wind_m_s=_finite_number(current["wind_speed_10m"], "wind speed"),
            solar_w_m2=_finite_number(current["shortwave_radiation"], "solar radiation"),
            pressure_hpa=_finite_number(current["surface_pressure"], "surface pressure"),
            time=observation_time.strip(),
            lat=float(lat),
            lon=float(lon),
        )
        if not 0 <= reading.rh_percent <= 100:
            raise ValueError("Open-Meteo returned humidity outside 0–100 percent.")
        if reading.wind_m_s < 0 or reading.solar_w_m2 < 0 or reading.pressure_hpa <= 0:
            raise ValueError("Open-Meteo returned physically invalid weather values.")

        _weather_cache.set(
            cache_key,
            reading,
            ttl_seconds=settings.weather_cache_ttl_seconds,
            max_entries=settings.weather_cache_max_entries,
        )
        return reading
    except ValueError as error:
        raise RuntimeError(str(error)) from error
    except Exception as error:
        raise RuntimeError("Open-Meteo fetch failed.") from error


def clear_weather_cache() -> None:
    """Clear cached provider readings (primarily useful for tests)."""
    _weather_cache.clear()
