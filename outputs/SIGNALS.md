# PJM SpreadLab: Testing Timestamped Load-Forecast Signals

**Trading result.** The primary Load HGB model returned **-$11,157** after modeled costs, versus **+$13,155** for unconditional INC on the same forecast-covered sample. Adding load-forecast information did not improve this trading result.

**Mechanism diagnostic.** Realized forecast error had a correlation of -0.165 with the DA–RT spread. However, the forecast-error model's MAE was 1.507 GW, worse than a zero-error forecast at 1.485 GW. Retrospective correlation did not translate into an effective ex-ante trading signal.

**Conclusion.** All preselected model variants are retained without tuning them to the observed P&L. Any further test requires genuinely new point-in-time information and later data rather than continued rule selection on this same sample.

**Inputs.** Historical RTO load forecasts include issue timestamps. For each delivery day, the most recent forecast available by 10:00 EPT on D−1 is selected with an assumed 15-minute publication buffer. Historical wind and solar forecast feeds retain only the most recent 30 days and are excluded.

The 2023–2025 study uses monthly expanding model fits with at least a 90-day lag before labels enter training. These are previously examined historical observations, not a blind holdout. Costs are reconstructed using the RTO + East mapping plus administrative charges.

## Data coverage and availability

| Year | Price hours | Hours with load forecasts | Hours with earlier forecast revisions |
|---|---:|---:|---:|
| 2022 | 8,760 | 8,712 | 8,689 |
| 2023 | 8,760 | 8,663 | 8,640 |
| 2024 | 8,784 | 8,712 | 8,712 |
| 2025 | 8,760 | 8,737 | 8,737 |

All strategies in this pilot are compared on the same **26,112 forecast-covered hours**. Hours with missing forecasts are excluded from the signal strategies and the unconditional baselines alike. The resulting unconditional INC benchmark therefore differs from the first milestone's full-price sample and should not be compared across unmatched samples.

`evaluated_at` records forecast creation time; the public release time of each historical revision has not been independently verified. The 15-minute availability buffer is a research assumption. Later archive ingestion is not treated as the contemporaneous release time. The selected creation times and assumed availability times precede the decision cutoff.

## Realized versus predicted load forecast error

Realized load minus the earlier forecast is an **ex-post error**. It can explain historical DA–RT spread movements but cannot be fed directly into a pre-delivery bid. The strategy inputs contain only earlier forecasts, revisions and forecast-profile features. The two-stage *Expected error → spread* approach first predicts load error using known inputs and then applies a spread relationship learned in training; it does not access the delivery day's realized load at trade time.

| Metric | Result |
|---|---:|
| Correlation: realized error vs DA–RT spread | -0.165 |
| Correlation: predicted vs realized error | 0.078 |
| MAE of zero-error forecast (GW) | 1.485 |
| MAE of modeled error forecast (GW) | 1.507 |

## Fixed model comparisons

Calendar HGB uses calendar features alone. Load HGB uses the same algorithm and hyperparameters but adds ex-ante load information, isolating the incremental information set. Load Ridge is a linear benchmark, and Expected error → spread is a two-stage mechanism diagnostic. All versions are reported; the results were not used to select new hyperparameters.

| Strategy | Traded MWh | Gross P&L ($) | Modeled cost ($) | After-cost P&L ($) | Max drawdown ($) | Worst day ($) | Daily ES95 ($) |
|---|---:|---:|---:|---:|---:|---:|---:|
| No trade | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Always INC | 26,112 | 26,352 | 13,197 | 13,155 | 11,334 | -3,426 | 723 |
| Always DEC | 26,112 | -26,352 | 16,173 | -42,525 | 43,001 | -3,315 | 725 |
| Calendar HGB | 24,710 | 20,741 | 12,836 | 7,905 | 7,464 | -1,289 | 522 |
| Load Ridge | 24,187 | 1,724 | 14,203 | -12,479 | 18,023 | -3,315 | 679 |
| Load HGB | 25,798 | 3,026 | 14,183 | -11,157 | 23,896 | -3,426 | 809 |
| Expected error → spread | 23,596 | -9,955 | 13,587 | -23,543 | 32,636 | -3,426 | 712 |

| Strategy | 2023 ($) | 2024 ($) | 2025 ($) | After five invoices per active month ($) |
|---|---:|---:|---:|---:|
| No trade | 0 | 0 | 0 | 0 |
| Always INC | 8,843 | 3,170 | 1,142 | 1,849 |
| Always DEC | -14,072 | -10,868 | -17,585 | -53,831 |
| Calendar HGB | 6,678 | -2,929 | 4,156 | -3,402 |
| Load Ridge | 4,044 | -8,132 | -8,391 | -23,785 |
| Load HGB | 197 | -7,188 | -4,167 | -22,463 |
| Expected error → spread | 4,959 | -12,323 | -16,178 | -34,849 |

## Uncertainty in incremental signal returns

| Strategy | Benchmark | Incremental P&L ($) | 95% paired block-bootstrap interval ($) |
|---|---|---:|---:|
| Calendar HGB | Always INC | -5,251 | [-26,699, 22,069] |
| Calendar HGB | Calendar HGB | 0 | [0, 0] |
| Calendar HGB | No trade | 7,905 | [-10,224, 25,784] |
| Load Ridge | Always INC | -25,634 | [-68,677, 22,176] |
| Load Ridge | Calendar HGB | -20,383 | [-49,800, 8,708] |
| Load Ridge | No trade | -12,479 | [-36,427, 11,320] |
| Load HGB | Always INC | -24,312 | [-52,253, -546] |
| Load HGB | Calendar HGB | -19,062 | [-50,974, 7,810] |
| Load HGB | No trade | -11,157 | [-33,880, 10,326] |
| Expected error → spread | Always INC | -36,698 | [-64,142, -11,690] |
| Expected error → spread | Calendar HGB | -31,447 | [-63,779, -3,811] |
| Expected error → spread | No trade | -23,543 | [-49,770, -1,878] |

The exploratory intervals use 2,000 circular seven-day block-bootstrap draws. They are not corrected for multiple comparisons or model-selection decisions.

## Forecast accuracy versus strategy P&L

| Model | Spread MAE ($/MWh) | RMSE ($/MWh) |
|---|---:|---:|
| Calendar HGB | 13.988 | 32.784 |
| Load Ridge | 12.961 | 30.036 |
| Load HGB | 14.703 | 39.374 |
| Expected error → spread | 12.814 | 29.878 |
| Zero spread | 11.551 | 29.257 |

## Reproducibility and accounting

Scripts: `python fetch_forecasts.py`, `python fetch_actual_load.py`, and `python signals.py`. Model specifications are retained in `signal_config.json`; local numeric and hourly evaluation outputs are referenced as `outputs/signal_results.json` and `outputs/signal_hourly_ledger.json` but are not all published. Load-error labels are based on preliminary actual load rather than final settled metered load. Publication-time archives for final prices, realized load and historical forecast revisions would strengthen point-in-time auditability. Additional settlement and cost details are documented in METHODS.md.

**Official source references**

- https://dataminer2.pjm.com/feed/load_frcstd_hist/definition
- https://dataminer2.pjm.com/feed/hrl_load_prelim/definition
- https://dataminer2.pjm.com/feed/hourly_wind_power_forecast/definition
- https://dataminer2.pjm.com/feed/hourly_solar_power_forecast/definition

## Post-hoc diagnostics: direction and load quintiles

The quintile boundaries were calculated from the entire evaluation sample of predicted load and are intended to describe where losses occurred. They are **not** prospective trading-selection rules, and the v1 strategy has not been modified.

| Direction | Hours | Gross P&L ($) | After-cost P&L ($) |
|---|---:|---:|---:|
| INC | 23,181 | 14,054 | 3,662 |
| DEC | 2,617 | -11,028 | -14,819 |
| No trade | 314 | 0 | 0 |

| Predicted-load quintile | Mean load (GW) | DEC share | After-cost P&L ($) |
|---|---:|---:|---:|
| Lowest | 72.6 | 0.5% | 223 |
| 2 | 82.5 | 2.1% | 3,247 |
| 3 | 89.1 | 4.0% | 2,852 |
| 4 | 97.6 | 7.0% | -1,864 |
| Highest | 117.2 | 36.4% | -15,615 |

Losses and DEC exposures were concentrated in the highest load quintile, consistent with tail sensitivity, but this is not a causal identification result. MAE worse than a zero-error predictor does not establish forecast bias; squared loss targets a conditional mean while absolute loss targets a conditional median.
