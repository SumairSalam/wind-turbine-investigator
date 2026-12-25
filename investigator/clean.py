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
