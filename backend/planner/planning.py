from dataclasses import dataclass
from datetime import datetime, timedelta

from django.conf import settings

from .geo import (
    METERS_PER_MILE,
    LatLon,
    cumulative_miles,
    interpolate,
    midpoint_boundaries,
    points_at,
    sample_miles,
    split_at,
)
from .grid import WeatherGrid, build_grid
from .recommend import compute_metrics, no_safe_route, recommend
from .risk import LABELS, Risk, assess
from .services import tomtom, weather
from .services.simulated_weather import simulate_hourly

HEATMAP_HOURS = 48
CORRIDOR_SAMPLE_MILES = 5


class PlanningError(Exception):
    pass


@dataclass
class TripRequest:
    origin: str
    destination: str
    departure: datetime
    load_lb: float
    interval_mi: int


@dataclass
class RouteSamples:
    raw: tomtom.RawRoute
    miles: list[float]
    coords: list[LatLon]
    etas: list[datetime]
    pieces: list[list[LatLon]]
    corridor: list[LatLon]


def plan_trip(req: TripRequest) -> dict:
    origin, destination = tomtom.geocode(req.origin), tomtom.geocode(req.destination)
    if origin is None:
        raise PlanningError(f"Could not find origin: {req.origin}")
    if destination is None:
        raise PlanningError(f"Could not find destination: {req.destination}")

    raw_routes = tomtom.fetch_routes(origin, destination, req.departure, req.load_lb)
    if not raw_routes:
        raise PlanningError("No truck route found between these locations.")

    routes = [_sample_route(r, req) for r in raw_routes]
    grid = build_grid([p for r in routes for p in r.corridor], settings.WEATHER_LOCATION_BUDGET)

    points = set(grid.cells) | {grid.snap(*c) for r in routes for c in r.coords}
    window_end = max([req.departure + timedelta(hours=HEATMAP_HOURS)] + [r.etas[-1] for r in routes])
    try:
        forecasts = weather.fetch_hourly(points, req.departure, window_end)
        weather_source = "live"
    except weather.WeatherRateLimited:
        forecasts = simulate_hourly(points, req.departure, window_end)
        weather_source = "simulated"

    route_payloads, metrics = [], []
    for i, route in enumerate(routes):
        payload, route_metrics = _evaluate_route(i, route, grid, forecasts, req.load_lb)
        route_payloads.append(payload)
        metrics.append(route_metrics)

    best, reason = recommend(metrics)
    return {
        "origin": {"name": origin.name, "lat": origin.lat, "lon": origin.lon},
        "destination": {"name": destination.name, "lat": destination.lat, "lon": destination.lon},
        "routes": route_payloads,
        "recommended_index": best,
        "recommendation_reason": reason,
        "no_safe_route": no_safe_route(metrics),
        "weather_source": weather_source,
        "heatmap": _heatmap(grid, forecasts, req),
    }


def _sample_route(raw: tomtom.RawRoute, req: TripRequest) -> RouteSamples:
    # Scale polyline distances to TomTom's reported length so miles and ETA anchors agree.
    length_mi = raw.length_m / METERS_PER_MILE
    cum = cumulative_miles(raw.points)
    scale = length_mi / cum[-1] if cum[-1] else 1.0
    cum = [d * scale for d in cum]

    anchor_miles = [a[0] / METERS_PER_MILE for a in raw.anchors]
    anchor_secs = [a[1] for a in raw.anchors]

    miles = sample_miles(length_mi, req.interval_mi)
    etas = [req.departure + timedelta(seconds=interpolate(anchor_miles, anchor_secs, m)) for m in miles]
    return RouteSamples(
        raw=raw,
        miles=miles,
        coords=points_at(raw.points, cum, miles),
        etas=etas,
        pieces=split_at(raw.points, cum, midpoint_boundaries(miles)),
        corridor=points_at(raw.points, cum, sample_miles(length_mi, CORRIDOR_SAMPLE_MILES)),
    )


def _evaluate_route(index: int, route: RouteSamples, grid: WeatherGrid, forecasts: dict, load_lb: float):
    checkpoints, levels = [], []
    for mile, (lat, lon), eta in zip(route.miles, route.coords, route.etas):
        reading = forecasts[grid.snap(lat, lon)].at(eta)
        result = assess(reading.wind_mph, reading.rain_in, reading.snow_in, load_lb)
        levels.append(result.level)
        checkpoints.append({
            "mile": round(mile, 1),
            "lat": round(lat, 5),
            "lon": round(lon, 5),
            "eta": eta.isoformat(),
            "wind_mph": reading.wind_mph,
            "gust_mph": reading.gust_mph,
            "rain_in": round(reading.rain_in, 3),
            "snow_in": reading.snow_in,
            "level": int(result.level),
            "factor": result.factor,
        })

    route_metrics = compute_metrics(midpoint_boundaries(route.miles), levels, route.raw.duration_s)
    segments = [
        {"level": int(level), "coords": [[round(lon, 5), round(lat, 5)] for lat, lon in piece]}
        for level, piece in zip(levels, route.pieces)
    ]
    payload = {
        "index": index,
        "distance_mi": round(route.raw.length_m / METERS_PER_MILE, 1),
        "duration_s": route.raw.duration_s,
        "departure": route.etas[0].isoformat(),
        "arrival": route.etas[-1].isoformat(),
        "miles_by_level": {LABELS[Risk(i)]: round(m, 1) for i, m in enumerate(route_metrics.miles_by_level)},
        "avg_risk": round(route_metrics.avg_risk, 2),
        "max_level": int(max(levels)),
        "checkpoints": checkpoints,
        "segments": segments,
    }
    return payload, route_metrics


def _heatmap(grid: WeatherGrid, forecasts: dict, req: TripRequest) -> dict:
    start = weather.floor_hour(req.departure)
    hours = [start + timedelta(hours=h) for h in range(HEATMAP_HOURS + 1)]
    points = []
    for lat, lon in grid.cells:
        series = forecasts[(lat, lon)]
        scores = []
        for t in hours:
            r = series.at(t)
            scores.append(assess(r.wind_mph, r.rain_in, r.snow_in, req.load_lb).score)
        points.append({"lat": lat, "lon": lon, "s": scores})
    return {"start_time": start.isoformat(), "hours": HEATMAP_HOURS, "grid_step_deg": grid.step, "points": points}
