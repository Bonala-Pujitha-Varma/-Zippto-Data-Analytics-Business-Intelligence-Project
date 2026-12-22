# A/B experiment

Intention to treat on all 42,000 assigned users (21,098 free, 20,902 control). Welch t-tests on per-user values (suitable for large samples with unequal spread, including conversion as 0/1); chi-square for group sizes (p=0.34) and city mix (p=0.49). Lift intervals use the delta method. P-values are not corrected for multiple tests; weekly results are exploratory. Only the night fee was waived (Rs 0 versus Rs 25).

## Balance

| metric | free_delivery | control | difference | diff_ci_low | diff_ci_high | p_value | lift_pct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| pre_orders | 3.41 | 3.41 | -0.0065 | -0.0648 | 0.0517 | 0.8257 | -0.1918 |
| pre_converted | 0.8682 | 0.8577 | 0.0105 | 0.0039 | 0.0171 | 0.0017 | 1.2263 |
| pre_gmv | 1,961.78 | 1,972.91 | -11.13 | -46.19 | 23.93 | 0.5337 | -0.5642 |
| pre_cm | 331.40 | 333.57 | -2.17 | -8.26 | 3.92 | 0.4845 | -0.6508 |
| tenure_days | 253.62 | 256.57 | -2.95 | -5.16 | -0.7419 | 0.0088 | -1.1504 |

Balance is mostly good. Pre-launch conversion and tenure differ by small but significant amounts; regression adjustment for them and pre-launch orders leaves the conclusions unchanged.

## Outcomes

| metric | free_delivery | control | difference | diff_ci_low | diff_ci_high | p_value | lift_pct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Night orders per user | 0.7467 | 0.6501 | 0.0966 | 0.0670 | 0.1262 | 1.66e-10 | 14.85 |
| Night conversion (share with 1+) | 0.2153 | 0.2118 | 0.0035 | -0.0043 | 0.0114 | 0.3773 | 1.6675 |
| Any-order conversion | 0.8950 | 0.8946 | 0.000411 | -0.0055 | 0.0063 | 0.8909 | 0.0459 |
| Day orders per user | 3.45 | 3.42 | 0.0326 | -0.0260 | 0.0912 | 0.2752 | 0.9537 |
| All orders per user | 4.20 | 4.07 | 0.1292 | 0.0635 | 0.1949 | 0.000115 | 3.17 |
| GMV per user | 2,346.43 | 2,272.46 | 73.97 | 35.99 | 111.95 | 0.000135 | 3.25 |
| Night CM per user (Rs) | -24.58 | -5.41 | -19.17 | -20.50 | -17.84 | 4.88e-174 | nan |
| Total CM per user (Rs) | 311.97 | 326.13 | -14.16 | -20.39 | -7.93 | 8.43e-06 | -4.34 |
| Night AOV (orderers) | 473.89 | 474.34 | -0.4450 | -6.45 | 5.56 | 0.8845 | -0.0938 |
| Day AOV (orderers) | 576.90 | 573.50 | 3.40 | -0.2672 | 7.06 | 0.0692 | 0.5925 |

## Adjusted

| metric | adjusted_difference | ci_low | ci_high |
| --- | --- | --- | --- |
| Night orders per user | 0.0970 | 0.0674 | 0.1267 |
| Total CM per user (Rs) | -13.84 | -18.93 | -8.75 |

## Weekly night orders per user

| week_since_launch | free_delivery | control | lift_pct | lift_ci_low | lift_ci_high | p_value |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 0.1084 | 0.0794 | 36.57 | 26.97 | 46.91 | 5.61e-17 |
| 2 | 0.1003 | 0.0789 | 27.19 | 18.22 | 36.84 | 1.31e-10 |
| 3 | 0.0954 | 0.0851 | 12.05 | 4.14 | 20.55 | 0.0023 |
| 4 | 0.0904 | 0.0790 | 14.42 | 6.23 | 23.24 | 0.000379 |
| 5 | 0.0883 | 0.0801 | 10.19 | 2.23 | 18.77 | 0.0112 |
| 6 | 0.0917 | 0.0815 | 12.51 | 4.51 | 21.12 | 0.0017 |
| 7 | 0.0880 | 0.0819 | 7.47 | -0.3614 | 15.91 | 0.0620 |
| 8 | 0.0842 | 0.0843 | -0.0289 | -7.22 | 7.72 | 0.9940 |

## Novelty

Per-user change from launch weeks 1-2 to weeks 7-8, free minus control: -0.0444 (95% CI -0.0558 to -0.0330, p=2.3e-14). The effect faded.

## Conclusion

Free delivery increased night order frequency, not the share of users ordering at night, and reduced margin. It did not improve profitability. AOV covers orderers only, so it is descriptive.