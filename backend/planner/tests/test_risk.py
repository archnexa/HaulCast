import pytest

from planner.risk import Risk, assess, loaded_wind_risk, rain_risk, snow_risk, wind_risk


@pytest.mark.parametrize("mph, expected", [
    (0, Risk.LOW), (24.9, Risk.LOW), (25, Risk.MODERATE), (34.9, Risk.MODERATE),
    (35, Risk.HIGH), (44.9, Risk.HIGH), (45, Risk.SEVERE), (54.9, Risk.SEVERE), (55, Risk.NO_TRAVEL),
])
def test_wind_bands(mph, expected):
    assert wind_risk(mph) == expected


@pytest.mark.parametrize("inches, expected", [
    (0.09, Risk.LOW), (0.10, Risk.MODERATE), (0.25, Risk.HIGH), (0.50, Risk.SEVERE),
    (1.00, Risk.SEVERE), (1.01, Risk.NO_TRAVEL),
])
def test_rain_bands(inches, expected):
    assert rain_risk(inches) == expected


@pytest.mark.parametrize("inches, expected", [
    (0.49, Risk.LOW), (0.5, Risk.MODERATE), (1.0, Risk.HIGH), (2.0, Risk.SEVERE),
    (3.0, Risk.SEVERE), (3.1, Risk.NO_TRAVEL),
])
def test_snow_bands(inches, expected):
    assert snow_risk(inches) == expected


@pytest.mark.parametrize("mph, load, expected", [
    (55, 0, Risk.NO_TRAVEL),
    (50, 30_000, Risk.SEVERE),
    (50, 30_001, Risk.NO_TRAVEL),
    (40, 40_000, Risk.HIGH),
    (40, 40_001, Risk.SEVERE),
    (30, 80_000, Risk.MODERATE),
])
def test_load_rules(mph, load, expected):
    assert loaded_wind_risk(mph, load) == expected


def test_assess_takes_worst_factor():
    result = assess(wind_mph=10, rain_in=0.3, snow_in=1.5, load_lb=20_000)
    assert result.level == Risk.HIGH
    assert result.factor == "rain"


def test_assess_low_has_no_factor():
    result = assess(5, 0, 0, 10_000)
    assert result.level == Risk.LOW
    assert result.factor is None


@pytest.mark.parametrize("args", [(5, 0, 0, 0), (30, 0, 0, 0), (40, 0, 0, 45_000), (50, 0, 0, 35_000), (0, 1.0, 0, 0)])
def test_score_floor_matches_level(args):
    result = assess(*args)
    assert int(result.score) == result.level
