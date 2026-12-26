"""Tests for investigator.clean, using small hand-made tables."""

import numpy as np
import pandas as pd
import pytest

from investigator.clean import (
    check_regular_10min,
    clean_sensor,
    clean_status,
    drop_empty_columns,
    parse_sensor_times,
)
from investigator.load import ZIP_PATH, load_turbine


def make_sensor() -> pd.DataFrame:
    """Three 10-minute rows, given out of order, with one empty column."""
    return pd.DataFrame(
        {
            "Date and time": ["2017-01-01 00:10:00", "2017-01-01 00:00:00", "2017-01-01 00:20:00"],
            "Wind speed (m/s)": [5.0, 4.0, 6.0],
            "Power (kW)": [300.0, 200.0, np.nan],  # one gap: NOT an empty column
            "Empty sensor": [np.nan, np.nan, np.nan],
        }
    )


# --- drop_empty_columns (you write this) -----------------------------------

def test_drop_empty_columns_removes_only_all_nan():
    out = drop_empty_columns(make_sensor())
    assert "Empty sensor" not in out.columns
    assert "Power (kW)" in out.columns  # has one NaN, but is not empty


def test_drop_empty_columns_does_not_change_input():
    df = make_sensor()
    drop_empty_columns(df)
    assert "Empty sensor" in df.columns


# --- parse_sensor_times (you write this) -----------------------------------

def test_parse_sensor_times_makes_sorted_utc_index():
    out = parse_sensor_times(make_sensor())
    assert out.index.name == "timestamp"
    assert str(out.index.tz) == "UTC"
    assert out.index.is_monotonic_increasing
    assert "Date and time" not in out.columns
    assert out["Wind speed (m/s)"].tolist() == [4.0, 5.0, 6.0]  # rows moved with times


# --- check_regular_10min ----------------------------------------------------

def test_regular_10min_passes():
    check_regular_10min(parse_sensor_times(make_sensor()))


def test_gap_is_detected():
    df = parse_sensor_times(make_sensor()).drop(pd.Timestamp("2017-01-01 00:10", tz="UTC"))
    with pytest.raises(ValueError, match="gaps"):
        check_regular_10min(df)


def test_duplicate_is_detected():
    df = parse_sensor_times(make_sensor())
    df = pd.concat([df, df.iloc[[0]]]).sort_index()
    with pytest.raises(ValueError, match="Duplicate"):
        check_regular_10min(df)


# --- clean_status -----------------------------------------------------------

def make_status() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Timestamp start": ["2017-01-02 06:55:53", "2017-01-01 10:00:00"],
            "Timestamp end": ["2017-01-02 06:58:10", "-"],
            "Duration": ["00:02:17", "-"],
            "Status": ["Stop", "Informational"],
        }
    )


def test_clean_status_handles_dash_and_duration():
    out = clean_status(make_status())

    # sorted by start time: the instant event (Jan 1) comes first
    assert out["is_instant"].tolist() == [True, False]
    assert pd.isna(out.loc[0, "Timestamp end"])
    assert out.loc[1, "Duration"] == pd.Timedelta(minutes=2, seconds=17)
    assert str(out["Timestamp start"].dt.tz) == "UTC"


# --- real data (skipped when the ZIP is missing, e.g. on GitHub) -------------

@pytest.mark.skipif(not ZIP_PATH.exists(), reason="real data not downloaded")
def test_real_turbine_1_cleaning():
    sensor, status = load_turbine(1)
    sensor = clean_sensor(sensor)
    status = clean_status(status)

    assert sensor.shape == (52_560, 161)          # 137 empty columns gone, time -> index
    assert str(sensor.index[0]) == "2017-01-01 00:00:00+00:00"
    assert str(sensor.index[-1]) == "2017-12-31 23:50:00+00:00"
    assert status.shape == (7_365, 10)            # is_instant added
    assert status["is_instant"].sum() == 6_228


# =============================================================================
# HOW THIS FILE WORKS (explanation notes)
# =============================================================================
# Job: prove investigator/clean.py works, using tiny hand-made tables.
# Run with:  pytest tests/test_clean.py -v
#
# make_sensor(): 3 rows, deliberately OUT of time order, with one completely
# empty column and one column (Power) that has just one gap.
#
# The tests:
#   - drop_empty_columns: removes only the all-empty column, keeps Power,
#                         and does not change the original table.
#   - parse_sensor_times: index is named "timestamp", is UTC, is sorted, the
#                         old text column is gone, and the data rows moved
#                         together with their times.
#   - check_regular_10min: passes on clean data; raises ValueError when a row
#                          is removed (gap) or copied (duplicate).
#                          pytest.raises(..., match="gaps") also checks the
#                          error message text.
#   - clean_status: "-" becomes missing, is_instant is True for it, Duration
#                   is 2 min 17 s for the normal event, times are UTC.
#   - test_real_turbine_1_cleaning: runs load -> clean on the REAL data and
#                   checks the measured numbers (52,560 x 161; full year
#                   2017; status 7,365 x 10; 6,228 instant events).
#                   @skipif skips it when the ZIP is missing.
#
# Why small tables? With 3 rows you KNOW the right answer, so a wrong result is
# obvious. The real data (52,560 rows) is checked separately.
# =============================================================================
