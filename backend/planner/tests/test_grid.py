from planner.grid import CORRIDOR_MILES, build_grid
from planner.geo import haversine_miles


def straight_route(length_deg: float, samples: int = 200):
    return [(40.0, -105.0 + length_deg * i / samples) for i in range(samples + 1)]


def test_grid_stays_within_budget_and_corridor():
    route = straight_route(10)
    grid = build_grid(route, budget=300)
    assert len(grid.cells) <= 300
    assert all(min(haversine_miles(c, p) for p in route) <= CORRIDOR_MILES for c in grid.cells)


def test_short_route_uses_finest_grid():
    assert build_grid(straight_route(0.5, 20), budget=500).step == 0.1


def test_snapped_route_points_are_grid_cells():
    route = straight_route(10)
    grid = build_grid(route, budget=300)
    cells = set(grid.cells)
    assert all(grid.snap(*p) in cells for p in route)
