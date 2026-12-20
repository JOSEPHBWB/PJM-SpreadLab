"""Frozen robust INC-only policy; one prequential 2026 evaluation, no result-based retuning."""
import base64,datetime,hashlib,html,json,re
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import research as R
import signals as S
ROOT=R.ROOT;OUT=R.OUT
CFG=json.loads((ROOT/'signal_v2_config.json').read_text())

def policy(pred,cost):
    return (np.asarray(pred)>np.asarray(cost)+CFG['extra_entry_buffer_usd_mwh']).astype(float)

def load_prices():
    old=R.load_data()
    body=json.loads((ROOT/'data/western_hub_2026.json').read_text())
    new=pd.DataFrame(body['items']).sort_values('datetime_beginning_utc').reset_index(drop=True)
    new['utc']=pd.to_datetime(new.datetime_beginning_utc,utc=True)
    new['local']=pd.to_datetime(new.datetime_beginning_ept)
    assert new.utc.is_unique and (new.pnode_id==51288).all()
    assert (new.utc.dt.tz_convert('America/New_York').dt.tz_localize(None)==new.local).all()
    for market in ['da','rt']:
        price=new[f'total_lmp_{market}'];assert np.isfinite(price).all()
        parts=sum(new[f'{part}_{market}'] for part in ['system_energy_price','congestion_price','marginal_loss_price'])
        assert np.abs(parts-price).max()<2e-5
    for k,v in {'date':new.local.dt.strftime('%Y-%m-%d'),'month':new.local.dt.strftime('%Y-%m'),'year':new.local.dt.year,'hour':new.local.dt.hour,'he':new.local.dt.hour+1,'weekend':(new.local.dt.dayofweek>=5).astype(int),'quarter':new.local.dt.quarter,'spread':new.total_lmp_da-new.total_lmp_rt}.items():new[k]=v
    allprices=pd.concat([old,new],ignore_index=True).sort_values('utc').reset_index(drop=True)
    assert allprices.utc.is_unique and (allprices.utc.diff().dropna()==pd.Timedelta(hours=1)).all()
    return R.attach_costs(allprices)

def hg(loss):return HistGradientBoostingRegressor(loss=loss,**CFG['hgb'])

def fit_month(train,test):
    ci=float((train.inc_unit_east+train.admin_segment).mean())
    cd=float((train.dec_unit_east+train.admin_segment).mean())
    models={'Load absolute INC':(hg('absolute_error'),S.CAL+S.LOAD),'Calendar absolute INC':(hg('absolute_error'),S.CAL),'Load squared INC':(hg('squared_error'),S.CAL+S.LOAD)}
    predictions={}
    for name,(model,features) in models.items():
        model.fit(train[features],train.spread)
        predictions[name]=model.predict(test[features])
    q={k:policy(v,ci) for k,v in predictions.items()}
    squared=predictions['Load squared INC']
    q['Load squared two-way']=np.where((squared-ci>0)&(squared-ci>=-squared-cd),1.,np.where(-squared-cd>0,-1.,0.))
    return q,predictions,ci,cd

def run():
    resultpath=OUT/'signal_v2_results.json'
    if resultpath.exists():raise RuntimeError('Evaluation already exists; refuse a second evaluation run.')
    freeze=json.loads((ROOT/'signal_v2_freeze.json').read_text())
    digest=hashlib.sha256((ROOT/'signal_v2_config.json').read_bytes()).hexdigest()
    assert digest==freeze['config_sha256'],'Frozen config changed'
    codefreeze=json.loads((ROOT/'signal_v2_code_freeze.json').read_text())
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==codefreeze['signal_v2_py_sha256']
    (OUT/'signal_v2_evaluation_started.json').write_text(json.dumps({'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'config_sha256':digest,'protocol':'first evaluation; no model selection from results'},indent=2))
    prices=load_prices();d,qa=S.build_features(prices)
    mask=(d.year==2026)&d.available
    e=d[mask].copy().reset_index(drop=True)
    names=['Load absolute INC','Calendar absolute INC','Load squared INC','Load squared two-way']
    qs={'No trade':np.zeros(len(e)),'Always INC':np.ones(len(e)),**{n:np.zeros(len(e)) for n in names}}
    preds={n:np.full(len(e),np.nan) for n in names[:-1]};audit=[]
    for month,g in e.groupby('month',sort=True):
        cut=pd.Timestamp(month+'-01')-pd.Timedelta(days=CFG['label_embargo_days'])
        train=d[(d.local<cut)&d.available]
        assert len(train)>30000 and train.local.max()<cut
        q,p,ci,cd=fit_month(train,g)
        ids=g.index.to_numpy()
        for name in names:qs[name][ids]=q[name]
        for name in preds:preds[name][ids]=p[name]
        audit.append({'month':month,'cutoff_exclusive':str(cut),'last_train_target':str(train.local.max()),'train_hours':len(train),'eval_hours':len(g),'expected_inc_cost':ci,'expected_dec_cost':cd})
        print('fitted',month,'train',len(train),'eval',len(g),flush=True)
    summaries={};monthly={};ledger={};sensitivity=[]
    for name,q in qs.items():
        net,gross,cost=R.pnl(e,q)
        summaries[name]=R.metrics(e,q,net,gross,cost)
        summaries[name]['invoice5_net']=float(R.pnl(e,q,invoices=5)[0].sum())
        ledger[name]={'q':q,'net':net,'gross':gross,'cost':cost}
        monthly[name]={}
        for month,g in e.groupby('month'):
            ids=g.index.to_numpy();monthly[name][month]=R.metrics(g,q[ids],net[ids],gross[ids],cost[ids])
        for extra in CFG['cost_sensitivity_usd_mwh']:sensitivity.append({'strategy':name,'extra_usd_mwh':extra,'net':float(R.pnl(e,q,extra=extra)[0].sum())})
    def daily(x):return pd.Series(x,index=e.date).groupby(level=0).sum().to_numpy()
    primary='Load absolute INC';paired={}
    for base in ['Always INC','Calendar absolute INC','Load squared INC','No trade']:
        paired[base]=R.paired_bootstrap(daily(ledger[primary]['net']),daily(ledger[base]['net']))
    matched=np.full(len(e),np.abs(qs[primary]).mean());matched_net,_,_=R.pnl(e,matched)
    paired['Equal-volume INC']=R.paired_bootstrap(daily(ledger[primary]['net']),daily(matched_net))
    result={'config':CFG,'freeze':freeze,'code_freeze':codefreeze,'availability':json.loads((ROOT/'data/availability_2026.json').read_text()),'qa':qa,'eval_months':list(monthly[primary]),'evaluation_hours':len(e),'strategies':summaries,'monthly':monthly,'paired_primary_increment':paired,'cost_sensitivity':sensitivity,'training_audit':audit}
    # Save numerical outcome once, even if presentation rendering later fails.
    resultpath.write_text(json.dumps(result,indent=2,allow_nan=False))
    rows=[]
    for i,row in e.iterrows():
        rows.append({'utc':str(row.utc),'issue_utc':str(row.issue),'decision_utc':str(row.decision),'assumed_available_utc':str(row.assumed_available),'median_spread_prediction':float(preds[primary][i]),'strategies':{name:{k:float(v[i]) for k,v in ls.items()} for name,ls in ledger.items()}})
    (OUT/'signal_v2_hourly_ledger.json').write_text(json.dumps(rows,allow_nan=False))
    plot(e,ledger)
    report(result)
    print('RESULTS',json.dumps({'net':{k:v['net']for k,v in summaries.items()},'paired':paired},ensure_ascii=False),flush=True)

def plot(e,ledger):
    fig,ax=plt.subplots(figsize=(12,5),layout='constrained')
    for name in ['Always INC','Load absolute INC','Calendar absolute INC','Load squared INC','Load squared two-way']:
        ax.plot(e.utc,np.cumsum(ledger[name]['net']),label=name,lw=1.4)
    ax.axhline(0,color='gray',lw=.6);ax.legend(fontsize=9)
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=2));ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m'))
    ax.set(title='Frozen v2 | 2026 follow-on evaluation',ylabel='Cost-adjusted P&L, USD (<=1 MW/hour)')
    fig.savefig(OUT/'signal_v2.png',dpi=150);plt.close(fig)

def report(r):
    primary='Load absolute INC';p=r['strategies'][primary];b=r['strategies']['Always INC'];pair=r['paired_primary_increment']['Always INC']
    lines=['# PJM SpreadLab v2: Frozen-Rule 2026 Evaluation','',
      f'**Results:** The primary absolute-loss INC-only strategy earns ${p["net"]:,.0f} after modeled costs, versus ${b["net"]:,.0f} for unconditional INC on the same sample, an increment of ${p["net"]-b["net"]:,.0f}.','',
      f'**Uncertainty:** The paired block bootstrap 95% interval for incremental P&L versus unconditional INC is [${pair["ci95_period_total"][0]:,.0f}, ${pair["ci95_period_total"][1]:,.0f}]. This prespecified comparison remains subject to sample length and regime changes.','',
      '**Sample status:** v2 was designed after reviewing 2022–2025 results. Its configuration and code were frozen before downloading 2026 spread outcomes in this project, and all controls were retained. Some 2026 DA prices had been used in other work, so this is a chronological fixed-rule follow-on rather than a completely untouched blind test.','',
      '## Frozen Rules','',
      '- Primary policy: HGB absolute_error estimates a conditional median; INC or no trade, at most 1 MW per hour.',
      '- Entry threshold: prediction > average training-period INC cost + $0.50/MWh. Absolute loss is not an expected-return estimate; realized evaluation retains all tail P&L.',
      '- Monthly expanding training with labels lagged at least 90 days; older 2026 labels can enter later training months under the same rule.',
      '- Inputs use only load forecasts, revisions and calendar information available before D−1 10:00 EPT, assuming a 15-minute post-creation availability buffer.', '',
      'Configuration SHA-256: '+r['freeze']['config_sha256'], '',
      f'Common complete end month: {r["availability"]["common_end_month"]}; evaluation includes {r["evaluation_hours"]:,} forecast-covered hours. Missing forecast hours are excluded consistently across all strategies. Preliminary operating reserve and regional mapping assumptions follow METHODS.md.','',
      '## Returns and Risk','',
      R.md_table(['Strategy','Traded MWh','Gross P&L $','Charges $','Cost-adjusted P&L $','Maximum drawdown $','Worst day $','Daily ES95 $'],[[name,f"{v['mwh']:,.0f}",f"{v['gross']:,.0f}",f"{v['cost']:,.0f}",f"{v['net']:,.0f}",f"{v['mdd']:,.0f}",f"{v['worst_day']:,.0f}",f"{v['daily_es95']:,.0f}"]for name,v in r['strategies'].items()]),'',
      '## Incremental Primary-Strategy Returns','',
      R.md_table(['Control','Total increment $','95% paired interval $'],[[name,f"{v['increment_total']:,.0f}",f"[{v['ci95_period_total'][0]:,.0f}, {v['ci95_period_total'][1]:,.0f}]"]for name,v in r['paired_primary_increment'].items()]),'',
      'The squared-loss INC control isolates the loss-function change while holding permitted direction fixed. The equal-total-volume uniform INC control separates exposure reduction from timing, but does not match tail risk or credit usage.','',
      '## Monthly Results','',
      R.md_table(['Month']+list(r['strategies']),[[month]+[f"{r['monthly'][name][month]['net']:,.0f}"for name in r['strategies']]for month in r['eval_months']]),'',
      '## Additional Cost Sensitivity','',
      R.md_table(['Strategy']+[f'+${c}/MWh'for c in CFG['cost_sensitivity_usd_mwh']],[[name]+[f"{v['net']:,.0f}"for v in r['cost_sensitivity']if v['strategy']==name]for name in r['strategies']]),'',
      '## Audit Records','',
      'signal_v2_config.json and signal_v2_freeze.json record the prespecified rules and configuration hash; signal_v2_code_freeze.json records the original implementation freeze. availability_2026.json records timestamp/count availability checks; signal_v2_evaluation_started.json marks the first evaluation. The evaluator rejects repeat runs when results exist. No model or threshold was reselected from these outcomes.','',
      'METRICS: Modeled charges are not a final full invoice; intervals do not adjust for all researcher choices. Forecast creation times are not independently verified public release times. Historical load forecasts have limited missing hours; execution, credit and financing are not fully modeled.','']
    text='\n'.join(lines);(OUT/'SIGNAL_V2_2026.md').write_text(text)
    render_html(text,OUT/'signal_v2.png',OUT/'PJM_2026_Frozen_Evaluation.html')

def render_html(text,picture,dest):
    blocks=[]
    for para in text.split('\n\n'):
        if para.startswith('|'):
            cells=[[c.strip()for c in row.strip('|').split('|')]for row in para.splitlines()]
            blocks.append('<div class="table"><table><tr>'+''.join('<th>'+html.escape(c)+'</th>'for c in cells[0])+'</tr>'+''.join('<tr>'+''.join('<td>'+html.escape(c)+'</td>'for c in row)+'</tr>'for row in cells[2:])+'</table></div>')
        elif para.startswith('#'):
            n=len(para)-len(para.lstrip('#'));blocks.append(f'<h{n}>'+html.escape(para[n:].strip())+f'</h{n}>')
        else:blocks.append('<p>'+re.sub(r'\*\*(.+?)\*\*',r'<strong>\1</strong>',html.escape(para)).replace('\n','<br>')+'</p>')
    data=base64.b64encode(picture.read_bytes()).decode();body=''.join(blocks).replace('</h1>','</h1><img src="data:image/png;base64,'+data+'" alt="Frozen v2 2026 equity curves">',1)
    dest.write_text('<!doctype html><html lang="en"><meta charset="utf-8"><title>PJM 2026 Frozen Evaluation</title><style>body{max-width:1200px;margin:40px auto;padding:0 24px;background:#f8fafc;color:#172033;font:16px/1.8 system-ui}img{width:100%}.table{overflow:auto}table{border-collapse:collapse;white-space:nowrap;background:white;width:100%;font-size:13px}th,td{padding:8px 12px;border-bottom:1px solid #ddd;text-align:right}th{background:#e2e8f0}th:first-child,td:first-child{text-align:left}p{overflow-wrap:anywhere}</style>'+body+'</html>')

if __name__=='__main__':run()
