"""Tests for the What-If calculation (what_if.py) and POST /api/what-if."""
import numpy as np
import pandas as pd
import pytest

import config
import what_if
from api import app as api_app
from conftest import SCALERS

LIMITS = {"rainfall": (0.0, 100.0), "tmax": (20.0, 40.0), "tmin": (10.0, 25.0)}
RAIN, TMAX, TMIN = 0, 1, 2


def make_window(land_mask, rain=10.0, tmax=30.0, tmin=20.0):
    """A 30-day window with the same value on every land cell, and 10 mm of rain outside."""
    window = np.zeros((config.SEQ_LEN_IN, *land_mask.shape, 3), dtype=np.float32)
    window[..., RAIN] = 0.10
    window[:, land_mask == 1] = [rain / 100, tmax / 45, tmin / 30]
    return window


def change(window, land_mask, rain=0, temp=0):
    return what_if.apply_changes(window, land_mask, SCALERS, LIMITS, rain, temp)


def on_land(window, land_mask, channel):
    """Land values of one variable in mm or C."""
    scale = [100, 45, 30][channel]
    return window[..., channel][:, land_mask == 1] * scale


def post(client, **overrides):
    body = {"start_date": "2010-07-01", "rainfall_change_pct": 0, "temperature_change_c": 0, **overrides}
    return client.post("/api/what-if", json=body)


# ---------------------------------------------------------------- calculation

def test_rainfall_change_is_a_percentage_in_mm(land_mask):
    changed, _ = change(make_window(land_mask, rain=10), land_mask, rain=-20)
    np.testing.assert_allclose(on_land(changed, land_mask, RAIN), 8.0, rtol=1e-5)


def test_temperature_change_is_added_to_both_tmax_and_tmin(land_mask):
    changed, _ = change(make_window(land_mask, tmax=30, tmin=20), land_mask, temp=2)
    np.testing.assert_allclose(on_land(changed, land_mask, TMAX), 32.0, rtol=1e-5)
    np.testing.assert_allclose(on_land(changed, land_mask, TMIN), 22.0, rtol=1e-5)


def test_a_slider_at_zero_leaves_its_variable_untouched(land_mask):
    window = make_window(land_mask)
    rain_only, _ = change(window, land_mask, rain=-20)
    np.testing.assert_array_equal(rain_only[..., [TMAX, TMIN]], window[..., [TMAX, TMIN]])
    temp_only, _ = change(window, land_mask, temp=2)
    np.testing.assert_array_equal(temp_only[..., RAIN], window[..., RAIN])


def test_cells_outside_karnataka_never_change(land_mask):
    window = make_window(land_mask)
    changed, _ = change(window, land_mask, rain=50, temp=3)
    outside = land_mask == 0
    np.testing.assert_array_equal(changed[:, outside], window[:, outside])
    assert np.all(changed[:, outside][..., [TMAX, TMIN]] == 0)


def test_the_original_window_is_not_modified(land_mask):
    window = make_window(land_mask)
    before = window.copy()
    change(window, land_mask, rain=50, temp=3)
    np.testing.assert_array_equal(window, before)


# -------------------------------------------------------------------- capping

def test_values_are_capped_at_the_training_range_and_counted(land_mask):
    changed, report = change(make_window(land_mask, tmax=39, tmin=20), land_mask, temp=3)
    np.testing.assert_allclose(on_land(changed, land_mask, TMAX), 40.0, rtol=1e-5)
    assert report["tmax"]["capped_count"] == report["tmax"]["total_values"] == 30 * int(land_mask.sum())
    assert report["tmax"]["capped_percent"] == 100
    assert report["tmin"]["capped_count"] == 0


def test_zero_sliders_keep_recorded_values_outside_the_training_range(land_mask):
    window = make_window(land_mask)
    window[3, 10, 10] = [1.2, 43 / 45, 5 / 30]  # 120 mm, 43 C, 5 C: all outside LIMITS
    changed, report = change(window, land_mask)
    np.testing.assert_array_equal(changed, window)
    assert sum(r["capped_count"] for r in report.values()) == 0


def test_capping_never_pulls_back_a_recorded_value(land_mask):
    window = make_window(land_mask, tmax=43)  # already above the 40 C limit
    hotter, report = change(window, land_mask, temp=2)
    np.testing.assert_array_equal(hotter[..., TMAX], window[..., TMAX])
    assert report["tmax"]["capped_count"] == report["tmax"]["total_values"]

    cooler, report = change(window, land_mask, temp=-1)
    np.testing.assert_allclose(on_land(cooler, land_mask, TMAX), 42.0, rtol=1e-5)
    assert report["tmax"]["capped_count"] == 0


def test_training_limits_ignore_other_years_and_cells_outside_the_state(land_mask):
    dates = pd.DatetimeIndex(["2015-01-01", "2016-01-01", "2024-01-01"])
    data = np.zeros((3, *land_mask.shape, 3))
    for day, tmax in enumerate([28, 36, 44]):  # 44 C falls in a test year
        data[day, land_mask == 1, TMAX] = tmax / 45
    limits = what_if.training_limits(data, dates, land_mask, SCALERS)
    assert limits["tmax"] == pytest.approx((28, 36))


# ------------------------------------------------------------------- endpoint

def test_zero_change_gives_the_same_forecast(client):
    res = post(client)
    assert res.status_code == 200
    body = res.get_json()
    assert len(body["days"]) == 14
    for day in body["days"]:
        assert day["original_grid"] == day["changed_grid"]
        assert not np.any([day["difference_grid"][v] for v in config.CHANNELS])
    original_input, changed_input = client.model.inputs
    np.testing.assert_array_equal(original_input, changed_input)


def test_every_map_is_zero_outside_karnataka(client, land_mask):
    body = post(client, rainfall_change_pct=30, temperature_change_c=3).get_json()
    for day in body["days"]:
        for grid in ("original_grid", "changed_grid", "difference_grid"):
            for var in config.CHANNELS:
                assert np.all(np.array(day[grid][var])[land_mask == 0] == 0)


def test_difference_is_changed_minus_original(client):
    body = post(client, rainfall_change_pct=-20, temperature_change_c=-1).get_json()
    day = body["days"][0]
    for var in config.CHANNELS:
        expected = np.array(day["changed_grid"][var]) - np.array(day["original_grid"][var])
        np.testing.assert_allclose(day["difference_grid"][var], expected, atol=1e-6)
    assert body["mean_difference"]["tmax"]["all_days"] < 0
    assert body["mean_difference"]["rainfall"]["all_days"] < 0


def test_model_reads_the_30_days_before_the_start_date(client, dataset):
    data, dates = dataset
    body = post(client, start_date="2010-07-01").get_json()
    assert body["input_window"] == {"start": "2010-06-01", "end": "2010-06-30", "is_recorded_period": True}
    start = dates.get_loc("2010-07-01")
    np.testing.assert_array_equal(client.model.inputs[0][0], data[start - 30:start])


def test_first_allowed_date_is_31_january_2010(client):
    assert post(client, start_date="2010-01-31").status_code == 200
    assert post(client, start_date="2010-01-30").status_code == 400


def test_future_date_is_flagged_as_not_recorded(client):
    res = post(client, start_date="2027-01-23")
    assert res.status_code == 200
    assert res.get_json()["input_window"]["is_recorded_period"] is False


@pytest.mark.parametrize("change", [
    {"rainfall_change_pct": -30}, {"rainfall_change_pct": 30}, {"rainfall_change_pct": -17},
    {"temperature_change_c": -3}, {"temperature_change_c": 3},
])
def test_slider_limits_and_exact_percentages_are_accepted(client, change):
    res = post(client, **change)
    assert res.status_code == 200
    (name, value), = change.items()
    assert res.get_json()[name] == value


@pytest.mark.parametrize("bad", [
    {"start_date": None},
    {"start_date": ""},
    {"start_date": "nan"},
    {"start_date": "hello"},
    {"start_date": 20240701},
    {"start_date": "01-07-2010"},
    {"start_date": "2010-02-30"},
    {"start_date": "2010-07-01T12:00"},
    {"start_date": "2009-12-31"},
    {"start_date": "9999-12-31"},
    {"rainfall_change_pct": -30.1},
    {"rainfall_change_pct": 31},
    {"rainfall_change_pct": "10"},
    {"rainfall_change_pct": None},
    {"rainfall_change_pct": True},
    {"rainfall_change_pct": float("nan")},
    {"temperature_change_c": -3.1},
    {"temperature_change_c": 4},
    {"temperature_change_c": float("inf")},
])
def test_bad_input_returns_400_with_a_message(client, bad):
    res = post(client, **bad)
    assert res.status_code == 400
    assert res.get_json()["error"]
    assert client.model.inputs == []  # rejected before the model runs


@pytest.mark.parametrize("raw", ["", "not json", "[1, 2]"])
def test_body_that_is_not_a_json_object_returns_400(client, raw):
    assert client.post("/api/what-if", data=raw).status_code == 400


def test_missing_model_returns_503(client, monkeypatch):
    monkeypatch.setattr(api_app, "MODEL", None)
    assert post(client).status_code == 503
