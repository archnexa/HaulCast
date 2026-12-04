from dataclasses import dataclass
from datetime import datetime, timezone
from urllib.parse import quote

import requests
from django.conf import settings

BASE_URL = "https://api.tomtom.com"
TIMEOUT = 20
KG_PER_LB = 0.45359237
TARE_WEIGHT_LB = 35_000  # typical empty tractor-trailer; TomTom expects gross weight

ROUTE_COUNT = 3
ROUTE_STRATEGIES = (
    {"routeType": "fastest"},
    {"routeType": "eco"},
    {"routeType": "shortest"},
    {"routeType": "fastest", "avoid": "motorways"},
)
OVERLAP_CELL_DEG = 0.01  # ~0.7 mi
SAME_ROUTE_OVERLAP = 0.95
MIN_MATCH_CONFIDENCE = 0.5


class TomTomError(Exception):
    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


@dataclass
class Place:
    name: str
    lat: float
    lon: float


@dataclass
class RawRoute:
    points: list[tuple[float, float]]
    length_m: float
    duration_s: float
    # (offset meters, elapsed seconds) pairs from turn-by-turn guidance, used for ETAs.
    anchors: list[tuple[float, float]]


def _get(path: str, params: dict) -> dict:
    if not settings.TOMTOM_API_KEY:
        raise TomTomError("TOMTOM_API_KEY is not configured.")
    try:
        resp = requests.get(f"{BASE_URL}{path}", params={"key": settings.TOMTOM_API_KEY, **params}, timeout=TIMEOUT)
    except requests.RequestException as exc:
        raise TomTomError(f"TomTom request failed: {exc}") from exc
    if resp.status_code != 200:
        try:
            detail = resp.json().get("detailedError", {}).get("message")
        except ValueError:
            detail = None
        raise TomTomError(detail or f"TomTom returned HTTP {resp.status_code}.", resp.status_code)
    return resp.json()


def geocode(query: str) -> Place | None:
    # Units and load rules are US-based, so restrict matches to the US.
    data = _get(f"/search/2/geocode/{quote(query)}.json", {"limit": 1, "countrySet": "US"})
    results = data.get("results") or []
    if not results or results[0].get("matchConfidence", {}).get("score", 1) < MIN_MATCH_CONFIDENCE:
        return None
    top = results[0]
    return Place(
        name=top["address"].get("freeformAddress", query),
        lat=top["position"]["lat"],
        lon=top["position"]["lon"],
    )


def fetch_routes(origin: Place, destination: Place, departure: datetime, load_lb: float) -> list[RawRoute]:
    locations = f"{origin.lat},{origin.lon}:{destination.lat},{destination.lon}"
    base = {
        "travelMode": "truck",
        "vehicleCommercial": "true",
        "vehicleWeight": round((load_lb + TARE_WEIGHT_LB) * KG_PER_LB),
        "maxAlternatives": 2,
        "alternativeType": "anyRoute",
        "instructionsType": "coded",
        "traffic": "true",
    }
    # TomTom rejects departAt values in the past.
    if departure > datetime.now(timezone.utc):
        base["departAt"] = departure.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # TomTom's alternatives are often fewer than requested or near-copies of each other,
    # so top up with other route strategies until there are enough distinct routes.
    routes: list[RawRoute] = []
    for strategy in ROUTE_STRATEGIES:
        data = _get(f"/routing/1/calculateRoute/{locations}/json", {**base, **strategy})
        for candidate in map(_parse_route, data.get("routes", [])):
            if not any(is_same_route(candidate, kept) for kept in routes):
                routes.append(candidate)
        if len(routes) >= ROUTE_COUNT:
            break
    return routes[:ROUTE_COUNT]


def is_same_route(a: RawRoute, b: RawRoute) -> bool:
    # Checked both ways so a route that adds a detour to another still counts as distinct.
    return _overlap(a, b) >= SAME_ROUTE_OVERLAP and _overlap(b, a) >= SAME_ROUTE_OVERLAP


def _overlap(a: RawRoute, b: RawRoute) -> float:
    cells = {_cell(p) for p in b.points}
    sample = a.points[:: max(1, len(a.points) // 100)]
    return sum(1 for p in sample if _near(_cell(p), cells)) / len(sample)


def _cell(point: tuple[float, float]) -> tuple[int, int]:
    return round(point[0] / OVERLAP_CELL_DEG), round(point[1] / OVERLAP_CELL_DEG)


def _near(cell: tuple[int, int], cells: set[tuple[int, int]]) -> bool:
    i, j = cell
    return any((i + di, j + dj) in cells for di in (-1, 0, 1) for dj in (-1, 0, 1))


def _parse_route(route: dict) -> RawRoute:
    summary = route["summary"]
    points = [(p["latitude"], p["longitude"]) for leg in route["legs"] for p in leg["points"]]
    length_m = float(summary["lengthInMeters"])
    duration_s = float(summary["travelTimeInSeconds"])

    anchors = [(0.0, 0.0)]
    for ins in route.get("guidance", {}).get("instructions", []):
        offset, elapsed = float(ins["routeOffsetInMeters"]), float(ins["travelTimeInSeconds"])
        if offset > anchors[-1][0] and elapsed >= anchors[-1][1]:
            anchors.append((offset, elapsed))
    if anchors[-1][0] < length_m:
        anchors.append((length_m, duration_s))

    return RawRoute(points=points, length_m=length_m, duration_s=duration_s, anchors=anchors)
