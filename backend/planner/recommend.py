from dataclasses import dataclass

from .risk import Risk


@dataclass
class RouteMetrics:
    miles_by_level: list[float]
    avg_risk: float
    duration_s: float

    def ranking_key(self) -> tuple:
        m = self.miles_by_level
        return (
            round(m[Risk.NO_TRAVEL], 1),
            round(m[Risk.SEVERE], 1),
            round(m[Risk.HIGH], 1),
            round(self.avg_risk, 3),
            self.duration_s,
        )


REASONS = (
    "Fewest No Travel miles",
    "Fewest Severe miles",
    "Fewest High miles",
    "Lowest average risk",
    "Shortest travel time",
)


def compute_metrics(boundaries: list[float], levels: list[Risk], duration_s: float) -> RouteMetrics:
    # Checkpoint k represents the stretch boundaries[k]..boundaries[k + 1].
    totals = [0.0] * len(Risk)
    for k, level in enumerate(levels):
        totals[level] += boundaries[k + 1] - boundaries[k]
    distance = sum(totals)
    avg = sum(level * m for level, m in enumerate(totals)) / distance if distance else float(max(levels))
    return RouteMetrics(miles_by_level=totals, avg_risk=avg, duration_s=duration_s)


def no_safe_route(metrics: list[RouteMetrics]) -> bool:
    return all(m.miles_by_level[Risk.NO_TRAVEL] > 0 for m in metrics)


def recommend(metrics: list[RouteMetrics]) -> tuple[int, str]:
    order = sorted(range(len(metrics)), key=lambda i: metrics[i].ranking_key())
    best = order[0]
    if len(order) == 1:
        return best, "Only route available"
    best_key, runner_key = metrics[best].ranking_key(), metrics[order[1]].ranking_key()
    for reason, a, b in zip(REASONS, best_key, runner_key):
        if a != b:
            return best, reason
    return best, "Routes are equivalent on all criteria"
