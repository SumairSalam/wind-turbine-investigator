"""Tests for investigator.power_curve, using small hand-made tables."""

import numpy as np
import pandas as pd

from investigator.power_curve import add_expected_power, build_power_curve, wind_bins

WIND = "Wind speed (m/s)"
POWER = "Power (kW)"


# --- wind_bins (you write this) ---------------------------------------------

def test_wind_bins_gives_bucket_centres():
    wind = pd.Series([0.2, 7.3, 7.6, 8.0])
    assert wind_bins(wind, 0.5).tolist() == [0.25, 7.25, 7.75, 8.25]


def test_wind_bins_keeps_missing_as_missing():
    out = wind_bins(pd.Series([np.nan, 5.1]), 0.5)
    assert pd.isna(out.iloc[0])
    assert out.iloc[1] == 5.25


# --- build_power_curve -------------------------------------------------------

def make_sensor() -> pd.DataFrame:
    """Bucket 7.25 has 4 normal rows and 1 stopped row; bucket 9.25 has only 1 row."""
    return pd.DataFrame(
        {
            WIND: [7.1, 7.2, 7.3, 7.4, 7.45, 9.3, np.nan],
            POWER: [700, 710, 720, 730, 0, 1400, 500],
        }
    )


def test_curve_uses_median_so_stopped_row_does_not_spoil_it():
    curve = build_power_curve(make_sensor(), bin_width=0.5, min_count=1)
    # values 0, 700, 710, 720, 730 -> median 710 (a mean would be 572)
    assert curve.loc[7.25, "expected_kw"] == 710
    assert curve.loc[7.25, "count"] == 5


def test_curve_drops_small_bins_and_missing_wind():
    curve = build_power_curve(make_sensor(), bin_width=0.5, min_count=2)
    assert list(curve.index) == [7.25]  # 9.25 has 1 row; NaN wind ignored


# --- add_expected_power (you write this) -------------------------------------

def test_add_expected_power_looks_up_each_row():
    sensor = make_sensor()
    curve = build_power_curve(sensor, bin_width=0.5, min_count=2)
    out = add_expected_power(sensor, curve, bin_width=0.5)

    assert out["expected_kw"].iloc[0] == 710        # bucket 7.25 is in the curve
    assert pd.isna(out["expected_kw"].iloc[5])      # bucket 9.25 was dropped
    assert pd.isna(out["expected_kw"].iloc[6])      # wind missing
    assert "expected_kw" not in sensor.columns      # original not changed
