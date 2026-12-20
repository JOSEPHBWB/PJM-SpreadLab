# PJM SpreadLab v2: 2026 Evaluation Under Frozen Rules

**Research finding.** The fixed-rule v2 study did **not** identify a deployable profitable signal. The primary strategy lost $11,085 after modeled costs. It lost $1,034 less than unconditional INC, but underperformed an equal-total-volume INC benchmark by $89, with a paired confidence interval spanning zero. The squared-loss INC control lost $3,823, so this test does not support a claim that absolute-loss modeling was superior.

**Primary result.** The absolute-loss load model with INC/no-trade decisions returned -$11,085 after modeled charges; Always INC returned -$12,119 on the same sample, an incremental $1,034.

**Uncertainty.** The paired block-bootstrap 95% interval for the primary strategy's difference from Always INC was [$274, $1,867]. This prespecified comparison remains sensitive to sample length and market-regime changes.

**Evaluation status.** v2 was developed after examining 2022–2025 results. Its configuration and code were frozen before this project's download of numeric 2026 spread outcomes, with all controls retained. Some 2026 DA prices had previously been used in other work. The sample is therefore a later-period fixed-policy sequential evaluation, **not** a completely untouched blind holdout.

## Frozen evaluation rules

- Primary model: HGB with `absolute_error`, estimating the conditional median; INC or no trade, at most 1 MW per hour.
- Entry threshold: predicted value exceeds mean training-period INC cost by $0.50/MWh. Absolute loss does not directly estimate expected cash profit; all realized outcome tails are retained in P&L evaluation.
- Expanding monthly training with labels delayed by at least 90 days. Eligible earlier 2026 labels may enter later monthly fits under the fixed rule.
- Input information: D−1 load forecasts, revisions and calendar features available before 10:00 EPT, with an assumed 15-minute availability buffer after forecast creation.

Configuration SHA-256: `8e04e39705859142be294072a324e6af70a4447785f318a8ea19bcb02f357078`

The common complete observation endpoint was September 2026. **6,528 forecast-covered hours** were evaluated, with missing-forecast hours removed consistently from all strategies. Preliminary operating-reserve and regional mapping assumptions follow METHODS.md.

## Strategy returns and downside risk

| Strategy | Traded MWh | Gross P&L ($) | Modeled fees ($) | After-cost P&L ($) | Max drawdown ($) | Worst day ($) | Daily ES95 ($) |
|---|---:|---:|---:|---:|---:|---:|---:|
| No trade | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Always INC | 6,528 | 2,936 | 15,055 | -12,119 | 40,043 | -9,064 | 3,298 |
| Load absolute INC | 5,915 | 2,762 | 13,847 | -11,085 | 39,065 | -9,064 | 3,286 |
| Calendar absolute INC | 5,982 | 2,348 | 13,991 | -11,644 | 39,544 | -9,046 | 3,291 |
| Load squared INC | 5,045 | 6,285 | 10,108 | -3,823 | 15,672 | -4,641 | 1,753 |
| Load squared two-way | 6,305 | 12,359 | 15,711 | -3,351 | 15,764 | -5,567 | 2,062 |

## Incremental P&L of the primary strategy

| Comparator | Total incremental P&L ($) | 95% paired interval ($) |
|---|---:|---:|
| Always INC | 1,034 | [274, 1,867] |
| Calendar absolute INC | 559 | [141, 1,036] |
| Load squared INC | -7,262 | [-36,592, 28,558] |
| No trade | -11,085 | [-61,676, 45,383] |
| Equal-volume INC | -89 | [-4,780, 5,190] |

The squared-loss INC control helps isolate the effect of removing DEC trades from that of changing the loss function. The equal-total-volume unconditional INC control distinguishes reduced exposure from possible timing skill, without matching tail risk or credit usage.

## Monthly after-cost P&L ($)

| Month | No trade | Always INC | Load absolute INC | Calendar absolute INC | Load squared INC | Load squared two-way |
|---|---:|---:|---:|---:|---:|---:|
| 2026-01 | 0 | 21,031 | 21,036 | 21,031 | 8,545 | -7,818 |
| 2026-02 | 0 | -7,650 | -7,650 | -7,650 | -1,494 | 3,162 |
| 2026-03 | 0 | -3,195 | -3,198 | -3,195 | -4,063 | -4,943 |
| 2026-04 | 0 | 296 | 296 | 296 | 176 | 262 |
| 2026-05 | 0 | -600 | -439 | -416 | -1,282 | -1,226 |
| 2026-06 | 0 | -2,885 | -3,115 | -3,099 | -30 | 2,818 |
| 2026-07 | 0 | -4,931 | -4,433 | -4,633 | -1,035 | 1,474 |
| 2026-08 | 0 | -2,301 | -1,749 | -2,126 | -796 | 191 |
| 2026-09 | 0 | -11,884 | -11,834 | -11,852 | -3,843 | 2,728 |

## Sensitivity to additional per-MWh charges

| Strategy | +$0/MWh | +$0.25/MWh | +$0.50/MWh | +$1/MWh | +$2/MWh |
|---|---:|---:|---:|---:|---:|
| No trade | 0 | 0 | 0 | 0 | 0 |
| Always INC | -12,119 | -13,751 | -15,383 | -18,647 | -25,175 |
| Load absolute INC | -11,085 | -12,564 | -14,043 | -17,000 | -22,915 |
| Calendar absolute INC | -11,644 | -13,139 | -14,635 | -17,626 | -23,608 |
| Load squared INC | -3,823 | -5,084 | -6,345 | -8,868 | -13,913 |
| Load squared two-way | -3,351 | -4,928 | -6,504 | -9,656 | -15,961 |

## Audit records

`signal_v2_config.json` and `signal_v2_freeze.json` retain the frozen rule and configuration hashes; `signal_v2_code_freeze.json` records the original implementation freeze. The original local run also wrote `availability_2026.json` (timestamp/count availability check) and `signal_v2_evaluation_started.json` (first evaluation marker). The one-shot evaluator rejects repeat runs when a numerical result already exists. Model selection and entry thresholds were not revised after this evaluation.

The modeled fee schedule is not a final participant invoice. The reported intervals do not correct for all earlier researcher choices. Creation timestamps are not independently verified public release timestamps. Historical load forecasts have limited missing hours. Execution, credit and financing constraints are not fully modeled.

## Interpretation of the single fixed-rule evaluation

**Conclusion.** The primary strategy lost $11,085, compared with -$12,119 for unconditional INC, an improvement of $1,034. Its equal-volume incremental P&L was -$89 and the paired interval crossed zero. The squared-loss INC control lost $3,823, so the observed outcome does not establish an advantage for absolute loss.

The primary strategy traded 9.4% less volume than unconditional INC. Against equal total INC volume, the 95% interval was [-$4,780, $5,190], consistent with no reliable timing benefit. A small improvement against an unscaled losing benchmark does not establish alpha.

Always INC generated $2,936 in gross profit but incurred $15,055 in modeled costs, or approximately $2.31/MWh. The primary strategy earned $2,762 gross and incurred $13,847 in charges. In this sample, the positive gross spread was more than offset by the cost burden.

An absolute-loss model targeting the conditional median can still retain positions with frequent small gains and rare large losses. Changing the loss function is not a substitute for tail-risk controls, and a conditional-mean target under squared loss is not intrinsically incorrect. This result pertains only to the tested fixed rules, not to all possible robust models.

After this evaluation, the 2026 outcome sample had been inspected. Subsequent rule changes must be labeled post-hoc and cannot treat the same observations as unseen. The frozen configuration, model and decision threshold remain unchanged.
