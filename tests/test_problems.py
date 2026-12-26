"""Tests for investigator.problems, using small hand-made tables."""

import pandas as pd
import pytest

from investigator.clean import clean_sensor
from investigator.load import ZIP_PATH, load_turbine
from investigator.power_curve import add_expected_power, build_power_curve
from investigator.problems import find_events, flag_problems, lost_energy_kwh


def make_table() -> pd.DataFrame:
    """7 rows, 10 minutes apart, from 14:00 to 15:00."""
    times = pd.date_range("2017-01-01 14:00", periods=7, freq="10min", tz="UTC")
    return pd.DataFrame(
        {
            "Power (kW)":  [700, 0,   100, 300, 800, 0,   0],
            "expected_kw": [700, 700, 700, 700, 800, 800, 50],
        },
        index=times,
    )
#   14:00 fine | 14:10 problem | 14:20 problem | 14:30 problem (300 < 350)
#   14:40 fine | 14:50 problem | 15:00 ignored (expected only 50 kW)


# --- flag_problems (you write this) -----------------------------------------

def test_flag_problems_applies_both_rules():
    flags = flag_problems(make_table())
    assert flags.tolist() == [False, True, True, True, False, True, False]


def test_flag_problems_half_is_not_a_problem():
    df = make_table().iloc[[0]].assign(**{"Power (kW)": [350]})  # exactly 50%
    assert flag_problems(df).tolist() == [False]


# --- lost_energy_kwh (you write this) ---------------------------------------

def test_lost_energy_is_shortfall_times_one_sixth_hour():
    lost = lost_energy_kwh(make_table())
    assert lost.iloc[0] == 0                          # 700 - 700
    assert lost.iloc[1] == pytest.approx(700 / 6)     # 700 kW missing for 10 min


# --- find_events ------------------------------------------------------------

def test_find_events_groups_neighbouring_rows():
    events = find_events(make_table())

    assert len(events) == 2
    first, second = events.iloc[0], events.iloc[1]

    assert first["start"] == pd.Timestamp("2017-01-01 14:10", tz="UTC")
    assert first["end"] == pd.Timestamp("2017-01-01 14:40", tz="UTC")
    assert first["rows"] == 3
    assert first["lost_kwh"] == pytest.approx((700 + 600 + 400) / 6)

    assert second["start"] == pd.Timestamp("2017-01-01 14:50", tz="UTC")
    assert second["rows"] == 1


# --- real data (skipped when the ZIP is missing, e.g. on GitHub) -------------

@pytest.mark.skipif(not ZIP_PATH.exists(), reason="real data not downloaded")
def test_real_turbine_1_events():
    sensor = clean_sensor(load_turbine(1)[0])
    sensor = add_expected_power(sensor, build_power_curve(sensor))
    events = find_events(sensor)

    assert events["rows"].sum() == 346
    assert len(events) == 101
    assert events["lost_kwh"].sum() / 1000 == pytest.approx(56.8, abs=0.05)

    biggest = events.loc[events["lost_kwh"].idxmax()]
    assert biggest["start"] == pd.Timestamp("2017-01-13 02:40", tz="UTC")
    assert biggest["rows"] == 50


# =============================================================================
# HOW THIS FILE WORKS (explanation notes)
# =============================================================================
# Job: prove investigator/problems.py works.
# Run with:  pytest tests/test_problems.py -v
#
# make_table(): 7 rows, 10 minutes apart, chosen so the answer is easy to work
# out by hand (see the comment under it).
#
# The tests:
#   - flag_problems: both rules work (under 50% AND expected >= 100 kW), and
#                    exactly 50% counts as fine ("less than half").
#   - lost_energy_kwh: shortfall x 1/6 hour. pytest.approx allows for tiny
#                    rounding in decimal numbers.
#   - find_events: 14:10-14:40 is one event of 3 rows; 14:50 is a second
#                    event; lost energy adds up correctly.
#   - test_real_turbine_1_events: runs the whole chain on the REAL data:
#                    346 problem rows, 101 events, 56.8 MWh lost, biggest event
#                    at 2017-01-13 02:40 with 50 rows. Skipped without the ZIP.
# =============================================================================
