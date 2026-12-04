from dataclasses import dataclass
from enum import IntEnum


class Risk(IntEnum):
    LOW = 0
    MODERATE = 1
    HIGH = 2
    SEVERE = 3
    NO_TRAVEL = 4


LABELS = {
    Risk.LOW: "Low",
    Risk.MODERATE: "Moderate",
    Risk.HIGH: "High",
    Risk.SEVERE: "Severe",
    Risk.NO_TRAVEL: "No Travel",
}


def wind_risk(mph: float) -> Risk:
    if mph < 25:
        return Risk.LOW
    if mph < 35:
        return Risk.MODERATE
    if mph < 45:
        return Risk.HIGH
    if mph < 55:
        return Risk.SEVERE
    return Risk.NO_TRAVEL


def rain_risk(in_per_hr: float) -> Risk:
    if in_per_hr < 0.10:
        return Risk.LOW
    if in_per_hr < 0.25:
        return Risk.MODERATE
    if in_per_hr < 0.50:
        return Risk.HIGH
    if in_per_hr <= 1.00:
        return Risk.SEVERE
    return Risk.NO_TRAVEL


def snow_risk(in_per_hr: float) -> Risk:
    if in_per_hr < 0.5:
        return Risk.LOW
    if in_per_hr < 1.0:
        return Risk.MODERATE
    if in_per_hr < 2.0:
        return Risk.HIGH
    if in_per_hr <= 3.0:
        return Risk.SEVERE
    return Risk.NO_TRAVEL


def loaded_wind_risk(mph: float, load_lb: float) -> Risk:
    base = wind_risk(mph)
    if base == Risk.SEVERE and load_lb > 30_000:
        return Risk.NO_TRAVEL
    if base == Risk.HIGH and load_lb > 40_000:
        return Risk.SEVERE
    return base


@dataclass(frozen=True)
class Assessment:
    level: Risk
    factor: str | None
    score: float  # continuous 0–4.99 where floor(score) == level; drives heatmap intensity


WIND_EDGES = [0, 25, 35, 45, 55]
RAIN_EDGES = [0, 0.10, 0.25, 0.50, 1.00]
SNOW_EDGES = [0, 0.5, 1.0, 2.0, 3.0]


def _band_position(value: float, edges: list[float]) -> float:
    for i in range(len(edges) - 1):
        if value < edges[i + 1]:
            return i + (value - edges[i]) / (edges[i + 1] - edges[i])
    return float(len(edges) - 1)


def assess(wind_mph: float, rain_in: float, snow_in: float, load_lb: float) -> Assessment:
    # Order matters on ties: the first factor at the max level is reported.
    levels = {
        "wind": loaded_wind_risk(wind_mph, load_lb),
        "rain": rain_risk(rain_in),
        "snow": snow_risk(snow_in),
    }
    factor = max(levels, key=levels.get)
    level = levels[factor]
    raw = max(
        _band_position(wind_mph, WIND_EDGES),
        _band_position(rain_in, RAIN_EDGES),
        _band_position(snow_in, SNOW_EDGES),
    )
    score = min(max(raw, float(level)), level + 0.99)
    return Assessment(level, factor if level > Risk.LOW else None, round(score, 2))
