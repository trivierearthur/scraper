"""One-off correction: replace stored Uccle daily MAX with daily MIN. Run once."""
from pathlib import Path
import re
import shutil

import h5py
import requests

BASE = Path(__file__).resolve().parent
H5 = BASE / "observed_risk_data.h5"
URL = "https://www.meteo.be/resources/climatology/uccle_month/Uccle_observations.txt"
N = r"(-?\d+(?:\.\d+)?)"
ROW = re.compile(rf"^\s*(\d{{2}}-\d{{2}}-\d{{4}})\s+{N}\s+{N}\s+{N}\s+{N}", re.M)

response = requests.get(URL, timeout=15, headers={
    "User-Agent": "Mozilla/5.0 (Academic Research Project; IU International University)"})
response.raise_for_status()
table = ROW.findall(response.text)  # date, max, min, mean, rain

shutil.copy(H5, H5.with_name("observed_risk_data_backup.h5"))
with h5py.File(H5, "a") as f:
    grp = f["kmi_uccle_obs"]
    if "metric_1_note" in grp.attrs:
        raise SystemExit("Already corrected, nothing to do.")
    temps, rain = grp["metric_1_values"], grp["metric_2_values"]
    for i, stamp in enumerate(grp["timestamps"][:]):
        hits = [r for r in table
                if float(r[1]) == temps[i] and float(r[4]) == rain[i]]
        if len(hits) == 1:
            print(f"{stamp.decode()}: max {temps[i]} -> min {hits[0][2]} (day {hits[0][0]})")
            temps[i] = float(hits[0][2])
        else:
            print(f"{stamp.decode()}: not changed ({len(hits)} matching days), check by hand")
    grp.attrs["metric_1_note"] = "Daily minimum temperature"
