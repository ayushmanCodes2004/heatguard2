from dataclasses import dataclass

from .iso7243 import RiskBand, RiskResult


@dataclass(frozen=True)
class RestPlan:
    # These values are intentionally absent until a qualified occupational
    # safety process validates a job-, climate-, and worker-specific schedule.
    work_minutes: int | None
    rest_minutes: int | None
    water_ml_per_hour: int | None
    note: str


_SCREENING_NOTE = (
    "No work/rest schedule or water quantity is prescribed. This prototype band "
    "is not an occupational exposure limit; follow a validated workplace heat "
    "plan and qualified safety guidance."
)


def build_rest_plan(risk: RiskResult) -> RestPlan:
    """Return screening metadata without inventing occupational prescriptions."""
    if not isinstance(risk.band, RiskBand):
        raise ValueError("risk must contain a supported RiskBand.")
    return RestPlan(
        work_minutes=None,
        rest_minutes=None,
        water_ml_per_hour=None,
        note=_SCREENING_NOTE,
    )
