import time
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone

import requests
from django.conf import settings
from django.core.cache import cache

FREE_URL = "https://api.open-meteo.com/v1/forecast"
CUSTOMER_URL = "https://customer-api.open-meteo.com/v1/forecast"
TIMEOUT = 30
CHUNK_SIZE = 1000  # locations per POST; one request covers a whole plan
MIN_WINDOW_DAYS = 4  # fixed-size day windows let repeat plans on the same day hit the cache

LatLon = tuple[float, float]


class WeatherError(Exception):
    pass


class WeatherRateLimited(WeatherError):
    def __init__(self, retry_after: int, reason: str = ""):
        detail = f" ({reason})" if reason else ""
        super().__init__(f"Weather service is at its rate limit{detail}. Try again in {retry_after} seconds.")
        self.retry_after = retry_after


@dataclass(frozen=True)
class Reading:
    wind_mph: float
    gust_mph: float
    rain_in: float
    snow_in: float


@dataclass
class Series:
    start_ts: int
    wind: list[float]
    gust: list[float]
    rain: list[float]
    snow: list[float]

    def at(self, when: datetime) -> Reading:
        i = round((when.timestamp() - self.start_ts) / 3600)
        i = min(max(i, 0), len(self.wind) - 1)
        return Reading(self.wind[i], self.gust[i], self.rain[i], self.snow[i])


def floor_hour(dt: datetime) -> datetime:
    return dt.astimezone(timezone.utc).replace(minute=0, second=0, microsecond=0)


def forecast_window(start: datetime, end: datetime) -> tuple[date, date]:
    first_day = start.astimezone(timezone.utc).date()
    last_day = max(end.astimezone(timezone.utc).date(), first_day + timedelta(days=MIN_WINDOW_DAYS - 1))
    return first_day, last_day


def fetch_hourly(points: set[LatLon], start: datetime, end: datetime) -> dict[LatLon, Series]:
    window = forecast_window(start, end)

    result: dict[LatLon, Series] = {}
    missing = []
    for point in points:
        cached = cache.get(_cache_key(point, window))
        if cached:
            result[point] = cached
        else:
            missing.append(point)

    quota_key = _reserve_quota(len(missing))
    fetched = 0
    try:
        for i in range(0, len(missing), CHUNK_SIZE):
            chunk = missing[i:i + CHUNK_SIZE]
            for point, series in zip(chunk, _fetch_chunk(chunk, window)):
                cache.set(_cache_key(point, window), series)
                result[point] = series
            fetched += len(chunk)
    except WeatherError:
        # Rejected requests aren't billed, so give the unused reservation back.
        _release_quota(quota_key, len(missing) - fetched)
        raise
    return result


def _reserve_quota(locations: int) -> str | None:
    # Open-Meteo bills each location as one call. Refuse up front rather than fail mid-plan.
    if not locations:
        return None
    now = time.time()
    key = f"wx-quota:{int(now // 60)}"
    cache.add(key, 0, timeout=120)
    if cache.incr(key, locations) > settings.WEATHER_CALLS_PER_MINUTE:
        cache.decr(key, locations)
        raise WeatherRateLimited(retry_after=60 - int(now % 60))
    return key


def _release_quota(key: str | None, locations: int) -> None:
    if key and locations:
        try:
            cache.decr(key, locations)
        except ValueError:
            pass  # the minute's counter already expired


def _cache_key(point: LatLon, window: tuple[date, date]) -> str:
    return f"wx:{point[0]}:{point[1]}:{window[0]}:{window[1]}"


def _fetch_chunk(chunk: list[LatLon], window: tuple[date, date]) -> list[Series]:
    params = {
        "latitude": ",".join(str(p[0]) for p in chunk),
        "longitude": ",".join(str(p[1]) for p in chunk),
        "hourly": "wind_speed_10m,wind_gusts_10m,rain,showers,snowfall",
        "wind_speed_unit": "mph",
        "precipitation_unit": "inch",
        "timezone": "GMT",
        "timeformat": "unixtime",
        "start_date": window[0].isoformat(),
        "end_date": window[1].isoformat(),
    }
    url = FREE_URL
    if settings.OPEN_METEO_API_KEY:
        url, params["apikey"] = CUSTOMER_URL, settings.OPEN_METEO_API_KEY
    try:
        # POST: hundreds of coordinates overflow the ~8 KB URL limit of a GET.
        resp = requests.post(url, data=params, timeout=TIMEOUT)
    except requests.RequestException as exc:
        raise WeatherError(f"Weather request failed: {exc}") from exc
    if resp.status_code != 200:
        try:
            reason = resp.json().get("reason", "")
        except ValueError:
            reason = ""
        if resp.status_code == 429:
            raise WeatherRateLimited(retry_after=60, reason=reason)
        raise WeatherError(f"Weather service returned HTTP {resp.status_code}. {reason}".strip())

    data = resp.json()
    if isinstance(data, dict):
        data = [data]
    return [parse_hourly(item["hourly"]) for item in data]


def _clean(values: list[float | None]) -> list[float]:
    return [v or 0.0 for v in values]


def parse_hourly(hourly: dict) -> Series:
    # Open-Meteo splits liquid precipitation: `rain` is stratiform, `showers` is convective
    # (thunderstorms). Both count toward the rain rate.
    rain = [r + s for r, s in zip(_clean(hourly["rain"]), _clean(hourly["showers"]))]
    return Series(
        start_ts=hourly["time"][0],
        wind=_clean(hourly["wind_speed_10m"]),
        gust=_clean(hourly["wind_gusts_10m"]),
        rain=rain,
        snow=_clean(hourly["snowfall"]),
    )
