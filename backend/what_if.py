"""
What-If simulator: the calculation behind POST /api/what-if.

It changes the 30-day window the model reads (less rain, more heat, ...) so the
model can be run on the original and on the changed window. The difference shows
how the model's forecast RESPONDS to its inputs. It is not a climate projection.

Nothing here knows about Flask or TensorFlow, so it can be tested on its own.
"""
import re
from datetime import datetime
from typing import Any, Dict, Tuple

import numpy as np
import pandas as pd

import config
from data_pipeline.preprocessor import inverse_transform

RAINFALL_CHANGE_LIMITS = (-50.0, 50.0)    # percent
TEMPERATURE_CHANGE_LIMITS = (-3.0, 3.0)   # degrees C, applied to Tmax and Tmin


def parse_start_date(value: Any, earliest: pd.Timestamp, latest: pd.Timestamp) -> pd.Timestamp:
    """Reads a strict YYYY-MM-DD date. Raises ValueError if it is invalid or out of range."""
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("start_date must be a date in YYYY-MM-DD format")
    try:
        # datetime, not pandas: pandas cannot hold years such as 9999.
        parsed = datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        raise ValueError(f"start_date {value} is not a real calendar date") from None
    if parsed < earliest.to_pydatetime():
        raise ValueError(
            f"start_date {value} is too early: the model needs {config.SEQ_LEN_IN} days of history, "
            f"so the earliest date is {earliest:%Y-%m-%d}"
        )
    if parsed > latest.to_pydatetime():
        raise ValueError(f"start_date {value} is too far ahead: the latest date is {latest:%Y-%m-%d}")
    return pd.Timestamp(parsed)


def parse_change(value: Any, name: str, limits: Tuple[float, float]) -> float:
    """Reads one slider value. Raises ValueError if it is not a number within `limits`."""
    # bool is a subclass of int in Python, so True would otherwise count as 1.
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number")
    low, high = limits
    # NaN fails this comparison too, so it is rejected here.
    if not low <= value <= high:
        raise ValueError(f"{name} must be between {low:g} and {high:g}")
    return float(value)


def training_limits(
    normalized: np.ndarray, dates: pd.DatetimeIndex, land_mask: np.ndarray, scalers: Dict
) -> Dict[str, Tuple[float, float]]:
    """
    Lowest and highest value of each variable on LAND cells in the training years.

    The scaler's own minimum is no use for temperature: it is 0 C, which comes
    from the blank cells outside Karnataka and not from any real reading.
    """
    in_training = np.isin(dates.year, config.TRAIN_YEARS)
    land_values = normalized[in_training][:, land_mask > 0.5]
    physical = inverse_transform(land_values.astype(np.float64), scalers)
    return {
        var: (float(physical[..., i].min()), float(physical[..., i].max()))
        for i, var in enumerate(config.CHANNELS)
    }


def apply_changes(
    window: np.ndarray,
    land_mask: np.ndarray,
    scalers: Dict,
    limits: Dict[str, Tuple[float, float]],
    rainfall_change_pct: float,
    temperature_change_c: float,
) -> Tuple[np.ndarray, Dict[str, Dict[str, float]]]:
    """
    Returns a changed copy of a normalised (days, H, W, 3) window, plus a report of
    how many values were capped. The window passed in is never modified.

    - Only land cells change. Everything outside Karnataka is left as recorded.
    - A change of 0 skips the variable: no conversion, no capping.
    - Capping limits only what the change adds. A recorded value that was already
      outside the training range is never pulled back into it.
    """
    changed = window.copy()
    land = land_mask > 0.5
    physical = inverse_transform(window.astype(np.float64), scalers)
    report = {}

    for i, var in enumerate(config.CHANNELS):
        change = rainfall_change_pct if var == "rainfall" else temperature_change_c
        original = physical[..., i][:, land]
        capped_count = 0

        if change != 0:
            if var == "rainfall":
                wanted = original * (1 + change / 100)
            else:
                wanted = original + change

            # Stretch the limits to include the recorded value itself, so capping
            # can stop a change part-way but cannot alter what was recorded.
            low, high = limits[var]
            allowed = np.clip(wanted, np.minimum(low, original), np.maximum(high, original))
            capped_count = int(np.count_nonzero(allowed != wanted))

            s_min, s_max = scalers[var]["min"], scalers[var]["max"]
            # Values that did not move keep their exact stored number.
            changed[..., i][:, land] = np.where(
                allowed == original,
                window[..., i][:, land],
                (allowed - s_min) / (s_max - s_min),
            )

        report[var] = {
            "capped_count": capped_count,
            "total_values": int(original.size),
            "capped_percent": round(100 * capped_count / original.size, 2) if original.size else 0.0,
            "limit_min": round(limits[var][0], 2),
            "limit_max": round(limits[var][1], 2),
        }
    return changed, report


def _grids(day: np.ndarray) -> Dict[str, list]:
    return {var: day[..., i].tolist() for i, var in enumerate(config.CHANNELS)}


def build_comparison(
    original: np.ndarray,
    changed: np.ndarray,
    land_mask: np.ndarray,
    forecast_dates: pd.DatetimeIndex,
    cities: Dict[str, Dict],
) -> Dict[str, Any]:
    """
    Turns two (14, H, W, 3) forecasts in mm and C into maps, city series and averages.
    Cells outside Karnataka are 0 in every map.
    """
    mask = land_mask[np.newaxis, ..., np.newaxis] > 0.5
    # float64 so that rounded values print as 27.31 and not 27.309999465942383.
    original = np.where(mask, np.round(original.astype(np.float64), 2), 0.0)
    changed = np.where(mask, np.round(changed.astype(np.float64), 2), 0.0)
    # Taken from the rounded maps, so changed - original always equals difference on screen.
    difference = np.round(changed - original, 2)

    date_strs = [d.strftime("%Y-%m-%d") for d in forecast_dates]
    days = [
        {
            "day_index": d + 1,
            "date": date_strs[d],
            "original_grid": _grids(original[d]),
            "changed_grid": _grids(changed[d]),
            "difference_grid": _grids(difference[d]),
        }
        for d in range(len(date_strs))
    ]

    city_timeseries = {}
    for city, c in cities.items():
        series = {"dates": date_strs}
        for i, var in enumerate(config.CHANNELS):
            series[f"original_{var}"] = original[:, c["y"], c["x"], i].tolist()
            series[f"changed_{var}"] = changed[:, c["y"], c["x"], i].tolist()
            series[f"difference_{var}"] = difference[:, c["y"], c["x"], i].tolist()
        city_timeseries[city] = series

    on_land = difference[:, land_mask > 0.5]  # (14, land cells, 3)
    mean_difference = {
        var: {
            "all_days": round(float(on_land[..., i].mean()), 3),
            "by_day": [round(float(v), 3) for v in on_land[..., i].mean(axis=1)],
        }
        for i, var in enumerate(config.CHANNELS)
    }
    return {"days": days, "city_timeseries": city_timeseries, "mean_difference": mean_difference}
