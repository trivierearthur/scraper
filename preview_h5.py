from pathlib import Path

import h5py
import pandas as pd

h5_path = Path(__file__).resolve().parent / "observed_risk_data.h5"

with h5py.File(h5_path, "r") as f:
    print("=== HDF5 FILE CONTENTS ===")
    for group_name, grp in f.items():
        print(f"\nGroup: /{group_name}")

        for key, value in grp.attrs.items():
            print(f"  [Attr] {key}: {value}")

        columns = {}
        for name, ds in grp.items():
            print(f"  [Dataset] {name} | shape={ds.shape}, dtype={ds.dtype}")
            data = ds[:]
            if name == "timestamps":
                data = [x.decode("utf-8") for x in data]
            columns[name] = data

        table = pd.DataFrame(columns)
        first = ["timestamps"] + [c for c in table.columns if c != "timestamps"]
        print()
        print(table[first].to_string(index=False))
