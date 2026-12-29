"""Tests for the accuracy formulas. The expected values are worked out by hand in the comments."""
import numpy as np
import pytest

import config
from conftest import SCALERS
from evaluation.metrics import calculate_mae, calculate_r2, calculate_rmse, compute_comprehensive_metrics

TRUE = np.array([1.0, 2.0, 3.0, 4.0])
PRED = np.array([2.0, 2.0, 5.0, 4.0])  # errors: 1, 0, 2, 0


def test_mae_by_hand():
    assert calculate_mae(TRUE, PRED) == pytest.approx(0.75)  # (1 + 0 + 2 + 0) / 4


def test_rmse_by_hand():
    assert calculate_rmse(TRUE, PRED) == pytest.approx(np.sqrt(1.25))  # sqrt((1 + 0 + 4 + 0) / 4)


def test_r2_by_hand():
    # Mean is 2.5. Total: 2.25 + 0.25 + 0.25 + 2.25 = 5. Unexplained: 5. So 1 - 5/5 = 0.
    assert calculate_r2(TRUE, PRED) == pytest.approx(0.0, abs=1e-6)
    # Errors of 1, 0, 0, 0 leave 1 of 5 unexplained.
    assert calculate_r2(TRUE, np.array([2.0, 2.0, 3.0, 4.0])) == pytest.approx(0.8)


def test_a_perfect_forecast():
    assert calculate_mae(TRUE, TRUE) == 0
    assert calculate_rmse(TRUE, TRUE) == 0
    assert calculate_r2(TRUE, TRUE) == pytest.approx(1.0)


def test_r2_is_negative_when_worse_than_the_average():
    assert calculate_r2(TRUE, TRUE[::-1]) == pytest.approx(-3.0)  # 1 - 20/5


def test_r2_when_every_reading_is_the_same():
    # Nothing to explain, so the formula would divide by zero.
    assert calculate_r2(np.full(4, 7.0), PRED) == 0.0


def test_the_mask_leaves_cells_out():
    mask = np.array([1.0, 1.0, 0.0, 0.0])  # keeps errors 1 and 0
    assert calculate_mae(TRUE, PRED, mask) == pytest.approx(0.5)
    assert calculate_rmse(TRUE, PRED, mask) == pytest.approx(np.sqrt(0.5))
    assert calculate_r2(TRUE, PRED, mask) == pytest.approx(-1.0)  # total 0.5, unexplained 1


@pytest.fixture
def report(land_mask):
    """Two forecasts. On land, rain is 5 mm too high on day 1 and 10 mm too high on day 2,
    Tmax is 4.5 C too low and Tmin is exact. Outside the state everything is far off."""
    shape = (2, 2, config.GRID_HEIGHT, config.GRID_WIDTH, 3)
    truth = np.full(shape, 0.5, dtype=np.float64)
    truth[1] = 0.6  # so that R2 has something to explain
    pred = truth.copy()
    pred[:, 0, ..., 0] += 0.05  # 5 of 100 mm
    pred[:, 1, ..., 0] += 0.10
    pred[..., 1] -= 0.10        # 4.5 of 45 C
    pred[:, :, land_mask == 0] = 0.0
    return compute_comprehensive_metrics(truth, pred, land_mask, SCALERS, "Test model")


def test_report_uses_real_units_and_land_only(report):
    assert report["variables"]["rainfall"]["unit"] == "mm/day"
    assert report["variables"]["rainfall"]["MAE"] == pytest.approx(7.5)  # (5 + 10) / 2
    assert report["variables"]["rainfall"]["RMSE"] == pytest.approx(np.sqrt(62.5), abs=1e-3)
    assert report["variables"]["tmax"]["MAE"] == pytest.approx(4.5)
    assert report["variables"]["tmin"]["MAE"] == 0
    assert report["variables"]["tmin"]["R2"] == pytest.approx(1.0)


def test_report_has_a_score_for_each_day_ahead(report):
    assert report["lead_time_metrics"]["day_1"]["rainfall"]["MAE"] == pytest.approx(5.0)
    assert report["lead_time_metrics"]["day_2"]["rainfall"]["MAE"] == pytest.approx(10.0)
    assert list(report["lead_time_metrics"]) == ["day_1", "day_2"]


def test_error_map_is_zero_outside_the_state(report, land_mask):
    error_map = np.array(report["spatial_error_maps"]["rainfall"]["MAE_map"])
    assert error_map[land_mask == 1] == pytest.approx(7.5)
    assert np.all(error_map[land_mask == 0] == 0)


def test_report_names_the_model_and_counts_samples(report):
    assert (report["model_name"], report["sample_count"], report["forecast_horizon_days"]) == ("Test model", 2, 2)
