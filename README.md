# Weather and River Observation Scraper

A small Python project that collects daily weather and Rhine river observations from KNMI, KMI, and WSV Pegelonline. It stores the readings in an HDF5 file and can plot the collected time series.

## Requirements

- Python 3.12 (the current environment was tested with Python 3.12)
- Internet access to retrieve the source pages

## Setup on Windows

Open PowerShell in this project folder and run:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If PowerShell prevents environment activation, use the environment's Python executable directly for both installation and running scripts:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe .\scrapper.py
```

## Run

Collect observations:

```powershell
python .\scrapper.py
```

Create and display a time-series chart:

```powershell
python .\plot_results.py
```

Inspect the HDF5 file and its contents:

```powershell
python .\preview_h5.py
```

The scraper fetches both metrics for each source before saving. It records at most one successful observation per source per calendar day; later runs that day are skipped. A failed source is reported, and processing continues with the remaining sources.

## Sources

Sources and extraction patterns are configured in [`sources.csv`](./sources.csv). Each row has these columns:

| Column | Meaning |
| --- | --- |
| `source_id` | Unique identifier used as the HDF5 group name |
| `name` | Display name for the source |
| `url` | Page or text file containing both metrics |
| `metric_1_regex`, `metric_2_regex` | Patterns for the two readings |
| `unit_1`, `unit_2` | Units saved with the readings |

Each regex must capture its numeric result in the first capturing group. Quote regex fields in the CSV when they contain commas, so those commas are not read as column separators. The current sources are De Bilt observations, Uccle daily observations, and Kaub water level and discharge.

## Output

The scraper creates `observed_risk_data.h5` in the project folder. Each source has a group containing:

- `timestamps`
- `metric_1_values` and `metric_2_values`
- source metadata and metric units as HDF5 attributes

`plot_results.py` reads this file and saves `insurance_cat_risk_timeseries.png` in the project folder before displaying the chart.

## Other scripts

- `fix_kmi_history.py` is a one-off correction for existing Uccle temperature history. It makes `observed_risk_data_backup.h5` before changing the data; run it only when that correction is needed.
- `preview_h5.py` prints the HDF5 groups, attributes, and stored values.

Source websites can change their page layouts or formats. If a source starts failing, check its URL and update the corresponding regex in `sources.csv`.
