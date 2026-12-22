"""Phase 3: 12 answers, computed in SQL AND pandas, then compared."""
import re
import sqlite3
import numpy as np
import pandas as pd
from clean import ROOT, read


def run_sql(raw, o):
    db = sqlite3.connect(":memory:")
    raw.to_sql("orders_raw", db, index=False)
    o.to_sql("o", db, index=False)
    read("cost_rider_by_hour").to_sql("rider_cost", db, index=False)
    read("experiment_assignment").to_sql("assignment", db, index=False)
    text = (ROOT / "sql" / "business_questions.sql").read_text()
    parts = re.split(r"^-- Q(\d+).*$", text, flags=re.M)[1:]
    return {int(q): (s.strip(), pd.read_sql(s, db)) for q, s in zip(parts[::2], parts[1::2])}


def run_pandas(raw, o):
    d = o[(o.status == "DELIVERED") & (o.since_launch == 1)]
    night = d[d.is_night == 1]
    by = d.groupby("is_night")
    city = d.groupby("city")[["gmv", "refund_amount"]].sum()
    users = read("experiment_assignment").experiment_group.value_counts()
    x = night.experiment_group.value_counts() / users
    a = {1: [(o.status == "DELIVERED").sum()],
         2: (city.gmv - city.refund_amount).sort_values(ascending=False),
         3: [100 * d.is_night.mean()],
         4: by.gmv.mean().sort_index(ascending=False),
         5: 100 * by.on_time.mean().sort_index(ascending=False),
         6: by.cm.mean().sort_index(ascending=False),
         7: night.groupby("city").cm.mean().sort_values(),
         8: [100 * (night.customer_id.value_counts() >= 2).mean()],
         9: (100 * by.refund_amount.sum() / by.gmv.sum()).sort_index(ascending=False),
         10: [len(raw) - raw.order_id.nunique()],
         11: [raw.created_at.str.endswith("Z").sum()],
         12: [x["free_delivery"], x["control"], 100 * (x["free_delivery"] / x["control"] - 1)]}
    return {k: np.array(v, dtype=float) for k, v in a.items()}


def answers(raw, o):
    s, p = run_sql(raw, o), run_pandas(raw, o)
    for q, (_, df) in s.items():
        v = df.select_dtypes("number")
        v = v.drop(columns="is_night", errors="ignore").to_numpy().ravel()
        assert np.allclose(v, p[q], atol=0.01), (q, v, p[q])
    return s
