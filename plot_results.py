from pathlib import Path
import h5py
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
H5_PATH = BASE_DIR / "observed_risk_data.h5"
OUTPUT_IMG = BASE_DIR / "insurance_cat_risk_timeseries.png"


def load_hdf5_data(h5_file: Path) -> dict:
    """Read all groups, attributes, timestamps, and observations from HDF5."""
    datasets = {}
    with h5py.File(h5_file, "r") as f:
        for sid in f.keys():
            grp = f[sid]
            ts = [t.decode("utf-8") for t in grp["timestamps"][:]]

            df = pd.DataFrame(
                {
                    "timestamp": pd.to_datetime(ts),
                    "metric_1": grp["metric_1_values"][:],
                    "metric_2": grp["metric_2_values"][:],
                }
            ).sort_values("timestamp")
            # One point per day: keep the first reading, drop later re-runs.
            df["timestamp"] = df["timestamp"].dt.normalize()
            df = df.drop_duplicates(subset="timestamp", keep="first")

            datasets[sid] = {
                "name": grp.attrs.get("name", sid),
                "url": grp.attrs.get("url", ""),
                "unit_1": grp.attrs.get("metric_1_unit", ""),
                "unit_2": grp.attrs.get("metric_2_unit", ""),
                "df": df,
            }
    return datasets


def create_time_series_plot(datasets: dict) -> None:
    """Generate a clean 3-panel temporal development chart for insurance risk monitoring."""
    plt.style.use("seaborn-v0_8-whitegrid")
    fig, axes = plt.subplots(3, 1, figsize=(11, 10), sharex=True)
    fig.suptitle(
        "Automated Benelux/Rhine Environmental Risk Monitor (Realized" " Observations)",
        fontsize=14,
        fontweight="bold",
        y=0.98,
    )

    # Panel 1: Temperature Comparison (Belgium KMI vs. Netherlands KNMI)
    ax1 = axes[0]
    if "kmi_uccle_obs" in datasets:
        d_kmi = datasets["kmi_uccle_obs"]["df"]
        ax1.plot(
            d_kmi["timestamp"],
            d_kmi["metric_1"],
            marker="o",
            linewidth=2,
            color="#1f77b4",
            label="KMI Belgium - Uccle Daily Min Temp (°C)",
        )
    if "knmi_obs_debilt" in datasets:
        d_knmi = datasets["knmi_obs_debilt"]["df"]
        ax1.plot(
            d_knmi["timestamp"],
            d_knmi["metric_1"],
            marker="s",
            linestyle="--",
            linewidth=2,
            color="#2ca02c",
            label="KNMI Netherlands - De Bilt Temp at Run Time (°C)",
        )
    ax1.axhline(
        0,
        color="#d62728",
        linestyle=":",
        linewidth=1.5,
        label="Frost / Black-Ice Claim Threshold (0°C)",
    )
    ax1.set_ylabel("Temperature (°C)", fontweight="bold")
    ax1.set_title(
        "1. Thermal Risk Indicator (Frost & Pipe-Burst Exposure)",
        loc="left",
        fontsize=11,
    )
    ax1.legend(loc="best", frameon=True)

    # Panel 2: Precipitation (Belgium) & Wind Gusts (Netherlands)
    ax2 = axes[1]
    ax2_twin = ax2.twinx()
    lines = []
    if "kmi_uccle_obs" in datasets:
        d_kmi = datasets["kmi_uccle_obs"]["df"]
        l1 = ax2.bar(
            d_kmi["timestamp"],
            d_kmi["metric_2"],
            width=0.35,
            alpha=0.45,
            color="#17becf",
            label="KMI Uccle Daily Rainfall (mm)",
        )
        lines.append(l1)
    if "knmi_obs_debilt" in datasets:
        d_knmi = datasets["knmi_obs_debilt"]["df"]
        (l2,) = ax2_twin.plot(
            d_knmi["timestamp"],
            d_knmi["metric_2"],
            marker="^",
            linewidth=2,
            color="#ff7f0e",
            label="KNMI De Bilt Wind Gusts (km/h)",
        )
        lines.append(l2)

    ax2.set_ylabel("Rainfall (mm)", fontweight="bold", color="#17becf")
    ax2_twin.set_ylabel("Wind Gusts (km/h)", fontweight="bold", color="#ff7f0e")
    ax2_twin.grid(False)
    ax2.set_title(
        "2. Storm & Precipitation Intensity (Motor & Roof Damage Exposure)",
        loc="left",
        fontsize=11,
    )
    labels = [l.get_label() for l in lines]
    ax2.legend(lines, labels, loc="upper left", frameon=True)

    # Panel 3: Rhine River Water Level & Discharge (Germany WSV)
    ax3 = axes[2]
    ax3_discharge = ax3.twinx()
    river_key = (
        "pegel_rhein_kaub" if "pegel_rhein_kaub" in datasets else "pegel_rhein_koblenz"
    )
    if river_key in datasets:
        d_riv = datasets[river_key]["df"]
        water_line, = ax3.plot(
            d_riv["timestamp"],
            d_riv["metric_1"],
            marker="D",
            linewidth=2.2,
            color="#9467bd",
            label=f"{datasets[river_key]['name']} Water Level (cm)",
        )
        ax3.fill_between(
            d_riv["timestamp"], d_riv["metric_1"], alpha=0.15, color="#9467bd"
        )
        discharge_line, = ax3_discharge.plot(
            d_riv["timestamp"],
            d_riv["metric_2"],
            marker="^",
            linestyle="--",
            linewidth=2,
            color="#8c564b",
            label=f"{datasets[river_key]['name']} Discharge (m³/s)",
        )
        ax3.legend(
            [water_line, discharge_line],
            [water_line.get_label(), discharge_line.get_label()],
            loc="best",
            frameon=True,
        )
    ax3.set_ylabel("Water Level (cm)", fontweight="bold", color="#9467bd")
    ax3_discharge.set_ylabel("Discharge (m³/s)", fontweight="bold", color="#8c564b")
    ax3_discharge.grid(False)
    ax3.set_xlabel("Observation Date", fontweight="bold")
    ax3.set_title(
        "3. Hydrological Indicator (Rhine Water Level & Discharge)",
        loc="left",
        fontsize=11,
    )

    # Format x-axis dates cleanly: one tick per day
    ax3.xaxis.set_major_locator(mdates.DayLocator())
    ax3.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m-%d"))
    fig.autofmt_xdate(rotation=25)

    plt.tight_layout(rect=[0, 0, 1, 0.96])
    plt.savefig(OUTPUT_IMG, dpi=300)
    print(f"\n[OK] Chart saved to: {OUTPUT_IMG}")
    plt.show()


def main():
    if not H5_PATH.exists():
        print(f"File not found: {H5_PATH}. Run scrapper.py first!")
        return

    datasets = load_hdf5_data(H5_PATH)

    print("=== SUMMARY OF COLLECTED HDF5 TIME SERIES ===")
    for sid, info in datasets.items():
        print(f"\nSource: {info['name']} ({sid})")
        print(info["df"].to_string(index=False))

    create_time_series_plot(datasets)


if __name__ == "__main__":
    main()
