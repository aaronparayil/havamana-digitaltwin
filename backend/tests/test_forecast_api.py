"""
Tests for the older endpoints: health, map details, accuracy results, date forecasts,
seasonal outlooks and /api/predict.
"""
import json

import numpy as np
import pandas as pd
import pytest
import xarray as xr

import config
from conftest import SCALERS, TODAY, LastDayModel, api_app

RECORDED = "2010-07-01"  # inside the test data, with 14 recorded days after it


def real_values(cells):
    return np.asarray(cells) * [SCALERS[var]["max"] for var in config.CHANNELS]


# ---------------------------------------------------------------- /api/health

def test_health_reports_the_loaded_model_and_dates(client):
    body = client.get("/api/health").get_json()
    assert body["status"] == "healthy" and body["model_loaded"] is True
    assert body["temporal_range"] == {"start": "2010-01-01", "end": "2011-02-04"}
    assert (body["input_sequence_days"], body["lookahead_days"]) == (30, 14)


def test_health_says_so_when_there_is_no_model(client, monkeypatch):
    monkeypatch.setattr(api_app, "MODEL", None)
    monkeypatch.setattr(api_app, "DATES", None)
    res = client.get("/api/health")
    assert res.status_code == 200 and res.get_json()["model_loaded"] is False


# ---------------------------------------------------------------- /api/spatial-metadata

def test_map_details_describe_the_grid(client, land_mask):
    body = client.get("/api/spatial-metadata").get_json()
    assert len(body["latitudes"]) == len(body["longitudes"]) == 32
    assert (body["latitudes"][0], body["latitudes"][-1]) == (11.5, 18.5)
    assert (body["longitudes"][0], body["longitudes"][-1]) == (74.0, 78.6)
    assert np.array_equal(body["land_mask"], land_mask)
    assert body["grid_resolution"] == "0.226°"


@pytest.mark.parametrize("city", api_app.KARNATAKA_CITIES)
def test_each_city_uses_its_nearest_cell_inside_the_state(client, city):
    from data_pipeline.preprocessor import get_karnataka_polygon_mask
    body = client.get("/api/spatial-metadata").get_json()
    place = body["cities"][city]
    assert place["y"] == np.argmin(np.abs(np.array(body["latitudes"]) - place["lat"]))
    assert place["x"] == np.argmin(np.abs(np.array(body["longitudes"]) - place["lon"]))
    assert get_karnataka_polygon_mask()[place["y"], place["x"]] == 1


def test_map_details_work_before_the_data_is_loaded(client, monkeypatch):
    monkeypatch.setattr(api_app, "LAND_MASK", None)
    res = client.get("/api/spatial-metadata")
    assert res.status_code == 200 and np.shape(res.get_json()["land_mask"]) == (32, 32)


# ---------------------------------------------------------------- /api/metrics

def test_metrics_returns_the_saved_results(client, monkeypatch, tmp_path):
    path = tmp_path / "metrics.json"
    path.write_text(json.dumps({"ConvLSTM2D": {"variables": {"tmin": {"MAE": 0.5}}}}))
    monkeypatch.setattr(config, "METRICS_SAVE_PATH", path)
    res = client.get("/api/metrics")
    assert res.status_code == 200
    assert res.get_json()["ConvLSTM2D"]["variables"]["tmin"]["MAE"] == 0.5


def test_metrics_never_invents_results(client, monkeypatch, tmp_path):
    monkeypatch.setattr(config, "METRICS_SAVE_PATH", tmp_path / "missing.json")
    res = client.get("/api/metrics")
    assert res.status_code == 404
    assert res.get_json()["status"] == "pending_evaluation"
    assert "ConvLSTM2D" not in res.get_json()


def test_the_results_in_the_project_are_complete():
    """The file the Comparisons page shows: four models, three variables, 14 days."""
    results = json.loads(config.METRICS_SAVE_PATH.read_text(encoding="utf-8"))
    assert set(results) == {"ConvLSTM2D", "Persistence", "Climatology", "LinearTrend"}
    for model in results.values():
        assert set(model["variables"]) == set(config.CHANNELS)
        assert len(model["lead_time_metrics"]) == 14
        for var in config.CHANNELS:
            # The average of the 14 daily errors has to equal the overall error.
            daily = [day[var]["MAE"] for day in model["lead_time_metrics"].values()]
            assert np.mean(daily) == pytest.approx(model["variables"][var]["MAE"], abs=0.002)


# ---------------------------------------------------------------- /api/forecast/date

def forecast(client, day):
    return client.get("/api/forecast/date", query_string={"date": day})


def test_a_recorded_date_comes_with_the_actual_weather(client, dataset, land_mask):
    data, dates = dataset
    body = forecast(client, RECORDED).get_json()
    at = dates.get_loc(RECORDED)
    assert np.array_equal(client.model.inputs[0][0], data[at - 30 : at])  # nothing from the forecast days
    assert body["has_ground_truth"] is True and len(body["days"]) == 14
    day = body["days"][3]
    predicted = real_values(data[at - 1])[..., 1] * land_mask  # the stand-in model repeats the last day
    actual = real_values(data[at + 3])[..., 1] * land_mask
    assert day["date"] == "2010-07-04"
    assert np.allclose(day["forecast_grid"]["tmax"], predicted, atol=0.006)
    assert np.allclose(day["actual_grid"]["tmax"], actual, atol=0.006)
    assert np.allclose(day["error_grid"]["tmax"], np.abs(predicted - actual), atol=0.006)


def test_city_values_match_the_map(client):
    body = forecast(client, RECORDED).get_json()
    city, cell = body["city_timeseries"]["Mysuru"], api_app.KARNATAKA_CITIES["Mysuru"]
    for var in config.CHANNELS:
        for kind, grid in [("pred", "forecast_grid"), ("actual", "actual_grid")]:
            from_map = [day[grid][var][cell["y"]][cell["x"]] for day in body["days"]]
            assert city[f"{kind}_{var}"] == pytest.approx(from_map, abs=0.011)


def test_window_scores_are_the_average_error_on_land(client, dataset, land_mask):
    data, dates = dataset
    at, land = dates.get_loc(RECORDED), land_mask == 1
    scores = forecast(client, RECORDED).get_json()["window_skill"]
    for label, days in [("first_3_days", 3), ("all_14_days", 14)]:
        errors = np.abs(data[at - 1] - data[at : at + days])[:, land].mean(axis=(0, 1)) * [100, 45, 30]
        for expected, var in zip(errors, config.CHANNELS):
            assert scores[label][var]["ConvLSTM2D"] == pytest.approx(expected, abs=0.002)
            # The stand-in model does the same as persistence, so they must score the same.
            assert scores[label][var]["ConvLSTM2D"] == scores[label][var]["Persistence"]


@pytest.mark.parametrize("day", ["2011-02-04", "2026-07-01"])  # too few days left, and past the record
def test_no_scores_without_14_recorded_days(client, day):
    body = forecast(client, day).get_json()
    assert body["has_ground_truth"] is False and body["window_skill"] is None
    assert "actual_grid" not in body["days"][0]
    assert body["city_timeseries"]["Mysuru"]["actual_tmax"] is None


def test_no_date_means_today(client):
    body = client.get("/api/forecast/date").get_json()
    assert body["forecast_start_date"] == TODAY.strftime("%Y-%m-%d")


def test_without_a_model_the_date_forecast_blends_the_baselines(client, monkeypatch, dataset, climatology):
    data, dates = dataset
    monkeypatch.setattr(api_app, "MODEL", None)
    got = forecast(client, RECORDED).get_json()["city_timeseries"]["Mysuru"]["pred_tmax"][0]
    last_day = data[dates.get_loc(RECORDED) - 1, 4, 18, 1]
    normal = climatology.climatology_map[pd.Timestamp(RECORDED).dayofyear][4, 18, 1]
    assert got == pytest.approx((0.6 * last_day + 0.4 * normal) * 45, abs=0.01)


# ---------------------------------------------------------------- /api/forecast/future and /latest

@pytest.mark.parametrize("scenario, start", [
    ("immediate", "2026-12-25"),  # "today" is 24 December 2026
    ("upcoming_monsoon", "2027-07-01"),
    ("upcoming_summer", "2027-05-10"),
    ("post_monsoon", "2027-10-15"),
    ("upcoming_winter", "2027-12-20"),  # 20 December 2026 has passed
])
def test_outlooks_start_on_the_next_such_date(client, scenario, start):
    body = client.get("/api/forecast/future", query_string={"scenario": scenario}).get_json()
    assert body["forecast_start_date"] == start == body["days"][0]["date"]
    assert body["forecast_end_date"] == (pd.Timestamp(start) + pd.Timedelta(days=13)).strftime("%Y-%m-%d")


def test_monsoon_outlook_reads_the_30_days_before_1_july(client, dataset):
    data, dates = dataset
    client.get("/api/forecast/future", query_string={"scenario": "upcoming_monsoon"})
    end = dates.get_loc("2010-06-30") + 1
    assert np.array_equal(client.model.inputs[0][0], data[end - 30 : end])


def test_anomaly_is_the_forecast_minus_the_normal(client):
    day = client.get("/api/forecast/future").get_json()["days"][5]
    for var in config.CHANNELS:
        gap = np.array(day["forecast_grid"][var]) - np.array(day["climatology_grid"][var])
        assert np.allclose(day["anomaly_grid"][var], gap, atol=0.011)


def test_outlook_without_a_model_still_answers(client, monkeypatch):
    monkeypatch.setattr(api_app, "MODEL", None)
    res = client.get("/api/forecast/future")
    assert res.status_code == 200 and len(res.get_json()["days"]) == 14


def test_latest_is_the_same_as_the_future_forecast(client):
    latest = client.get("/api/forecast/latest")
    assert latest.status_code == 200
    assert latest.get_json() == client.get("/api/forecast/future").get_json()
    assert client.get("/api/forecast/latest?scenario=banana").status_code == 400


@pytest.mark.parametrize("url", ["/api/forecast/date", "/api/forecast/future", "/api/forecast/latest"])
def test_forecasts_say_so_when_there_is_no_data(client, monkeypatch, url):
    monkeypatch.setattr(api_app, "DATES", None)
    res = client.get(url)
    assert res.status_code == 500 and res.get_json() == {"error": "Dataset not loaded"}


# ---------------------------------------------------------------- the calendar rules behind the outlooks

@pytest.mark.parametrize("after, expected", [
    ("2026-06-30", "2026-07-01"),
    ("2026-07-01", "2026-07-01"),  # the day itself counts
    ("2026-07-02", "2027-07-01"),
])
def test_next_occurrence(after, expected):
    assert api_app.get_next_occurrence(7, 1, pd.Timestamp(after)) == pd.Timestamp(expected)


def test_next_29_february_falls_back_in_a_short_year():
    assert api_app.get_next_occurrence(2, 29, pd.Timestamp("2027-01-01")) == pd.Timestamp("2027-02-28")


# ---------------------------------------------------------------- /api/predict

def sequence(shape=(30, 32, 32, 3), value=0.5):
    return np.full(shape, value).tolist()


@pytest.mark.parametrize("shape", [(30, 32, 32, 3), (1, 30, 32, 32, 3)])
def test_predict_accepts_a_sequence(client, shape):
    body = client.post("/api/predict", json={"sequence": sequence(shape), "end_date": "2010-06-30"}).get_json()
    assert body["prediction_shape"] == [14, 32, 32, 3]
    assert [body[f"forecast_{var}_mean"] for var in config.CHANNELS] == pytest.approx([50, 22.5, 15])


def test_predict_works_without_a_model(client, monkeypatch):
    monkeypatch.setattr(api_app, "MODEL", None)
    body = client.post("/api/predict", json={"sequence": sequence(value=0.2)}).get_json()
    assert body["forecast_rainfall_mean"] == pytest.approx(20)


@pytest.mark.parametrize("body", [
    {}, None, [1, 2], {"sequence": "words"}, {"sequence": []},
    {"sequence": sequence((30, 32, 32, 2))},
    {"sequence": sequence(), "end_date": "rubbish"},
])
def test_predict_rejects_bad_input(client, body):
    res = client.post("/api/predict", json=body)
    assert res.status_code == 400 and res.get_json()["error"]


# Known bugs, not fixed yet. strict=True makes these tests fail once the bug is fixed,
# as a reminder to remove the mark.
known_bug = pytest.mark.xfail(strict=True, raises=AssertionError, reason="known bug, see the bug log")


@known_bug
@pytest.mark.parametrize("body", [5, "date", ["date"]])
def test_predict_rejects_json_that_is_not_an_object(client, body):
    assert client.post("/api/predict", json=body).status_code == 400


@known_bug
def test_predict_rejects_values_that_are_not_numbers(client):
    bad = sequence()
    bad[-1][0][0][0] = float("nan")
    # Answering 200 with NaN inside is not valid JSON, so a browser cannot read it.
    assert client.post("/api/predict", json={"sequence": bad}).status_code == 400


# ---------------------------------------------------------------- starting up

@pytest.fixture
def startup(client, monkeypatch, dataset, land_mask, tmp_path):
    """Runs the real start-up steps on the made-up data."""
    data, dates = dataset
    loaded = xr.Dataset(coords={"time": dates})
    monkeypatch.setattr(api_app, "prepare_full_pipeline", lambda: (loaded, data, land_mask, SCALERS))
    monkeypatch.setattr(config, "MODEL_SAVE_PATH", tmp_path / "model.keras")
    monkeypatch.setattr(api_app, "DATASET", None)
    monkeypatch.setattr(api_app, "MODEL", None)
    return monkeypatch


def test_startup_loads_the_model_when_there_is_one(client, startup, land_mask):
    config.MODEL_SAVE_PATH.write_text("stand-in")
    model = LastDayModel()
    startup.setattr(api_app, "load_trained_model", lambda path, land_mask: model)
    api_app.initialize_service()
    assert api_app.MODEL is model
    assert client.get("/api/health").get_json()["model_loaded"] is True


def test_startup_without_a_model_does_not_claim_one(client, startup):
    api_app.initialize_service()
    assert client.get("/api/health").get_json()["model_loaded"] is False


def test_startup_survives_missing_data(client, startup):
    def missing():
        raise FileNotFoundError("no dataset")
    startup.setattr(api_app, "prepare_full_pipeline", missing)
    api_app.initialize_service()
    assert client.get("/api/health").status_code == 200
