"""Phases 4-5 and bonus: unit economics, A/B test, forecast."""
import numpy as np
import pandas as pd
from scipy import stats
from clean import LAUNCH, read, store_nights

SUMS = ["gmv", "discount", "delivery_fee", "revenue", "rider_cost", "packaging_cost",
        "night_store_cost", "cm", "refund_amount"]


def table(d, keys):
    t = d.groupby(keys)[SUMS].sum()
    t.insert(0, "orders", d.groupby(keys).size())
    t["cm_per_order"] = t.cm / t.orders
    return t.reset_index()


def economics(o, costs):
    d = o[(o.status == "DELIVERED") & (o.since_launch == 1)].assign(total="All")
    d["period"] = np.where(d.is_night == 1, "Night", "Day")
    out = {n: table(d, k) for n, k in {
        "total": "total", "night_day": "period", "city": "city", "city_period": ["city", "period"],
        "hour_band": "hour_band", "hour": "hour", "group_period": ["experiment_group", "period"],
        "city_group_night": ["city", "experiment_group", "is_night"], "store": ["city", "store_id"]}.items()}
    sn = store_nights(o, costs)
    out["store_opex"] = sn.groupby("city").agg(store_nights=("cost", "size"), opex=("cost", "sum"),
                                               orders=("orders", "sum")).reset_index()
    out["store_opex"]["empty_store_nights"] = sn[sn.orders == 0].groupby("city").size().reindex(
        out["store_opex"].city, fill_value=0).values
    night = d[d.is_night == 1]
    c = night.groupby("city")
    be = pd.DataFrame({"actual_orders_per_store_night": c.size() / sn.groupby("city").size(),
                       "cm_before_store_cost": c.cm.mean() + c.night_store_cost.mean()})
    be["breakeven_orders"] = costs["night_store_cost_per_store_per_night_inr"] / be.cm_before_store_cost
    out["breakeven"] = be.reset_index()
    # refund sensitivity: deduct refunded cash from margin
    s = d.groupby("period")[["cm", "refund_amount"]].sum()
    s["cm_per_order_after_refunds"] = (s.cm - s.refund_amount) / d.groupby("period").size()
    out["refund_sensitivity"] = s.reset_index()
    return out


def compare(a, b):
    """Welch t-test of per-user means (a = free delivery, b = control) with CIs."""
    ma, mb = a.mean(), b.mean()
    va, vb = a.var(ddof=1) / len(a), b.var(ddof=1) / len(b)
    diff, se = ma - mb, np.sqrt(va + vb)
    r = dict(free_delivery=ma, control=mb, difference=diff, diff_ci_low=diff - 1.96 * se,
             diff_ci_high=diff + 1.96 * se, p_value=stats.ttest_ind(a, b, equal_var=False).pvalue)
    if mb > 0 and ma > 0:  # delta method on log ratio
        r["lift_pct"] = 100 * (ma / mb - 1)
        sl = np.sqrt(va / ma**2 + vb / mb**2)
        r["lift_ci_low"], r["lift_ci_high"] = [100 * (np.exp(np.log(ma / mb) + k * sl) - 1) for k in (-1.96, 1.96)]
    return r


def experiment(o):
    users = read("experiment_assignment").set_index("customer_id")[["experiment_group"]]
    users = users.join(read("customers").set_index("customer_id"))
    d = o[o.status == "DELIVERED"]

    def per_user(x, col=None):
        g = x.groupby("customer_id")
        return (g[col].sum() if col else g.size()).reindex(users.index, fill_value=0)

    pre, post = d[d.since_launch == 0], d[d.since_launch == 1]
    night, day = post[post.is_night == 1], post[post.is_night == 0]
    users["pre_orders"] = per_user(pre)
    users["pre_converted"] = (users.pre_orders > 0).astype(int)
    users["pre_gmv"] = per_user(pre, "gmv")
    users["pre_cm"] = per_user(pre, "cm")
    users["tenure_days"] = (LAUNCH - pd.to_datetime(users.signup_date)).dt.days
    post_m = {"Night orders per user": per_user(night), "Night conversion (share with 1+)": (per_user(night) > 0).astype(int),
              "Any-order conversion": (per_user(post) > 0).astype(int), "Day orders per user": per_user(day),
              "All orders per user": per_user(post), "GMV per user": per_user(post, "gmv"),
              "Night CM per user (Rs)": per_user(night, "cm"), "Total CM per user (Rs)": per_user(post, "cm")}
    free = users.experiment_group == "free_delivery"

    def rows(metrics):
        return pd.DataFrame([dict(metric=k, **compare(v[free], v[~free])) for k, v in metrics.items()])

    balance = rows({c: users[c] for c in ["pre_orders", "pre_converted", "pre_gmv", "pre_cm", "tenure_days"]})
    n = users.experiment_group.value_counts()
    checks = dict(users_free=int(n.free_delivery), users_control=int(n.control),
                  sample_ratio_p=float(stats.chisquare(n.values).pvalue),
                  city_balance_p=float(stats.chi2_contingency(pd.crosstab(users.city, users.experiment_group)).pvalue))
    result = rows(post_m)
    # AOV is per ordering customer (conditional on ordering, so descriptive, not ITT)
    aov = {}
    for name, x in {"Night AOV (orderers)": night, "Day AOV (orderers)": day}.items():
        m = x.groupby("customer_id").gmv.mean()
        g = users.experiment_group.reindex(m.index)
        aov[name] = compare(m[g == "free_delivery"], m[g == "control"])
    result = pd.concat([result, pd.DataFrame([dict(metric=k, **v) for k, v in aov.items()])])
    weekly = pd.DataFrame([dict(week_since_launch=w - 8, **compare(v[free], v[~free]))
                           for w in range(9, 17) for v in [per_user(night[night.week == w])]])
    change = per_user(night[night.week >= 15]) - per_user(night[night.week <= 10])
    novelty = compare(change[free], change[~free])  # ratio keys are meaningless for changes
    for k in ["lift_pct", "lift_ci_low", "lift_ci_high"]:
        novelty.pop(k, None)
    cohort = per_user(night) > 0
    bonus = []
    for label, x in [("Before launch", pre), ("Since launch (day only)", day)]:
        v = per_user(x)
        bonus.append(dict(period=label, night_customers=v[cohort].mean(), other_customers=v[~cohort].mean()))
    return dict(balance=balance, checks=checks, results=result, weekly=weekly,
                novelty=novelty, day_behaviour=pd.DataFrame(bonus))


def forecast(o):
    d = o[(o.status == "DELIVERED") & (o.since_launch == 1) & (o.is_night == 1)]
    y = d.groupby("order_date").size()
    y.index = pd.to_datetime(y.index)

    def fit(train, dates):
        def design(ix):
            t = (ix - LAUNCH).days.values
            return np.column_stack([np.ones(len(ix)), t] + [(ix.dayofweek == k).astype(float) for k in range(1, 7)])
        X, Z, v = design(train.index), design(dates), train.values.astype(float)
        inv = np.linalg.pinv(X.T @ X)
        b = inv @ X.T @ v
        dof = len(v) - X.shape[1]
        s2 = ((v - X @ b) ** 2).sum() / dof
        se = np.sqrt(s2 * (1 + np.einsum("ij,jk,ik->i", Z, inv, Z)))
        mean, q = Z @ b, stats.t.ppf(0.975, dof)
        return pd.DataFrame({"date": dates, "forecast": mean, "low": mean - q * se, "high": mean + q * se})

    test = fit(y[:-14], y[-14:].index)
    actual = y[-14:].values
    info = dict(backtest_mape=float(100 * np.mean(np.abs(test.forecast - actual) / actual)),
                backtest_coverage=float(100 * np.mean((actual >= test.low) & (actual <= test.high))))
    future = fit(y, pd.date_range(y.index[-1] + pd.Timedelta("1D"), periods=28))
    return future, y, info
