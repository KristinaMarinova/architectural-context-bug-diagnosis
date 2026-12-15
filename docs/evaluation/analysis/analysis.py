"""Run with python3 analysis.py /path/to/repo. Requires numpy, scipy and matplotlib."""
import csv,json,sys
from pathlib import Path
import numpy as np
from scipy.stats import binomtest
import matplotlib
matplotlib.use('Agg')
matplotlib.rcParams['pdf.fonttype']=42
import matplotlib.pyplot as plt
root=Path(sys.argv[1])
out=Path(__file__).resolve().parent
docs=root/'docs/evaluation'
def read(f):
    return json.loads(f.read_text())
def save(name,rows):
    with (out/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
data=read(docs/'localization-results.json')
assert set(data)=={x['instance_id'] for x in read(docs/'cases.json')} and len(data)==50
rows=[]
timing=[]
for case,c in data.items():
    folder=root/'runs'/case
    f=folder/'maps/timing.json'
    if f.exists():
        timing.append(read(f)['map_build_seconds'])
    eligible=any(g['functions'] for g in c['gold'].values())
    for r in c['runs']:
        uid=r['output_id']
        sub=uid.split('/',1)[1]+'.json'
        info=read(folder/'diagnoses'/sub)['info']
        assert info['exit_status']==r['status'] and uid.startswith(case+'/'+r['condition']+'/')
        ok=r['status']=='Submitted'
        assert (r['file_hit'] is not None)==ok and (r['function_hit'] is not None)==(eligible and ok)
        stats=info['model_stats']
        row=dict(id=uid,completed=int(ok),file=int(bool(r['file_hit'])),function=int(bool(r['function_hit'])) if eligible else None,calls=stats['api_calls'],seconds=info['elapsed_seconds'],usd=stats['instance_cost'],correctness=None,clarity=None)
        if ok:
            j=read(root/'judgeResults'/(uid+'.json'))
            assert j['output_id']==uid
            for key in ('correctness','clarity'):
                row[key]={'Yes':1,'No':0}[j['judgment'][key]['score']]
        rows.append(row)
indexed={r['id']:r for r in rows}
assert len(indexed)==len(rows)==300
save('attempts.csv',rows)
print('map timing',len(timing),np.median(timing))
def human(who):
    result={}
    for line in (docs/f'assessment-{who}.md').read_text().splitlines():
        if '/run-' in line and line.startswith('|'):
            uid,a,b=[s.strip().strip('`') for s in line.split('|')[1:4]]
            if uid in indexed and indexed[uid]['completed']:
                assert a in ('Yes','No') and b in ('Yes','No')
                result[uid]=(int(a=='Yes'),int(b=='Yes'))
    return result
h,k=map(human,['Stipe','Kristina'])
assert h.keys()==k.keys()
print('manual',len(h),sum(h[i]==k[i] for i in h))
for col,key in enumerate(['correctness','clarity']):
    print(key,'human yes',sum(a[col] for a in h.values()),'judge disagreements',[i for i in h if h[i][col]!=indexed[i][key]])
metrics=['completed','file','function','calls','seconds','usd']
labels=['Completion','File Top-1','Function Top-1','API calls','Agent time (s)','Cost (USD)']
conditions=['baseline','with-tree']
rng=np.random.default_rng(20261213)
def repetition_summary(metric, attempts):
    """Return one success rate per repetition, plus its mean and sample SD."""
    # Axes are eligible bugs, conditions and repetitions, in that order.
    for condition, rates in zip(conditions, attempts.mean(axis=0) * 100, strict=True):
        yield dict(
            metric=metric,
            condition=condition,
            bugs=len(attempts),
            run_1_pct=rates[0],
            run_2_pct=rates[1],
            run_3_pct=rates[2],
            mean_pct=rates.mean(),
            sample_sd_pp=rates.std(ddof=1),
        )


repetitions = []
results=[]
diffs=[]
for m,key in enumerate(metrics):
    a=np.array([[[indexed[f'{case}/{cond}/run-{i}'][key] for i in (1,2,3)] for cond in conditions] for case in data],float)
    valid=np.isfinite(a).all(axis=(1,2))
    a=a[valid]
    if key in ("completed", "file", "function"):
        repetitions.extend(repetition_summary(key, a))
    means=a.mean(axis=2)
    delta=(means[:,1]-means[:,0])*(100 if m<3 else 1)
    diffs.append(delta)
    lo,hi=np.quantile(rng.choice(delta,(50000,len(delta))).mean(axis=1),[.025,.975])
    gain=int(sum(delta>0 if m<3 else delta<0))
    loss=int(sum(delta<0 if m<3 else delta>0))
    p=binomtest(gain,gain+loss).pvalue if gain+loss else 1.
    results.append(dict(metric=key,bugs=len(a),baseline=means[:,0].mean(),with_map=means[:,1].mean(),difference=delta.mean(),ci_low=lo,ci_high=hi,better=gain,tied=len(a)-gain-loss,worse=loss,sign_p=p))
    print(key,'totals',a.sum(axis=(0,2)),'medians',np.median(a,axis=(0,2)))
adj=0
for i,r in enumerate(sorted(results,key=lambda r:r['sign_p'])):
    adj=max(adj,min(1,r['sign_p']*(len(results)-i)))
    r['holm_p']=adj
save('statistics.csv',results)
save('repetitions.csv', repetitions)
for cond in conditions:
    s=[r for r in rows if '/'+cond+'/' in r['id'] and r['completed']]
    print(cond,len(s),[(key,sum(v),len(v)) for key in ['file','function','correctness','clarity'] for v in [[r[key] for r in s if r[key]!=None]]])
ink='#172D45'
teal='#00776D'
rust='#AF4826'
plt.rcParams.update({'font.size':11,'text.color':ink,'axes.labelcolor':ink,'xtick.color':ink,'ytick.color':ink,'pdf.fonttype':42})
def export(fig,name):
    for ext in ['pdf','png']:
        fig.savefig(out/(name+'.'+ext),dpi=240,facecolor='white',metadata={'CreationDate':None} if ext=='pdf' else None)
    plt.close(fig)
fig,ax=plt.subplots(figsize=(9,3.65))
fig.subplots_adjust(left=.21,right=.91,top=.79,bottom=.23)
fig.text(.025,.9,'Change in success rate with a dependency map',weight='bold',size=16)
ax.axvline(0,color=ink,ls='--',lw=1)
for i,r in enumerate(results[:3]):
    y=2-i
    ax.plot([r['ci_low'],r['ci_high']],[y,y],lw=3,color=teal,solid_capstyle='round')
    ax.scatter(r['difference'],y,color=teal,s=86,zorder=3,edgecolor='white')
    ax.text(r['ci_high']+.35,y,f"{r['difference']:+.2f}",va='center',weight='bold')
ax.set(yticks=[2,1,0],yticklabels=labels[:3],ylim=(-.55,2.55),xlim=(-3,13),xlabel='With map minus baseline (percentage points)')
ax.spines[:].set_visible(False)
ax.tick_params(length=0,pad=6)
ax.grid(axis='x',alpha=.16)
fig.text(.025,.028,'95% paired bootstrap intervals across bugs. All attempts count, including incomplete runs.'+'\n50 bugs for completion and file localization, 46 for function localization. Three attempts per condition.',fontsize=9)
export(fig,'localization')
# Keep the report figure compact. Its caption explains the sorting and timing scope.
figure, axes = plt.subplots(1, 3, figsize=(6.5, 2.35))
figure.subplots_adjust(left=0.065, right=0.99, top=0.82, bottom=0.28, wspace=0.43)
panel_titles = ("API calls", "Elapsed run time (s)", "Estimated cost\n(thousandths of USD)")
for metric_index, (axis, title) in enumerate(zip(axes, panel_titles), start=3):
    scale = 1000 if metric_index == 5 else 1
    changes = np.sort(diffs[metric_index] * scale)
    colours = [teal if value < 0 else rust if value > 0 else ink for value in changes]
    axis.axhline(0, color=ink, linewidth=0.8)
    axis.scatter(np.arange(1, len(changes) + 1), changes, c=colours, s=12)
    axis.set_title(title, fontsize=9, color=ink)
    axis.set_xticks([1, 25, 50])
    axis.set_xlabel("Bug rank", fontsize=8)
    axis.tick_params(labelsize=8, length=2)
    axis.spines[:].set_visible(False)
    axis.grid(axis="y", alpha=0.15)
    axis.set_axisbelow(True)
    axis.text(
        0.5, -0.43,
        f"{sum(changes < 0)} lower / {sum(changes == 0)} tied / {sum(changes > 0)} higher",
        transform=axis.transAxes, ha="center", fontsize=8,
    )
export(figure, 'efficiency')
