"""Problem 3, block 1: unadjusted within-experiment difference in any response."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest

ROOT = Path(__file__).resolve().parents[1]
source = ROOT / 'processed/Data02_clean.csv'
data = pd.read_csv(source)
flags = ['HeadsUpYesNo', 'VocalYesNo', 'ApproachYesNo']
assert data[flags + ['ResponseYesNo']].isin([0, 1]).all().all()
assert data[flags].max(axis=1).equals(data.ResponseYesNo)
assert data[['expID', 'Type', 'Distance']].notna().all().all()
pairs = data.pivot(index='expID', columns='Type', values='ResponseYesNo')
assert set(pairs.columns) == {'call', 'control'} and not pairs.isna().any().any()


def compare(frame):
    n = len(frame)
    d = frame.call - frame.control
    b, c = int((d == 1).sum()), int((d == -1).sum())
    return dict(n_pairs=n, both=int((frame.call & frame.control).sum()),
                call_only=b, control_only=c, neither=int(frame.eq(0).all(axis=1).sum()),
                call_responses=int(frame.call.sum()), control_responses=int(frame.control.sum()),
                call_rate=float(frame.call.mean()), control_rate=float(frame.control.mean()),
                risk_difference=float(d.mean()),
                exact_mcnemar_two_sided_p=binomtest(b, b+c).pvalue if b+c else 1.)


full = compare(pairs)
# Resampling whole pairs is equivalent to drawing counts of differences -1, 0, +1.
n = len(pairs)
seed, reps = 20261205, 100000
freq = np.bincount((pairs.call - pairs.control + 1).to_numpy(), minlength=3)
draws = np.random.default_rng(seed).multinomial(n, freq/n, size=reps)
ci = np.quantile((draws[:, 2] - draws[:, 0])/n, [.025, .975]).tolist()
dist = data.pivot(index='expID', columns='Type', values='Distance')
result = dict(source=source.name, sha256=sha256(source.read_bytes()).hexdigest(),
              outcome='Group showed at least one of head raising, vocalizing, approaching.',
              full=full, paired_risk_difference_ci95=dict(method='paired percentile bootstrap',
              draws=reps, seed=seed, bounds=ci),
              same_recorded_distance=compare(pairs.loc[dist.call == dist.control]),
              interpretation='Unadjusted comparison; inference treats distinct experiment pairs as independent.')
out = ROOT / 'results/Q3/paired_response.json'
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(result, indent=2, allow_nan=False) + '\n', encoding='utf8')
