"""KPI formulas for the dashboard (same definitions as src/)."""
import pandas as pd


def apply_filters(d, cities, bands, weeks, period, groups):
    m = d.city.isin(cities) & d.hour_band.isin(bands) & d.week.between(*weeks) & d.experiment_group.isin(groups)
    if period != "All":
        m &= d.is_night == int(period == "Night")
    return d[m]


def kpis(d):
    n = len(d)
    if n == 0:
        return {}
    night = d[(d.is_night == 1) & (d.since_launch == 1)].customer_id.value_counts()
    return {"Delivered orders": n, "GMV": d.gmv.sum(), "Net GMV": d.gmv.sum() - d.refund_amount.sum(),
            "Average order value": d.gmv.mean(), "CM per order": d.cm.mean(), "Total CM": d.cm.sum(),
            "Night order share %": 100 * d.is_night.mean(),
            "Night repeat rate %": 100 * (night >= 2).mean() if len(night) else float("nan"),
            "On-time %": 100 * d.on_time.mean(), "Refund rate %": 100 * d.refund_amount.sum() / d.gmv.sum()}


def experiment(d, users, cities, groups):
    """Night orders per ASSIGNED user (users with no orders stay in the denominator)."""
    den = users[users.city.isin(cities) & users.experiment_group.isin(groups)].groupby("experiment_group").users.sum()
    num = d[(d.is_night == 1) & (d.since_launch == 1)].groupby(["week", "experiment_group"]).size()
    weekly = (num.unstack().reindex(columns=den.index) / den) if len(num) else pd.DataFrame()
    total = d[(d.is_night == 1) & (d.since_launch == 1)].experiment_group.value_counts().reindex(den.index, fill_value=0) / den
    return total, weekly
