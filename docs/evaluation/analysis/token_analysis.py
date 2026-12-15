"""Offline paired usage audit. Run python3 token_analysis.py REPO_ROOT."""
from collections import Counter
from pathlib import Path
import csv
import json
import math
import sys


def read_call_usage(message):
    """Read usage once, including responses saved with formatting errors."""
    # Failed tool-call parsing keeps the API response inside the error record.
    return (
        message.get("usage")
        or message.get("extra", {}).get("response", {}).get("usage")
    )


def main():
    root=Path(sys.argv[1])
    out=Path(__file__).resolve().parent
    def read(f):
        return json.loads(f.read_text())
    def save(name,rows):
        with (out/name).open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    cases=[i['instance_id'] for i in read(root/'docs/evaluation/cases.json')]
    conditions=['baseline','with-tree']
    runs={}
    excluded=set()
    for case in cases:
        for cond in conditions:
            for rep in (1,2,3):
                d=read(root/f'runs/{case}/diagnoses/{cond}/run-{rep}.json')
                s=d['info']['model_stats']
                calls=[m for m in d['messages'] if 'cost' in m.get('extra',{})]
                assert len(calls)==s['api_calls']
                assert math.isclose(sum(m['extra']['cost'] for m in calls),s['instance_cost'],abs_tol=1e-10)
                r=Counter(calls=len(calls),usd=s['instance_cost'],first_cost=calls[0]['extra']['cost'],missing=0)
                for i,m in enumerate(calls):
                    u=read_call_usage(m)
                    if not u:
                        r['missing']+=1
                        excluded.add(case)
                        continue
                    a,b=u['input_tokens'],u['output_tokens']
                    c=u['input_tokens_details']['cached_tokens']
                    w=u['input_tokens_details']['cache_write_tokens']
                    t=u['output_tokens_details']['reasoning_tokens']
                    assert a+b==u['total_tokens'] and 0<=t<=b and a>=c+w
                    # Empirical decomposition of recorded estimates. Not an external price list.
                    components=dict(ordinary_usd=(a-c-w)*.1e-6,read_usd=c*.01e-6,write_usd=w*.125e-6,output_usd=b*.5e-6)
                    assert abs(sum(components.values())-m['extra']['cost'])<1e-10,(case,i,u,m['extra']['cost'])
                    r.update(components)
                    r.update(dict(input=a,cache_read=c,cache_write=w,ordinary=a-c-w,output=b,reasoning=t,total=a+b,first_input=a if i==0 else 0))
                runs[case,cond,rep]=r
    print('Excluded',sorted(excluded))
    def aggregate(cond,select):
        return Counter({key:sum(v[key] for (case,co,rep),v in runs.items() if co==cond and select(case,rep)) for key in next(iter(runs.values()))})
    def complete(case,rep):
        return case not in excluded
    base,mapped=[aggregate(c,complete) for c in conditions]
    rows=[]
    for key,x in base.items():
        y=mapped[key]
        if not x:continue
        rows.append(dict(metric=key,baseline=x,with_map=y,delta=y-x,percent_change=100*(y/x-1)))
        print(key,x,y,round(y-x,7),round(100*(y/x-1),2))
    for cond in conditions:
        x=aggregate(cond,lambda a,b:True)
        print('Full',cond,x['calls'],x['usd'],x['missing'],x['first_cost'])
    for key in ['first_input','input','total','usd']:
        print(key,'higher in',sum(sum(runs[case,'with-tree',i][key]-runs[case,'baseline',i][key] for i in (1,2,3))>0 for case in cases if case not in excluded))
    save('tokens-summary.csv',rows)
    save('tokens-runs.csv',[dict(case=k,condition=c,rep=i,included=k not in excluded,**v) for (k,c,i),v in runs.items()])
    import matplotlib
    matplotlib.use('Agg')
    matplotlib.rcParams['pdf.fonttype']=42
    import matplotlib.pyplot as plt
    n=(len(cases)-len(excluded))*3
    for group in (base,mapped):
        print('first input per attempt, cache share, later cost',group['first_input']/n,group['cache_read']/group['input'],group['usd']-group['first_cost'])
    print('first call share of cost gap',(mapped['first_cost']-base['first_cost'])/(mapped['usd']-base['usd']))
    fig,axes=plt.subplots(2,1,figsize=(8.9,4.8))
    ink='#172D45'
    fig.subplots_adjust(left=.17,right=.88,top=.81,bottom=.17,hspace=.95)
    fig.text(.035,.915,'Why fewer calls still cost more',weight='bold',size=17,color=ink)
    for ax,title,key1,key2,labels in zip(axes,['Input tokens (millions)','Estimated diagnosis cost (USD)'],['input','usd'],['cache_read','first_cost'],[('Other input','Cache reads'),('First call','Later calls')]):
        for y,r in enumerate([mapped,base]):
            scale=1e6 if key1=='input' else 1
            a,b=(r[key1]-r[key2])/scale,r[key2]/scale
            if scale==1:a,b=b,a
            ax.barh(y,a,color='#00776D',height=.64)
            ax.barh(y,b,left=a,color='#DBE6EE',height=.64)
            fmt='.2f' if scale>1 else '.3f'
            ax.text(a+b+(.22 if scale>1 else .009),y,format(a+b,fmt),va='center',weight='bold',color=ink)
            ax.text(a+b/2,y,labels[1]+'  '+format(b,fmt),ha='center',va='center',color=ink,size=10)
        ax.set_yticks([0,1],['With map','Baseline'])
        ax.set_xticks([])
        ax.set_title(title,loc='left',color=ink,weight='bold',size=11)
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0,colors=ink)
        values=[format((v['input']-v['cache_read'])/scale,'.2f')+'M' if scale>1 else '$'+format(v['first_cost'],'.3f') for v in (base,mapped)]
        ax.text(0,-.26,'■  '+labels[0]+'   '+values[0]+' baseline  /  '+values[1]+' with map',color='#00776D',transform=ax.transAxes,size=10,parse_math=False)
    fig.text(.035,.025,f'{len(cases)-len(excluded)} bugs with complete usage logs  •  {n} attempts per condition  •  Repeated context counts on every call',size=9,color=ink)
    for ext in ('png','pdf'):
        fig.savefig(out/('tokens.'+ext),dpi=240,metadata={'CreationDate':None} if ext=='pdf' else None)


if __name__ == "__main__":
    main()
