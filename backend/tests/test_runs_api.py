"""Tests for /api/runs. The `db` fixture gives each test its own temporary database."""
import re
from datetime import datetime

import pytest
from sqlalchemy import event, func, select, text

import config
import database
from api import app as api_app
from database import RunResult, Session, WhatIfRun

INPUTS = {"start_date": "2010-07-01", "rainfall_change_pct": -20, "temperature_change_c": 1}


def save(client, **overrides):
    return client.post("/api/runs", json={**INPUTS, **overrides})


def rows(table):
    with Session() as session:
        return session.scalar(select(func.count()).select_from(table))


# ------------------------------------------------------------- save and read

def test_save_and_read_back(client, db):
    res = save(client, name="Dry July")
    assert res.status_code == 201
    saved = res.get_json()
    assert saved["name"] == "Dry July"
    assert (saved["start_date"], saved["rainfall_change_pct"], saved["temperature_change_c"]) == ("2010-07-01", -20, 1)
    assert (saved["input_start"], saved["input_end"]) == ("2010-06-01", "2010-06-30")
    assert client.get(f"/api/runs/{saved['id']}").get_json() == saved
    assert client.get("/api/runs").get_json() == {"runs": [saved]}


def test_saved_results_match_what_if(client, db):
    what_if = client.post("/api/what-if", json=INPUTS).get_json()
    assert save(client).get_json()["results"] == {
        var: {
            "mean_change": what_if["mean_difference"][var]["all_days"],
            "capped_count": what_if["capping"][var]["capped_count"],
        } for var in config.CHANNELS
    }
    assert rows(RunResult) == 3


def test_results_sent_by_the_browser_are_ignored(client, db):
    honest = save(client).get_json()
    fake = {var: {"mean_change": 999, "capped_count": 999} for var in config.CHANNELS}
    res = save(client, results=fake, mean_difference={"rainfall": {"all_days": 999}}, mean_change=999,
               capping=fake, id=999, created_at="2000-01-01T00:00:00Z", input_start="2000-01-01")
    assert res.status_code == 201
    stored = client.get(f"/api/runs/{res.get_json()['id']}").get_json()
    assert stored["results"] == honest["results"]
    assert stored["input_start"] == "2010-06-01"
    assert stored["id"] != 999
    assert not stored["created_at"].startswith("2000")


def test_saved_time_is_utc_and_ends_in_z(client, db):
    run_id = save(client).get_json()["id"]
    with Session.begin() as session:
        session.get(WhatIfRun, run_id).created_at = datetime(2026, 12, 24, 20, 30, 5)
    assert client.get(f"/api/runs/{run_id}").get_json()["created_at"] == "2026-12-24T20:30:05Z"
    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", save(client).get_json()["created_at"])


def test_list_is_newest_first(client, db):
    ids = [save(client, name=n).get_json()["id"] for n in ("first", "second", "third")]
    with Session.begin() as session:  # make the first one the newest
        session.get(WhatIfRun, ids[0]).created_at = datetime(2030, 1, 1)
    assert [r["name"] for r in client.get("/api/runs").get_json()["runs"]] == ["first", "third", "second"]


def test_empty_list(client, db):
    assert client.get("/api/runs").get_json() == {"runs": []}


def test_list_uses_the_same_number_of_queries_for_any_number_of_runs(client, db):
    queries = []
    event.listen(db, "before_cursor_execute", lambda *args: queries.append(args[2]))

    def queries_to_list():
        queries.clear()
        client.get("/api/runs")
        return len(queries)

    save(client)
    with_one = queries_to_list()
    for _ in range(4):
        save(client)
    assert queries_to_list() == with_one == 2  # one for the runs, one for all their results


# --------------------------------------------------------------------- names

@pytest.mark.parametrize("sent, stored", [
    ("  Dry July  ", "Dry July"), ("", None), ("   ", None), (None, None),
    ("x" * 80, "x" * 80), (" " + "x" * 80 + " ", "x" * 80), ("ಮಳೆ 🌧", "ಮಳೆ 🌧"),
    ("'; DROP TABLE what_if_runs; --", "'; DROP TABLE what_if_runs; --"),
])
def test_names_are_trimmed_and_saved_as_plain_text(client, db, sent, stored):
    run_id = save(client, name=sent).get_json()["id"]
    assert client.get(f"/api/runs/{run_id}").get_json()["name"] == stored


def test_name_can_be_left_out(client, db):
    assert save(client).get_json()["name"] is None


# ----------------------------------------------------- bad input saves nothing

@pytest.mark.parametrize("bad", [
    {"name": "x" * 81}, {"name": 5}, {"name": ["a"]}, {"name": "\ud800"},
    {"start_date": None}, {"start_date": "hello"}, {"start_date": "2010-01-30"}, {"start_date": "2027-12-25"},
    {"rainfall_change_pct": 51}, {"rainfall_change_pct": "10"}, {"temperature_change_c": -3.1},
    {"temperature_change_c": None},
])
def test_bad_input_returns_400_and_saves_nothing(client, db, bad):
    res = save(client, **bad)
    assert res.status_code == 400
    assert res.get_json()["error"]
    assert client.model.inputs == []  # rejected before the model runs
    assert rows(WhatIfRun) == rows(RunResult) == 0


@pytest.mark.parametrize("raw", ["", "not json", "[1, 2]"])
def test_body_that_is_not_a_json_object_returns_400(client, db, raw):
    assert client.post("/api/runs", data=raw).status_code == 400
    assert rows(WhatIfRun) == 0


@pytest.mark.parametrize("variables", [[], ["rainfall", "tmax"], ["rainfall", "tmax", "tmin", "wind"]])
def test_a_run_without_exactly_three_results_is_not_saved(db, variables):
    results = {v: {"mean_change": 0.0, "capped_count": 0} for v in variables}
    with pytest.raises(ValueError, match="rainfall, tmax and tmin"):
        database.save_run(results=results)
    assert rows(WhatIfRun) == 0


# ------------------------------------------------------------ delete and 404s

def test_delete_removes_the_run_and_its_results(client, db):
    first, second = save(client).get_json()["id"], save(client).get_json()["id"]
    res = client.delete(f"/api/runs/{first}")
    assert (res.status_code, res.data) == (204, b"")
    assert client.get(f"/api/runs/{first}").status_code == 404
    assert [r["id"] for r in client.get("/api/runs").get_json()["runs"]] == [second]
    assert rows(RunResult) == 3


@pytest.mark.parametrize("method", ["get", "delete"])
@pytest.mark.parametrize("run_id", ["999", "0", "99999999999999999999"])
def test_a_missing_run_returns_404(client, db, method, run_id):
    res = getattr(client, method)(f"/api/runs/{run_id}")
    assert res.status_code == 404
    assert res.get_json()["error"]


# --------------------------------------------------- model or database missing

def test_without_the_model_saving_returns_503_and_saves_nothing(client, db, monkeypatch):
    save(client, name="earlier")
    monkeypatch.setattr(api_app, "MODEL", None)
    res = save(client)
    assert res.status_code == 503
    assert "model" in res.get_json()["error"]
    assert [r["name"] for r in client.get("/api/runs").get_json()["runs"]] == ["earlier"]  # reading still works


def never_opened(_db_request):
    """The database could not be opened when the backend started."""


def lost_later(request):
    """The database opened, but its tables have since gone."""
    engine = request.getfixturevalue("db")
    with engine.begin() as connection:
        connection.execute(text("DROP TABLE run_results"))
        connection.execute(text("DROP TABLE what_if_runs"))


@pytest.mark.parametrize("break_database", [never_opened, lost_later])
def test_without_the_database_runs_return_503_and_forecasts_still_work(client, request, break_database):
    break_database(request)
    for res in (save(client), client.get("/api/runs"), client.get("/api/runs/1"), client.delete("/api/runs/1")):
        assert res.status_code == 503
        assert "database" in res.get_json()["error"]
    assert client.post("/api/what-if", json=INPUTS).status_code == 200
    assert client.get("/api/forecast/date?date=2010-07-01").status_code == 200
