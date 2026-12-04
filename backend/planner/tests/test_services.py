import pytest
from django.core.cache import cache
from django.test import override_settings

from planner.services.tomtom import RawRoute, is_same_route
from planner.services.weather import WeatherRateLimited, _reserve_quota, parse_hourly


def route(points):
    return RawRoute(points=points, length_m=1, duration_s=1, anchors=[(0, 0), (1, 1)])


def test_rain_includes_convective_showers():
    series = parse_hourly({
        "time": [0, 3600],
        "wind_speed_10m": [10, 12],
        "wind_gusts_10m": [20, None],
        "rain": [0.05, None],
        "showers": [0.4, 0.6],
        "snowfall": [0, 0],
    })
    assert series.rain == [pytest.approx(0.45), 0.6]
    assert series.gust == [20, 0.0]


def test_identical_routes_are_duplicates():
    line = [(40.0, -105.0 + i * 0.01) for i in range(300)]
    assert is_same_route(route(line), route(list(line)))


def test_route_with_detour_is_distinct():
    line = [(40.0, -105.0 + i * 0.01) for i in range(300)]
    detour = line[:100] + [(40.0 + 0.2 * (i % 2), -104.0 + i * 0.01) for i in range(100)] + line[200:]
    assert not is_same_route(route(line), route(detour))


@override_settings(WEATHER_CALLS_PER_MINUTE=100)
def test_quota_refuses_requests_over_the_per_minute_limit():
    cache.clear()
    _reserve_quota(80)
    with pytest.raises(WeatherRateLimited):
        _reserve_quota(30)
    _reserve_quota(20)


@override_settings(WEATHER_CALLS_PER_MINUTE=100)
def test_failed_fetch_releases_its_quota(monkeypatch):
    from datetime import datetime, timezone

    from planner.services import weather

    def reject(chunk, window):
        raise WeatherRateLimited(retry_after=60, reason="Minutely API request limit exceeded")

    cache.clear()
    monkeypatch.setattr(weather, "_fetch_chunk", reject)
    start = datetime(2026, 12, 10, tzinfo=timezone.utc)
    with pytest.raises(WeatherRateLimited, match="Minutely API request limit exceeded"):
        weather.fetch_hourly({(40.0, -105.0 + i * 0.1) for i in range(90)}, start, start)
    _reserve_quota(90)  # would fail if the first 90 were still counted
