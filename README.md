# Wind Turbine Fault Investigator

Pick a turbine and a date. A power curve check finds the problem, an AI agent
investigates it with tools and writes a report, and code fact-checks the
report's numbers against the data.

**Status:** work in progress. Module 1 (project setup and data loading).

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
