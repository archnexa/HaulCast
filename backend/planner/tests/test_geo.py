import pytest

from planner.geo import (
    cumulative_miles,
    haversine_miles,
    interpolate,
    midpoint_boundaries,
    points_at,
    sample_miles,
    split_at,
)


def test_haversine_one_degree_latitude():
    assert haversine_miles((0, 0), (1, 0)) == pytest.approx(69.09, abs=0.05)


def test_sample_miles_includes_endpoints():
    assert sample_miles(60, 25) == [0, 25, 50, 60]
    assert sample_miles(50, 25) == [0, 25, 50]


def test_interpolate_clamps_and_blends():
    xs, ys = [0, 10, 20], [0, 100, 400]
    assert interpolate(xs, ys, -5) == 0
    assert interpolate(xs, ys, 5) == 50
    assert interpolate(xs, ys, 15) == 250
    assert interpolate(xs, ys, 25) == 400


def test_points_and_split_on_straight_line():
    line = [(0, 0), (0.5, 0), (1, 0), (1.5, 0), (2, 0)]
    cum = cumulative_miles(line)
    miles = sample_miles(cum[-1], 50)
    pts = points_at(line, cum, miles)
    assert pts[0] == (0, 0)
    assert pts[-1] == pytest.approx((2, 0))
    assert pts[1][0] == pytest.approx(50 / cum[-1] * 2, rel=1e-6)

    pieces = split_at(line, cum, miles)
    assert len(pieces) == len(miles) - 1
    assert pieces[0][0] == (0, 0)
    assert pieces[-1][-1] == pytest.approx((2, 0))
    for a, b in zip(pieces, pieces[1:]):
        assert a[-1] == b[0]


def test_midpoint_boundaries():
    assert midpoint_boundaries([0, 25, 50, 60]) == [0, 12.5, 37.5, 55, 60]
    assert midpoint_boundaries([0]) == [0, 0]
