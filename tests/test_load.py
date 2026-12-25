"""Tests for investigator.load.

Most tests build a tiny fake ZIP, so they run anywhere (including GitHub CI,
where data/raw/ does not exist). One test checks the real data if it is present.
"""

import zipfile
from pathlib import Path

import pytest

from investigator.load import ZIP_PATH, find_turbine_files, load_turbine

COMMENTS = "".join(f"# comment line {i}\n" for i in range(1, 10))  # 9 lines

SENSOR_CSV = (
    COMMENTS
    + "# Date and time,Wind speed (m/s),Power (kW)\n"
    + "2017-01-01 00:00:00,5.1,300\n"
    + "2017-01-01 00:10:00,5.3,320\n"
)

STATUS_CSV = (
    COMMENTS
    + "Timestamp start,Timestamp end,Status\n"
    + "2017-01-01 00:00:00,-,Running\n"
)


@pytest.fixture
def fake_zip(tmp_path: Path) -> Path:
    """A small ZIP shaped like the real one, for turbine 1."""
    path = tmp_path / "fake.zip"
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("Turbine_Data_Kelmarsh_1_2017.csv", SENSOR_CSV)
        zf.writestr("Status_Kelmarsh_1_2017.csv", STATUS_CSV)
    return path


def test_finds_both_files(fake_zip):
    sensor, status = find_turbine_files(fake_zip, 1)
    assert sensor == "Turbine_Data_Kelmarsh_1_2017.csv"
    assert status == "Status_Kelmarsh_1_2017.csv"


def test_missing_turbine_raises(fake_zip):
    with pytest.raises(FileNotFoundError):
        find_turbine_files(fake_zip, 9)


def test_header_is_kept_and_cleaned(fake_zip):
    sensor, status = load_turbine(1, zip_path=fake_zip)
    assert list(sensor.columns) == ["Date and time", "Wind speed (m/s)", "Power (kW)"]
    assert len(sensor) == 2
    assert list(status.columns) == ["Timestamp start", "Timestamp end", "Status"]
    assert len(status) == 1


@pytest.mark.skipif(not ZIP_PATH.exists(), reason="real data not downloaded")
def test_real_turbine_1_shape():
    sensor, status = load_turbine(1)
    assert sensor.shape == (52_560, 299)
    assert status.shape == (7_365, 9)


# =============================================================================
# HOW THIS FILE WORKS (explanation notes)
# =============================================================================
# Job: prove investigator/load.py works. Run with:  pytest -v
#
# Each test follows Arrange -> Act -> Assert:
#   build a known input -> run the function -> check the result with assert.
#
# The tests:
#   - fake_zip (fixture):  builds a tiny ZIP shaped like the real one (9
#                          comment lines, then a header starting with "#") in a
#                          temporary folder (tmp_path) that pytest cleans up.
#   - test_finds_both_files:           picks the right sensor + status names.
#   - test_missing_turbine_raises:     turbine 9 -> FileNotFoundError.
#   - test_header_is_kept_and_cleaned: guards the "#" header trap. If someone
#                                      switches to comment="#", this goes red.
#   - test_real_turbine_1_shape:       checks the real numbers (52,560 x 299 and
#                                      7,365 x 9). @skipif skips it when the
#                                      ZIP is missing, e.g. on GitHub.
#
# Why a fake ZIP? We know the exact right answer, it runs in under a second,
# and it works anywhere, even without the real data.
# =============================================================================
