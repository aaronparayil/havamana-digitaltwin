"""Tests for reading, cleaning, scaling and splitting the climate data, on small made-up grids."""
import json

import numpy as np
import pandas as pd
import pytest
import xarray as xr

import config
from data_pipeline import preprocessor, reader
from data_pipeline.calendar_features import encode_day_of_year
from data_pipeline.sequence_builder import create_sliding_sequences, get_tf_dataset, split_chronologically


@pytest.fixture(autouse=True)
def temporary_files(monkeypatch, tmp_path):
    """The pipeline writes its scaler and cache files. Never let a test overwrite the real ones."""
    monkeypatch.setattr(config, "SCALER_PARAMS_PATH", tmp_path / "scalers.json")
    monkeypatch.setattr(config, "NC_COMBINED_PATH", tmp_path / "fused.nc")


def make_dataset(dates, rainfall, tmax, tmin):
    """Values may be single numbers or (time, 32, 32) arrays."""
    shape = (len(dates), config.GRID_HEIGHT, config.GRID_WIDTH)
    return xr.Dataset(
        {name: (("time", "lat", "lon"), np.broadcast_to(np.asarray(values, dtype=np.float64), shape).copy())
         for name, values in {"rainfall": rainfall, "tmax": tmax, "tmin": tmin}.items()},
        coords={"time": dates,
                "lat": np.linspace(config.LAT_MIN, config.LAT_MAX, config.GRID_HEIGHT),
                "lon": np.linspace(config.LON_MIN, config.LON_MAX, config.GRID_WIDTH)})


# ---------------------------------------------------------------- reading the IMD files

def write_grid(path, year_days, nlat, nlon, value, changes=()):
    grid = np.full((year_days, nlat, nlon), value, dtype=np.float32)
    for index, new in changes:
        grid[index] = new
    grid.tofile(path)


def test_rainfall_file_is_read_with_missing_values_marked(tmp_path):
    path = tmp_path / "rain.grd"
    write_grid(path, 365, reader.RF_NLAT, reader.RF_NLON, 5.0,
               [((0, 0, 0), -999.0), ((1, 0, 0), -0.5), ((364, 128, 134), 80.0)])
    rain = reader.read_imd_rainfall_year(2023, path)
    assert np.isnan(rain[0, 0, 0]) and np.isnan(rain[1, 0, 0])
    assert rain.sel(time="2023-12-31", lat=38.5, lon=100.0).item() == 80.0
    assert rain.sel(time="2023-06-01", lat=12.5, lon=77.5).item() == 5.0


def test_temperature_file_is_read_with_missing_values_marked(tmp_path):
    path = tmp_path / "tmax.GRD"
    write_grid(path, 366, reader.TEMP_NLAT, reader.TEMP_NLON, 30.0,
               [((0, 0, 0), 99.9), ((365, 30, 30), 41.0)])
    tmax = reader.read_imd_temperature_year(2024, path, "tmax")
    assert np.isnan(tmax[0, 0, 0])
    assert len(tmax.time) == 366  # leap year
    assert tmax.sel(time="2024-12-31", lat=37.5, lon=97.5).item() == pytest.approx(41.0)


@pytest.mark.parametrize("read, nlat, nlon", [
    (reader.read_imd_rainfall_year, reader.RF_NLAT, reader.RF_NLON),
    (reader.read_imd_temperature_year, reader.TEMP_NLAT, reader.TEMP_NLON),
])
def test_a_file_of_the_wrong_size_is_rejected(tmp_path, read, nlat, nlon):
    path = tmp_path / "short.grd"
    write_grid(path, 365, nlat, nlon, 1.0)  # one day short for a leap year
    with pytest.raises(ValueError, match="does not match expected"):
        read(2024, path)


@pytest.fixture
def imd_folders(monkeypatch, tmp_path):
    """Files for 2022 and 2023. The 2023 ones have other names, which the reader should still find."""
    for setting, name in [("RAINFALL_DIR", "rain"), ("TMAX_DIR", "tmax"), ("TMIN_DIR", "tmin")]:
        (tmp_path / name).mkdir()
        monkeypatch.setattr(config, setting, tmp_path / name)
    write_grid(tmp_path / "rain/Rainfall_ind2022_rfp25.grd", 365, reader.RF_NLAT, reader.RF_NLON, 1.0)
    write_grid(tmp_path / "rain/other_2023.grd", 365, reader.RF_NLAT, reader.RF_NLON, 2.0)
    for folder, name, warm in [("tmax", "Maxtemp_MaxT_", 32.0), ("tmin", "Mintemp_MinT_", 21.0)]:
        write_grid(tmp_path / folder / f"{name}2022.GRD", 365, reader.TEMP_NLAT, reader.TEMP_NLON, warm)
        write_grid(tmp_path / folder / "other_2023.GRD", 365, reader.TEMP_NLAT, reader.TEMP_NLON, warm + 1)
    return tmp_path


def test_years_are_joined_in_order(imd_folders):
    rain, tmax, tmin = reader.load_all_imd_data(2022, 2023)
    assert len(rain.time) == len(tmax.time) == len(tmin.time) == 730
    assert rain.time.to_index().is_monotonic_increasing
    assert [grid.sel(time=day)[0, 0].item() for grid in (rain, tmax, tmin) for day in ("2022-12-31", "2023-01-01")] \
        == [1, 2, 32, 33, 21, 22]


@pytest.mark.parametrize("folder, variable", [("rain", "rainfall"), ("tmax", "Tmax"), ("tmin", "Tmin")])
def test_a_missing_year_is_reported(imd_folders, folder, variable):
    next((imd_folders / folder).glob("other_2023*")).unlink()
    with pytest.raises(FileNotFoundError, match=f"Missing {variable} file for year 2023"):
        reader.load_all_imd_data(2022, 2023)


def test_no_satellite_file_gives_none(tmp_path):
    assert reader.load_satellite_data() is None
    assert reader.load_satellite_data(tmp_path / "missing.nc") is None


# ---------------------------------------------------------------- the 32 x 32 grid

def slope_grid(lats, lons):
    """A value that rises evenly to the north and east, so any point between cells can be worked out."""
    dates = pd.date_range("2023-01-01", periods=2)
    values = np.broadcast_to(lats[None, :, None] + 2 * lons[None, None, :], (2, len(lats), len(lons)))
    return xr.DataArray(values, coords=[("time", dates), ("lat", lats), ("lon", lons)])


def test_all_three_variables_land_on_the_same_grid():
    rain = slope_grid(reader.RF_LATS, reader.RF_LONS)
    temperature = slope_grid(reader.TEMP_LATS, reader.TEMP_LONS)
    grid = preprocessor.align_and_regrid_dataset(rain, temperature, temperature + 10)
    expected = grid.lat.values[:, None] + 2 * grid.lon.values[None, :]
    assert grid.rainfall.shape == (2, 32, 32)
    assert np.allclose(grid.rainfall, expected) and np.allclose(grid.tmax, expected)
    assert np.allclose(grid.tmin, expected + 10)
    assert (grid.lat.values[0], grid.lat.values[-1]) == (config.LAT_MIN, config.LAT_MAX)


def test_state_outline_covers_karnataka_and_not_its_neighbours():
    mask = preprocessor.get_karnataka_polygon_mask()

    def cell(lat, lon):
        return mask[round((lat - config.LAT_MIN) / 7.0 * 31), round((lon - config.LON_MIN) / 4.6 * 31)]

    assert cell(12.97, 77.59) == cell(12.30, 76.65) == cell(17.33, 76.83) == 1  # Bengaluru, Mysuru, Kalaburagi
    assert cell(13.5, 74.2) == cell(17.4, 78.4) == cell(11.6, 78.1) == 0  # sea, Hyderabad, Salem
    assert set(np.unique(mask)) == {0.0, 1.0}


def test_cells_with_few_readings_are_not_land():
    tmax = np.full((10, 32, 32), 30.0)
    tmax[1:, 7, 24] = np.nan  # Bengaluru has 1 reading in 10
    ds = make_dataset(pd.date_range("2023-01-01", periods=10), 0, tmax, 20)
    outline = preprocessor.get_karnataka_polygon_mask()
    mask = preprocessor.compute_land_mask(ds)
    assert outline[7, 24] == 1 and mask[7, 24] == 0
    assert mask.sum() == outline.sum() - 1


# ---------------------------------------------------------------- missing values

def test_missing_and_negative_rain_become_zero(land_mask):
    rain = np.full((2, 32, 32), 4.0)
    rain[0, 10, 10], rain[1, 10, 10] = np.nan, -3.0
    ds = make_dataset(pd.date_range("2023-01-01", periods=2), rain, 30, 20)
    filled = preprocessor.fill_missing_values(ds, land_mask).rainfall.values
    assert filled[0, 10, 10] == filled[1, 10, 10] == 0
    assert filled[0, 11, 11] == 4


def test_a_missing_temperature_gets_that_days_average(land_mask):
    tmax = np.full((2, 32, 32), 30.0)
    tmax[1] = 40.0
    tmax[:, 10, 10] = np.nan
    ds = make_dataset(pd.date_range("2023-01-01", periods=2), 0, tmax, 20)
    filled = preprocessor.fill_missing_values(ds, land_mask).tmax.values
    assert filled[:, 10, 10].tolist() == [30, 40]  # each day from its own readings
    assert np.all(filled[:, land_mask == 0] == 0)


@pytest.mark.filterwarnings("ignore:Mean of empty slice")
def test_a_day_with_no_temperatures_gets_a_typical_value(land_mask):
    ds = make_dataset(pd.date_range("2023-01-01", periods=1), 0, np.nan, np.nan)
    filled = preprocessor.fill_missing_values(ds, land_mask)
    assert (filled.tmax.values[0, 10, 10], filled.tmin.values[0, 10, 10]) == (32, 22)


# ---------------------------------------------------------------- scaling

@pytest.fixture
def two_periods():
    """2020 is a training year. 2023 is a test year with much bigger values."""
    dates = pd.DatetimeIndex(["2020-01-01", "2020-01-02", "2023-01-01"])
    by_day = [np.array(values).reshape(3, 1, 1) for values in ([0, 50, 500], [20, 40, 60], [10, 20, 35])]
    return make_dataset(dates, *by_day)


def test_scaling_limits_come_from_training_years_only(two_periods):
    scalers = preprocessor.fit_scalers(two_periods, config.TRAIN_YEARS)
    assert {var: (s["min"], s["max"]) for var, s in scalers.items()} \
        == {"rainfall": (0, 50), "tmax": (20, 40), "tmin": (10, 20)}  # nothing from 2023
    assert json.loads(config.SCALER_PARAMS_PATH.read_text()) == scalers


def test_one_extreme_rain_reading_does_not_set_the_limit():
    rain = np.tile([0.0, 10.0], (2, 32, 16))  # half the cells dry, half with 10 mm
    rain[0, 5, 5] = 900.0  # 1 of 2,048 values
    ds = make_dataset(pd.date_range("2020-01-01", periods=2), rain, 30, 20)
    assert preprocessor.fit_scalers(ds, [2020])["rainfall"]["max"] == 10


def test_mostly_dry_data_still_gets_a_usable_limit():
    rain = np.zeros((2, 32, 32))
    rain[0, 5, 5] = 8.0  # so rare that the usual limit would be 0
    ds = make_dataset(pd.date_range("2020-01-01", periods=2), rain, 30, 20)
    assert preprocessor.fit_scalers(ds, [2020])["rainfall"]["max"] == 8


def test_scaled_values_stay_between_0_and_1(two_periods):
    scalers = preprocessor.fit_scalers(two_periods, config.TRAIN_YEARS)
    scaled = preprocessor.normalize_dataset(two_periods, scalers)
    assert scaled.shape == (3, 32, 32, 3)
    assert scaled[:, 0, 0, 0].tolist() == pytest.approx([0, 1, 1])  # 500 mm is held at the limit


def test_scaling_can_be_undone(two_periods):
    scalers = preprocessor.fit_scalers(two_periods, config.TRAIN_YEARS)
    scaled = preprocessor.normalize_dataset(two_periods, scalers)
    before = scaled.copy()
    restored = preprocessor.inverse_transform(scaled, scalers)
    assert restored[:2, 0, 0].ravel().tolist() == pytest.approx([0, 20, 10, 50, 40, 20], abs=1e-3)
    assert np.array_equal(scaled, before)  # the input is not changed
    assert np.array_equal(preprocessor.inverse_transform(scaled), restored)  # reads the saved file


def test_restored_rain_is_never_negative():
    scalers = {var: {"min": 0.0, "max": 10.0} for var in config.CHANNELS}
    assert preprocessor.inverse_transform(np.full((1, 3), -0.5), scalers).tolist() == [[0, -5, -5]]


# ---------------------------------------------------------------- the whole pipeline

def test_pipeline_builds_the_data_once_and_then_uses_its_saved_copy(monkeypatch):
    dates = pd.date_range("2020-01-01", periods=3)

    def national(lats, lons, value):
        return xr.DataArray(np.full((3, len(lats), len(lons)), value),
                            coords=[("time", dates), ("lat", lats), ("lon", lons)])

    loads = []

    def load():
        loads.append(1)
        return (national(reader.RF_LATS, reader.RF_LONS, 5.0),
                national(reader.TEMP_LATS, reader.TEMP_LONS, 30.0),
                national(reader.TEMP_LATS, reader.TEMP_LONS, 20.0))

    monkeypatch.setattr(preprocessor, "load_all_imd_data", load)
    _, first, mask, scalers = preprocessor.prepare_full_pipeline()
    saved, second, saved_mask, _ = preprocessor.prepare_full_pipeline()
    saved.close()  # Windows cannot delete the temporary file while it is open
    assert len(loads) == 1
    assert first.shape == (3, 32, 32, 3)
    assert np.array_equal(first, second) and np.array_equal(mask, saved_mask)
    assert np.array_equal(mask, preprocessor.get_karnataka_polygon_mask())
    assert scalers["tmax"]["max"] == 30


# ---------------------------------------------------------------- calendar

def test_31_december_is_next_to_1_january():
    end, start, mid = encode_day_of_year(pd.DatetimeIndex(["2023-12-31", "2024-01-01", "2023-07-02"]))
    assert start.tolist() == pytest.approx([0, 1])
    assert np.linalg.norm(end - start) < 0.02
    assert np.linalg.norm(mid - start) > 1.99  # half a year away


# ---------------------------------------------------------------- 30 days in, 14 days out

@pytest.fixture(scope="module")
def samples():
    """Real calendar, but each day's value is its position, so every day in a sample can be traced."""
    dates = pd.date_range("2010-01-01", "2025-12-31")
    data = np.arange(len(dates), dtype=np.float32).reshape(-1, 1, 1, 1)
    X, Y, cal_in, cal_out, starts, ends = create_sliding_sequences(data, dates)
    return dates, (X, Y, cal_in, cal_out, starts, ends), split_chronologically(X, Y, cal_in, cal_out, starts)


def dates_in(dates, values):
    return dates[np.unique(values.astype(int))]


def test_each_sample_is_30_days_followed_by_the_next_14(samples):
    dates, (X, Y, cal_in, cal_out, starts, ends), _ = samples
    assert len(X) == len(dates) - 30 - 14 + 1
    assert X[100].ravel().tolist() == list(range(100, 130))
    assert Y[100].ravel().tolist() == list(range(130, 144))
    assert (starts[100], ends[100]) == (dates[130], dates[143])
    assert np.array_equal(cal_in[100], encode_day_of_year(dates[100:130]))
    assert np.array_equal(cal_out[100], encode_day_of_year(dates[130:144]))


def test_samples_are_split_by_year(samples):
    _, (X, *_), splits = samples
    assert {name: sorted(set(split[4].year)) for name, split in splits.items()} \
        == {"train": config.TRAIN_YEARS, "val": config.VAL_YEARS, "test": config.TEST_YEARS}
    assert sum(len(split[0]) for split in splits.values()) == len(X)  # none lost and none used twice


def test_training_never_sees_a_test_year(samples):
    dates, _, splits = samples
    X, Y, *_ = splits["train"]
    assert dates_in(dates, X).max() < pd.Timestamp("2023-01-01")
    assert dates_in(dates, Y).max() < pd.Timestamp("2023-01-01")


def test_overlap_at_the_year_boundaries_is_only_13_samples(samples):
    """Samples are split by their FIRST forecast day. One that starts in late December runs into
    January, so the last 13 of each set share up to 13 days with the next set. Known and small.
    This test fails if the overlap ever grows."""
    dates, _, splits = samples
    for earlier, first_day_of_next in [("train", "2021-01-01"), ("val", "2023-01-01")]:
        last_day = dates[splits[earlier][1][:, -1].ravel().astype(int)]
        assert (last_day >= first_day_of_next).sum() == 13
        assert last_day.max() == pd.Timestamp(first_day_of_next) + pd.Timedelta(days=12)


def test_batches_keep_inputs_and_answers_together(samples):
    _, (X, Y, cal_in, cal_out, *_), _ = samples
    batches = list(get_tf_dataset(X[:40], Y[:40], cal_in[:40], cal_out[:40], batch_size=16, shuffle=True))
    assert [len(answers) for _, answers in batches] == [16, 16, 8]
    seen = []
    for (inputs, _, _), answers in batches:
        # The forecast starts the day after the input ends, even after shuffling.
        assert np.array_equal(inputs[:, -1, 0, 0, 0] + 1, answers[:, 0, 0, 0, 0])
        seen += inputs[:, 0, 0, 0, 0].numpy().tolist()
    assert sorted(seen) == list(range(40)) and seen != sorted(seen)
