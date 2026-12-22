from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st
from metrics import apply_filters, kpis, experiment

HERE = Path(__file__).parent
st.set_page_config(page_title="Zippto Night Owl", page_icon="🌙", layout="wide")


@st.cache_data
def load():
    orders = pd.read_csv(HERE / "orders_clean.csv.xz")
    users = pd.read_csv(HERE / "users.csv")
    return orders, users


d, users = load()
st.write(d.columns.tolist())
st.title("🌙 Zippto Night Owl dashboard")
st.caption("Delivered, cleaned orders. Times are IST. Margin = 22% × (GMV − discount) + delivery fee "
           "− rider − packaging − night store cost. Refunds are not deducted from margin.")
s = st.sidebar
cities = s.multiselect("City", sorted(d.city.unique()), sorted(d.city.unique()))
bands = s.multiselect("Hour band", sorted(d.hour_band.unique()), sorted(d.hour_band.unique()))
weeks = s.slider("Week (launch = week 9)", 1, 16, (9, 16))
period = s.radio("Night / day", ["All", "Night", "Day"])
groups = s.multiselect("Experiment group", ["control", "free_delivery"], ["control", "free_delivery"])

f = apply_filters(d, cities, bands, weeks, period, groups)
if f.empty:
    st.warning("No orders match these filters.")
    st.stop()
k = list(kpis(f).items())
for row in (k[:5], k[5:]):
    for col, (name, v) in zip(st.columns(5), row):
        money = name in ("GMV", "Net GMV", "Average order value", "CM per order", "Total CM")
        col.metric(name, "n/a" if v != v else f"₹{v:,.2f}" if money else f"{v:,.2f}%" if "%" in name else f"{v:,.0f}")

f = f.assign(period=f.is_night.map({1: "Night", 0: "Day"}), net_gmv=f.gmv - f.refund_amount)


def bar(data, y, title, x="period", **kw):
    return px.bar(data, x=x, y=y, title=title, **kw)


def show(*figs):
    for col, fig in zip(st.columns(len(figs)), figs):
        col.plotly_chart(fig)


tabs = st.tabs(["Night vs day", "Cities and drill-down", "Experiment", "Ask the data"])
with tabs[0]:
    g = f.groupby("period").agg(orders=("gmv", "size"), aov=("gmv", "mean"), on_time=("on_time", "mean"),
                                refund=("refund_amount", "sum"), gmv=("gmv", "sum"), cm=("cm", "mean")).reset_index()
    g["on_time"] *= 100
    g["refund_rate"] = 100 * g.refund / g.gmv
    show(bar(g, "orders", "Orders"), bar(g, "aov", "Average order value (₹)"), bar(g, "cm", "CM per order (₹)"))
    show(bar(g, "on_time", "On-time %"), bar(g, "refund_rate", "Refund rate %"))
    h = f.groupby("hour").agg(orders=("gmv", "size"), cm=("cm", "mean")).reset_index()
    show(bar(h, "orders", "Orders by hour", x="hour"), bar(h, "cm", "CM per order by hour (₹)", x="hour"))
    n = f[(f.is_night == 1) & (f.since_launch == 1)].customer_id.value_counts().clip(upper=6).value_counts()
    if len(n):
        show(px.bar(n.sort_index(), title="Repeat: customers by night orders (6 means 6+)",
                    labels={"index": "night orders", "value": "customers"}))
with tabs[1]:
    c = f.groupby("city")[["net_gmv", "cm"]].sum().reset_index()
    show(bar(c, "net_gmv", "Net GMV (₹)", x="city"), bar(c, "cm", "Total contribution margin (₹)", x="city"))
    pick = st.selectbox("Drill down into a city", sorted(f.city.unique()))
    st.subheader(f"{pick}: stores")
    x = f[f.city == pick]
    st.dataframe(x.groupby(["store_id", "period"]).agg(orders=("gmv", "size"), gmv=("gmv", "sum"),
                 cm=("cm", "sum"), cm_per_order=("cm", "mean")).round(2))
    store = st.selectbox("Drill down into a store", sorted(x.store_id.unique()))
    st.plotly_chart(px.line(x[x.store_id == store].groupby("order_date").cm.sum(), title=f"{store}: daily margin"))
with tabs[2]:
    total, weekly = experiment(f, users, cities, groups)
    st.caption("Night orders per assigned user. City, week and hour filters apply.")
    for col, (g_name, v) in zip(st.columns(2), total.items()):
        col.metric(g_name, f"{v:.4f}")
    if {"control", "free_delivery"} <= set(total.index) and total["control"] > 0:
        st.metric("Lift", f"{100 * (total['free_delivery'] / total['control'] - 1):.2f}%")
    if len(weekly):
        show(px.bar(total, title="Free delivery vs control"), px.line(weekly, markers=True, title="Weekly trend"))
with tabs[3]:
    st.caption("Offline keyword lookup (not a generative AI model). It returns only validated tables, "
               "for all data, ignoring the sidebar filters.")
    topics = {"q01": "delivered orders count", "q02": "net gmv city", "q03": "night share", "q04": "aov average order value",
              "q05": "on time delivery", "q06": "contribution margin profit", "q07": "worst city loss",
              "q08": "repeat rate habit", "q09": "refund rate", "q10": "duplicate rows", "q11": "utc timestamps",
              "q12": "experiment free delivery lift"}
    q = st.text_input("Ask a question, for example: which city has the worst loss?").lower()
    if q:
        words = set(q.replace("?", "").replace("-", " ").split())
        score = {key: len(words & set(v.split())) for key, v in topics.items()}
        best = max(score, key=score.get)
        path = HERE.parent / "outputs" / "answer_tables" / f"{best}.csv"
        if score[best] == 0 or list(score.values()).count(score[best]) > 1 or not path.exists():
            st.info("I can't answer that reliably. Try: " + "; ".join(topics.values()))
        else:
            st.write(f"Matched question {int(best[1:])}: {topics[best]}")
            st.dataframe(pd.read_csv(path))
