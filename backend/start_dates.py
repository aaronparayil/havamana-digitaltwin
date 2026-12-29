"""
Which forecast start dates the API accepts. Every endpoint that takes a date uses
these rules, so they cannot disagree. The limit itself is config.MAX_YEARS_AHEAD.
"""
import re
from datetime import datetime
from typing import Any

import pandas as pd

import config


def latest_start_date(today: pd.Timestamp) -> pd.Timestamp:
    """The last allowed start date. From 29 February this is 28 February next year."""
    return today + pd.DateOffset(years=config.MAX_YEARS_AHEAD)


def parse_start_date(value: Any, name: str, earliest: pd.Timestamp, today: pd.Timestamp) -> pd.Timestamp:
    """
    Reads a strict YYYY-MM-DD date. Raises ValueError, with a message for the user,
    if it is invalid or out of range. `name` is what the request calls the field.
    """
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError(f"{name} must be a date in YYYY-MM-DD format")
    try:
        # datetime, not pandas: pandas cannot hold years such as 9999.
        parsed = datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        raise ValueError(f"{name} {value} is not a real calendar date") from None
    if parsed < earliest.to_pydatetime():
        raise ValueError(
            f"{name} {value} is too early: the model needs {config.SEQ_LEN_IN} days of history, "
            f"so the earliest date is {earliest:%Y-%m-%d}"
        )
    latest = latest_start_date(today)
    if parsed > latest.to_pydatetime():
        raise ValueError(f"{name} {value} is too far ahead: the latest date is {latest:%Y-%m-%d}")
    return pd.Timestamp(parsed)
