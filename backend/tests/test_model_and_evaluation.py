"""
Tests for the model's own layers and loss, loading the saved model, and the evaluation
script. Nothing here trains the model or writes to the real saved_models and outputs folders.
"""
import json
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
import tensorflow as tf
import xarray as xr

import config
import evaluate
from api.app import KARNATAKA_CITIES
from conftest import SCALERS
from evaluation import visualizations
from models import convlstm_model as cm
from training.trainer import ClimateModelTrainer


# ---------------------------------------------------------------- layers

def test_layers_repeat_broadcast_pick_and_clip():
    frame = np.arange(8, dtype=np.float32).reshape(1, 2, 2, 2)
    repeated = cm.TemporalRepeat(seq_len_out=3)(frame).numpy()
    assert repeated.shape == (1, 3, 2, 2, 2) and all(np.array_equal(repeated[:, t], frame) for t in range(3))

    calendar = np.array([[[0.1, 0.2], [0.3, 0.4]]], dtype=np.float32)
    spread = cm.BroadcastCalendar(height=4, width=5)(calendar).numpy()
    assert spread.shape == (1, 2, 4, 5, 2) and np.all(spread[0, 1, :, :, 0] == np.float32(0.3))

    days = np.arange(3, dtype=np.float32).reshape(1, 3, 1, 1, 1)
    assert cm.LastTimestep()(days).numpy().ravel().tolist() == [2]
    assert cm.ClipToUnitRange()(np.array([-0.5, 0.5, 1.5], dtype=np.float32)).numpy().tolist() == [0, 0.5, 1]


# ---------------------------------------------------------------- loss

def cells(rain, tmax, tmin):
    """One sample, one day, a 1 x 2 grid."""
    return tf.constant(np.stack([rain, tmax, tmin], axis=-1).reshape(1, 1, 1, 2, 3), dtype=tf.float32)


def test_loss_by_hand():
    # Every value is 0.1 out, so each square is 0.01. Rainy cells count 6 times and dry ones twice.
    loss = cm.WeightedClimateLoss(land_mask=[[1, 1]])
    truth = cells([0.5, 0.0], [0.5, 0.5], [0.5, 0.5])
    guess = cells([0.6, 0.1], [0.6, 0.6], [0.6, 0.6])
    # (0.06 + 0.02 rain + 4 x 0.01 temperature) / 6 values = 0.02
    assert float(loss(truth, guess)) == pytest.approx(0.02, abs=1e-6)


def test_loss_ignores_cells_outside_the_state():
    loss = cm.WeightedClimateLoss(land_mask=[[1, 0]])
    truth = cells([0.5, 0.5], [0.5, 0.5], [0.5, 0.5])
    guess = cells([0.5, 0.9], [0.5, 0.9], [0.5, 0.9])  # only the outside cell is wrong
    assert float(loss(truth, guess)) == 0


# ---------------------------------------------------------------- the network

def model_inputs(seed=0):
    rng = np.random.default_rng(seed)
    return [rng.random((1, 30, 32, 32, 3)).astype(np.float32),
            rng.uniform(-1, 1, (1, 30, 2)).astype(np.float32),
            rng.uniform(-1, 1, (1, 14, 2)).astype(np.float32)]


def test_a_new_network_gives_14_days_between_0_and_1(land_mask):
    model = cm.build_convlstm_model(land_mask=land_mask, filters=2)
    result = model.predict(model_inputs(), verbose=0)
    assert result.shape == (1, 14, 32, 32, 3)
    assert result.min() >= 0 and result.max() <= 1


@pytest.mark.skipif(not config.MODEL_SAVE_PATH.exists(), reason="no saved model on this computer")
def test_the_saved_model_loads_the_same_both_ways(land_mask, monkeypatch):
    """load_trained_model has a second way for other Keras versions. Both must give the same forecast."""
    normal = cm.load_trained_model(config.MODEL_SAVE_PATH, land_mask=land_mask).predict(model_inputs(), verbose=0)

    def other_version(*args, **kwargs):
        raise TypeError("saved by another Keras version")
    monkeypatch.setattr(tf.keras.models, "load_model", other_version)
    rebuilt = cm.load_trained_model(config.MODEL_SAVE_PATH, land_mask=land_mask).predict(model_inputs(), verbose=0)
    assert normal.shape == (1, 14, 32, 32, 3)
    assert np.allclose(normal, rebuilt, atol=1e-5)


# ---------------------------------------------------------------- training set-up, with a stand-in network

def test_training_keeps_the_best_version_by_validation_error(tmp_path, monkeypatch):
    class StandIn:
        def fit(self, train, validation_data, epochs, callbacks, verbose):
            self.sizes = [sum(len(y) for _, y in ds) for ds in (train, validation_data)]
            self.epochs, self.callbacks = epochs, callbacks
            return SimpleNamespace(history={"loss": [2, 1], "val_loss": [3, 2]})

        def save(self, path):
            self.saved_to = path

    def data(count):
        return (np.zeros((count, 30, 2, 2, 3), "float32"), np.zeros((count, 14, 2, 2, 3), "float32"),
                np.zeros((count, 30, 2), "float32"), np.zeros((count, 14, 2), "float32"))

    model = StandIn()
    trainer = ClimateModelTrainer(model=model, save_path=tmp_path / "model.keras")
    real_plot = trainer.plot_learning_curves
    monkeypatch.setattr(trainer, "plot_learning_curves", lambda: real_plot(tmp_path / "curves.png"))
    trainer.train(data(5), data(3), epochs=2, batch_size=2)
    assert model.sizes == [5, 3] and model.epochs == 2
    assert {callback.monitor for callback in model.callbacks} == {"val_loss"}
    stop = next(c for c in model.callbacks if isinstance(c, tf.keras.callbacks.EarlyStopping))
    assert stop.restore_best_weights is True
    assert model.saved_to == tmp_path / "model.keras"
    assert (tmp_path / "curves.png").stat().st_size > 0


# ---------------------------------------------------------------- the evaluation script

def test_the_charts_use_the_same_city_cells_as_the_api():
    assert {city: (c["y"], c["x"]) for city, c in visualizations.CITIES.items()} \
        == {city: (c["y"], c["x"]) for city, c in KARNATAKA_CITIES.items()}


@pytest.fixture
def evaluation(monkeypatch, tmp_path, land_mask):
    """100 made-up days around July 2024, and output folders that are temporary."""
    dates = pd.date_range("2024-06-01", periods=100)
    data = np.random.default_rng(3).random((100, 32, 32, 3)).astype(np.float32)
    monkeypatch.setattr(evaluate, "prepare_full_pipeline",
                        lambda: (xr.Dataset(coords={"time": dates}), data, land_mask, SCALERS))
    monkeypatch.setattr(config, "TRAIN_YEARS", [2024])
    monkeypatch.setattr(config, "METRICS_SAVE_PATH", tmp_path / "metrics.json")
    monkeypatch.setattr(config, "MODEL_SAVE_PATH", tmp_path / "model.keras")
    monkeypatch.setattr(config, "FIGURES_DIR", tmp_path)
    return tmp_path


def test_evaluation_scores_all_four_models_and_saves_the_charts(evaluation, monkeypatch):
    class RepeatsTheLastDay:
        def predict(self, inputs, batch_size, verbose):
            return np.repeat(inputs[0][:, -1:], 14, axis=1)

    config.MODEL_SAVE_PATH.write_text("stand-in")
    monkeypatch.setattr(evaluate, "load_trained_model", lambda path, land_mask: RepeatsTheLastDay())
    evaluate.main()
    results = json.loads(config.METRICS_SAVE_PATH.read_text())
    assert list(results) == ["ConvLSTM2D", "Persistence", "Climatology", "LinearTrend"]
    assert all(result["sample_count"] == 57 for result in results.values())  # 100 - 30 - 14 + 1
    # The stand-in does exactly what persistence does, so a fair comparison gives equal scores.
    assert results["ConvLSTM2D"]["variables"] == results["Persistence"]["variables"]
    assert results["Climatology"]["variables"] != results["Persistence"]["variables"]
    assert len(list(evaluation.glob("*.png"))) == 8


def test_evaluation_without_a_model_saves_no_results(evaluation):
    evaluate.main()
    assert not config.METRICS_SAVE_PATH.exists()
