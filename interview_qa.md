# Interview preparation

**1. How did you find duplicates?**

I grouped by order_id, then checked that every business field matched after converting time to IST and fixing city names. 3,702 extra rows; only 1,133 were exact copies.

**2. Could you have deleted genuine orders?**

I did not remove rows just because amounts or customers matched. Only the same order_id with identical details was removed.

**3. Why convert UTC to IST?**

IST is UTC plus 5:30. Night is defined in IST, so an unconverted time can put an order in the wrong period.

**4. How did you handle refunds?**

I attached each negative row to its original order as refund_amount. They are never counted as orders, and each is subtracted once.

**5. Why use the original order time for refunds?**

Refund rows are stamped 6 hours later. Using that time would mislabel 4,303 of them as night or day.

**6. What is GMV and net GMV?**

GMV is the goods value ordered. Net GMV is GMV minus refunds. Neither is Zippto's profit.

**7. What is contribution margin?**

What is left after the variable and night-specific costs: 22% of discounted GMV plus fee, minus rider, packaging and night store cost. Head office costs are not included.

**8. Why not start margin from full GMV?**

Most of GMV pays for the goods. The cost sheet says Zippto keeps 22%.

**9. How did you allocate store cost?**

Rs 2,300 per night-enabled store per night, split over that store-night's orders. 16 stores x 56 nights = 896; none were empty. The code would still report an empty night's cost.

**10. Explain your main SQL technique.**

COUNT(*) OVER (PARTITION BY store_id, order_date) is a window function. It counts orders per store-night while keeping each row, so the cost can be split.

**11. How did you check the numbers?**

Every one of the 12 answers is computed in SQL and in pandas, and the program stops if they differ.

**12. What is an A/B test?**

Users are randomly split into two groups that get different treatments, so a difference in outcomes can be attributed to the treatment.

**13. Did randomisation work?**

Mostly. Group sizes (p=0.34), cities (p=0.49) and pre-launch orders per user (p=0.83) match. Pre-launch conversion (1 point) and tenure (3 days) differ slightly. Adjusting for them barely changes the result.

**14. What is intention to treat?**

Each user is analysed in the assigned group, whether or not they ordered. It keeps the benefit of randomisation.

**15. Why a Welch t-test?**

It compares two averages without assuming equal spread. With over 20,000 users per group, the average is well approximated by a normal distribution.

**16. What is a p-value?**

If there were truly no difference, the chance of seeing one at least this large. It is not the chance that the result is wrong.

**17. What is a 95% confidence interval?**

A range built by a method that captures the true value in 95% of repeated experiments. For night-order lift it is 10.1% to 19.8%.

**18. What is the novelty effect?**

An early reaction that fades. The lift went from 36.6% in week 1 to about 0% in week 8. Novelty is a likely explanation, though the test cannot prove the reason.

**19. Is AOV an experimental result?**

Only descriptively. It includes only people who ordered, and the treatment can change who orders.

**20. Do night customers order more in the day?**

No clear difference: 3.44 daytime orders each versus 3.44 for others. The experiment also found no significant change in day orders.

**21. Why not stop night delivery everywhere?**

Bengaluru and Mumbai are near break-even and have volume. A time-limited trial with a stop rule limits the loss.

**22. How reliable is the forecast?**

It uses only 8 weeks. A 14-day backtest had about 4.6% error, but changes in price or cities would break its assumptions.

**23. Why does the dashboard open on weeks 9-16?**

Most business questions are about the period since launch. Choose weeks 1-16 to see all 316,981 delivered orders.

**24. Give one AI mistake you caught.**

A forecast chart ran without error but showed no forecast, because two plotting methods used different date axes. I saw it on the report page and plotted both the same way. Only use this answer after comparing the before and after charts yourself.

**25. Where did you use Generative AI?**

For the code, checks and drafting. I verified results by SQL and pandas agreement and reviewed the definitions against questions.md.