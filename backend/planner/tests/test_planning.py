from datetime import datetime, timedelta, timezone

from planner import planning
from planner.services import tomtom, weather


def fake_routes(origin, destination, departure, load_lb):
    points = [(39.7, -105.0 + i * 0.05) for i in range(41)]
    return [tomtom.RawRoute(points, 170_000, 7_200, [(0, 0), (170_000, 7_200)])]


def request():
    return planning.TripRequest(
        origin="A", destination="B",
        departure=datetime.now(timezone.utc) + timedelta(hours=1),
        load_lb=42_000, interval_mi=25,
    )


def test_rate_limited_weather_falls_back_to_simulated(monkeypatch):
    def rate_limited(points, start, end):
        raise weather.WeatherRateLimited(retry_after=60)

    monkeypatch.setattr(tomtom, "geocode", lambda q: tomtom.Place(q, 39.7, -105.0))
    monkeypatch.setattr(tomtom, "fetch_routes", fake_routes)
    monkeypatch.setattr(weather, "fetch_hourly", rate_limited)

    result = planning.plan_trip(request())
    assert result["weather_source"] == "simulated"
    assert len(result["routes"][0]["checkpoints"]) == 6
    assert len(result["heatmap"]["points"][0]["s"]) == planning.HEATMAP_HOURS + 1
