"""
Shared test setup: a small synthetic dataset and a stand-in model, so the tests
need neither the 144 MB dataset nor the trained network.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config
from data_pipeline import preprocessor


def _no_real_data(*args, **kwargs):
    raise RuntimeError("tests use synthetic data")


# api.app loads the dataset when it is imported. Block that; its own error
# handling leaves the globals empty and the `client` fixture fills them in.
_real_pipeline = preprocessor.prepare_full_pipeline
preprocessor.prepare_full_pipeline = _no_real_data
from api import app as api_app  # noqa: E402
preprocessor.prepare_full_pipeline = _real_pipeline

import database  # noqa: E402
import what_if  # noqa: E402
from models.baselines import ClimatologyBaseline  # noqa: E402

SCALERS = {
    "rainfall": {"min": 0.0, "max": 100.0},
    "tmax": {"min": 0.0, "max": 45.0},
    "tmin": {"min": 0.0, "max": 30.0},
}


class LastDayModel:
    """Stand-in for the ConvLSTM: repeats the last input day 14 times."""
    def __init__(self):
        self.inputs = []

    def predict(self, inputs, verbose=0):
        self.inputs.append(inputs[0].copy())
        return np.repeat(inputs[0][:, -1:], config.SEQ_LEN_OUT, axis=1)


# "Today" in every test, so the one-year limit never depends on the real date.
TODAY = pd.Timestamp("2026-12-24")


@pytest.fixture(scope="session")
def land_mask():
    mask = np.zeros((config.GRID_HEIGHT, config.GRID_WIDTH), dtype=np.float32)
    mask[2:29, 2:29] = 1.0  # covers every city in KARNATAKA_CITIES
    return mask


@pytest.fixture(scope="session")
def dataset(land_mask):
    """400 days from 1 Jan 2010. As in the real data, rain also falls outside the
    state, while temperature there is 0."""
    rng = np.random.default_rng(0)
    dates = pd.date_range("2010-01-01", periods=400, freq="D")
    shape = (len(dates), config.GRID_HEIGHT, config.GRID_WIDTH)
    data = np.stack([
        rng.uniform(0.0, 0.5, shape),               # 0-50 mm
        rng.uniform(0.6, 0.8, shape) * land_mask,   # 27-36 C
        rng.uniform(0.5, 0.7, shape) * land_mask,   # 15-21 C
    ], axis=-1).astype(np.float32)
    return data, dates


@pytest.fixture(scope="session")
def climatology(dataset):
    data, dates = dataset
    model = ClimatologyBaseline()
    model.fit(data, dates, config.TRAIN_YEARS)
    return model


@pytest.fixture
def db(tmp_path):
    """An empty database in a temporary folder. Tests never open the real one."""
    engine = database.init_db(f"sqlite:///{(tmp_path / 'test.db').as_posix()}")
    yield engine
    engine.dispose()
    database.Session.configure(bind=None)


@pytest.fixture
def client(monkeypatch, dataset, land_mask, climatology):
    data, dates = dataset
    model = LastDayModel()
    monkeypatch.setattr(api_app, "today", lambda: TODAY)
    monkeypatch.setattr(api_app, "CLIMATOLOGY_MODEL", climatology)
    monkeypatch.setattr(api_app, "NORMALIZED_TENSOR", data)
    monkeypatch.setattr(api_app, "DATES", dates)
    monkeypatch.setattr(api_app, "LAND_MASK", land_mask)
    monkeypatch.setattr(api_app, "SCALERS", SCALERS)
    monkeypatch.setattr(api_app, "MODEL", model)
    monkeypatch.setattr(api_app, "TRAINING_LIMITS", what_if.training_limits(data, dates, land_mask, SCALERS))
    test_client = api_app.app.test_client()
    test_client.model = model
    return test_client
