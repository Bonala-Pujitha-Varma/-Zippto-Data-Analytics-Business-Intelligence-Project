"""Written text used by make_reports.py."""
# (question, explanation, pandas code, interpretation)
# In the code: o = cleaned table, d = delivered since launch, n = night part of d, raw, a = assignment
Q = [
 ("Delivered orders after cleaning, 16 weeks", "Count delivered orders after removing duplicates and tests. Refunded orders stay delivered.",
  "(o.status=='DELIVERED').sum()", "This is the base for all order metrics."),
 ("Net GMV by city since launch, ranked", "GMV minus refunds. A refund counts against its original order's date.",
  "d.groupby('city').apply(lambda x: x.gmv.sum()-x.refund_amount.sum()).sort_values(ascending=False)", "Bengaluru and Mumbai are much larger than Gurugram and Hyderabad."),
 ("Night share of orders since launch (%)", "Night delivered orders / all delivered orders since launch.",
  "100*d.is_night.mean()", "About one order in six is at night."),
 ("Average order value, night and day (Rs)", "Mean GMV per delivered order, before discount.",
  "d.groupby('is_night').gmv.mean()", "Night baskets are about Rs 100 smaller."),
 ("On-time %, night and day", "On time means delivered_minutes <= promised_minutes.",
  "100*d.groupby('is_night').on_time.mean()", "Night service is better than day service."),
 ("Contribution margin per order, night and day (Rs)", "22% x (GMV - discount) + fee - rider - packaging - night store cost, averaged over orders.",
  "d.groupby('is_night').cm.mean()", "Each night order loses money; each day order earns."),
 ("Night contribution margin per order by city (Rs)", "Same formula, night orders only. Lowest value is the answer.",
  "n.groupby('city').cm.mean().sort_values()", "Hyderabad is worst, closely followed by Gurugram."),
 ("Night repeat rate (%)", "Customers with 2+ night orders / customers with 1+.",
  "100*(n.customer_id.value_counts()>=2).mean()", "Night users return often, but this alone does not show the launch created a habit."),
 ("Refund rate, night and day (%)", "Refunded GMV / GMV of delivered orders.",
  "100*d.groupby('is_night').refund_amount.sum()/d.groupby('is_night').gmv.sum()", "Night refunds are about 50% higher than day."),
 ("Duplicate order rows removed", "Extra rows sharing an order_id, after confirming the rows match once time and city are fixed.",
  "len(raw)-raw.order_id.nunique()", "Removing only exact copies would miss most duplicates."),
 ("Raw rows stamped in UTC", "Raw timestamps ending in Z, counted before cleaning.",
  "raw.created_at.str.endswith('Z').sum()", "Without conversion these would be 5.5 hours wrong."),
 ("Night orders per assigned user: free vs control, and lift", "Intention to treat: every assigned user is in the denominator, including those with no orders.",
  "(n.experiment_group.value_counts()/a.experiment_group.value_counts()); (_['free_delivery']/_['control']-1)*100", "Free delivery raised night orders overall, but the effect faded to zero."),
]

DECISION = ("Do not continue midnight delivery in its current form. End the free-delivery offer. Pause night delivery in "
            "Gurugram and Hyderabad. Keep Bengaluru and Mumbai for a 4-week trial with the fee, with a clear stop rule.")
EVIDENCE = [
 "Night lost Rs 6.32 lakh in 8 weeks (Rs -21.52 per order) while day earned Rs 97.17 per order.",
 "Gurugram and Hyderabad lose over Rs 50 per night order. They average about 23 orders per store-night and need about 46-48 to break even.",
 "Free delivery lifted night orders 14.9% over 8 weeks, but the lift fell from 36.6% in week 1 to 0% in week 8, and it reduced total margin per user by Rs 14.16.",
]
RISKS = [
 "Store cost is assumed fixed per store-night. If it changes with hours or demand, the scenarios change.",
 "Pausing a city may lose customers or later growth that 8 weeks cannot show.",
 "Refunds are not deducted in the margin definition. Deducting them in full makes night Rs -34.44 and day Rs 86.76 per order.",
 "Using two stores per city may hurt delivery times and demand.",
]
STEPS = [
 "Stop the night fee waiver now.",
 "Pause Gurugram and Hyderabad nights, or first test two stores each if Operations can keep service levels.",
 "Trial two night stores in Bengaluru and Mumbai.",
 "Stop rule: any city whose night margin per order is still below zero after 4 weeks pauses night delivery.",
]
CITY = [
 ("Bengaluru", "Continue on trial with fee. Closest to break-even (Rs -1.77)."),
 ("Mumbai", "Continue on trial with fee (Rs -9.41). Needs more orders per store-night or lower cost."),
 ("Gurugram", "Pause (Rs -50.65)."),
 ("Hyderabad", "Pause (Rs -52.14)."),
]
INTERVIEW = [
 ("How did you find duplicates?", "I grouped by order_id, then checked that every business field matched after converting time to IST and fixing city names. 3,702 extra rows; only 1,133 were exact copies."),
 ("Could you have deleted genuine orders?", "I did not remove rows just because amounts or customers matched. Only the same order_id with identical details was removed."),
 ("Why convert UTC to IST?", "IST is UTC plus 5:30. Night is defined in IST, so an unconverted time can put an order in the wrong period."),
 ("How did you handle refunds?", "I attached each negative row to its original order as refund_amount. They are never counted as orders, and each is subtracted once."),
 ("Why use the original order time for refunds?", "Refund rows are stamped 6 hours later. Using that time would mislabel 4,303 of them as night or day."),
 ("What is GMV and net GMV?", "GMV is the goods value ordered. Net GMV is GMV minus refunds. Neither is Zippto's profit."),
 ("What is contribution margin?", "What is left after the variable and night-specific costs: 22% of discounted GMV plus fee, minus rider, packaging and night store cost. Head office costs are not included."),
 ("Why not start margin from full GMV?", "Most of GMV pays for the goods. The cost sheet says Zippto keeps 22%."),
 ("How did you allocate store cost?", "Rs 2,300 per night-enabled store per night, split over that store-night's orders. 16 stores x 56 nights = 896; none were empty. The code would still report an empty night's cost."),
 ("Explain your main SQL technique.", "COUNT(*) OVER (PARTITION BY store_id, order_date) is a window function. It counts orders per store-night while keeping each row, so the cost can be split."),
 ("How did you check the numbers?", "Every one of the 12 answers is computed in SQL and in pandas, and the program stops if they differ."),
 ("What is an A/B test?", "Users are randomly split into two groups that get different treatments, so a difference in outcomes can be attributed to the treatment."),
 ("Did randomisation work?", "Mostly. Group sizes (p=0.34), cities (p=0.49) and pre-launch orders per user (p=0.83) match. Pre-launch conversion (1 point) and tenure (3 days) differ slightly. Adjusting for them barely changes the result."),
 ("What is intention to treat?", "Each user is analysed in the assigned group, whether or not they ordered. It keeps the benefit of randomisation."),
 ("Why a Welch t-test?", "It compares two averages without assuming equal spread. With over 20,000 users per group, the average is well approximated by a normal distribution."),
 ("What is a p-value?", "If there were truly no difference, the chance of seeing one at least this large. It is not the chance that the result is wrong."),
 ("What is a 95% confidence interval?", "A range built by a method that captures the true value in 95% of repeated experiments. For night-order lift it is 10.1% to 19.8%."),
 ("What is the novelty effect?", "An early reaction that fades. The lift went from 36.6% in week 1 to about 0% in week 8. Novelty is a likely explanation, though the test cannot prove the reason."),
 ("Is AOV an experimental result?", "Only descriptively. It includes only people who ordered, and the treatment can change who orders."),
 ("Do night customers order more in the day?", "No clear difference: 3.44 daytime orders each versus 3.44 for others. The experiment also found no significant change in day orders."),
 ("Why not stop night delivery everywhere?", "Bengaluru and Mumbai are near break-even and have volume. A time-limited trial with a stop rule limits the loss."),
 ("How reliable is the forecast?", "It uses only 8 weeks. A 14-day backtest had about 4.6% error, but changes in price or cities would break its assumptions."),
 ("Why does the dashboard open on weeks 9-16?", "Most business questions are about the period since launch. Choose weeks 1-16 to see all 316,981 delivered orders."),
 ("Give one AI mistake you caught.", "A forecast chart ran without error but showed no forecast, because two plotting methods used different date axes. I saw it on the report page and plotted both the same way. Only use this answer after comparing the before and after charts yourself."),
 ("Where did you use Generative AI?", "For the code, checks and drafting. I verified results by SQL and pandas agreement and reviewed the definitions against questions.md."),
]
AI = """# Generative AI judgment

**Where AI helped:** an AI assistant (Claude) wrote the inspection, cleaning, SQL, analysis, dashboard and report code, and drafted the text.

**How it was checked:** all 12 answers were computed twice (SQL and pandas) with an automatic comparison; row counts were reconciled at each cleaning step; definitions were taken from questions.md and cost_sheet.json. You should also re-run the code and review it yourself.

**Genuine example 1 (misleading output):** the AI-written forecast chart was titled "4-week forecast" but showed no forecast line or interval. The history was drawn with pandas and the forecast with matplotlib, which use different date axes. The code finished with only a warning. It was noticed by looking at the rendered report page, and fixed by drawing both with matplotlib. Evidence: docs/ai_error_evidence/forecast_chart_before_fix.png versus outputs/charts/12_forecast.png. The forecast numbers in the CSV were unaffected.

**Genuine example 2:** the report's CFO memo section came out empty, because building the memo PDF emptied the list that the report then reused. It was found in the same page review and fixed by passing a copy.

**Lesson:** code that runs without an error can still produce wrong output, so inspect every chart and page as well as checking numbers.

**Traps tested (not AI errors):** removing only exact duplicates would leave 2,569 duplicates; using refund timestamps would mislabel 4,303 refunds; the margin formula in the initial brief omitted the 22% goods margin in the cost sheet.
"""
