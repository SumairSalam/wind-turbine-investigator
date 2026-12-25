"""Quick demo: load one turbine and print a summary."""

from investigator.load import load_turbine


def main() -> None:
    sensor, status = load_turbine(1)
    print(f"Sensor: {sensor.shape[0]:,} rows x {sensor.shape[1]} columns")
    print(f"Status: {status.shape[0]:,} rows x {status.shape[1]} columns")
    empty = sensor.columns[sensor.isna().all()]
    print(f"Completely empty sensor columns: {len(empty)}")
    print(sensor.iloc[:3, :5])


if __name__ == "__main__":
    main()


# =============================================================================
# HOW THIS FILE WORKS (explanation notes)
# =============================================================================
# Job: a quick demo you can run to see the data loads.
#   python main.py   (or: uv run python main.py)
#
# Flow: load turbine 1 -> print table sizes -> count completely empty sensor
# columns -> print the first 3 rows and 5 columns.
#
# Key ideas:
#   - sensor.shape:         (rows, columns).
#   - f"{n:,}":             prints 52560 as 52,560.
#   - sensor.isna().all():  True for each column where every value is empty.
#   - sensor.iloc[:3, :5]:  first 3 rows, first 5 columns (by position).
#   - if __name__ == "__main__":  main() runs only when this file is started
#                                 directly, not when another file imports it.
# =============================================================================
