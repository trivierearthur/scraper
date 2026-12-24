from datetime import datetime
from pathlib import Path
import re
from bs4 import BeautifulSoup
import h5py
import pandas as pd
import requests

# Automatically uses the folder where scraper.py and sources.csv are saved
BASE_DIR = Path(__file__).resolve().parent
CSV_PATH = BASE_DIR / "sources.csv"
H5_PATH = BASE_DIR / "observed_risk_data.h5"


def scrape_value(url: str, pattern: str) -> float:
    """Fetch webpage HTML and extract the numeric observation via regex."""
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Academic Research Project; IU International University)"
        )
    }
    response = requests.get(url, headers=headers, timeout=15)
    response.raise_for_status()

    content_type = response.headers.get("Content-Type", "").lower()
    is_plain_text = "text/plain" in content_type or url.split("?", 1)[0].lower().endswith(
        ".txt"
    )
    if is_plain_text:
        clean_text = "\n".join(
            " ".join(line.split()) for line in response.text.splitlines()
        )
    else:
        soup = BeautifulSoup(response.content, "html.parser")
        for tag in soup(["script", "style"]):
            tag.decompose()
        clean_text = " ".join(soup.get_text(separator=" ").split())

    match = re.search(pattern, clean_text, re.MULTILINE)
    if not match:
        raise ValueError(f"Pattern '{pattern}' not found on {url}")
    return float(match.group(1))


def save_to_hdf5(
    h5_file: Path, row: pd.Series, timestamp: str, values: dict[str, float]
) -> bool:
    """Append today's metrics into a self-describing HDF5 group."""
    sid = row["source_id"]
    with h5py.File(h5_file, "a") as f:
        if sid not in f:
            grp = f.create_group(sid)
            grp.attrs["name"] = str(row["name"])
            grp.attrs["url"] = str(row["url"])
            grp.attrs["created_at"] = timestamp
            grp.attrs["last_updated"] = timestamp

            ts_ds = grp.create_dataset(
                "timestamps",
                data=[timestamp.encode("utf-8")],
                maxshape=(None,),
                dtype="S20",
            )
            ts_ds.attrs["format"] = "YYYY-MM-DD HH:MM"

            for metric, value in values.items():
                metric_number = metric.rsplit("_", 1)[1]
                unit_str = str(row[f"unit_{metric_number}"])
                grp.attrs[f"{metric}_unit"] = unit_str
                ds = grp.create_dataset(
                    f"{metric}_values",
                    data=[value],
                    maxshape=(None,),
                    dtype="float64",
                )
                ds.attrs["unit"] = unit_str
        else:
            grp = f[sid]
            n = len(grp["timestamps"])
            # Keep one reading per day: the first successful run wins.
            if grp["timestamps"][n - 1][:10] == timestamp[:10].encode("utf-8"):
                return False
            grp["timestamps"].resize((n + 1,))
            grp["timestamps"][n] = timestamp.encode("utf-8")
            grp.attrs["last_updated"] = timestamp
            for metric, value in values.items():
                metric_number = metric.rsplit("_", 1)[1]
                unit_str = str(row[f"unit_{metric_number}"])
                dataset = grp[f"{metric}_values"]
                dataset.resize((n + 1,))
                dataset[n] = value
                if "unit" not in dataset.attrs:
                    dataset.attrs["unit"] = unit_str
    return True


def main():
    sources = pd.read_csv(CSV_PATH)
    run_time = datetime.now().strftime("%Y-%m-%d %H:%M")
    print(f"--- Starting Daily Scrape at {run_time} ---")

    for _, row in sources.iterrows():
        try:
            values = {
                f"metric_{i}": scrape_value(row["url"], row[f"metric_{i}_regex"])
                for i in (1, 2)
            }
            if not save_to_hdf5(H5_PATH, row, run_time, values):
                print(f"[SKIP] {row['name']}: already saved today")
                continue
            formatted_values = ", ".join(
                f"{metric}={value} {row['unit_' + metric[-1]]}"
                for metric, value in values.items()
            )
            print(f"[OK] {row['name']}: {formatted_values}")
        except Exception as e:
            print(f"[ERROR] {row['name']}: {e}")


if __name__ == "__main__":
    main()
