"""
The start-date rules shared by /api/what-if, /api/forecast/date and /api/predict.
Today is fixed at 24 December 2026 in conftest.py; recorded data runs from
1 January 2010 to 4 February 2011.
"""
import numpy as np
import pandas as pd
import pytest

from api import app as api_app


def what_if(client, date):
    return client.post("/api/what-if", json={
        "start_date": date, "rainfall_change_pct": 0, "temperature_change_c": 0})


def forecast_date(client, date):
    return client.get("/api/forecast/date", query_string={"date": date})


def predict(client, date):
    return client.post("/api/predict", json={"date": date})


every_endpoint = pytest.mark.parametrize("ask", [what_if, forecast_date, predict])


@every_endpoint
def test_exactly_one_year_ahead_works(client, ask):
    assert ask(client, "2027-12-24").status_code == 200


@every_endpoint
def test_one_day_past_a_year_returns_400(client, ask):
    res = ask(client, "2027-12-25")
    assert res.status_code == 400
    assert "2027-12-24" in res.get_json()["error"]  # says which date is allowed


@every_endpoint
def test_first_date_with_30_days_of_history(client, ask):
    assert ask(client, "2010-01-31").status_code == 200
    assert ask(client, "2010-01-30").status_code == 400


@every_endpoint
@pytest.mark.parametrize("bad", ["nan", "hello", "2010-02-30", "9999-12-31", "2010-07-15T12:00"])
def test_bad_dates_return_400(client, ask, bad):
    res = ask(client, bad)
    assert res.status_code == 400
    assert res.get_json()["error"]


def input_days(client, dataset):
    """The first and last recorded day the model was given."""
    data, dates = dataset
    window = client.model.inputs[0][0]
    return tuple(
        str(dates[np.flatnonzero((data == day).all(axis=(1, 2, 3)))[0]].date())
        for day in (window[0], window[-1]))


@every_endpoint
def test_future_date_uses_the_30_days_before_it(client, dataset, ask):
    # 24 December 2010 is the latest 24 December in the test data.
    ask(client, "2026-12-24")
    assert input_days(client, dataset) == ("2010-11-24", "2010-12-23")


@every_endpoint
def test_1_january_uses_the_latest_recorded_december(client, dataset, monkeypatch, ask):
    # End the record on 31 December, as the real one does. The latest 1 January
    # is then a year older than the latest 31 December.
    data, dates = dataset
    monkeypatch.setattr(api_app, "NORMALIZED_TENSOR", data[:365])
    monkeypatch.setattr(api_app, "DATES", dates[:365])
    ask(client, "2027-01-01")
    assert input_days(client, dataset) == ("2010-12-02", "2010-12-31")


@pytest.mark.parametrize("scenario, last_day", [
    ("immediate", "2010-12-24"),  # starts tomorrow, 25 December
    ("upcoming_monsoon", "2010-06-30"),
    ("upcoming_summer", "2010-05-09"),
    ("post_monsoon", "2010-10-14"),
    ("upcoming_winter", "2010-12-19"),
])
def test_outlook_input_ends_the_day_before_it_starts(client, dataset, scenario, last_day):
    client.get("/api/forecast/future", query_string={"scenario": scenario})
    assert input_days(client, dataset)[1] == last_day


def test_a_leap_day_allows_28_february_next_year(client, monkeypatch):
    monkeypatch.setattr(api_app, "today", lambda: pd.Timestamp("2028-02-29"))
    assert what_if(client, "2029-02-28").status_code == 200
    assert what_if(client, "2029-03-01").status_code == 400


def test_health_reports_the_latest_date_for_the_date_pickers(client):
    assert client.get("/api/health").get_json()["latest_start_date"] == "2027-12-24"


def test_predict_forecasts_from_the_date_it_was_given(client):
    body = predict(client, "2010-07-01").get_json()
    assert body["forecast_start_date"] == "2010-07-01"
    assert body == forecast_date(client, "2010-07-01").get_json()


def test_predict_rejects_an_empty_date(client):
    assert predict(client, None).status_code == 400


def test_forecast_without_a_date_starts_today(client):
    body = client.get("/api/forecast/date").get_json()
    assert body["forecast_start_date"] == "2026-12-24"
    assert body["has_ground_truth"] is False
