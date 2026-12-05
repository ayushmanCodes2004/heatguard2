import math
from dataclasses import dataclass
from enum import Enum


class Workload(str, Enum):
    LIGHT = "light"
    MODERATE = "moderate"
    HEAVY = "heavy"
    VERY_HEAVY = "very_heavy"


class RiskBand(str, Enum):
    LOW = "LOW"
    CAUTION = "CAUTION"
    HIGH = "HIGH"
    EXTREME = "EXTREME"


# Starter job -> workload dictionary. Needs real input from target
# worker groups before this is trustworthy (README flags this).
JOB_TYPE_TO_WORKLOAD = {
    "street_vendor_sitting": Workload.LIGHT,
    "domestic_outdoor": Workload.LIGHT,
    "street_vendor_walking": Workload.MODERATE,
    "delivery_rider": Workload.MODERATE,
    "farm_field_work": Workload.MODERATE,
    "head_loading": Workload.HEAVY,
    "construction_general": Workload.HEAVY,
    "construction_mason": Workload.HEAVY,
    "quarry_manual": Workload.VERY_HEAVY,
}

# NIOSH 2016 Publication 2016-106, Table 5-1 (PDF p. 70), NIOSH column:
# acclimatized RELs for light/moderate/heavy/very-heavy work. Its class
# bounds are <200, 201-300, 301-400, and 401-500 kcal/h, respectively.
_ACCLIMATIZED_REL_WBGT_C = {
    Workload.LIGHT: 30.0,
    Workload.MODERATE: 28.0,
    Workload.HEAVY: 26.0,
    Workload.VERY_HEAVY: 25.0,
}

# NIOSH 2016, §8.1 (PDF p. 93), defines RAL = 59.9 - 14.1 log10(M),
# with M in watts. Evaluate at each NIOSH workload band's upper bound
# (200/300/400/500 kcal/h -> 233/349/465/580 W). This is a conservative
# prototype derivation, not a discrete NIOSH-published RAL table.
_UNACCLIMATIZED_MAX_METABOLIC_RATE_W = {
    Workload.LIGHT: 233.0,
    Workload.MODERATE: 349.0,
    Workload.HEAVY: 465.0,
    Workload.VERY_HEAVY: 580.0,
}

_REFERENCE_WBGT_C = {
    True: _ACCLIMATIZED_REL_WBGT_C,
    False: {
        workload: round(59.9 - 14.1 * math.log10(rate_w), 2)
        for workload, rate_w in _UNACCLIMATIZED_MAX_METABOLIC_RATE_W.items()
    },
}

# Prototype-only default; callers can override it per classification.
_BAND_WIDTH_C = 3.0


@dataclass
class RiskResult:
    band: RiskBand
    wbgt_c: float
    threshold_c: float
    workload: Workload
    acclimatised: bool


def classify_risk(
    wbgt_effective_c: float,
    workload: Workload,
    acclimatised: bool,
    *,
    band_width_c: float = _BAND_WIDTH_C,
) -> RiskResult:
    """
    Classify heat-strain risk using prototype-defined bands around an
    NIOSH-derived reference threshold. Risk-band labels and their width
    are application-defined, not occupational exposure-limit categories.

    Args:
        wbgt_effective_c: effective WBGT from wbgt.estimate_wbgt()
        workload: Workload enum (or a JOB_TYPE_TO_WORKLOAD value)
        acclimatised: whether the worker is heat-acclimatised
        band_width_c: prototype band width around the reference, in °C

    Returns:
        RiskResult with a LOW/CAUTION/HIGH/EXTREME prototype band.
    """
    if isinstance(wbgt_effective_c, bool) or not isinstance(wbgt_effective_c, (int, float)):
        raise ValueError("wbgt_effective_c must be a finite number.")
    if not math.isfinite(float(wbgt_effective_c)):
        raise ValueError("wbgt_effective_c must be a finite number.")
    if (
        isinstance(band_width_c, bool)
        or not isinstance(band_width_c, (int, float))
        or not math.isfinite(float(band_width_c))
        or band_width_c <= 0
    ):
        raise ValueError("band_width_c must be a positive finite number.")
    if not isinstance(acclimatised, bool):
        raise ValueError("acclimatised must be a boolean.")
    try:
        workload = Workload(workload)
    except (TypeError, ValueError) as error:
        raise ValueError("workload must be a supported Workload value.") from error

    threshold = _REFERENCE_WBGT_C[acclimatised][workload]

    if wbgt_effective_c <= threshold - band_width_c:
        band = RiskBand.LOW
    elif wbgt_effective_c <= threshold:
        band = RiskBand.CAUTION
    elif wbgt_effective_c <= threshold + band_width_c:
        band = RiskBand.HIGH
    else:
        band = RiskBand.EXTREME

    return RiskResult(
        band=band,
        wbgt_c=wbgt_effective_c,
        threshold_c=threshold,
        workload=workload,
        acclimatised=acclimatised,
    )
