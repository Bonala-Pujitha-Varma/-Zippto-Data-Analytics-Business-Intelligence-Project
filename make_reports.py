"""Build documents, PDFs and notebooks:  python src/make_reports.py  (after run_all.py)."""
import json
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Image, PageBreak, Paragraph, Preformatted, SimpleDocTemplate, Spacer, Table
from clean import ROOT, OUT, clean, read
from questions import answers
from content import *

TAB, CH, REP, DOC = ROOT / "outputs" / "answer_tables", ROOT / "outputs" / "charts", ROOT / "reports", ROOT / "docs"
S = getSampleStyleSheet()
P = lambda t, s="BodyText": Paragraph(str(t).replace("&", "&amp;").replace("<", "&lt;"), S[s])
H = lambda t: P(t, "Heading2")
B = lambda items: [Paragraph(x.replace("<", "&lt;"), S["BodyText"], bulletText="•") for x in items]
tab = lambda n: pd.read_csv(TAB / f"{n}.csv")


def fmt(v):
    if isinstance(v, float):
        return f"{v:.3g}" if 0 < abs(v) < 0.001 else f"{v:,.2f}" if abs(v) >= 2 else f"{v:.4f}"
    return str(v)


def T(df, size=7.5, widths=None):
    st = S["BodyText"].clone("c", fontSize=size, leading=size + 2)
    data = [[Paragraph(str(c).replace("_", " "), st) for c in df.columns]]
    data += [[Paragraph(fmt(v).replace("<", "&lt;"), st) for v in r] for r in df.itertuples(index=False)]
    return Table(data, colWidths=widths, repeatRows=1, style=[
        ("GRID", (0, 0), (-1, -1), 0.3, colors.grey), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dfe6f5")),
        ("VALIGN", (0, 0), (-1, -1), "TOP")])


def md(df):
    rows = [list(df.columns), ["---"] * len(df.columns)] + [[fmt(v) for v in r] for r in df.itertuples(index=False)]
    return "\n".join("| " + " | ".join(map(str, r)) + " |" for r in rows)


def pdf(name, story, margin=40):
    SimpleDocTemplate(str(REP / name), pagesize=A4, leftMargin=margin, rightMargin=margin,
                      topMargin=margin, bottomMargin=margin, title=name[:-4]).build(story)


def main():
    raw, o, log, _ = clean()
    sql = answers(raw, o)
    d = o[(o.status == "DELIVERED") & (o.since_launch == 1)]
    env = dict(raw=raw, o=o, d=d, n=d[d.is_night == 1], a=read("experiment_assignment"))
    for q in Q:  # every printed pandas snippet must actually run
        last = None
        for part in q[2].split("; "):
            last = eval(part, dict(env, _=last))
    night, day = "night", "day"
    short = [
        "316,981", "Bengaluru 32,123,771.74; Mumbai 29,164,027.49; Gurugram 17,017,372.66; Hyderabad 16,815,852.52",
        "16.89%", "Night 475.08; Day 575.30", "Night 80.31%; Day 66.58%", "Night -21.52; Day 97.17",
        "Hyderabad (-52.14)", "85.72%", "Night 2.719%; Day 1.810%", "3,702", "102,224",
        "Free 0.7467; Control 0.6501; lift 14.85%"]
    ans = pd.DataFrame({"#": range(1, 13), "Question": [q[0] for q in Q], "Answer": short})
    ans.to_csv(TAB / "all_12_answers.csv", index=False)

    detail = ["# Answers to the 12 questions", "", md(ans)]
    for i, (q, how, code, meaning) in enumerate(Q, 1):
        detail += [f"\n## Q{i}. {q}", f"**Answer:** {short[i-1]}", f"\n{how}\n", "```sql", sql[i][0], "```",
                   "```python", code, "```", f"**Meaning:** {meaning}"]
    (DOC / "answers_12_questions.md").write_text("\n".join(detail), encoding="utf-8")
    (DOC / "data_cleaning.md").write_text(
        "# Data cleaning\n\nRaw files are never edited. Output: data/processed/orders_clean.csv.xz "
        "(one row per order; refunds in refund_amount; cancelled orders kept and labelled).\n\n" + md(log), encoding="utf-8")

    results, weekly, bal, adj = tab("ab_results"), tab("ab_weekly"), tab("ab_balance"), tab("ab_adjusted")
    checks = json.loads((TAB / "ab_checks.json").read_text())
    cols = ["metric", "free_delivery", "control", "difference", "diff_ci_low", "diff_ci_high", "p_value", "lift_pct"]
    wcols = ["week_since_launch", "free_delivery", "control", "lift_pct", "lift_ci_low", "lift_ci_high", "p_value"]
    nov = checks["novelty"]
    method = (f"Intention to treat on all 42,000 assigned users ({checks['users_free']:,} free, {checks['users_control']:,} control). "
              f"Welch t-tests on per-user values (suitable for large samples with unequal spread, including conversion as 0/1); "
              f"chi-square for group sizes (p={checks['sample_ratio_p']:.2f}) and city mix (p={checks['city_balance_p']:.2f}). "
              "Lift intervals use the delta method. P-values are not corrected for multiple tests; weekly results are exploratory. "
              "Only the night fee was waived (Rs 0 versus Rs 25).")
    balance_note = ("Balance is mostly good. Pre-launch conversion and tenure differ by small but significant amounts; "
                    "regression adjustment for them and pre-launch orders leaves the conclusions unchanged.")
    nov_note = (f"Per-user change from launch weeks 1-2 to weeks 7-8, free minus control: {nov['difference']:.4f} "
                f"(95% CI {nov['diff_ci_low']:.4f} to {nov['diff_ci_high']:.4f}, p={nov['p_value']:.1e}). The effect faded.")
    verdict = ("Free delivery increased night order frequency, not the share of users ordering at night, and reduced margin. "
               "It did not improve profitability. AOV covers orderers only, so it is descriptive.")
    (DOC / "ab_test.md").write_text("\n\n".join(["# A/B experiment", method, "## Balance", md(bal[cols]), balance_note,
        "## Outcomes", md(results[cols]), "## Adjusted", md(adj), "## Weekly night orders per user", md(weekly[wcols]),
        "## Novelty", nov_note, "## Conclusion", verdict]), encoding="utf-8")
    (DOC / "interview_qa.md").write_text("# Interview preparation\n\n" + "\n\n".join(
        f"**{i}. {q}**\n\n{a}" for i, (q, a) in enumerate(INTERVIEW, 1)), encoding="utf-8")
    (DOC / "ai_judgment.md").write_text(AI, encoding="utf-8")

    eco = lambda n, c: tab(f"economics_{n}")[c]
    fin = eco("city_period", ["city", "period", "orders", "cm", "cm_per_order"])
    scen = tab("economics_scenarios")[["city", "actual_total_cm", "charge_everyone_fee_cm", "two_stores_same_demand_cm",
                                       "close_at_2am_if_cost_halves_cm", "close_at_2am_if_cost_fixed_cm"]]
    scen_note = ("Scenarios are 8-week estimates, not measurements. 'Charge everyone' applies control-group behaviour to all users. "
                 "'Two stores' assumes unchanged demand and rider cost. The 2 am cases depend on how store cost behaves.")

    s9 = S["BodyText"].clone("m", fontSize=8.6, leading=10.4)
    mp = lambda t: Paragraph(t, s9)
    mh = lambda t: Paragraph(t, S["Heading3"])
    bl = lambda xs: [Paragraph(x, s9, bulletText="•") for x in xs]
    memo = [P("To: CFO | Zippto midnight delivery | 8 weeks from 28 September 2026", "Heading2"),
            mh("Recommendation"), mp(f"<b>{DECISION}</b>"), mh("Three strongest pieces of evidence"), *bl(EVIDENCE),
            mh("Financial performance"), mp("Night: 29,343 orders, margin Rs -6.32 lakh. Day: 144,383 orders, margin Rs 1.40 crore. "
                                            "The last 4 weeks of night delivery still lost Rs 22.86 per order."),
            mh("Experiment"), mp("Night orders per user: 0.747 free vs 0.650 control (95% CI for lift 10.1% to 19.8%). "
                                 "No significant change in day orders. The effect had gone by week 8."),
            mh("City actions"), *bl([f"<b>{c}:</b> {a}" for c, a in CITY]),
            mp("Charging everyone the fee is estimated to cut the 8-week night loss to about Rs 3.68 lakh, so removing the waiver alone is not enough."),
            mh("Main risks"), *bl(RISKS), mh("Next steps"), *bl(STEPS)]
    pdf("CFO_Memo.pdf", list(memo), 36)  # build() empties the list it gets

    story = [Spacer(1, 180), P("Zippto Night Owl", "Title"), P("Is midnight delivery financially worthwhile?", "Heading2"),
             P("Data Analyst (Gen AI) Round 2 | Data: 3 August to 22 November 2026"), PageBreak(),
             H("1. Executive summary"), P(DECISION), *B(EVIDENCE),
             H("2. Business problem"), P("The CFO believes night delivery loses money; Growth believes it builds habits. Night is 00:00-04:00 IST in four cities."),
             H("3. Dataset"), P("340,249 raw order rows, 42,000 customers, 28 stores (16 night-enabled), 240 riders, 42,000 experiment assignments and two cost files. Promo codes and refunds are inside orders.csv."),
             H("4. Data quality and cleaning"), T(log),
             H("5. Methodology"), P("Clean once, then compute in pandas; answer the 12 questions independently in SQL and compare. "
                                    "Margin = 22% x (GMV - discount) + fee - rider - packaging - night store cost. Refunds are reported separately and not deducted from margin."),
             PageBreak(), H("6. The 12 answers"), T(ans, widths=[20, 190, 305])]
    for i, (q, how, code, meaning) in enumerate(Q, 1):
        story += [P(f"Q{i}. {q}", "Heading3"), P(f"{how} Answer: {short[i-1]}. {meaning}"),
                  Preformatted(sql[i][0], S["Code"].clone("sq", fontSize=6.5, leading=8), maxLineLength=115)]
    story += [PageBreak(), H("7. Unit economics"), T(eco("night_day", ["period", "orders", "revenue", "rider_cost", "packaging_cost", "night_store_cost", "cm", "cm_per_order"])),
              H("City"), T(fin), H("Hour band"), T(eco("hour_band", ["hour_band", "orders", "rider_cost", "cm", "cm_per_order"])),
              H("Rider cost and margin by hour"), T(eco("hour", ["hour", "orders", "rider_cost", "cm_per_order"])),
              H("Night store operating cost"), T(tab("economics_store_opex")),
              H("Break-even orders per store-night"), T(tab("economics_breakeven")),
              P("Night orders are contribution-margin negative overall. Before store cost they are positive; the store cost and higher rider cost cause the loss."),
              H("Scenarios"), T(scen), P(scen_note),
              PageBreak(), H("8. A/B experiment"), P(method), H("Balance"), T(bal[cols], 6.5), P(balance_note),
              H("Outcomes"), T(results[cols], 6.5), H("Adjusted estimates"), T(adj), H("Week by week"), T(weekly[wcols]),
              P(nov_note), P(verdict)]
    shots = sorted((ROOT / "outputs" / "screenshots").glob("*.png"))
    story += [PageBreak(), H("9. Dashboard and charts"),
              P("Dashboard screenshots are included below." if shots else
                "Dashboard screenshots are not yet included: run the Streamlit app, save PNGs to outputs/screenshots and rebuild. The charts below are static analysis charts, not screenshots.")]
    for f in shots + sorted(CH.glob("*.png")):
        img = Image(str(f))
        r = min(470 / img.imageWidth, 330 / img.imageHeight)
        img.drawWidth, img.drawHeight = img.imageWidth * r, img.imageHeight * r
        story.append(img)
    story += [PageBreak(), H("10. CFO memo"), *memo[1:], PageBreak(), H("11. Generative AI judgment")]
    story += [P(x.replace("**", "")) for x in AI.split("\n\n")[1:]]
    story += [H("12. Bonus analysis"), P("Daytime orders per user, night customers versus others (descriptive; night customers are self-selected):"),
              T(tab("ab_day_behaviour")),
              P(f"Forecast: trend plus weekday regression on 56 nights, with 95% prediction intervals. 14-day backtest error {checks['backtest_mape']:.1f}%. "
                f"Next 28 nights (from 23 November): about {tab('forecast_4_weeks').forecast.sum():,.0f} orders in total, assuming current offer and cities continue. Daily values are in forecast_4_weeks.csv."),
              H("13. Conclusion"), P(DECISION),
              H("14. Limitations and assumptions"), *B(RISKS + ["Only 8 post-launch weeks; long-term habit and seasonality are unknown.",
                "Cancelled orders carry no cost in this margin.", "Fixed head-office and capital costs are not included."])]
    pdf("Zippto_Final_Report.pdf", story)

    setup = "import sys; sys.path.insert(0, '../src')\nfrom clean import clean\nraw, o, log, costs = clean()"
    books = {"01_data_exploration": ["from clean import read\nfor f in ['orders','customers','stores','riders','experiment_assignment']:\n    x = read(f); print(f, x.shape); print(x.dtypes)"],
             "02_data_cleaning": ["display(log)"],
             "03_business_analysis": ["from questions import answers\nfor q, (sql, result) in answers(raw, o).items():\n    print('Q', q); display(result)",
                                      "from analysis import economics\nfor name, t in economics(o, costs).items():\n    print(name); display(t)"],
             "04_ab_testing": ["from analysis import experiment\nr = experiment(o)\nfor k in ['balance','results','weekly']:\n    display(r[k])"]}
    for name, cells in books.items():
        nb = {"nbformat": 4, "nbformat_minor": 4, "metadata": {}, "cells": [
            {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": c} for c in [setup] + cells]}
        (ROOT / "notebooks" / f"{name}.ipynb").write_text(json.dumps(nb, indent=1))


if __name__ == "__main__":
    main()
