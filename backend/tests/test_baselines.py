"""Tests for the three simple forecasts that the model is compared with."""
import numpy as np
import pandas as pd
import pytest

import config
from models.baselines import ClimatologyBaseline, LinearTrendBaseline, PersistenceBaseline

GRID = (config.GRID_HEIGHT, config.GRID_WIDTH, config.NUM_CHANNELS)


def days(values):
    """One 30-day input where every cell has the same value on a given day."""
    return np.broadcast_to(np.asarray(values, dtype=np.float32).reshape(1, -1, 1, 1, 1), (1, len(values), *GRID))


def grids(values):
    return np.broadcast_to(np.asarray(values, dtype=np.float32).reshape(-1, 1, 1, 1), (len(values), *GRID))


# ---------------------------------------------------------------- persistence

def test_persistence_repeats_the_last_day():
    result = PersistenceBaseline().predict(days(np.linspace(0.1, 0.4, 30)))
    assert result.shape == (1, 14, *GRID)
    assert np.allclose(result, 0.4)


def test_persistence_keeps_samples_and_cells_apart():
    inputs = np.random.default_rng(1).random((3, 30, 4, 5, 3))
    result = PersistenceBaseline().predict(inputs)
    for day in range(14):
        assert np.array_equal(result[:, day], inputs[:, -1])


# ---------------------------------------------------------------- climatology

@pytest.fixture
def two_years():
    """2010 is 0.2 every day and 2011 is 0.4, so the average is 0.3. 2023 is 0.9 and must not count."""
    dates = pd.date_range("2010-01-01", "2011-12-31").append(pd.date_range("2023-01-01", "2023-12-31"))
    values = np.select([dates.year == 2010, dates.year == 2011], [0.2, 0.4], 0.9)
    return grids(values), dates


def test_climatology_averages_the_same_day_over_the_training_years(two_years):
    model = ClimatologyBaseline()
    model.fit(*two_years, [2010, 2011])
    result = model.predict_for_dates(pd.DatetimeIndex(["2024-05-04"]), 1)
    assert result.shape == (1, 14, *GRID)
    assert np.allclose(result, 0.3)  # 0.3 and not higher: 2023 was left out


def test_climatology_uses_the_right_calendar_days():
    dates = pd.date_range("2010-01-01", "2010-12-31")
    model = ClimatologyBaseline()
    model.fit(grids(dates.dayofyear / 1000), dates, [2010])
    result = model.predict_for_dates(pd.DatetimeIndex(["2023-12-25", "2023-03-01"]), 2)
    # 25 to 31 December are days 359 to 365. Then 1 to 7 January are days 1 to 7.
    assert np.allclose(result[0, :, 0, 0, 0] * 1000, [*range(359, 366), *range(1, 8)])
    assert np.allclose(result[1, :, 0, 0, 0] * 1000, range(60, 74))


def test_climatology_has_a_value_for_day_366():
    # 2010 has no day 366, so the average of the whole year stands in.
    dates = pd.date_range("2010-01-01", "2010-12-31")
    model = ClimatologyBaseline()
    model.fit(grids(dates.dayofyear / 1000), dates, [2010])
    result = model.predict_for_dates(pd.DatetimeIndex(["2024-12-31"]), 1)
    assert result[0, 0, 0, 0, 0] == pytest.approx(0.183, abs=1e-5)  # average of 1 to 365 is 183


# ---------------------------------------------------------------- linear trend

def test_trend_continues_a_straight_line():
    result = LinearTrendBaseline().predict(days(0.1 + 0.01 * np.arange(30)))
    assert np.allclose(result[0, :, 0, 0, 0], 0.1 + 0.01 * np.arange(30, 44), atol=1e-5)


def test_trend_of_a_flat_line_is_flat():
    assert np.allclose(LinearTrendBaseline().predict(days([0.6] * 30)), 0.6, atol=1e-6)


@pytest.mark.parametrize("step, limit", [(0.03, 1.0), (-0.03, 0.0)])
def test_trend_stays_between_0_and_1(step, limit):
    result = LinearTrendBaseline().predict(days(0.5 + step * (np.arange(30) - 15)))
    assert result.min() >= 0 and result.max() <= 1
    assert np.allclose(result[0, -1], limit)
