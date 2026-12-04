from planner.recommend import RouteMetrics, compute_metrics, no_safe_route, recommend
from planner.risk import Risk


def metrics(no_travel=0, severe=0, high=0, avg=0.0, duration=3600):
    return RouteMetrics([0, 0, high, severe, no_travel], avg, duration)


def test_each_checkpoint_owns_half_of_each_neighbouring_stretch():
    # Checkpoints at 0, 25, 50, 60 -> stretches 0-12.5, 12.5-37.5, 37.5-55, 55-60.
    m = compute_metrics([0, 12.5, 37.5, 55, 60], [Risk.LOW, Risk.HIGH, Risk.LOW, Risk.LOW], 3600)
    assert m.miles_by_level[Risk.HIGH] == 25
    assert m.miles_by_level[Risk.LOW] == 35
    assert m.avg_risk == 50 / 60


def test_no_safe_route_only_when_every_route_has_no_travel_miles():
    assert no_safe_route([metrics(no_travel=5), metrics(no_travel=1)])
    assert not no_safe_route([metrics(no_travel=5), metrics(severe=40)])


def test_fewest_severe_beats_shorter_time():
    best, reason = recommend([metrics(severe=10, duration=100), metrics(severe=0, high=50, duration=900)])
    assert best == 1
    assert reason == "Fewest Severe miles"


def test_no_travel_outranks_severe():
    best, _ = recommend([metrics(no_travel=5), metrics(severe=100)])
    assert best == 1


def test_high_then_avg_then_time():
    assert recommend([metrics(high=20), metrics(high=10)]) == (1, "Fewest High miles")
    assert recommend([metrics(avg=1.2), metrics(avg=0.8)]) == (1, "Lowest average risk")
    assert recommend([metrics(duration=5000), metrics(duration=4000)]) == (1, "Shortest travel time")
