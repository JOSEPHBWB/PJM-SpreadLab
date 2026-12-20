"""Presentation-only interpretation of saved one-shot outcomes; does not fit/evaluate models."""
import json
import signal_v2 as V
r=json.loads((V.OUT/'signal_v2_results.json').read_text())
V.report(r)  # regenerate presentation only, keeping this script idempotent
p=r['strategies']['Load absolute INC'];b=r['strategies']['Always INC'];s=r['strategies']['Load squared INC'];volume=r['paired_primary_increment']['Equal-volume INC']
summary=f'**Research conclusion:** v2 did not establish a deployable profitable signal. The primary strategy lost ${-p["net"]:,.0f}; it lost ${p["net"]-b["net"]:,.0f} less than unconditional INC, but its increment versus equal-volume uniform INC was ${volume["increment_total"]:,.0f}, with an interval spanning zero. The squared-loss INC control lost only ${-s["net"]:,.0f}; this result does not support absolute loss outperforming squared loss.'
assessment=['## Interpretation of the Single Fixed-Rule Evaluation','',summary,'',
 f'The primary strategy traded {1-p["mwh"]/b["mwh"]:.1%} less volume than unconditional INC. The equal-volume incremental 95% interval was [${volume["ci95_period_total"][0]:,.0f}, ${volume["ci95_period_total"][1]:,.0f}], providing no reliable evidence of timing value. A small increment over an unscaled losing benchmark does not establish alpha.','',
 f'Unconditional INC generated ${b["gross"]:,.0f} gross P&L and ${b["cost"]:,.0f} in modeled charges, averaging ${b["cost"]/b["mwh"]:.2f}/MWh. The primary strategy generated ${p["gross"]:,.0f} gross and incurred ${p["cost"]:,.0f} in charges. Positive gross spreads did not offset cost pressure.','',
 'Absolute loss targets a conditional median and can retain positions with frequent gains but rare severe losses. Changing the loss function is not a substitute for risk management; the conditional-mean objective of squared loss is not inherently incorrect. This result applies only to the frozen rules tested and does not rule out other robust models.','',
 'The 2026 data have been inspected after this evaluation. Subsequent rule changes must be labeled post-hoc; these observations cannot be treated as unseen. The configuration, model and threshold were not revised.']
(V.OUT/'V2_ASSESSMENT.md').write_text('\n'.join(assessment))
path=V.OUT/'SIGNAL_V2_2026.md';text=path.read_text();text=text.replace('\n\n','\n\n'+summary+'\n\n',1);text+='\n\n'+'\n'.join(assessment)
path.write_text(text)
V.render_html(text,V.OUT/'signal_v2.png',V.OUT/'PJM_2026_Frozen_Evaluation.html')
print('Saved interpretation from existing numerical results; no refits.')
