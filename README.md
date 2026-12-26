# Wind Turbine Fault Investigator

Pick a turbine and a date. A power curve check finds the problem, an AI agent
investigates it with tools and writes a report, and code fact-checks the
report's numbers against the data.

**Status:** work in progress.

## Progress

- [x] Project setup and data loading: read each turbine's files straight from the ZIP
- [x] Data cleaning with tests: UTC timestamps, empty columns removed, 10-minute grid checked, status events cleaned
- [x] Power curve and problem detection: median power per wind bin, flag rows under 50% of expected, group them into events with lost energy
- [ ] Investigation agent with fact checks
- [ ] PostgreSQL storage
- [ ] Evaluation and results
- [ ] FastAPI and web page
- [ ] Docker, CI and deployment

## Power curve

![Turbine 1 power vs wind speed, 2017](docs/power_curve_turbine1.png)

Each dot is one 10-minute average. A healthy turbine follows the S-shaped
band: no power in very low wind, a steep rise, then flat at its 2050 kW
maximum. The line of dots along 0 kW at higher wind speeds shows times the
turbine was stopped despite having wind.

The expected power for each wind speed is the median power in 0.5 m/s wind
bins, so stopped periods don't drag the definition of "normal" down.

## Problem detection

A 10-minute row is a problem when it made less than half its expected power
(rows where expected power is under 100 kW are ignored). Neighbouring problem
rows are grouped into events, and lost energy is (expected - actual) x 1/6 hour.

Turbine 1, 2017:

| | |
|---|---|
| Problem rows | 346 (about 58 hours) |
| Events | 101 (12 lasting 1 hour or more) |
| Energy lost | 56.8 MWh, about 1% of the 5,578 MWh produced |

The biggest event started on 13 January 2017 at 02:40 UTC and lost about
15.3 MWh. The turbine's status log shows "Rotor sensor A defective" at 02:37,
then a "High rotor speed nacelle" stop from 02:42 to 14:10.

## Setup

1. Install [uv](https://docs.astral.sh/uv/).
2. Run `uv sync` to create the virtual environment and install packages.
3. Download the data (see below) into `data/raw/`.

## Usage

```python
from investigator.load import load_turbine

sensor, status = load_turbine(1)  # turbines 1-6
```

`load_turbine` reads one turbine's sensor and status CSVs straight from the
ZIP, without unzipping it.

```python
from investigator.clean import clean_sensor, clean_status

sensor = clean_sensor(sensor)  # UTC time index, empty columns dropped
status = clean_status(status)  # real times, instant events marked
```

Run the demo and the tests:

```
uv run python main.py
uv run pytest -v
```

## Data

This project uses SCADA data from the Kelmarsh wind farm in the UK: six
Senvion MM92 turbines, 2050 kW each, with 10-minute data for 2017. The raw
files are **not** in this repository. Download them from Zenodo and put them
in `data/raw/`:

- `Kelmarsh_SCADA_2017_3083.zip`
- `Kelmarsh_WT_static.csv`
- `Kelmarsh_WT_dataSignalMapping.csv`

This project **changes** the data: it reads, cleans, filters and reshapes it.
Its outputs are not the original dataset.

**Credit:** Plumley, C., & Takeuchi, R. (2025). *Kelmarsh wind farm data*
[Dataset]. Zenodo. https://doi.org/10.5281/zenodo.16807551. Released by
Cubico Sustainable Investments Ltd under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
