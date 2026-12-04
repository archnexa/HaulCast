import math
from bisect import bisect_right

EARTH_RADIUS_MI = 3958.8
METERS_PER_MILE = 1609.344

LatLon = tuple[float, float]


def haversine_miles(a: LatLon, b: LatLon) -> float:
    lat1, lon1 = map(math.radians, a)
    lat2, lon2 = map(math.radians, b)
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * EARTH_RADIUS_MI * math.asin(math.sqrt(h))


def cumulative_miles(points: list[LatLon]) -> list[float]:
    cum = [0.0]
    for a, b in zip(points, points[1:]):
        cum.append(cum[-1] + haversine_miles(a, b))
    return cum


def interpolate(xs: list[float], ys: list[float], x: float) -> float:
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    i = bisect_right(xs, x) - 1
    span = xs[i + 1] - xs[i]
    t = (x - xs[i]) / span if span else 0.0
    return ys[i] + t * (ys[i + 1] - ys[i])


def points_at(points: list[LatLon], cum: list[float], miles: list[float]) -> list[LatLon]:
    lats = [p[0] for p in points]
    lons = [p[1] for p in points]
    return [(interpolate(cum, lats, m), interpolate(cum, lons, m)) for m in miles]


def split_at(points: list[LatLon], cum: list[float], miles: list[float]) -> list[list[LatLon]]:
    """Cut the polyline into consecutive pieces between each pair of mile markers."""
    cuts = points_at(points, cum, miles)
    pieces = []
    for k in range(len(miles) - 1):
        lo = bisect_right(cum, miles[k])
        hi = bisect_right(cum, miles[k + 1] - 1e-9)
        pieces.append([cuts[k], *points[lo:hi], cuts[k + 1]])
    return pieces


def sample_miles(total: float, step: float) -> list[float]:
    count = int(total // step)
    miles = [i * step for i in range(count + 1)]
    if total - miles[-1] > 1e-6:
        miles.append(total)
    return miles


def midpoint_boundaries(miles: list[float]) -> list[float]:
    """Edges of the stretch each checkpoint represents: halfway to its neighbours."""
    mids = [(a + b) / 2 for a, b in zip(miles, miles[1:])]
    return [miles[0], *mids, miles[-1]]
