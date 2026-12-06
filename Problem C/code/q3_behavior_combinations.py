"""Problem 3, block 3: observed and adjusted group-level behaviour combinations."""
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss
from sklearn.model_selection import GroupKFold

ROOT = Path(__file__).resolve().parents[1]
source = ROOT / 'processed/Data02_clean.csv'
x = pd.read_csv(source).sort_values(['expID', 'Type']).reset_index(drop=True)
stim = ['control', 'flat', 'mod', 'tv']
eight = ['none', 'H', 'V', 'A', 'HV', 'HA', 'VA', 'HVA']
five = ['none', 'H', 'V', 'HV', 'any_A']
flags = ['HeadsUpYesNo', 'VocalYesNo', 'ApproachYesNo']
assert x[flags].isin([0, 1]).all().all() and x[flags].max(axis=1).equals(x.ResponseYesNo)
assert pd.crosstab(x.expID, x.Type).eq(1).all().all() and x.Type.eq('control').equals(x.CallType.eq('control'))
assert set(x.CallType) == set(stim) and set(x.Context) == {'commuting', 'after', 'searching'}
assert x.Distance.notna().all() and x.Npenguins.gt(0).all()
x['combo'] = [''.join(b for b, flag in zip('HVA', row) if flag) or 'none' for row in x[flags].to_numpy()]
counts = pd.crosstab(x.CallType, x.combo).reindex(index=stim, columns=eight, fill_value=0)
rates = counts.div(counts.sum(axis=1), axis=0)
pairs = x.pivot(index='expID', columns='Type', values='combo')
n = len(pairs)
unit = np.eye(8, dtype=np.int16)
delta = unit[pairs.call.map(eight.index)] - unit[pairs.control.map(eight.index)]
observed_l1 = abs(delta.sum(axis=0)).sum()
seed = 20261205
perm_rng, boot_rng = [np.random.default_rng(s) for s in np.random.SeedSequence(seed).spawn(2)]
extreme = 0
for _ in range(100):
    signs = 2 * perm_rng.integers(2, size=(1000, n), dtype=np.int16) - 1
    extreme += int((abs(signs @ delta).sum(axis=1) >= observed_l1).sum())
test = dict(TV=observed_l1 / (2*n), permutations=100000, at_least_as_extreme=extreme,
            p_plus_one=(extreme+1)/100001, null='exchangeable stimulus labels within each experiment')

y = x.combo.map(lambda c: five.index('any_A' if 'A' in c else c)).to_numpy()
z = np.column_stack([x.CallType.eq(s) for s in stim] + [x.Context.eq('searching'), x.Context.eq('after'),
                    (x.Distance-80)/50, np.log2(x.Npenguins/8)])
reference = np.column_stack((np.eye(4), np.zeros((4, 4))))
row_ids = x.reset_index().pivot(index='expID', columns='Type', values='index').loc[pairs.index, ['call', 'control']].to_numpy()
cv = GroupKFold(n_splits=5, shuffle=True, random_state=seed)
groups = x.expID.to_numpy()
rows_all = np.arange(len(y))


def fit(design, labels, C):
    m = LogisticRegression(C=C, solver='lbfgs', max_iter=500, tol=1e-8).fit(design, labels)
    assert m.n_iter_.max() < m.max_iter and np.array_equal(m.classes_, np.arange(5))
    return m


def tune(design, rows):
    folds = list(cv.split(rows, groups=groups[rows]))
    scores = {}
    for C in [0.1, 0.3, 1., 3., 10., 30., 100.]:
        pred = np.zeros((len(rows), 5))
        for train, held in folds:
            tr = rows[train]
            pred[held] = fit(design[tr], y[tr], C).predict_proba(design[rows[held]])
        scores[C] = float(log_loss(y[rows], pred, labels=range(5)))
    return min(scores, key=scores.get), scores


pooled_design = np.column_stack((z[:, 0], 1-z[:, 0], z[:, 4:]))
C, scores = tune(z, rows_all)
_, pooled = tune(pooled_design, rows_all)
nested_cv = {}
for name, design in [('full', z), ('pooled_natural', pooled_design)]:
    pred = np.zeros((len(y), 5))
    details = []
    for train, held in cv.split(rows_all, groups=groups):
        assert not np.intersect1d(groups[train], groups[held]).size
        chosen, _ = tune(design, train)
        pred[held] = fit(design[train], y[train], chosen).predict_proba(design[held])
        details.append(dict(n=len(held), C=chosen, loss=float(log_loss(y[held], pred[held], labels=range(5)))))
    nested_cv[name] = dict(log_loss=float(log_loss(y, pred, labels=range(5))), folds=details)
model = fit(z, y, C)
estimate = model.predict_proba(reference)
draws = []
for _ in range(2000):
    rows = row_ids[boot_rng.integers(n, size=n)].ravel()
    draws.append(fit(z[rows], y[rows], C).predict_proba(reference))
draws = np.asarray(draws)
assert np.allclose(draws.sum(axis=2), 1.) and np.allclose(estimate.sum(axis=1), 1.)
contrasts = {}
for i, j in combinations(range(4), 2):
    low, high = np.quantile(draws[:, j] - draws[:, i], [.025, .975], axis=0)
    contrasts[f'{stim[j]} minus {stim[i]}'] = {k: dict(delta=v, lo=l, hi=h) for k, v, l, h in
        zip(five, estimate[j]-estimate[i], low, high)}

# Resample intact pairs sharing the natural track (or field date), including their controls.
cluster_seed = 20261206
cluster_intervals = {}
for unit in ['PlaybackTrack', 'Date']:
    labels = x[unit].to_numpy()[row_ids[:, 0]]
    blocks = [row_ids[labels == key].ravel() for key in np.unique(labels)]
    rng = np.random.default_rng(cluster_seed)
    diffs = []
    for _ in range(2000):
        rows = np.concatenate([blocks[j] for j in rng.integers(len(blocks), size=len(blocks))])
        if len(np.unique(y[rows])) < len(five) or not z[rows, :4].any(axis=0).all():
            continue
        pred = fit(z[rows], y[rows], C).predict_proba(reference)
        diffs.append([pred[1, 3]-pred[0, 3], pred[1, 3]-pred[3, 3], pred[3, 2]-pred[2, 2]])
    names = ['flat_minus_control_HV', 'flat_minus_tv_HV', 'tv_minus_mod_V']
    intervals = np.quantile(diffs, [.025, .975], axis=0).T
    cluster_intervals[unit] = dict(clusters=len(blocks), valid=len(diffs),
                                  ci95={k: v.tolist() for k, v in zip(names, intervals)})

natural = counts.loc[stim[1:]].sum()
out = dict(source=source.name, sha256=sha256(source.read_bytes()).hexdigest(), seed=seed, n_pairs=n,
    observed_counts=counts.to_dict('index'), observed_probabilities=rates.to_dict('index'),
    natural_counts=natural.to_dict(), natural_probabilities=(natural/n).to_dict(),
    multiple_behaviour_counts={'natural': int(natural[['HV','HA','VA','HVA']].sum()),
                               'control': int(counts.loc['control', ['HV','HA','VA','HVA']].sum())},
    paired_permutation=test, outcomes=five, reference='commuting, 80 m, 8 penguins; probabilities per trial',
    features=stim + ['searching', 'after', '(Distance-80)/50', 'log2(Npenguins/8)'],
    fit='Multinomial logit with L2 coefficient penalty and unpenalised intercepts; all four stimulus indicators.',
    grouped_cv=dict(folds=5, metric='five-fold tuning loss on the full data', C=C, full=scores, pooled_natural=pooled),
    nested_cv=dict(method='Five outer experiment folds, five inner experiment folds for C; mean outer loss per trial.',
                   **nested_cv),
    coefficients=model.coef_.tolist(), intercepts=model.intercept_.tolist(),
    fitted={s:dict(zip(five, p)) for s,p in zip(stim, estimate)},
    bootstrap='2000 whole-experiment resamples; pointwise percentile intervals, chosen C held fixed.',
    contrasts=contrasts, cluster_sensitivity=dict(seed=cluster_seed, draws=2000,
        method='Sample clusters with replacement, carrying whole pairs; require all stimuli and outcomes. Fixed C, pointwise intervals.',
        by_unit=cluster_intervals))
target = ROOT / 'results/Q3/behavior_combinations/frozen_numbers.json'
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text(json.dumps(out, indent=2, allow_nan=False) + '\n', encoding='utf8', newline='\n')
