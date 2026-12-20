# PJM SpreadLab: Transaction Costs, Tail Risk and Incremental Signal Value

**Costs.** From 2023 to 2025, unconditional INC generated $24,984 in gross P&L and $11,750 after modeled charges. Of the decrease in performance from 2023 to 2025, higher modeled costs explained 64.7%, while lower gross spread returns explained 35.3%.

**Tail exposure.** The worst gross INC day in 2022 lost $23,053. Across all four years, unconditional INC earned a combined -$3,432 after modeled charges. A high hourly win rate did not protect against losses concentrated in a few extreme days.

**Signal value.** The calendar INC filter earned $11,030 in modeled cost-adjusted P&L over 2023–2025, $720 below unconditional INC. The confidence interval for its advantage over an equal-volume control also included zero. The calendar signal did not establish a robust incremental edge.

The target is the full Western Hub DA–RT total-LMP spread: INC = DA − RT, DEC = RT − DA. The year 2022 is used for initial training and risk description; 2023–2025 form the historical rolling evaluation. Maximum position size is 1 MW per hour. The base case includes RTO and East operating-reserve charges plus administrative fees, while fixed account-level invoices are shown separately. Accounting assumptions are detailed in [METHODS.md](../METHODS.md).

## 1. Rising transaction-cost hurdle

| Year | Gross DA–RT spread ($/MWh) | RTO BOR ($/MWh) | East BOR ($/MWh) | Admin fees ($/MWh) | Unconditional INC gross P&L ($) | Net of modeled charges ($) |
|---|---:|---:|---:|---:|---:|---:|
| 2022 | -1.162 | 0.360 | 0.143 | 0.068 | -10,179 | -15,182 |
| 2023 | 1.289 | 0.151 | 0.053 | 0.072 | 11,287 | 8,870 |
| 2024 | 0.587 | 0.261 | 0.047 | 0.075 | 5,156 | 1,787 |
| 2025 | 0.975 | 0.491 | 0.285 | 0.074 | 8,540 | 1,093 |

Between 2023 and 2025, modeled charges increased by $5,030 and gross returns fell by $2,747, together reducing unconditional INC P&L by $7,777. Operating-reserve uplift—not administrative fees—accounted for most of the cost increase. DA operating-reserve charges apply to DEC in this model, not INC; their annual average rose from $0.048/MWh to $0.178/MWh, so this component should not be cited as the cause of higher INC costs.

PJM's mapping updated September 16, 2026 assigns WESTERN HUB to the East region. The base case therefore applies RTO + East. The maximum of East and West is retained only as a regional stress scenario. Historical continuity of the published mapping and settlement details remain assumptions documented in METHODS.md; the RTO-only sensitivity excludes the East regional component.

The unconditional INC position could absorb another $0.447/MWh before breaking even over 2023–2025. Under the scenario of five invoices per active month, modeled P&L falls to $444. These are more decision-relevant hurdles than whether the gross spread is positive.

## 2. Losses concentrated in the tails

| Year | Hourly mean | Median | Hourly win rate | Skewness | NW168 t-stat | Worst day | Gross P&L that day ($) | Daily ES95 ($) |
|---|---:|---:|---:|---:|---:|---|---:|---:|
| 2022 | -1.162 | 4.77 | 70.9% | -21.60 | -0.32 | 2022-12-24 | -23,053 | 3,176 |
| 2023 | 1.289 | 2.72 | 69.3% | -5.44 | 2.08 | 2023-07-06 | -703 | 411 |
| 2024 | 0.587 | 2.31 | 66.7% | -4.42 | 0.79 | 2024-12-04 | -1,256 | 585 |
| 2025 | 0.975 | 3.48 | 67.2% | -14.34 | 0.88 | 2025-06-24 | -3,388 | 1,035 |

The hourly win rate ranged from roughly 67% to 71%, but negative skew and extreme losses pulled the mean below the median. The loss on December 24, 2022 alone exceeded that year's gross full-year INC loss. Daily ES95 is the average loss in the worst 5% of days, **not** a loss ceiling.

## 3. DEC exposure drove the two-sided strategy's weakness

| Two-sided strategy leg | Gross P&L ($) | Modeled cost ($) | After-cost P&L ($) |
|---|---:|---:|---:|
| INC | 19,258 | 8,228 | 11,030 |
| DEC | -6,403 | 3,419 | -9,821 |

DEC occurred most often in HE18 (972 hours), HE17 (645), HE2 (511), HE6 (483), and HE7 (470); Q4 represented 34.1% of DEC hours. Hour ending (HE) is the local hour beginning plus one, with repeated autumn DST hours distinguished by UTC.

A **post-hoc training-influence diagnostic** removed December 23–24, 2022 from training but retained all evaluation outcomes. Of 6,353 original DEC hours, 4,190 (66.0%) were no longer classified as DEC. This measures the sensitivity of estimates to exceptional training observations; it is not a practicable rule for predicting storm dates.

Neither a median nor a trimmed-mean estimator was substituted, and the strategy was not reselected. A median predicts a typical hour, which need not maximize expected cash profit; trimming changes the contribution of tail observations. Such variants would require clear post-hoc labeling and evaluation against the original untrimmed P&L and losses.

Order-submission fees do not explain the main result. The equal-volume unconditional INC control paid approximately $241 more in segment fees. The risk-scaled strategy's median active position was 0.165 MW and its gross return was only $389, so the poor performance cannot be ascribed solely to segment fees.

## 4. Incremental return and risk of calendar signals

Calendar means are grouped by hour × weekend × quarter and hierarchically shrunk. Models refit monthly using labels lagged at least 60 days. The INC filter enters only when the expected spread covers modeled charges, the two-sided strategy allows DEC, and the risk-scaled version sizes both directions using historical ES99.

| Strategy | Traded MWh | Gross P&L ($) | Modeled cost ($) | After-cost P&L ($) | Max drawdown ($) | Worst day ($) | Daily ES95 ($) |
|---|---:|---:|---:|---:|---:|---:|---:|
| No trade | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Always INC | 26,304 | 24,984 | 13,234 | 11,750 | 11,383 | -3,426 | 735 |
| Always DEC | 26,304 | -24,984 | 16,218 | -41,202 | 41,678 | -3,315 | 725 |
| Calendar INC filter | 16,101 | 19,258 | 8,228 | 11,030 | 6,871 | -2,066 | 506 |
| Calendar two-way | 22,454 | 12,856 | 11,647 | 1,208 | 9,229 | -2,113 | 460 |
| Calendar risk-scaled | 4,625 | 389 | 2,930 | -2,541 | 3,192 | -360 | 86 |

| Strategy | 2023 ($) | 2024 ($) | 2025 ($) | After 5 monthly invoices ($) | Regional stress with same invoices ($) |
|---|---:|---:|---:|---:|---:|
| No trade | 0 | 0 | 0 | 0 | 0 |
| Always INC | 8,870 | 1,787 | 1,093 | 444 | 288 |
| Always DEC | -14,125 | -9,525 | -17,551 | -52,508 | -52,663 |
| Calendar INC filter | 6,902 | 3,255 | 872 | -277 | -377 |
| Calendar two-way | 3,805 | 2,277 | -4,873 | -10,098 | -10,233 |
| Calendar risk-scaled | -254 | -208 | -2,079 | -13,847 | -13,874 |

The calendar INC filter reduced maximum drawdown by 39.6% relative to Always INC but also traded 38.8% less volume. An equal-volume control helps distinguish lower exposure from timing skill.

| Signal | Benchmark | Total incremental P&L ($) | 95% paired block-bootstrap interval ($) |
|---|---|---:|---:|
| Calendar INC filter | Always INC | -720 | [-11,393, 10,286] |
| Calendar INC filter | No trade | 11,030 | [-6,325, 27,639] |
| Calendar INC filter | Equal-volume INC | 4,079 | [-1,496, 9,608] |
| Calendar two-way | Always INC | -10,542 | [-28,469, 6,572] |
| Calendar two-way | No trade | 1,208 | [-14,977, 16,850] |
| Calendar two-way | Equal-volume INC | -8,731 | [-23,682, 5,571] |
| Calendar risk-scaled | Always INC | -14,291 | [-38,144, 10,986] |
| Calendar risk-scaled | No trade | -2,541 | [-5,510, 256] |
| Calendar risk-scaled | Equal-volume INC | -4,093 | [-8,722, 355] |

### Additional cost sensitivity with positions held fixed

| Strategy | +$0/MWh | +$0.25/MWh | +$0.50/MWh | +$1/MWh | +$2/MWh | +$5/MWh |
|---|---:|---:|---:|---:|---:|---:|
| No trade | 0 | 0 | 0 | 0 | 0 | 0 |
| Always INC | 11,750 | 5,174 | -1,402 | -14,554 | -40,858 | -119,770 |
| Always DEC | -41,202 | -47,778 | -54,354 | -67,506 | -93,810 | -172,722 |
| Calendar INC filter | 11,030 | 7,005 | 2,979 | -5,071 | -21,172 | -69,475 |
| Calendar two-way | 1,208 | -4,405 | -10,019 | -21,246 | -43,700 | -111,062 |
| Calendar risk-scaled | -2,541 | -3,697 | -4,853 | -7,165 | -11,790 | -25,663 |

## 5. Conclusion and reproducibility

The study quantified rising cost hurdles and tail exposure, but the calendar signals did not establish stable incremental alpha. A future research version could incorporate verifiable point-in-time load, renewable and weather forecasts and be assessed on genuinely new data under newly fixed rules.

The analysis relies on preliminary rates, available settlement versions and historical rolling tests, not final participant settlement invoices. The methodology document details cost assignment, regional mapping, data vintages, execution and statistical qualifications.

Reproduction: `python research.py`. Independent audit: `python validate_research.py`. Detailed saved metrics and training cutoffs are referenced as `outputs/results.json`; hourly forecasts, decisions and accounting are referenced as `outputs/hourly_ledger.json`. `v1_results.json` and `research_config_v1.json` describe the earlier regional-stress configuration. These local numerical artifacts are not all redistributed in this repository.

**Official source references**

- https://dataminer2.pjm.com/feed/rt_da_monthly_lmps/definition
- https://dataminer2.pjm.com/feed/sched_9_10_rates/definition
- https://dataminer2.pjm.com/feed/prelim_or_rates/definition
- https://www.pjm.com/-/media/DotCom/markets-ops/energy/op-reserves/bor-hubs-zones-interfaces-aggregates-posting.xlsx (updated September 16, 2026; WESTERN HUB = East)
- https://www.pjm.com/-/media/DotCom/documents/manuals/archive/m28/m28v93-operating-agreement-accounting-09-21-2023.pdf
- https://www.pjm.com/-/media/DotCom/documents/manuals/m27.pdf
