"""Build a turbine's normal power curve and compare each row against it."""

import pandas as pd

WIND = "Wind speed (m/s)"
POWER = "Power (kW)"
BIN_WIDTH = 0.5   # m/s: 0.0-0.5, 0.5-1.0, ...
MIN_COUNT = 20    # ignore wind bins with too few rows to trust


def wind_bins(wind: pd.Series, bin_width: float = BIN_WIDTH) -> pd.Series:
    """Return the centre of each value's wind bin, e.g. 7.3 -> 7.25 for 0.5 m/s bins."""
    return (wind // bin_width)*bin_width+ bin_width/2


def build_power_curve(
    sensor: pd.DataFrame, bin_width: float = BIN_WIDTH, min_count: int = MIN_COUNT
) -> pd.DataFrame:
    """Typical (median) power for each wind bin.

    Returns a table indexed by wind bin centre, with columns:
      expected_kw - median power of all rows in that bin
      count       - how many rows were in that bin
    Bins with fewer than min_count rows are dropped.
    """
    data = sensor[[WIND, POWER]].dropna()
    centres = wind_bins(data[WIND], bin_width)
    curve = data.groupby(centres)[POWER].agg(expected_kw="median", count="size")
    curve.index.name = "wind_bin_centre"
    return curve[curve["count"] >= min_count]


def add_expected_power(
    sensor: pd.DataFrame, curve: pd.DataFrame, bin_width: float = BIN_WIDTH
) -> pd.DataFrame:
    """Return a copy of sensor with a new column 'expected_kw' from the curve.

    Rows whose wind bin is not in the curve (or whose wind is missing) get NaN.
    """
    out = sensor.copy()
    out["expected_kw"] = wind_bins(out[WIND], bin_width).map(curve["expected_kw"])
    return out


# =============================================================================
# HOW THIS FILE WORKS (explanation notes)
# =============================================================================
# Job: learn what "normal" power is for each wind speed, from the data itself,
# then write that expected power next to every 10-minute row.
#
# Flow:
#   1. wind_bins          -> put every wind speed into a 0.5 m/s "bucket"
#                            and label it by the bucket's centre:
#                            7.3 -> 7.25,  7.6 -> 7.75,  0.2 -> 0.25.
#   2. build_power_curve  -> for each bucket, take the MEDIAN power.
#                            That middle value is the turbine's normal power
#                            for that wind = the middle of the blue band.
#   3. add_expected_power -> look up each row's bucket in the curve and write
#                            the normal power into a new column expected_kw.
#
# Key ideas:
#   - binning:      wind is a smooth number (7.31, 7.32...). Grouping into
#                   buckets gives enough rows per bucket to find a typical value.
#   - // (floor division): 7.3 // 0.5 = 14.0  ->  14 * 0.5 = 7.0 (bucket start)
#                   + 0.25 = 7.25 (bucket centre).
#   - median, not mean: stopped rows (0 kW in strong wind) would pull a MEAN
#                   down. The median ignores a few extreme values, so faults
#                   don't spoil the definition of "normal".
#   - groupby(...).agg(...): split rows by bucket, then compute median + count.
#   - min_count=20: above about 16 m/s there are very few rows, so the median
#                   there is not trustworthy. Those buckets are dropped.
#   - .map(curve["expected_kw"]): look up each row's bucket in the curve,
#                   like VLOOKUP in Excel.
#
# Measured on turbine 1 (0.5 m/s bins, min 20 rows):
#   32 buckets, from 0.25 to 15.75 m/s.
#   Median power is about -1 kW below 2.5 m/s (idle), 34 kW at 3.25 m/s,
#   1,065 kW at 8.25 m/s, and 2,032-2,051 kW from 12.25 m/s up.
#   51,840 of 52,560 rows get an expected_kw (the rest: missing wind, or a
#   bucket with fewer than 20 rows).
#
# Interview answer: "I build the expected power curve from the turbine's own
# data: 0.5 m/s wind bins, median power per bin. The median keeps stopped
# periods from dragging 'normal' down. Then every row gets its expected power,
# so I can compare actual vs expected."
# =============================================================================
