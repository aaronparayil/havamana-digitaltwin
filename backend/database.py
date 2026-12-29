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
from typing import Any, Dict, List, Optional

from sqlalchemy import CheckConstraint, Double, ForeignKey, String, UniqueConstraint, create_engine, event, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, selectinload, sessionmaker, validates

DEFAULT_PATH = Path(__file__).resolve().parent / "instance" / "havamana.db"
NAME_MAX_LENGTH = 80
VARIABLES = ("rainfall", "tmax", "tmin")


def utc_now() -> datetime:
    """The time in UTC, to the second. Stored without a timezone label, because
    SQLite and MySQL would drop it."""
    return datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)


def clean_name(name: Any) -> Optional[str]:
    """Trims a run's name; an empty one becomes None. Raises ValueError if it cannot be saved."""
    if name is None:
        return None
    if not isinstance(name, str):
        raise ValueError("name must be text")
    name = name.strip()
    # Checked here because SQLite does not enforce the column's length.
    if len(name) > NAME_MAX_LENGTH:
        raise ValueError(f"name must be at most {NAME_MAX_LENGTH} characters")
    try:
        name.encode("utf-8")  # half of an emoji is valid JSON but cannot be stored
    except UnicodeEncodeError:
        raise ValueError("name contains a character that cannot be saved") from None
    return name or None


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
        return clean_name(name)

    def to_dict(self) -> Dict[str, Any]:
        """The run as the API returns it."""
        return {
            "id": self.id,
            "name": self.name,
            "created_at": self.created_at.isoformat() + "Z",  # Z means UTC
            "start_date": self.start_date.isoformat(),
            "rainfall_change_pct": self.rainfall_change_pct,
            "temperature_change_c": self.temperature_change_c,
            "input_start": self.input_start.isoformat(),
            "input_end": self.input_end.isoformat(),
            "results": {
                r.variable: {"mean_change": r.mean_change, "capped_count": r.capped_count} for r in self.results
            },
        }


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


def save_run(results: Dict[str, Dict[str, Any]], **run) -> Dict[str, Any]:
    """Saves one run and its three results together, and returns the saved run."""
    if set(results) != set(VARIABLES):
        raise ValueError("a run needs exactly three results: rainfall, tmax and tmin")
    with Session.begin() as session:
        saved = WhatIfRun(**run, results=[RunResult(variable=v, **results[v]) for v in VARIABLES])
        session.add(saved)
        session.flush()  # sends the rows, which fills in the id and the saved time
        return saved.to_dict()


def list_runs() -> List[Dict[str, Any]]:
    """Every saved run, newest first."""
    # selectinload fetches the results of all runs in one extra query, not one per run.
    query = (select(WhatIfRun).options(selectinload(WhatIfRun.results))
             .order_by(WhatIfRun.created_at.desc(), WhatIfRun.id.desc()))
    with Session() as session:
        return [run.to_dict() for run in session.scalars(query)]


def get_run(run_id: int) -> Optional[Dict[str, Any]]:
    """One saved run, or None if there is no such run."""
    with Session() as session:
        run = session.get(WhatIfRun, run_id)
        return run.to_dict() if run else None


def delete_run(run_id: int) -> bool:
    """Deletes a run and its results. Returns False if there is no such run."""
    with Session.begin() as session:
        run = session.get(WhatIfRun, run_id)
        if run is None:
            return False
        session.delete(run)
        return True
