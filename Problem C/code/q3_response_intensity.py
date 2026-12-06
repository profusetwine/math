"""Problem 3, block 4: recorded intensity per playback and among responders."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from statsmodels.discrete.truncated_model import TruncatedLFNegativeBinomialP, TruncatedLFPoisson

root = Path(__file__).resolve().parents[1]
source = root / 'processed/Data02_clean.csv'
x = pd.read_csv(source)
flags = {'VocalNcalls': 'VocalYesNo', 'VocalRelNCalls': 'VocalYesNo',
         'HeadsUpDuration': 'HeadsUpYesNo', 'ApproachDuration': 'ApproachYesNo'}
assert pd.crosstab(x.expID, x.Type)[['call', 'control']].eq(1).all().all()
assert x.Type.eq('control').equals(x.CallType.eq('control'))
assert not x[[*flags, *flags.values(), 'VocalNcallsBefore', 'Context', 'CallType', 'Date',
              'Npenguins', 'Distance', 'PlaybackTrack']].isna().any().any()
assert x[list(flags)].ge(0).all().all() and x.Npenguins.gt(0).all()
assert x.VocalRelNCalls.equals((x.VocalNcalls - x.VocalNcallsBefore).clip(lower=0))
for y, f in flags.items():
    if y != 'VocalNcalls':
        assert x[y].gt(0).astype(int).equals(x[f])
x['d'] = (x.Distance-80)/50
x['g'] = np.log2(x.Npenguins/8)
levels = ['control', 'flat', 'mod', 'tv']
pairs = x.pivot(index='expID', columns='Type', values=list(flags))
seed = 20261205
rows = np.random.default_rng(seed).integers(len(pairs), size=(10000, len(pairs)))
outputs = {}
for y, flag in flags.items():
    d = (pairs[y]['call']-pairs[y]['control']).to_numpy()
    stats = {}
    for level in levels:
        part = x.loc[x.CallType.eq(level)]
        positive = part.loc[part[flag].eq(1), y]
        stats[level] = dict(trials=len(part), responders=len(positive),
                            median=float(positive.median()) if len(positive) else None,
                            at_60=int(positive.eq(60).sum()) if y.endswith('Duration') else None)
    outputs[y] = dict(by_stimulus=stats, all_trial_means=pairs[y].mean().to_dict(),
                      paired_mean_difference=float(d.mean()),
                      ci95=np.quantile(d[rows].mean(axis=1), [.025, .975]).tolist())

# Conditional fits use natural calls only: five control vocal responders, no control approaches.
calls = x.loc[x.Type.eq('call')].copy()
rhs = ' ~ C(CallType) + C(Context) + g + d'
joint = 'C(CallType)[T.mod]=0, C(CallType)[T.tv]=0'
v = calls.loc[calls.VocalYesNo.eq(1)]
h = calls.loc[calls.HeadsUpYesNo.eq(1)]


def describe(fit, df, unit):
    return dict(n=len(df), clusters=df[unit].nunique(), coef=fit.params.to_dict(),
                ci95={k: v.tolist() for k, v in fit.conf_int().iterrows()},
                natural_type_joint_F_p=float(fit.f_test(joint).pvalue), aic=float(fit.aic))


conditional = {}
for unit in ['PlaybackTrack', 'Date']:
    results = {}
    for name, cls in [('truncated_NB2', TruncatedLFNegativeBinomialP), ('truncated_Poisson', TruncatedLFPoisson)]:
        m = cls.from_formula('VocalRelNCalls'+rhs, v).fit(disp=False, maxiter=300, cov_type='cluster',
            cov_kwds={'groups': v[unit]}, use_t=True)
        assert m.mle_retvals['converged'] and m.nobs == len(v)
        results[name] = describe(m, v, unit)
    for name, subset in [('log_head_seconds', h), ('log_head_seconds_below_60', h.loc[h.HeadsUpDuration.lt(60)])]:
        m = smf.ols('np.log(HeadsUpDuration)'+rhs, subset).fit(cov_type='cluster',
            cov_kwds={'groups': subset[unit]}, use_t=True)
        assert m.nobs == len(subset)
        results[name] = describe(m, subset, unit)
    conditional[unit] = results

window_check = {}
for behaviour in ['HeadsUp', 'Approach']:
    flag = x[behaviour+'YesNo'].eq(1)
    onset = x[behaviour+'Latency'].where(flag, 0)
    assert onset.between(0, 60).all()
    duration = x[behaviour+'Duration']
    within_window = duration.clip(upper=60-onset)
    paired = x.assign(within_window=within_window).pivot(index='expID', columns='Type', values='within_window')
    window_check[behaviour] = dict(
        exceeds_window=int((duration > within_window).sum()),
        seconds_over_window=int((duration - within_window).sum()),
        paired_mean_difference=float((paired.call - paired.control).mean()))

out = dict(source=source.name, sha256=sha256(source.read_bytes()).hexdigest(), n_pairs=len(pairs),
           per_trial='Natural minus control, pointwise percentile intervals, 10000 resamples of whole experiments.',
           seed=seed, summaries=outputs, raw_positive_without_vocal_response=int((x.VocalNcalls.gt(0)&x.VocalYesNo.eq(0)).sum()),
           conditional_design='Responding natural trials: flat and after-feeding references; distance per 50 m, group size per doubling. Track-cluster t intervals and joint F tests, date clusters as sensitivity.',
           vocal_model='Zero-truncated NB2 for positive excess calls; zero-truncated Poisson comparison.',
           head_model='Log-linear model for recorded positive durations; refit excluding records at 60 s.',
           approach='Observed durations only; no positive control and upper-tail lengths not identified.',
           conditional=conditional, duration_window_s=60,
           window_check='Sensitivity only: limit each observed group duration to 60 s minus the flagged onset.',
           window_capped_durations=window_check)
target = root / 'results/Q3/response_intensity/frozen_numbers.json'
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text(json.dumps(out, indent=2, allow_nan=False)+'\n', encoding='utf8')
