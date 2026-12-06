"""Task 7: compare paired playback outcomes and propagation by call type, not by trial."""
from hashlib import sha256
import json
from pathlib import Path

import pandas as pd

root = Path(__file__).resolve().parents[1]
inputs = {}


def load(i):
    path = root / f'processed/Data{i:02d}_clean.csv'
    inputs[path.name] = sha256(path.read_bytes()).hexdigest()
    return pd.read_csv(path)


types = ['flat', 'mod', 'tv']
distances = [4, 8, 16, 32, 64, 128, 256]
prop = {t: {} for t in types}
for m, metric in enumerate(['spectrogram', 'spectrum', 'envelope']):
    for j, t in enumerate(types):
        x = load(3 + 3*m + j)
        assert list(x) == [f'{d}m' for d in distances] and len(x) == 300
        for d in distances:
            values = x[f'{d}m'].dropna()
            assert not values.empty and values.between(-1, 1).all()
            prop[t].setdefault(str(d), {})[metric] = {'n': len(values), 'median': float(values.median())}

x = load(2)
cols = ['ResponseYesNo', 'HeadsUpYesNo', 'VocalYesNo', 'ApproachYesNo']
assert x[cols].isin([0, 1]).all().all() and x[cols[1:]].max(axis=1).equals(x.ResponseYesNo)
assert not x.duplicated(['expID', 'Type']).any() and set(x.Type) == {'call', 'control'}
calls = x[x.Type == 'call'].set_index('expID')
controls = x[x.Type == 'control'].set_index('expID')
assert len(calls) == 139 and set(calls.index) == set(controls.index) and set(calls.CallType) == set(types)
assert x[['Distance', 'Npenguins']].notna().all().all()
play = {}
for t, g in calls.groupby('CallType'):
    paired = controls.loc[g.index]
    delta = g.ResponseYesNo - paired.ResponseYesNo
    play[t] = {
        'n_pairs': len(g), 'call_counts': g[cols].sum().astype(int).to_dict(),
        'control_counts': paired[cols].sum().astype(int).to_dict(),
        'call_only': int((delta == 1).sum()), 'control_only': int((delta == -1).sum()),
        'head_and_vocal_no_approach': int(((g.HeadsUpYesNo == 1) & (g.VocalYesNo == 1) & (g.ApproachYesNo == 0)).sum()),
        'vocal_only': int(((g.HeadsUpYesNo == 0) & (g.VocalYesNo == 1) & (g.ApproachYesNo == 0)).sum()),
        'median_call_distance_m': float(g.Distance.median()),
    }

result = dict(source_sha256=inputs, reference_distance_m=1, propagation=prop, playback=play,
              unit='Propagation: available correlations at each distance, not independent birds. Playback: one trial per stimulus per expID, group-level outcomes; controls assigned by paired natural call.',
              distance_mismatch_pairs=int((calls.Distance != controls.loc[calls.index].Distance).sum()),
              group_size_mismatch_pairs=int((calls.Npenguins != controls.loc[calls.index].Npenguins).sum()))
(root / 'results/Q1/communication_evidence.json').write_text(
    json.dumps(result, indent=2, allow_nan=False) + '\n', encoding='utf-8')
