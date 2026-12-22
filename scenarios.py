"""Robustness check and what-if scenarios (scenarios are estimates, not measurements)."""
import numpy as np
import pandas as pd
from clean import LAUNCH, read

STORE = 2300.0
NIGHTS = 56


def adjusted_effects(o):
    """Regression-adjust for pre-launch orders, pre-launch conversion and tenure."""
    u = read("experiment_assignment").merge(read("customers"), on="customer_id").set_index("customer_id")
    d = o[o.status == "DELIVERED"]
    pre, post = d[d.since_launch == 0], d[d.since_launch == 1]
    n = pre.groupby("customer_id").size().reindex(u.index, fill_value=0)
    t = (u.experiment_group == "free_delivery").astype(float)
    X = np.column_stack([np.ones(len(u)), t, n, (n > 0).astype(float),
                         (LAUNCH - pd.to_datetime(u.signup_date)).dt.days])
    inv, rows = np.linalg.pinv(X.T @ X), []
    night = post[post.is_night == 1]
    for name, y in {"Night orders per user": night.groupby("customer_id").size(),
                    "Total CM per user (Rs)": post.groupby("customer_id").cm.sum()}.items():
        y = y.reindex(u.index, fill_value=0).values.astype(float)
        b = inv @ X.T @ y
        e = y - X @ b
        cov = inv @ (X.T * e**2) @ X @ inv  # robust (HC0)
        se = np.sqrt(cov[1, 1])
        rows.append(dict(metric=name, adjusted_difference=b[1], ci_low=b[1] - 1.96 * se, ci_high=b[1] + 1.96 * se))
    return pd.DataFrame(rows)


def scenarios(o):
    d = o[(o.status == "DELIVERED") & (o.since_launch == 1) & (o.is_night == 1)].copy()
    d["pre_store"] = d.cm + d.night_store_cost
    users = read("experiment_assignment").merge(read("customers"), on="customer_id")
    all_u, ctl_u = users.city.value_counts(), users[users.experiment_group == "control"].city.value_counts()
    rows = []
    for city, x in d.groupby("city"):
        c = x[x.experiment_group == "control"]
        vol = len(c) / ctl_u[city] * all_u[city]  # everyone behaves like control
        first2 = x[x.hour < 2]
        last4 = x[x.week >= 13]
        rows.append({"city": city,
                     "actual_total_cm": x.cm.sum(),
                     "last_4_weeks_cm_per_order": last4.cm.mean(),
                     "charge_everyone_fee_cm": vol * c.pre_store.mean() - STORE * 4 * NIGHTS,
                     "two_stores_same_demand_cm": x.pre_store.sum() - STORE * 2 * NIGHTS,
                     "close_at_2am_if_cost_halves_cm": first2.pre_store.sum() - STORE / 2 * 4 * NIGHTS,
                     "close_at_2am_if_cost_fixed_cm": first2.pre_store.sum() - STORE * 4 * NIGHTS})
    t = pd.DataFrame(rows)
    return pd.concat([t, pd.DataFrame([dict(t.drop(columns=["city", "last_4_weeks_cm_per_order"]).sum(),
                                            city="TOTAL", last_4_weeks_cm_per_order=d[d.week >= 13].cm.mean())])])
