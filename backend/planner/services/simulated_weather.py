"""Stand-in forecast used when Open-Meteo rejects requests for rate limiting.

Values are deterministic and smooth: storm bands drift east over time, so the map and
heatmap behave like real weather. Responses using it are flagged as simulated.
"""

import math
from datetime import datetime, timezone

from .weather import LatLon, Series, forecast_window


def simulate_hourly(points: set[LatLon], start: datetime, end: datetime) -> dict[LatLon, Series]:
    first_day, last_day = forecast_window(start, end)
    start_ts = int(datetime(first_day.year, first_day.month, first_day.day, tzinfo=timezone.utc).timestamp())
    hours = ((last_day - first_day).days + 1) * 24
    return {point: _series(point, start_ts, hours) for point in points}


def _series(point: LatLon, start_ts: int, hours: int) -> Series:
    lat, lon = point
    wind, gust, rain, snow = [], [], [], []
    for h in range(hours):
        t = (start_ts / 3600 + h) % 240
        storm = max(0.0, math.sin(lon * 0.55 + lat * 0.25 - t * 0.09)) ** 4
        breeze = 3 * math.sin(lat * 1.7 + lon * 0.9 + t * 0.3)
        w = 8 + 31 * storm + breeze
        precip = 0.45 * storm ** 2
        cold = lat > 41 or (lat > 38 and lon < -104)
        wind.append(round(w, 1))
        gust.append(round(w * 1.45, 1))
        rain.append(0.0 if cold else round(precip, 3))
        snow.append(round(precip * 2.2, 3) if cold else 0.0)
    return Series(start_ts=start_ts, wind=wind, gust=gust, rain=rain, snow=snow)
