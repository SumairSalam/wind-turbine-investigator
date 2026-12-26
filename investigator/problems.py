"""Find times when a turbine made much less power than expected."""

import pandas as pd

POWER = "Power (kW)"
EXPECTED = "expected_kw"
RATIO = 0.5              # problem if actual < 50% of expected
MIN_EXPECTED_KW = 100    # ignore low wind, where expected power is tiny
HOURS_PER_ROW = 10 / 60  # each row covers 10 minutes = 1/6 hour


def flag_problems(
    df: pd.DataFrame, ratio: float = RATIO, min_expected: float = MIN_EXPECTED_KW
) -> pd.Series:
    """True for rows where expected >= min_expected AND actual < ratio * expected."""

    return (df[EXPECTED] >= min_expected) & (df[POWER] < ratio * df[EXPECTED])


def lost_energy_kwh(df: pd.DataFrame) -> pd.Series:
    """Energy lost in each 10-minute row: (expected - actual) * 1/6 hour, in kWh."""
    return (df[EXPECTED] - df[POWER]) * HOURS_PER_ROW
 


def find_events(
    df: pd.DataFrame, ratio: float = RATIO, min_expected: float = MIN_EXPECTED_KW
) -> pd.DataFrame:
    """Group problem rows that are next to each other into events.

    Returns one row per event with columns:
      start    - time of the first problem row
      end      - end of the last problem row (its time + 10 minutes)
      rows     - number of 10-minute rows in the event
      lost_kwh - energy lost during the event
    """
    flags = flag_problems(df, ratio, min_expected)
    lost = lost_energy_kwh(df)

    # A new event starts every time the flag changes (False->True or True->False).
    event_id = (flags != flags.shift()).cumsum()

    problem = pd.DataFrame(
        {"time": df.index[flags], "event_id": event_id[flags], "lost_kwh": lost[flags]}
    )
    events = problem.groupby("event_id").agg(
        start=("time", "min"),
        last=("time", "max"),
        rows=("time", "size"),
        lost_kwh=("lost_kwh", "sum"),
    )
    events["end"] = events["last"] + pd.Timedelta(minutes=10)
    return events[["start", "end", "rows", "lost_kwh"]].reset_index(drop=True)


# =============================================================================
# HOW THIS FILE WORKS (explanation notes)
# =============================================================================
# Job: compare actual power with expected power (from power_curve.py) and turn
# the bad rows into a list of events with their lost energy.
#
# Flow:
#   1. flag_problems   -> True/False for every row:
#                         expected >= 100 kW  AND  actual < 50% of expected.
#   2. lost_energy_kwh -> energy missing in each row:
#                         (expected - actual) kW x 1/6 hour = kWh.
#   3. find_events     -> problem rows next to each other become ONE event,
#                         with start, end, number of rows and total lost kWh.
#
# Key ideas:
#   - & means AND for whole columns (Python's "and" doesn't work on columns).
#   - MIN_EXPECTED_KW: in low wind, a small dip looks like a big percentage.
#   - kW vs kWh: kW is power (how fast), kWh is energy (how much).
#     700 kW for 10 minutes = 700 x 1/6 = about 117 kWh.
#   - event_id trick: flags.shift() is the previous row's flag. Where the flag
#     changes, (flags != flags.shift()) is True; cumsum() counts those changes,
#     so every run of identical flags gets its own number:
#        flags:    F  T  T  T  F  T  F
#        changed:  T  T  F  F  T  T  T
#        event_id: 1  2  2  2  3  4  5   -> keep only the True rows: events 2, 4
#   - end = last row's time + 10 minutes, because each row covers 10 minutes.
#
# Measured on turbine 1, 2017 (50% rule, expected >= 100 kW):
#   346 problem rows (about 58 hours) in 101 events, 12 of them 1 hour or longer.
#   56.8 MWh lost, about 1% of the 5,578 MWh produced.
#   Biggest event: 2017-01-13 02:40 UTC, 50 rows, 15.3 MWh lost. The status file
#   shows "Rotor sensor A defective" at 02:37 and "High rotor speed nacelle"
#   from 02:42 to 14:10.
#
# Interview answer: "I flag 10-minute rows that made under half the expected
# power, ignoring very low wind, group neighbouring flags into events, and
# report each event's duration and lost energy in kWh."
# =============================================================================
