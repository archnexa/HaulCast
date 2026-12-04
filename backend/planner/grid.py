import math
from dataclasses import dataclass

from .geo import LatLon, haversine_miles

CORRIDOR_MILES = 30
MIN_STEP_DEG = 0.1  # ~7 mi, close to the forecast models' native resolution
STEP_INCREMENT_DEG = 0.05
MILES_PER_DEG_LAT = 69.0


@dataclass(frozen=True)
class WeatherGrid:
    """Forecast sample points shared by the checkpoints and the heatmap."""

    step: float
    cells: list[LatLon]

    def snap(self, lat: float, lon: float) -> LatLon:
        return _center(round(lat / self.step), round(lon / self.step), self.step)


def build_grid(route_samples: list[LatLon], budget: int) -> WeatherGrid:
    """Finest grid covering the corridor around the routes within `budget` points."""
    step = MIN_STEP_DEG
    while True:
        cells = _cells_near(route_samples, step)
        if len(cells) <= budget:
            return WeatherGrid(step, [_center(i, j, step) for i, j in sorted(cells)])
        step = round(step + STEP_INCREMENT_DEG, 4)


def _center(i: int, j: int, step: float) -> LatLon:
    return round(i * step, 4), round(j * step, 4)


def _cells_near(samples: list[LatLon], step: float) -> set[tuple[int, int]]:
    cells: set[tuple[int, int]] = set()
    dlat = CORRIDOR_MILES / MILES_PER_DEG_LAT
    for lat, lon in samples:
        dlon = dlat / max(math.cos(math.radians(lat)), 0.1)
        for i in range(math.floor((lat - dlat) / step), math.ceil((lat + dlat) / step) + 1):
            for j in range(math.floor((lon - dlon) / step), math.ceil((lon + dlon) / step) + 1):
                if (i, j) not in cells and haversine_miles((lat, lon), (i * step, j * step)) <= CORRIDOR_MILES:
                    cells.add((i, j))
    return cells
