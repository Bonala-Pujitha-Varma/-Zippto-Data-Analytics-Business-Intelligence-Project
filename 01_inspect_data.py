"""Phase 1: inspect the Zippto data. Read-only: it never changes the ZIP.
Run:  python 01_inspect_data.py path\\to\\zippto.zip
"""
import sys
import zipfile

import numpy as np
import pandas as pd

if len(sys.argv) != 2:
    sys.exit("Usage: python 01_inspect_data.py <path to zip>")

z = zipfile.ZipFile(sys.argv[1])


def read(name):
    with z.open(name) as f:
        return pd.read_csv(f)


print("=== 1. FILES, COLUMNS, TYPES, MISSING VALUES ===")
for name in z.namelist():
    if not name.endswith(".csv"):
        print(f"\n{name} (text file)")
        continue
    df = read(name)
    print(f"\n{name}: {len(df):,} rows, {df.duplicated().sum():,} exact duplicate rows")
    for col in df.columns:
        print(f"  {col:22s} type={str(df[col].dtype):8s} missing={df[col].isna().sum():,}")

o = read("orders.csv")

print("\n=== 2. TEXT VALUES ===")
for col in ["city", "source_system", "status", "is_test", "delivery_fee"]:
    print("\n" + o[col].value_counts().to_string())

print("\n=== 3. TIMESTAMPS ===")
is_utc = o["created_at"].str.endswith("Z")   # Z means UTC
print(f"Raw rows stamped in UTC: {is_utc.sum():,}")
print(pd.crosstab(o["source_system"], is_utc.rename("is_utc")))
clock = o["created_at"].str.replace("T", " ").str.rstrip("Z")
shift = pd.to_timedelta(np.where(is_utc, 330, 0), unit="m")   # IST = UTC + 5:30
o["created_ist"] = pd.to_datetime(clock) + shift

print("\n=== 4. DUPLICATES (after fixing time and city) ===")
city_map = {
    "bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru",
    "mumbai": "Mumbai", "bombay": "Mumbai",
    "gurugram": "Gurugram", "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad", "hyd": "Hyderabad",
}
o["city_clean"] = o["city"].str.strip().str.lower().map(city_map)
assert o["city_clean"].notna().all(), "Unknown city spelling found"

raw_cols = [c for c in o.columns if c not in ("created_ist", "city_clean")]
exact = o.duplicated(subset=raw_cols).sum()
compare = ["order_id", "customer_id", "store_id", "rider_id", "city_clean",
           "created_ist", "status", "gmv", "discount", "delivery_fee",
           "promo_code", "promised_minutes", "delivered_minutes", "is_test"]
full = o.duplicated(subset=compare).sum()
by_id = o.duplicated(subset="order_id").sum()
assert full == by_id, "Some rows share an order_id but differ"
print(f"Exact copies: {exact:,}")
print(f"Copies that differ only in source/time zone/city spelling: {full - exact:,}")
print(f"Total extra rows: {full:,}")

print("\n=== 5. ROW FUNNEL ===")
dedup = o.drop_duplicates(subset="order_id")
real = dedup[~dedup["is_test"]]
print(f"Raw {len(o):,} -> no duplicates {len(dedup):,} -> no test rows {len(real):,}")
print(real["status"].value_counts().to_string())

print("\n=== 6. REFUND ROWS ===")
ref = real[real["status"] == "REFUNDED"].copy()
ref["parent_id"] = ref["order_id"].str.removesuffix("-R")
m = ref.merge(dedup, left_on="parent_id", right_on="order_id",
              how="left", suffixes=("", "_order"))
print(f"Refund rows: {len(m):,}")
print(f"Without an original order: {m['order_id_order'].isna().sum():,}")
print(f"Refund bigger than order: {(-m['gmv'] > m['gmv_order'] + 0.01).sum():,}")
hours = (m["created_ist"] - m["created_ist_order"]).dt.total_seconds() / 3600
print(f"Hours between order and refund: min {hours.min()}, max {hours.max()}")
changed = (m["created_ist"].dt.hour < 4) != (m["created_ist_order"].dt.hour < 4)
print(f"Refunds that would get the wrong night/day label: {changed.sum():,}")
