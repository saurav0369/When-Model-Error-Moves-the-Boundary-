from __future__ import annotations
import csv, json, math, random
from pathlib import Path
from statistics import mean
try:
    from scipy.stats import binomtest, spearmanr
except Exception as e:
    raise RuntimeError("scipy is required for exact binomial intervals and Spearman analysis") from e

ROOT = Path(__file__).resolve().parent
RES = ROOT / "results"
SHOCKS = (5.0,10.0,15.0,20.0)
BOOT_N = 20_000
BOOT_SEED = 20260930


def boot_ci(values, rng, n=BOOT_N):
    vals=list(values); m=len(vals)
    reps=[]
    for _ in range(n):
        reps.append(mean(vals[rng.randrange(m)] for _ in range(m)))
    reps.sort()
    lo=reps[int(0.025*n)]
    hi=reps[min(n-1,int(0.975*n))]
    return [lo,hi]


def exact_ci(k,n):
    ci=binomtest(k,n).proportion_ci(confidence_level=0.95,method='exact')
    return [ci.low,ci.high]


def bin_name(d):
    if 2.0 <= d < 4.6666666667: return "near"
    if 4.6666666667 <= d < 7.3333333333: return "middle"
    if 7.3333333333 <= d <= 10.000000001: return "far"
    return "outside"


def main():
    rows=list(csv.DictReader((RES/'world_level_outcomes.csv').open()))
    for r in rows:
        for k in ['shock','boundary_distance','raw_degradation_vs_line_cut','normalized_value','min_headroom','min_cash']:
            if r.get(k,'')!='': r[k]=float(r[k])
        for k in ['nominal_recession_failure','true_optimum_recession_failure']:
            if r.get(k,'')!='': r[k]=int(r[k])

    rng=random.Random(BOOT_SEED)
    summary=[]; gradient=[]; correlations=[]
    for fam in ['min_cash','leverage']:
        for shock in SHOCKS:
            rr=[r for r in rows if r['family']==fam and r['regime']=='cash_trap' and r['shock']==shock]
            n=len(rr); k=sum(r['nominal_recession_failure'] for r in rr); kt=sum(r['true_optimum_recession_failure'] for r in rr)
            vals=[r['normalized_value'] for r in rr if math.isfinite(r['normalized_value'])]
            deg=[r['raw_degradation_vs_line_cut'] for r in rr]
            summary.append({
                'family':fam,'shock':shock,'n':n,
                'failure_count':k,'failure_rate':k/n,'failure_ci95':exact_ci(k,n),
                'true_failure_count':kt,'true_failure_rate':kt/n,'true_failure_ci95':exact_ci(kt,n),
                'mean_normalized_value':mean(vals),'normalized_value_ci95':boot_ci(vals,rng),
                'mean_degradation':mean(deg),'degradation_ci95':boot_ci(deg,rng),
                'mean_min_headroom':mean(r['min_headroom'] for r in rr),
            })
            # fixed boundary bins
            for b in ['near','middle','far','outside']:
                br=[r for r in rr if bin_name(r['boundary_distance'])==b]
                if br:
                    gradient.append({'family':fam,'shock':shock,'bin':b,'n':len(br),
                                     'failures':sum(r['nominal_recession_failure'] for r in br),
                                     'failure_rate':mean(r['nominal_recession_failure'] for r in br),
                                     'mean_degradation':mean(r['raw_degradation_vs_line_cut'] for r in br),
                                     'mean_boundary_distance':mean(r['boundary_distance'] for r in br)})
            rho,p=spearmanr([r['boundary_distance'] for r in rr],deg)
            correlations.append({'family':fam,'shock':shock,'spearman_rho_distance_vs_degradation':float(rho),'p_descriptive':float(p)})

    anchor=[x for x in summary if x['shock']==15.0]
    output={'status':'COMPLETE_SOURCE_ANCHORED_FOLLOWUP','summary':summary,'anchor_15':anchor,
            'boundary_bins':gradient,'correlations':correlations,
            'interpretation_warning':'Synthetic source-anchored replication; not hash-continuous with unavailable CleanCredit-v1 frozen archive.'}
    (RES/'summary.json').write_text(json.dumps(output,indent=2,sort_keys=True),encoding='utf-8')

    fields=['family','shock','n','failure_count','failure_rate','failure_ci95','true_failure_count','true_failure_rate','true_failure_ci95','mean_normalized_value','normalized_value_ci95','mean_degradation','degradation_ci95','mean_min_headroom']
    with (RES/'summary.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader()
        for x in summary:
            y=x.copy();
            for k in ['failure_ci95','true_failure_ci95','normalized_value_ci95','degradation_ci95']:
                y[k]=json.dumps(y[k])
            w.writerow(y)
    print(json.dumps(output['anchor_15'],indent=2))

if __name__=='__main__': main()
