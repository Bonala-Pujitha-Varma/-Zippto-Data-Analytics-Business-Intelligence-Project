"""Phase 2: cleaning. Raw files are only read, never changed."""
from pathlib import Path
import json
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, OUT = ROOT / "data" / "raw", ROOT / "data" / "processed"
LAUNCH = pd.Timestamp("2026-09-28")
START = pd.Timestamp("2026-08-03")
CITY = {"bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru",
        "mumbai": "Mumbai", "bombay": "Mumbai", "gurugram": "Gurugram",
        "gurgaon": "Gurugram", "hyderabad": "Hyderabad", "hyd": "Hyderabad"}


def read(name):
    path = RAW / f"{name}.csv"
    if not path.exists():
        path = RAW / f"{name}.csv.xz"  # compressed to fit GitHub's upload limit
    return pd.read_csv(path)


def band(h):
    return np.select([h < 4, h < 6, h < 12, h < 17, h < 22],
                     ["00-04 Night", "04-06", "06-12", "12-17", "17-22"], "22-24")


def clean():
    raw = read("orders")
    costs = json.loads((RAW / "cost_sheet.json").read_text())
    o, log = raw.copy(), []

    def step(issue, found, affected, fix, before, after):
        log.append(dict(issue=issue, how_identified=found, rows_affected=int(affected),
                        correction=fix, rows_before=before, rows_after=after))

    n = len(o)
    utc = o.created_at.str.endswith("Z")
    t = pd.to_datetime(o.created_at.str.replace("T", " ").str.rstrip("Z"))
    o["created_ist"] = t + pd.to_timedelta(np.where(utc, 330, 0), unit="m")
    step("UTC and IST timestamps mixed", "Text ends in Z (all legacy_pos)", utc.sum(),
         "Added 5h30m to UTC rows", n, n)
    fixed = o.city.str.strip().str.lower().map(CITY)
    assert fixed.notna().all()
    step("Inconsistent city spellings", "value_counts on city", (fixed != o.city).sum(),
         "Mapped 13 spellings to 4 cities", n, n)
    o["city"] = fixed
    d = o.drop_duplicates("order_id")
    step("Duplicate order rows", "Same order_id; all business fields equal after time/city fix",
         n - len(d), "Kept one row per order_id", n, len(d))
    real = d[~d.is_test]
    step("Test orders", "is_test = True", len(d) - len(real), "Removed", len(d), len(real))
    ref = real[real.status == "REFUNDED"]
    amt = pd.Series(-ref.gmv.values, index=ref.order_id.str.removesuffix("-R"))
    o2 = real[real.status != "REFUNDED"].copy()
    assert amt.index.isin(o2.order_id).all() and amt.index.is_unique
    o2["refund_amount"] = o2.order_id.map(amt).fillna(0)
    step("Refunds stored as negative rows", "status = REFUNDED, id ends -R", len(ref),
         "Moved onto the original order as refund_amount (uses order time)", len(real), len(o2))
    step("Missing delivered_minutes", "Null check", raw.delivered_minutes.isna().sum(),
         "Kept: only cancelled and refund rows", len(o2), len(o2))
    step("Missing promo_code", "Null check", raw.promo_code.isna().sum(),
         "Kept: means no promo", len(o2), len(o2))
    step("Text data types", "Schema check", len(o2), "created_at parsed to date-time", len(o2), len(o2))

    o2["hour"] = o2.created_ist.dt.hour
    o2["order_date"] = o2.created_ist.dt.strftime("%Y-%m-%d")
    o2["week"] = (o2.created_ist - START).dt.days // 7 + 1
    o2["is_night"] = (o2.hour < 4).astype(int)
    o2["since_launch"] = (o2.created_ist >= LAUNCH).astype(int)
    o2["hour_band"] = band(o2.hour)
    o2["on_time"] = (o2.delivered_minutes <= o2.promised_minutes).astype(int)
    o2 = o2.merge(read("experiment_assignment")[["customer_id", "experiment_group"]],
                  on="customer_id", how="left", validate="many_to_one")

    # Unit economics for delivered orders
    ok = o2.status == "DELIVERED"
    rider = read("cost_rider_by_hour").set_index("hour").rider_cost_per_order
    o2["revenue"] = np.where(ok, costs["gross_margin_on_goods"] * (o2.gmv - o2.discount) + o2.delivery_fee, 0)
    o2["rider_cost"] = np.where(ok, o2.hour.map(rider), 0)
    o2["packaging_cost"] = np.where(ok, costs["packaging_cost_per_order"], 0)
    night = ok & (o2.is_night == 1) & (o2.since_launch == 1)
    size = o2[night].groupby(["store_id", "order_date"]).order_id.transform("size")
    o2["night_store_cost"] = 0.0
    o2.loc[night, "night_store_cost"] = costs["night_store_cost_per_store_per_night_inr"] / size
    o2["cm"] = o2.revenue - o2.rider_cost - o2.packaging_cost - o2.night_store_cost
    o2 = o2.drop(columns=["created_at", "is_test"])
    return raw, o2, pd.DataFrame(log), costs


def store_nights(o, costs):
    """Every night-enabled store x every night since launch, including empty ones."""
    s = read("stores")
    days = pd.date_range(LAUNCH, o[o.status == "DELIVERED"].created_ist.max().normalize()).strftime("%Y-%m-%d")
    g = s[s.night_enabled].merge(pd.DataFrame({"order_date": days}), how="cross")
    n = o[(o.status == "DELIVERED") & (o.is_night == 1)].groupby(["store_id", "order_date"]).size()
    g = g.join(n.rename("orders"), on=["store_id", "order_date"]).fillna({"orders": 0})
    g["cost"] = costs["night_store_cost_per_store_per_night_inr"]
    return g
