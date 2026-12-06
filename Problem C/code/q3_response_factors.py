"""Problem 3, block 2: marginal logistic model for any observed group response."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf

ROOT = Path(__file__).resolve().parents[1]
source = ROOT / 'processed/Data02_clean.csv'
x = pd.read_csv(source)
flags = ['HeadsUpYesNo', 'VocalYesNo', 'ApproachYesNo']
assert not x[['expID', 'Date', 'Context', 'CallType', 'Distance', 'Npenguins', *flags]].isna().any().any()
assert x[flags].isin([0, 1]).all().all() and x[flags].max(axis=1).equals(x.ResponseYesNo)
assert pd.crosstab(x.expID, x.Type)[['call', 'control']].eq(1).all().all()
assert x.Type.eq('control').equals(x.CallType.eq('control'))
assert set(x.Context) == {'commuting', 'searching', 'after'} and set(x.CallType) == {'flat','mod','tv','control'}
assert x.groupby('expID').Date.nunique().eq(1).all() and x.Npenguins.gt(0).all()
x['natural'] = x.Type.eq('call').astype(int)
for name, level in [('search', 'searching'), ('after', 'after')]:
    x[name] = x.Context.eq(level).astype(int)
x['d'] = (x.Distance - 80)/50
x['g'] = np.log2(x.Npenguins/8)
# Share slopes across natural call types to avoid fitting sparse type-by-context response cells separately.
formula = 'ResponseYesNo ~ C(CallType) + search + after + d + g + natural:(search + after + d + g)'
models = {key: smf.gee(formula, key, x, family=sm.families.Binomial(),
                       cov_struct=sm.cov_struct.Independence()).fit(cov_type='robust') for key in ['expID', 'Date']}
assert all(m.converged and int(m.nobs) == len(x) for m in models.values())
assert np.allclose(models['expID'].params, models['Date'].params)


def odds(m, term):
    test = m.t_test(term + ' = 0')
    estimate = np.asarray(test.effect).item()
    return dict(odds_ratio=float(np.exp(estimate)), ci95=np.exp(test.conf_int()[0]).tolist(), p=float(test.pvalue))


tests = {'natural_types_equal': 'C(CallType)[T.flat]=C(CallType)[T.mod], C(CallType)[T.mod]=C(CallType)[T.tv]',
         'stimulus_by_context': 'natural:search=0, natural:after=0'}
fits = {}
for key, model in models.items():
    fits[key] = dict(clusters=int(x[key].nunique()), coefficients=model.params.to_dict(),
                     effects={t: {'control': odds(model, t), 'natural': odds(model, f'{t} + natural:{t}')}
                              for t in ['search', 'after', 'd', 'g']},
                     joint_wald_p={name: float(model.wald_test(hyp, scalar=True).pvalue)
                                   for name, hyp in tests.items()})
counts = x.groupby(['Context','Type']).ResponseYesNo.agg(['sum','size']).reset_index().to_dict('records')
result = dict(source=source.name, sha256=sha256(source.read_bytes()).hexdigest(), n=len(x), formula=formula,
              reference='Control, commuting, 80 m, 8 penguins; d per 50 m, g per doubling of group size.',
              estimation='Binomial logit GEE; independence working correlation, robust sandwich covariance.',
              observed_context_counts=counts,
              median_size_natural=x.loc[x.natural.eq(1)].groupby('Context').Npenguins.median().to_dict(),
              fits=fits)
calls = x.loc[x.natural.eq(1)]
assert calls.PlaybackTrack.notna().all() and calls.groupby('PlaybackTrack').CallType.nunique().eq(1).all()
track = smf.gee('ResponseYesNo ~ C(CallType) + search + after + d + g', 'PlaybackTrack', calls,
                family=sm.families.Binomial(), cov_struct=sm.cov_struct.Independence()).fit(cov_type='robust')
assert track.converged and int(track.nobs) == len(calls)
for term in ['search', 'after', 'd', 'g']:
    assert np.isclose(track.params[term], models['expID'].params[term] + models['expID'].params['natural:' + term])
result['recording_check'] = dict(n_natural=len(calls), tracks=int(calls.PlaybackTrack.nunique()),
    tracks_by_type=calls.groupby('CallType').PlaybackTrack.nunique().to_dict(),
    formula=track.model.formula, cluster='PlaybackTrack', coefficients=track.params.to_dict(),
    types_equal_wald_p=float(track.wald_test('C(CallType)[T.mod]=0, C(CallType)[T.tv]=0', scalar=True).pvalue))
out = ROOT / 'results/Q3/response_factors.json'
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(result, indent=2, allow_nan=False) + '\n', encoding='utf8')
