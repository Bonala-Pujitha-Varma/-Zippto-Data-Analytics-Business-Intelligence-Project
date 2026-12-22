"""Run everything:  python src/run_all.py  (from the project folder)."""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from clean import ROOT, OUT, clean, read
from questions import answers
from analysis import economics, experiment, forecast
from scenarios import adjusted_effects, scenarios

TAB, CH = ROOT / "outputs" / "answer_tables", ROOT / "outputs" / "charts"


def chart(name, title, data, kind="bar", **kw):
    ax = data.plot(kind=kind, figsize=(8, 4), title=title, **kw)
    ax.axhline(0, color="black", lw=0.8)
    ax.set_xlabel(ax.get_xlabel().replace("_", " "))
    plt.xticks(rotation=0)
    plt.tight_layout()
    plt.savefig(CH / f"{name}.png", dpi=120)
    plt.close()


def main():
    for p in (OUT, TAB, CH, ROOT / "dashboard" / "data"):
        p.mkdir(parents=True, exist_ok=True)
    raw, o, log, costs = clean()
    o.to_csv(OUT / "orders_clean.csv.xz", index=False, compression={"method": "xz", "preset": 2})
    log.to_csv(TAB / "cleaning_log.csv", index=False)
    sql = answers(raw, o)
    for q, (_, df) in sql.items():
        df.to_csv(TAB / f"q{q:02d}.csv", index=False)
    eco, ab = economics(o, costs), experiment(o)
    fc, hist, info = forecast(o)
    for k, v in eco.items():
        v.round(3).to_csv(TAB / f"economics_{k}.csv", index=False)
    for k in ["balance", "results", "weekly", "day_behaviour"]:
        ab[k].to_csv(TAB / f"ab_{k}.csv", index=False)
    adjusted_effects(o).to_csv(TAB / "ab_adjusted.csv", index=False)
    scenarios(o).round(2).to_csv(TAB / "economics_scenarios.csv", index=False)
    fc.round({"forecast": 1, "low": 1, "high": 1}).to_csv(TAB / "forecast_4_weeks.csv", index=False)
    (TAB / "ab_checks.json").write_text(json.dumps(dict(ab["checks"], novelty=ab["novelty"], **info), indent=1))

    keep = ["order_id", "customer_id", "store_id", "city", "order_date", "week", "hour", "hour_band", "is_night",
            "since_launch", "experiment_group", "gmv", "refund_amount", "on_time", "cm"]
    o[o.status == "DELIVERED"][keep].round(4).to_csv(ROOT / "dashboard" / "data" / "orders.csv.gz", index=False)

    read("experiment_assignment").merge(read("customers"), on="customer_id").groupby(
        ["city", "experiment_group"]).size().rename("users").reset_index().to_csv(ROOT / "dashboard" / "data" / "users.csv", index=False)
    d = o[(o.status == "DELIVERED") & (o.since_launch == 1)].assign(
        period=lambda x: x.is_night.map({1: "Night", 0: "Day"}))
    g = d.groupby("period")
    chart("01_orders_night_day", "Orders since launch", g.size())
    chart("02_city_net_gmv", "Net GMV by city (Rs)", (d.gmv - d.refund_amount).groupby(d.city).sum())
    chart("03_city_cm", "Contribution margin per order by city (Rs)", d.groupby(["city", "period"]).cm.mean().unstack())
    chart("04_hourly_orders", "Orders by IST hour", d.groupby("hour").size())
    chart("05_aov", "Average order value (Rs)", g.gmv.mean())
    chart("06_refund_rate", "Refund rate (%)", 100 * g.refund_amount.sum() / g.gmv.sum())
    nights = d[d.is_night == 1].customer_id.value_counts().clip(upper=6).value_counts().sort_index()
    nights.index = [str(i) if i < 6 else "6+" for i in nights.index]
    chart("07_repeat", "Customers by number of night orders", nights)
    chart("08_on_time", "On-time delivery (%)", 100 * g.on_time.mean())
    r = ab["results"].set_index("metric")
    chart("09_experiment", "Orders per assigned user", r.loc[["Night orders per user", "Day orders per user"], ["free_delivery", "control"]])
    w = ab["weekly"].set_index("week_since_launch")
    chart("10_weekly_experiment", "Night orders per user by week", w[["free_delivery", "control"]], "line", marker="o")
    chart("11_hour_cm", "Contribution margin per order by hour (Rs)", d.groupby("hour").cm.mean())
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(hist.index, hist.values, label="Actual")
    ax.set_title("Night orders per night: 4-week forecast")
    fig.autofmt_xdate()
    ax.plot(fc.date, fc.forecast, label="Forecast")
    ax.fill_between(fc.date, fc.low, fc.high, alpha=0.25, label="95% interval")
    ax.legend(); plt.tight_layout(); plt.savefig(CH / "12_forecast.png", dpi=120); plt.close()
    return eco, ab, fc, info


if __name__ == "__main__":
    pd.set_option("display.width", 250)
    eco, ab, fc, info = main()
    for k in ["total", "night_day", "city_period", "hour_band", "group_period", "store_opex", "breakeven", "refund_sensitivity"]:
        print("\n--", k); print(eco[k][[c for c in eco[k].columns if c not in ("gmv", "discount", "delivery_fee", "packaging_cost")]].round(2).to_string(index=False))
    print(ab["checks"], "\nnovelty", ab["novelty"])
    for k in ["balance", "results", "weekly", "day_behaviour"]:
        print("\n--", k); print(ab[k].round(4).to_string(index=False))
    print(info, fc.forecast.sum(), fc.iloc[[0, -1]].to_string())
