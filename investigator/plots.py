from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

RATED_POWER_KW = 2050


def plot_power_curve(sensor: pd.DataFrame, turbine: int, out_path: Path) -> None:
    """Save a scatter chart of power vs wind speed."""
    fig, ax = plt.subplots(figsize=(9, 5.5))

    ax.scatter(
        sensor["Wind speed (m/s)"],
        sensor["Power (kW)"],
        s=2, alpha=0.25, color="#257de0", linewidths=0,
    )
    ax.axhline(RATED_POWER_KW, color="#666666", linestyle="--", linewidth=1)
    ax.text(0.3, RATED_POWER_KW + 25, f"Rated power {RATED_POWER_KW} kW",
            color="#666666", fontsize=9)

    ax.set_xlabel("Wind speed (m/s)")
    ax.set_ylabel("Power (kW)")
    ax.set_title(f"Kelmarsh turbine {turbine}, 2017: power vs wind speed "
                 "(10-minute averages)", loc="left")
    ax.grid(color="#e6e6e6", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(out_path, dpi=120)
    plt.close(fig)


if __name__ == "__main__":
    from investigator.clean import clean_sensor
    from investigator.load import load_turbine

    sensor, _ = load_turbine(1)
    sensor = clean_sensor(sensor)
    out = Path("docs/power_curve_turbine1.png")
    plot_power_curve(sensor, 1, out)
    print(f"Saved {out}")
    """Charts for exploring turbine data."""
print(f"Saved {out}")

# =============================================================================
# HOW THIS FILE WORKS (explanation notes)
# =============================================================================
# Job: draw the power curve (wind speed vs power) and save it as a PNG.
# Run with:  python -m investigator.plots   -> docs/power_curve_turbine1.png
#
# Flow: load turbine 1 -> clean it -> scatter chart -> save PNG.
#
# Key ideas:
#   - fig, ax = plt.subplots():  fig = the picture, ax = the chart area in it.
#   - ax.scatter(x, y):          one dot per 10-minute row (x wind, y power).
#   - s=2, alpha=0.25:           tiny see-through dots, so dense areas look
#                                darker among about 52,000 points.
#   - axhline(2050):             dashed line at the turbine's maximum power.
#   - plt.close(fig):            free memory after saving.
#   - python -m:                 runs the file as part of the package, so
#                                "from investigator..." imports work.
#
# How to read the chart:
#   - healthy turbine = S-shaped curve: ~0 kW at low wind, fast rise,
#     flat at 2050 kW in strong wind.
#   - dots far BELOW the curve = wind was there but power wasn't = problems.
#
# Measured on turbine 1: 51,932 points plotted (rows with both wind and power).
# =============================================================================

"HOW THIS FILE WORKS"
