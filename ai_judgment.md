# Generative AI judgment

**Where AI helped:** an AI assistant (Claude) wrote the inspection, cleaning, SQL, analysis, dashboard and report code, and drafted the text.

**How it was checked:** all 12 answers were computed twice (SQL and pandas) with an automatic comparison; row counts were reconciled at each cleaning step; definitions were taken from questions.md and cost_sheet.json. You should also re-run the code and review it yourself.

**Genuine example 1 (misleading output):** the AI-written forecast chart was titled "4-week forecast" but showed no forecast line or interval. The history was drawn with pandas and the forecast with matplotlib, which use different date axes. The code finished with only a warning. It was noticed by looking at the rendered report page, and fixed by drawing both with matplotlib. Evidence: docs/ai_error_evidence/forecast_chart_before_fix.png versus outputs/charts/12_forecast.png. The forecast numbers in the CSV were unaffected.

**Genuine example 2:** the report's CFO memo section came out empty, because building the memo PDF emptied the list that the report then reused. It was found in the same page review and fixed by passing a copy.

**Lesson:** code that runs without an error can still produce wrong output, so inspect every chart and page as well as checking numbers.

**Traps tested (not AI errors):** removing only exact duplicates would leave 2,569 duplicates; using refund timestamps would mislabel 4,303 refunds; the margin formula in the initial brief omitted the 22% goods margin in the cost sheet.
