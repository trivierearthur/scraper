from pathlib import Path
import h5py

h5_path = Path(__file__).resolve().parent / "observed_risk_data.h5"

with h5py.File(h5_path, "r") as f:
    print("=== HDF5 FILE STRUCTURE ===")
    for group_name in f.keys():
        grp = f[group_name]
        print(f"\nGroup: /{group_name}")

        # Print metadata attributes
        for attr_key, attr_val in grp.attrs.items():
            print(f"  [Attr] {attr_key}: {attr_val}")

        # Print datasets (timestamps & values)
        for ds_name in grp.keys():
            ds = grp[ds_name]
            data = ds[:]
            if ds_name == "timestamps":
                data = [x.decode("utf-8") for x in data]
            print(
                f"  [Dataset] {ds_name} | shape={ds.shape}, dtype={ds.dtype} ->"
                f" {data}"
            )
