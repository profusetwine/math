"""Finite-window latency distributions, matched by stimulus and smoothed across conditions."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from sklearn.model_selection import GroupKFold
from threadpoolctl import threadpool_limits

root = Path(__file__).resolve().parents[1]
source = root / 'processed/Data02_clean.csv'
x = pd.read_csv(source).sort_values(['expID', 'Type']).reset_index(drop=True)
stim = x.CallType.to_numpy()
group = x.expID.to_numpy()
levels = ['control', 'flat', 'mod', 'tv']
beh = ['First', 'HeadsUp', 'Vocal', 'Approach']
assert set(stim) == set(levels) and pd.crosstab(x.expID, x.Type).eq(1).all().all()
assert x.Type.eq('control').equals(x.CallType.eq('control'))
assert not x[['Context','Npenguins','Distance','Date']].isna().any().any() and x.Npenguins.gt(0).all()
assert x.groupby('expID').Context.nunique().eq(1).all()
times = []
for b in beh[1:]:
    flag, t = x[b+'YesNo'], x[b+'Latency']
    assert flag.isin([0, 1]).all() and t[flag.eq(1)].ge(0).all()
    times.append(t.where(flag.eq(1), np.inf).to_numpy())
times = np.array(times).T
times = np.column_stack([times.min(1), times])
assert np.array_equal(np.isfinite(times[:, 0]), x.ResponseYesNo.eq(1))
denom = len(x)
cs, ns = np.unique(x.Context, return_counts=True)
mix = ns/denom
median = float(x.Npenguins.median())
g = np.log2(x.Npenguins.to_numpy()/median)
d = x.Distance.to_numpy()
c = x.Context.to_numpy()
idx = np.arange(denom)
grid = list(product([20.,35.,50.,80.,np.inf], [.75,1.5,3.,np.inf], [.15,.4,.7,1.]))
baseline = (np.inf, np.inf, 1.)
cut = [2, 5, 10]
# Endpoint is an observed response at any time within the recording, not an eventual lifetime response.
Y = np.concatenate([(times <= t) for t in cut] + [np.isfinite(times)], axis=1).astype(float)
D2 = (d[:,None]-d)**2
G2 = (g[:,None]-g)**2
same_c = c[:,None] == c
same_stim = stim[:,None] == stim
keep = same_stim & (group[:,None] != group)


def kernel(D2, G2, same_c, h):
    hd, hg, q = h
    return np.exp(-.5*(D2/hd**2 + G2/hg**2))*np.where(same_c, 1., q)


def loss(W, train, test):
    w = W[np.ix_(test, train)]
    return float(np.mean((w@Y[train]/w.sum(axis=1,keepdims=True)-Y[test])**2))


def cv():
    outer = list(GroupKFold(5, shuffle=True, random_state=20261205).split(idx, groups=group))
    scores = np.empty((len(grid), len(outer)+1))
    for i, hp in enumerate(grid):
        w = keep * kernel(D2, G2, same_c, hp)
        scores[i,0] = loss(w,idx,idx)
        for j,(train,_) in enumerate(outer, 1):
            scores[i,j] = loss(w,train,train)
    best = [grid[k] for k in scores.argmin(axis=0)]
    metrics = {}
    for name in ['kernel','type_only']:
        ls = []
        for (train,test),hp in zip(outer,best[1:]):
            w = keep * kernel(D2, G2, same_c, hp if name=='kernel' else baseline)
            ls.append(loss(w,train,test))
        metrics[name] = float(np.average(ls, weights=[len(test) for _,test in outer]))
    return best[0], metrics


def interval(a):
    valid = a[np.isfinite(a)]
    return [float(v) for v in np.quantile(valid, [.025,.975])] if len(valid) else None


def run():
    h, scores = cv()
    rng = np.random.default_rng(20261205)
    ids, mapping = np.unique(group, return_inverse=True)
    nboot = 2000
    # Multiplicity of the whole experiment, shared by its natural and control trials.
    multiplicity = np.vstack([np.ones(len(ids)), rng.multinomial(len(ids),np.full(len(ids),1/len(ids)),size=nboot)])[:,mapping]
    predictions = []
    for s, distance in product(levels, [50,100,150]):
        selected = stim==s
        t = times[selected]
        local = kernel((d[selected]-distance)**2, g[selected]**2, cs[:,None]==c[selected], h)
        weights = np.zeros((nboot+1, len(t)))
        for wk, pk in zip(local,mix):
            wk = wk*multiplicity[:,selected]
            assert (wk.sum(axis=1)>0).all()
            weights += pk*wk/wk.sum(axis=1,keepdims=True)
        nearby = d[selected]==distance
        for k,b in enumerate(beh):
            ok = np.isfinite(t[:,k]); p = weights@ok.astype(float)
            observed = int((ok&nearby).sum())
            m = np.full(nboot+1,np.nan)
            if ok.any():
                order = np.where(ok)[0][np.argsort(t[ok,k], kind='stable')]
                valid = p>0
                pos = (weights[valid][:,order].cumsum(axis=1) < .5*p[valid,None]).sum(axis=1)
                m[valid] = t[order[pos],k]
            predictions.append(dict(stimulus=s,distance=distance,behaviour=b,n=int(nearby.sum()),events=observed,
                p=float(p[0]), p_ci=interval(p[1:]), median_s=float(m[0]) if observed else None,
                median_ci=interval(m[1:]) if observed else None,
                valid_median_resamples=int(np.isfinite(m[1:]).sum()), report='latency' if observed else 'NR'))
    return h, scores, predictions


with threadpool_limits(limits=1):
    h, scores, predictions = run()

# Two conditional distance summaries on the same natural responders and covariates.
responders = x.loc[(stim != 'control') & np.isfinite(times[:,0])].copy()
responders['first_s'] = times[responders.index, 0]
responders['d50'] = (responders.Distance-80)/50
responders['g'] = np.log2(responders.Npenguins/median)
responders['log_first'] = np.log(responders.first_s.replace(0, .5))
distance_checks = {}
for outcome in ['first_s', 'log_first']:
    fit = smf.ols(outcome+' ~ d50 + g + C(Context) + C(CallType)', responders).fit(
        cov_type='cluster', cov_kwds={'groups':responders.PlaybackTrack}, use_t=True)
    vals = np.r_[fit.params['d50'], fit.conf_int().loc['d50']]
    if outcome == 'log_first':
        vals = np.exp(vals)
    distance_checks[outcome] = dict(estimate=float(vals[0]), ci95=vals[1:].tolist())
notes = {s:{'n':int(mask.sum()), 'first':int(np.isfinite(times[mask,0]).sum()),
            'by_10s':int((times[mask,0]<=10).sum()),
            'responder_median_s':{b:float(np.median(v)) if len(v) else None for b,k in zip(beh,times.T)
                                  for v in [k[mask & np.isfinite(k)]]}}
         for s,mask in [('natural',stim!='control'),('control',stim=='control')]}
mod_100 = x.loc[x.CallType.eq('mod') & x.Distance.eq(100)]
out = dict(source=source.name,sha256=sha256(source.read_bytes()).hexdigest(),n_pairs=int(x.expID.nunique()),
    size_median=median,context_weights=dict(zip(cs,mix)),kernel=dict(distance_m=h[0],log2_size=h[1],other_context=h[2]),
    score='Mean Brier loss over four outcomes by 2, 5, 10 s and by end of recording; 5 outer experiment folds, leave-one-experiment-out inner tuning.',
    held_out_loss=scores,observed=notes, flagged_zero_onsets=dict(zip(beh,(times==0).sum(axis=0).tolist())),
    mod_100_dates=mod_100.Date.value_counts().to_dict(),
    median_definition='Context-standardised joint subdistribution divided by its endpoint probability, then inverted at 0.5. NR suppresses the time if no events at that exact type and distance, regardless of group size.',
    bootstrap='2000 whole-pair percentile resamples, fixed smoothness, median size and target context mix; latency intervals exclude resamples with no weighted event.',
    distance_among_responders=dict(n=len(responders), immediate=int(responders.first_s.eq(0).sum()),
        tracks=int(responders.PlaybackTrack.nunique()),
        method='Per 50 m, adjusted for call type, context and log2 size; track-cluster t intervals. first_s is a mean difference in seconds; log_first is a geometric mean ratio, replacing zero by 0.5 s only in this check.',
        **distance_checks), predictions=predictions)
folder=root/'results/Q3/response_latency'
folder.mkdir(parents=True,exist_ok=True)
(folder/'frozen_numbers.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n',encoding='utf8',newline='\n')
