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
