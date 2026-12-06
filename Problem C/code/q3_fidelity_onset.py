"""Natural-call fidelity validation and empirical first-response curves for Problem 3."""
from hashlib import sha256
from pathlib import Path
import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
import statsmodels.api as sm
from statsmodels.stats.multitest import multipletests
from threadpoolctl import threadpool_limits

root = Path(__file__).resolve().parents[1]
src = root / 'processed/Data02_clean.csv'
q2file = root / 'results/Q2/frozen_numbers.json'
q2 = json.loads(q2file.read_text())
digest = sha256(src.read_bytes()).hexdigest()
assert q2['selected_model'] == 'hill' and q2['source_sha256'][src.name] == digest
x = pd.read_csv(src).sort_values(['expID', 'Type']).reset_index(drop=True)
beh = ['HeadsUp', 'Vocal', 'Approach']
flags = [b+'YesNo' for b in beh]
assert x[flags].isin([0, 1]).all().all() and x[flags].max(axis=1).equals(x.ResponseYesNo)
assert pd.crosstab(x.expID, x.Type).eq(1).all().all() and x.Type.eq('control').equals(x.CallType.eq('control'))
times = []
for b in beh:
    t = x[b+'Latency'].where(x[b+'YesNo'].eq(1))
    assert t.notna().equals(x[b+'YesNo'].eq(1)) and t.dropna().ge(0).all()
    times.append(t)
x['first'] = pd.concat(times, axis=1).min(axis=1)
assert x['first'].notna().equals(x.ResponseYesNo.eq(1))
n = x.loc[x.Type.eq('call')].copy().reset_index(drop=True)
assert n.expID.is_unique and n.Distance.between(min(q2['distances_m']), max(q2['distances_m'])).all()
for kind, sub in n.groupby('CallType'):
    a, L, p = q2['model_fits'][kind]['hill']['params']
    fidelity = a / (1 + (sub.Distance/L)**p)
    n.loc[sub.index, 'fidelity'] = fidelity
    assert [int(fidelity.ge(t).sum()) for t in q2['thresholds']] == q2['playback'][kind]['at_or_above']
assert n.fidelity.between(0, 1).all() and n.PlaybackTrack.notna().all()
common = np.column_stack([n.Context.eq('searching'), n.Context.eq('after'), np.log2(n.Npenguins/8)])
f = (n.fidelity.to_numpy()-.6)/.1
designs = {'type_distance': np.column_stack([common, *(n.CallType.eq(s) for s in ['flat','mod','tv']), (n.Distance-80)/50]),
           'fidelity': np.column_stack([common, f]), 'context_size': common}
labels = ['none', 'H', 'V', 'HV', 'any_A']
y = np.where(n.ApproachYesNo, 4, n.HeadsUpYesNo + 2*n.VocalYesNo)
seed = 20261205
grid = [.1, .3, 1., 3., 10., 30., 100.]


def losses(z, train, test, c):
    m = LogisticRegression(C=c, max_iter=500, tol=1e-8).fit(z[train], y[train])
    assert list(m.classes_) == list(range(5)) and m.n_iter_.max() < m.max_iter
    return -np.log(m.predict_proba(z[test])[np.arange(len(test)), y[test]])


def nested(groups):
    cv = GroupKFold(5, shuffle=True, random_state=seed)
    records = {k: [] for k in designs}
    for train, test in cv.split(y, groups=groups):
        assert not set(groups[train]) & set(groups[test])
        inner = [(train[a], train[b]) for a,b in cv.split(train, groups=groups[train])]
        for key, z in designs.items():
            c = min(grid, key=lambda v: np.concatenate([losses(z,a,b,v) for a,b in inner]).mean())
            held = losses(z,train,test,c)
            records[key].append(dict(n=len(test), C=c, loss=float(held.mean())))
    return {k: dict(folds=r, log_loss=float(np.average([v['loss'] for v in r], weights=[v['n'] for v in r])))
            for k,r in records.items()}


def draw_curves():
    end = 60  # seconds of observation from playback onset
    series = {}
    panels = [('Stimulus', x, 'CallType', [('control','Control'), ('flat','Flat'), ('mod','Modulated'), ('tv','Two-voice')]),
              ('Context (natural calls)', n, 'Context', [('commuting','Commuting'), ('after','After feeding'), ('searching','Searching')])]
    styles = [('#303030','-'),('#0072B2','--'),('#A74400','-.'),('#00745F',':')]
    plt.rcParams.update({'font.size':9, 'pdf.fonttype':42, 'axes.spines.right':False, 'axes.spines.top':False})
    fig, axes = plt.subplots(1,2,figsize=(7.1,2.8), sharey=True)
    fig.subplots_adjust(left=.085, right=.985, bottom=.36, top=.90, wspace=.12)
    for ax, (title, data, key, levels), letter in zip(axes, panels, 'AB'):
        series[key] = {}
        for (value, label),(color, ls) in zip(levels, styles):
            rows = data.loc[data[key].eq(value)]
            onset, count = np.unique(rows['first'].dropna(), return_counts=True)
            prob = count.cumsum()/len(rows)
            assert count.sum() == rows.ResponseYesNo.sum()
            series[key][value] = dict(n=len(rows), events=int(count.sum()), onsets_s=onset.tolist(), events_at_onset=count.tolist())
            ax.step(np.r_[0,onset,end], np.r_[0,100*prob,100*prob[-1]], where='post', lw=1.65,
                    color=color, ls=ls, label=f'{label} ({count.sum()}/{len(rows)})')
        ax.set(xlim=(-.5,end), ylim=(0,102), xticks=range(0,end+1,10), yticks=[0,25,50,75,100], xlabel='Time since playback (s)')
        ax.set_title(f'{letter}. {title}', loc='left', fontsize=10, fontweight='bold')
        ax.grid(axis='y', color='.88', lw=.6)
        ax.legend(loc='upper center', bbox_to_anchor=(.5,-.31), ncol=2, frameon=False, fontsize=8, columnspacing=.9, handlelength=2.1)
    axes[0].set_ylabel('Trials with a response (%)')
    assert x['first'].dropna().between(0,end).all()
    fig.savefig(root/'paper/figures/q3_first_onset.pdf', metadata={'CreationDate':None,'ModDate':None})
    plt.close(fig)
    return series


with threadpool_limits(limits=1):
    scores = {g:nested(n[g].to_numpy()) for g in ['expID','PlaybackTrack']}
slopes = {}
for flag in flags:
    m = sm.GLM(n[flag], sm.add_constant(designs['fidelity']), family=sm.families.Binomial()).fit(
        cov_type='cluster', cov_kwds={'groups':n.PlaybackTrack})
    assert m.converged
    slopes[flag] = dict(events=int(n[flag].sum()), OR=float(np.exp(m.params.iloc[-1])),
                        ci95=np.exp(m.conf_int().iloc[-1]).tolist(), p=float(m.pvalues.iloc[-1]))
for s, p in zip(slopes.values(), multipletests([s['p'] for s in slopes.values()], method='holm')[1]):
    s['holm_p'] = float(p)
v = n.loc[n.VocalYesNo.eq(1)]
assert v.VocalRelNCalls.eq(v.VocalNcalls-v.VocalNcallsBefore).all()
rho, p = spearmanr(v.VocalLatency, v.VocalRelNCalls)
out = dict(source_sha256={src.name:digest,'Q2/frozen_numbers.json':sha256(q2file.read_bytes()).hexdigest()},
           n=len(n), tracks=int(n.PlaybackTrack.nunique()), outcomes=dict(zip(labels,np.bincount(y).tolist())), seed=seed,
           cv='Same 5 outer group folds; in each training partition choose C by pooled log loss on 5 inner group folds; mean per held-out trial.',
           C_grid=grid, held_out=scores, behaviour_per_0p10_fidelity=slopes,
           behaviour_model='Binary logit adjusted for context and log2 group size; track-clustered pointwise Wald intervals; Holm across three behaviours.',
           latency_excess_calls=dict(n=len(v),spearman_rho=float(rho),unadjusted_trial_p=float(p)),
           immediate_first=int(x['first'].eq(0).sum()),
           last_first_onset_s=x.groupby('Type')['first'].max().to_dict(), curves=draw_curves())
target = root/'results/Q3/fidelity_onset/frozen_numbers.json'
target.parent.mkdir(parents=True,exist_ok=True)
target.write_text(json.dumps(out,indent=2,allow_nan=False)+'\n',encoding='utf8')
