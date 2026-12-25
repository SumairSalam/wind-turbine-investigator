"""Clean raw Kelmarsh sensor and status tables loaded by investigator.load."""

import pandas as pd

TIME_COLUMN = "Date and time"


# ---------------------------------------------------------------------------
# Sensor table
# ---------------------------------------------------------------------------

def drop_empty_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Return a copy of df without columns that are completely empty (all NaN)."""
    return df.dropna( axis=1, how="all")

def parse_sensor_times(df: pd.DataFrame) -> pd.DataFrame:
    """Turn the 'Date and time' text column into a UTC DatetimeIndex named 'timestamp'.

    The returned table has no 'Date and time' column any more, and is sorted by time.
    """
    df=df.copy()
    df["timestamp"]= pd.to_datetime(df[TIME_COLUMN], utc=True)
    df=df.drop(columns=TIME_COLUMN)
    return df.set_index("timestamp").sort_index()
   


def check_regular_10min(df: pd.DataFrame) -> None:
    """Raise ValueError if timestamps repeat or are not exactly 10 minutes apart."""
    if df.index.has_duplicates:
        raise ValueError("Duplicate timestamps found")
    steps = df.index.to_series().diff().dropna()
    bad = steps[steps != pd.Timedelta(minutes=10)]
    if not bad.empty:
        raise ValueError(f"{len(bad)} gaps that are not 10 minutes, first at {bad.index[0]}")


def clean_sensor(df: pd.DataFrame) -> pd.DataFrame:
    """Full cleaning for a sensor table: times, empty columns, regularity check."""
    df = parse_sensor_times(df)
    df = drop_empty_columns(df)
    check_regular_10min(df)
    return df


# ---------------------------------------------------------------------------
# Status table
# ---------------------------------------------------------------------------

def clean_status(df: pd.DataFrame) -> pd.DataFrame:
    """Clean a status table.

    - 'Timestamp start' / 'Timestamp end' become UTC datetimes.
    - '-' in 'Timestamp end' means a one-moment event: it becomes NaT (missing),
      and a new column 'is_instant' marks those rows.
    - 'Duration' is recomputed as end - start (NaT for instant events), because
      the original text ("548:13:20") is not a clean time type.
    """
    df = df.copy()
    end_text = df["Timestamp end"].replace("-", pd.NA)

    df["is_instant"] = end_text.isna()
    df["Timestamp start"] = pd.to_datetime(df["Timestamp start"], utc=True)
    df["Timestamp end"] = pd.to_datetime(end_text, utc=True)
    df["Duration"] = df["Timestamp end"] - df["Timestamp start"]

    return df.sort_values("Timestamp start").reset_index(drop=True)


# =============================================================================
# HOW THIS FILE WORKS (explanation notes)
# =============================================================================
# Job: make the raw tables from load.py correct and easy to use. Pure pandas,
# all in memory (no database yet; PostgreSQL comes in a later module).
#
# SENSOR flow - clean_sensor(df):
#   1. parse_sensor_times  -> "Date and time" text becomes real UTC times,
#                             used as the row label (index), sorted by time.
#   2. drop_empty_columns  -> remove columns where EVERY value is empty.
#   3. check_regular_10min -> stop with an error if a time repeats or two rows
#                             are not exactly 10 minutes apart.
#
# STATUS flow - clean_status(df):
#   1. "-" in "Timestamp end" -> missing (pd.NA). It means a one-moment event.
#   2. new column is_instant  -> True for those one-moment events.
#   3. start / end            -> real UTC times (missing end becomes NaT).
#   4. Duration               -> recomputed as end - start (text "548:13:20"
#                                was not a usable time type).
#   5. sort by start time, renumber rows 0, 1, 2...
#
# Key ideas:
#   - df.copy():          never change the caller's table by accident.
#   - axis=1, how="all":  drop COLUMNS only if ALL values are empty.
#                         how="any" would wrongly drop Power (628 gaps).
#   - utc=True:           times are labelled UTC, so no summer-time confusion.
#   - time as index:      lets you write df.loc["2017-03-05"] for one day.
#   - .diff():            time between each row and the one before it.
#   - raise, not fix:     filling gaps silently would invent data.
#
# Measured on turbine 1:
#   sensor 52,560 x 299 -> 52,560 x 161 (137 empty columns dropped, time moved
#   to the index); no duplicates, no gaps.
#   status 7,365 x 9 -> 7,365 x 10 (is_instant added); 6,228 instant events,
#   all "Informational".
#
# Interview answer: "Cleaning turns times into a UTC index, drops completely
# empty columns, checks for a perfect 10-minute grid, and turns the '-' end time
# in the status log into a proper missing value with an is_instant flag."
# =============================================================================
