import math
from dataclasses import dataclass
from datetime import datetime, timezone

import heatstress as hs


@dataclass
class WBGTResult:
    wbgt_sun_c: float
    wbgt_effective_c: float
    vapor_pressure_hpa: float
    in_shade: bool


def vapor_pressure_hpa(temp_c: float, rh_percent: float) -> float:
    """Water vapour pressure (hPa) via the Magnus formula."""
    return (rh_percent / 100.0) * 6.105 * math.exp(17.27 * temp_c / (237.7 + temp_c))


def estimate_wbgt(
    temp_c: float,
    rh_percent: float,
    *,
    wind_m_s: float,
    solar_w_m2: float,
    pressure_hpa: float,
    time: str,
    lat: float,
    lon: float,
    in_shade: bool = False,
) -> WBGTResult:
    """
    Estimate outdoor WBGT with the Liljegren et al. model via heatstress.

    Required weather data are air temperature (°C), relative humidity (%),
    10 m wind speed (m/s), global solar radiation (W/m²), surface pressure
    (hPa), and the UTC observation time. Latitude and longitude are used to
    calculate solar zenith. For shaded exposure, the effective value uses
    heatstress's Liljegren shade calculation; the sun value remains available
    for comparison.
    """
    required = {
        "temp_c": temp_c,
        "rh_percent": rh_percent,
        "wind_m_s": wind_m_s,
        "solar_w_m2": solar_w_m2,
        "pressure_hpa": pressure_hpa,
        "time": time,
        "lat": lat,
        "lon": lon,
    }
    missing = [name for name, value in required.items() if value is None]
    if missing:
        raise ValueError(f"Missing required WBGT input(s): {', '.join(missing)}")
    if not isinstance(time, str) or not time.strip():
        raise ValueError("time must be a non-empty UTC timestamp.")
    try:
        parsed_time = datetime.fromisoformat(time.strip().replace("Z", "+00:00"))
    except ValueError as error:
        raise ValueError("time must be a valid ISO-8601 timestamp.") from error
    # Open-Meteo was explicitly requested with timezone=UTC. Its timestamps
    # may omit an offset, so naive values are interpreted as UTC.
    if parsed_time.tzinfo is None:
        parsed_time = parsed_time.replace(tzinfo=timezone.utc)
    time = parsed_time.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")

    numeric = {
        name: value
        for name, value in required.items()
        if name != "time"
    }
    invalid = [
        name
        for name, value in numeric.items()
        if isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(float(value))
    ]
    if invalid:
        raise ValueError(f"WBGT input(s) must be finite numbers: {', '.join(invalid)}")
    if not -80 <= temp_c <= 70:
        raise ValueError("temp_c must be between -80 and 70 °C.")
    if not 0 <= rh_percent <= 100:
        raise ValueError("rh_percent must be between 0 and 100.")
    if wind_m_s < 0 or solar_w_m2 < 0 or pressure_hpa <= 0:
        raise ValueError("wind_m_s and solar_w_m2 must be non-negative; pressure_hpa must be positive.")
    if not -90 <= lat <= 90 or not -180 <= lon <= 180:
        raise ValueError("lat must be between -90 and 90 and lon between -180 and 180.")

    zenith = hs.solar_zenith(time, lat=lat, lon=lon)
    sun_result = hs.wbgt_liljegren_components(
        t=temp_c,
        rh=rh_percent,
        wind=wind_m_s,
        solar=solar_w_m2,
        zenith=zenith,
        pressure=pressure_hpa,
        wind_height=10,
    )
    effective_wbgt = sun_result.wbgt
    if in_shade:
        wind_at_2m = hs.wind_speed_at_height(wind_m_s, from_height=10, to_height=2)
        effective_wbgt = hs.wbgt_shade(
            t=temp_c,
            rh=rh_percent,
            pressure=pressure_hpa,
            wind=wind_at_2m,
            method="liljegren",
        )

    calculated = {
        "wbgt_sun_c": float(sun_result.wbgt),
        "wbgt_effective_c": float(effective_wbgt),
        "vapor_pressure_hpa": float(vapor_pressure_hpa(temp_c, rh_percent)),
    }
    if any(not math.isfinite(value) for value in calculated.values()):
        raise ValueError("WBGT calculation returned a non-finite result.")
    return WBGTResult(
        wbgt_sun_c=round(calculated["wbgt_sun_c"], 2),
        wbgt_effective_c=round(calculated["wbgt_effective_c"], 2),
        vapor_pressure_hpa=round(calculated["vapor_pressure_hpa"], 2),
        in_shade=in_shade,
    )
