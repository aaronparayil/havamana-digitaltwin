"""Tests for database.py. Each test gets its own temporary database file."""
from datetime import date, datetime, timezone

import pytest
from sqlalchemy import func, inspect, select, text
from sqlalchemy.dialects import mysql, postgresql
from sqlalchemy.exc import IntegrityError
from sqlalchemy.schema import CreateTable

import database
from database import RunResult, Session, WhatIfRun


def make_run(**overrides):
    values = dict(
        name="Dry July", start_date=date(2024, 7, 1), rainfall_change_pct=-20.0, temperature_change_c=0.0,
        input_start=date(2024, 6, 1), input_end=date(2024, 6, 30),
        results=[
            RunResult(variable="rainfall", mean_change=-0.549, capped_count=0),
            RunResult(variable="tmax", mean_change=-0.035, capped_count=0),
            RunResult(variable="tmin", mean_change=-0.005, capped_count=49),
        ])
    return WhatIfRun(**{**values, **overrides})


def save(run):
    with Session.begin() as session:
        session.add(run)
        session.flush()
        return run.id


def count(table):
    with Session() as session:
        return session.scalar(select(func.count()).select_from(table))


def test_first_start_creates_both_tables(db):
    assert set(inspect(db).get_table_names()) == {"what_if_runs", "run_results"}


def test_starting_again_keeps_saved_runs(db):
    save(make_run())
    database.init_db(str(db.url)).dispose()
    assert count(WhatIfRun) == 1


def test_database_url_chooses_the_database(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DEFAULT_PATH", tmp_path / "instance" / "default.db")
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{(tmp_path / 'chosen.db').as_posix()}")
    database.init_db().dispose()
    assert (tmp_path / "chosen.db").exists()
    assert not database.DEFAULT_PATH.exists()


def test_without_database_url_the_default_file_is_used(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DEFAULT_PATH", tmp_path / "instance" / "default.db")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    database.init_db().dispose()
    assert database.DEFAULT_PATH.exists()


def test_a_run_and_its_three_results_can_be_read_back(db):
    before = database.utc_now()
    run_id = save(make_run())
    with Session() as session:
        run = session.get(WhatIfRun, run_id)
        assert (run.name, run.start_date, run.rainfall_change_pct, run.temperature_change_c) == (
            "Dry July", date(2024, 7, 1), -20.0, 0.0)
        assert (run.input_start, run.input_end) == (date(2024, 6, 1), date(2024, 6, 30))
        assert before <= run.created_at <= datetime.now(timezone.utc).replace(tzinfo=None)
        assert [(r.variable, r.mean_change, r.capped_count) for r in run.results] == [
            ("rainfall", -0.549, 0), ("tmax", -0.035, 0), ("tmin", -0.005, 49)]


def test_name_is_optional_and_at_most_80_characters(db):
    save(make_run(name=None))
    save(make_run(name="x" * 80))
    with pytest.raises(ValueError, match="80"):
        make_run(name="x" * 81)


def test_deleting_a_run_deletes_only_its_own_results(db):
    first, second = save(make_run()), save(make_run())
    with Session.begin() as session:
        session.delete(session.get(WhatIfRun, first))
    with Session() as session:
        assert set(session.scalars(select(RunResult.run_id))) == {second}
    assert count(RunResult) == 3


def test_the_database_itself_enforces_the_link(db):
    # Plain SQL, so this checks the database and not SQLAlchemy.
    run_id = save(make_run())
    with db.begin() as connection:
        connection.execute(text("DELETE FROM what_if_runs WHERE id = :id"), {"id": run_id})
    assert count(RunResult) == 0
    with pytest.raises(IntegrityError), db.begin() as connection:
        connection.execute(text(
            "INSERT INTO run_results (run_id, variable, mean_change, capped_count) VALUES (999, 'tmax', 0, 0)"))


@pytest.mark.parametrize("variables", [["rainfall", "wind"], ["rainfall", "rainfall"]])
def test_one_bad_result_means_nothing_is_saved(db, variables):
    results = [RunResult(variable=v, mean_change=0.0, capped_count=0) for v in variables]
    with pytest.raises(IntegrityError):
        save(make_run(results=results))
    assert count(WhatIfRun) == count(RunResult) == 0


def test_sql_in_a_name_is_saved_as_plain_text(db):
    name = "'; DROP TABLE what_if_runs; --"
    run_id = save(make_run(name=name))
    with Session() as session:
        assert session.get(WhatIfRun, run_id).name == name
    assert count(WhatIfRun) == 1


@pytest.mark.parametrize("dialect", [mysql.dialect(), postgresql.dialect()], ids=["mysql", "postgresql"])
def test_tables_can_be_written_for_other_databases(dialect):
    # Only builds the SQL; no MySQL or PostgreSQL server is used.
    for table in database.Base.metadata.sorted_tables:
        assert "CREATE TABLE" in str(CreateTable(table).compile(dialect=dialect))
