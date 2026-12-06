"""补充匹配检查：同一实测FAR的ROC比较，以及实际误差分布匹配。

这两项在主实验之后计算，明确标记补充分析，不替换预先定义的四项Holm检验。
"""
import argparse,csv,gzip,json
from pathlib import Path
import numpy as np
from scipy.stats import wasserstein_distance
from fogsearch.audio_experiment import cluster_ci
from fogsearch.benchmark import write_csv


def operating_point(negative,positive,far=.05):
    threshold=float(np.quantile(negative,1-far,method='higher'))
    greater=np.sum(negative>threshold);equal=np.sum(negative==threshold)
    tie=float(np.clip((far*len(negative)-greater)/equal,0,1)) if equal else 0.
    # Fractional tie acceptance = interpolation on the empirical ROC, not a deployed rule.
    flags=(positive>threshold).astype(float)+tie*(positive==threshold)
    actual=float(np.mean((negative>threshold).astype(float)+tie*(negative==threshold)))
    return flags,dict(threshold=threshold,tie_acceptance=tie,honest_fpr=actual)


def analyze(folder):
    folder=Path(folder)
    path=folder/'steps.csv'
    # GitHub keeps only steps.csv.gz (the plain file is >100 MB); read whichever exists.
    handle=path.open() if path.exists() else gzip.open(str(path)+'.gz','rt')
    with handle:
        rows=list(csv.DictReader(handle))
    usable=[r for r in rows if r['policy']=='fixed' and r['input_mode']=='estimated' and r.get('wall_aware','True')=='True' and r['missing']=='False']
    neg=[r for r in usable if r['attack']=='honest']
    pos=[r for r in usable if r['attack']!='honest' and r['fooled']=='True' and r['decoy_seen']=='True']
    nscore=np.array([[float(r['temporal']),float(r['map'])] for r in neg])
    pscore=np.array([[float(r['temporal']),float(r['map'])] for r in pos])
    ng=np.array([r['plan_id'] for r in neg]);pg=np.array([r['plan_id'] for r in pos])
    groups=np.unique(np.concatenate([ng,pg]));rng=np.random.default_rng(890)
    nn=[np.flatnonzero(ng==g) for g in groups];pp=[np.flatnonzero(pg==g) for g in groups]
    comparisons=[]
    for far in [.01,.05,.1]:
        ft,mt=operating_point(nscore[:,0],pscore[:,0],far)
        fm,mm=operating_point(nscore[:,1],pscore[:,1],far)
        boot=[]
        for _ in range(1000):
            selected=rng.integers(len(groups),size=len(groups))
            ni=np.concatenate([nn[i] for i in selected]);pi=np.concatenate([pp[i] for i in selected])
            if not len(ni) or not len(pi):continue
            bt,_=operating_point(nscore[ni,0],pscore[pi,0],far)
            bm,_=operating_point(nscore[ni,1],pscore[pi,1],far)
            boot.append(float(bm.mean()-bt.mean()))
        lo,hi=np.quantile(boot,[.025,.975])
        comparisons.append(dict(target_fpr=far,temporal_fpr=mt['honest_fpr'],map_fpr=mm['honest_fpr'],
                                temporal_recall=float(ft.mean()),map_recall=float(fm.mean()),
                                map_minus_time=float(fm.mean()-ft.mean()),lo=float(lo),hi=float(hi),
                                honest_steps=len(neg),conflicting_fooled_steps=len(pos),
                                note='Supplementary test-set ROC evaluation, ties interpolated; thresholds reestimated within plan-cluster bootstrap; not deployment tuning or one of the Holm tests.'))
    write_csv(folder/'matched_fpr_roc.csv',comparisons)
    # Same plan/s/p, but match entire empirical distributions rather than just their means.
    errors={}
    for r in usable:
        if r['attack'] in ['random','coherent'] and r['s']=='90' and r['p']=='0.75' and r['attacked']=='True':
            errors.setdefault((r['seed'],r['attack']),[]).append(float(r['error']))
    ep=list(csv.DictReader((folder/'episodes.csv').open()))
    selected={}
    for r in ep:
        if r['control']=='main' and r['policy']=='fixed' and r['input_mode']=='estimated' and r['s']=='90' and r['p']=='0.75':
            selected[(r['seed'],r['attack'])]=r
    pairs=[]
    for (seed,attack),co in selected.items():
        if attack!='coherent':continue
        a=errors.get((seed,'coherent'));b=errors.get((seed,'random'));ra=selected.get((seed,'random'))
        if not a or not b or not ra:continue
        distance=float(np.rad2deg(wasserstein_distance(a,b)))
        if distance<=15:
            pairs.append(dict(seed=seed,plan_id=co['plan_id'],wasserstein_deg=distance,
                              coherent_rounds=int(co['rounds']),random_rounds=int(ra['rounds']),
                              cost_difference=int(co['rounds'])-int(ra['rounds'])))
    write_csv(folder/'matched_error_distributions.csv',pairs)
    ci=cluster_ci([r['cost_difference'] for r in pairs],[r['plan_id'] for r in pairs]) if pairs else [None]*3
    result=dict(n_pairs=len(pairs),caliper_degrees=15,effect=ci[0],lo=ci[1],hi=ci[2],
                note='Supplementary same-layout s90/p.75 matching with empirical angular-error Wasserstein distance <=15deg; still post-exposure descriptive conditioning, not causal identification.')
    (folder/'matched_error_distributions_summary.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(dict(matched_fpr=comparisons,distribution_matching=result),indent=2))

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('folder',nargs='?',default='results/audio-full');args=ap.parse_args();analyze(args.folder)
