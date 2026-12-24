"""Load Kelmarsh SCADA files straight from the ZIP, without unzipping."""

import zipfile
from pathlib import Path

import pandas as pd

ZIP_PATH = Path("data/raw/Kelmarsh_SCADA_2017_3083.zip")

# Each CSV starts with 9 comment lines; the header is on line 10.
# The header line itself starts with "#", so pandas' comment="#" would
# throw the header away. Skipping exactly 9 lines keeps it.
COMMENT_LINES = 9


def find_turbine_files(zip_path: Path, turbine: int) -> tuple[str, str]:
    """Return (sensor_file, status_file) names inside the ZIP for one turbine."""
    with zipfile.ZipFile(zip_path) as zf:
        names = zf.namelist()

    tag = f"Kelmarsh_{turbine}_"
    csvs = [n for n in names if tag in n and n.endswith(".csv")]
    status = [n for n in csvs if Path(n).name.startswith("Status")]
    sensor = [n for n in csvs if n not in status]

    if len(sensor) != 1 or len(status) != 1:
        raise FileNotFoundError(
            f"Turbine {turbine}: expected 1 sensor and 1 status file, "
            f"found sensor={sensor}, status={status}"
        )
    return sensor[0], status[0]


def read_csv_from_zip(zip_path: Path, member: str) -> pd.DataFrame:
    """Read one CSV inside the ZIP into a DataFrame."""
    with zipfile.ZipFile(zip_path) as zf:
        with zf.open(member) as f:
            df = pd.read_csv(f, skiprows=COMMENT_LINES, low_memory=False)

    # The first column name comes in as "# Date and time" -> tidy it.
    df.columns = df.columns.str.lstrip("# ").str.strip()
    return df


def load_turbine(turbine: int, zip_path: Path = ZIP_PATH) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load (sensor_df, status_df) for one turbine (1-6)."""
    sensor_name, status_name = find_turbine_files(zip_path, turbine)
    sensor = read_csv_from_zip(zip_path, sensor_name)
    status = read_csv_from_zip(zip_path, status_name)
    return sensor, status
