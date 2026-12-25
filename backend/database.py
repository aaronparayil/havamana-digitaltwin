"""
Saved What-If runs. All database code is in this file.

SQLAlchemy turns the classes below into tables, and Python calls into SQL. The SQL
it writes suits the database in use, so moving from SQLite to MySQL or PostgreSQL
means changing DATABASE_URL, not this code.

    what_if_runs   one row per saved run: its name, date and slider values
    run_results    three rows per run: one each for rainfall, tmax and tmin
"""
import os
from datetime import date, datetime, timezone
from pathlib import Path
from typing import List, Optional

from sqlalchemy import CheckConstraint, Double, ForeignKey, String, UniqueConstraint, create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker, validates

DEFAULT_PATH = Path(__file__).resolve().parent / "instance" / "havamana.db"
NAME_MAX_LENGTH = 80


def utc_now() -> datetime:
    """The time in UTC, to the second. Stored without a timezone label, because
    SQLite and MySQL would drop it."""
    return datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)


class Base(DeclarativeBase):
    # MySQL's plain FLOAT keeps only about 7 digits.
    type_annotation_map = {float: Double()}


class WhatIfRun(Base):
    __tablename__ = "what_if_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[Optional[str]] = mapped_column(String(NAME_MAX_LENGTH))
    created_at: Mapped[datetime] = mapped_column(default=utc_now)
    start_date: Mapped[date]
    rainfall_change_pct: Mapped[float]
    temperature_change_c: Mapped[float]
    # First and last of the 30 recorded days the model read.
    input_start: Mapped[date]
    input_end: Mapped[date]

    # passive_deletes leaves deleting the results to the database (ON DELETE CASCADE).
    results: Mapped[List["RunResult"]] = relationship(
        back_populates="run", cascade="all, delete-orphan", passive_deletes=True, order_by="RunResult.id")

    @validates("name")
    def _check_name(self, _key, name):
        # SQLite does not enforce String(80), so it is checked here.
        if name is not None and len(name) > NAME_MAX_LENGTH:
            raise ValueError(f"name must be at most {NAME_MAX_LENGTH} characters")
        return name


class RunResult(Base):
    __tablename__ = "run_results"
    __table_args__ = (
        UniqueConstraint("run_id", "variable", name="uq_run_results_run_variable"),
        CheckConstraint("variable IN ('rainfall', 'tmax', 'tmin')", name="ck_run_results_variable"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("what_if_runs.id", ondelete="CASCADE"))
    variable: Mapped[str] = mapped_column(String(10))
    mean_change: Mapped[float]  # mm/day for rainfall, degrees C for tmax and tmin
    capped_count: Mapped[int]

    run: Mapped[WhatIfRun] = relationship(back_populates="results")


# Use as `with Session.begin() as session:`. Everything in the block is saved together,
# or nothing is if there is an error. It does not work until init_db has been called,
# so importing this file can never open the real database by accident.
Session = sessionmaker()


def _turn_on_foreign_keys(connection, _record):
    cursor = connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def init_db(url: Optional[str] = None) -> Engine:
    """Connects to `url`, or DATABASE_URL, or the default file, and creates missing tables."""
    url = url or os.environ.get("DATABASE_URL")
    if not url:
        DEFAULT_PATH.parent.mkdir(exist_ok=True)
        url = f"sqlite:///{DEFAULT_PATH.as_posix()}"

    engine = create_engine(url)
    if engine.dialect.name == "sqlite":
        # SQLite ignores foreign keys unless each new connection asks for them.
        event.listen(engine, "connect", _turn_on_foreign_keys)
    Base.metadata.create_all(engine)
    Session.configure(bind=engine)
    return engine
