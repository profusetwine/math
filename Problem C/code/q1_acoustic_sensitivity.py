"""Reproduce the recording-date and recording-site checks for the acoustic rank tests."""
import json
from hashlib import sha256
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests


SHARED = ['Duration', 'F01', 'Fpeak', 'Q25', 'Q50', 'Q75']
TYPES = ['flat', 'mod', 'tv']
PERMUTATIONS = 49_999
BATCH_SIZE = 500
SEED = 20261206


def call_level_tests(groups):
    """The seven primary tests, with groups ordered as flat, modulated, two-voice."""
    rows = []
    for feature in SHARED:
        h, p = stats.kruskal(*(g[feature] for g in groups))
        rows.append(dict(feature=feature, test='Kruskal-Wallis H', statistic=h, p=p))
    mod, tv = (g.PulseRate.dropna() for g in groups[1:])
    u, p = stats.mannwhitneyu(mod, tv, alternative='two-sided', method='asymptotic')
    rows.append(dict(feature='PulseRate', test='Mann-Whitney U (mod vs tv)', statistic=u, p=p))
    for row, adjusted in zip(rows, multipletests([r['p'] for r in rows], method='holm')[1]):
        row['p_holm_7'] = adjusted
    return rows


def date_permutation_p(frame, features, rng):
    """Permute type labels within dates, sharing each shuffle across the supplied features."""
    ranks = frame[features].rank().to_numpy()
    labels, _ = pd.factorize(frame.CallType, sort=True)
    counts = np.bincount(labels)
    dates = list(frame.groupby('Date', sort=False).indices.values())

    def rank_score(shuffles):
        # With fixed group sizes and ties this orders H, or |U - n1*n2/2| for two groups.
        score = np.zeros((len(shuffles), len(features)))
        for group, count in enumerate(counts):
            rank_sum = np.einsum('bn,nf->bf', shuffles == group, ranks)
            score += rank_sum**2 / count
        return score

    observed = rank_score(labels[None, :])
    extreme = np.zeros(len(features), dtype=int)
    for start in range(0, PERMUTATIONS, BATCH_SIZE):
        shuffles = np.tile(labels, (min(BATCH_SIZE, PERMUTATIONS - start), 1))
        for idx in dates:
            shuffles[:, idx] = rng.permuted(shuffles[:, idx], axis=1)
        extreme += (rank_score(shuffles) >= observed - 1e-7).sum(axis=0)
    return (extreme + 1) / (PERMUTATIONS + 1)


def main():
    root = Path(__file__).resolve().parents[1]
    source = root / 'processed/Data01_clean.csv'
    results = root / 'results/Q1'
    digest = sha256(source.read_bytes()).hexdigest()
    primary = json.loads((results / 'group_differences.json').read_text(encoding='utf-8'))
    assert digest == primary['sha256']
    calls = pd.read_csv(source)
    assert calls[['Date', 'Location', 'CallType', *SHARED]].notna().all().all()
    assert set(calls.CallType) == set(TYPES) and set(calls.Location) == {'FalseBay', 'Seapoint'}
    recomputed = call_level_tests([calls[calls.CallType == t] for t in TYPES])
    assert [r['feature'] for r in recomputed] == [r['feature'] for r in primary['primary']]
    for key in ['statistic', 'p', 'p_holm_7']:
        np.testing.assert_allclose([r[key] for r in recomputed], [r[key] for r in primary['primary']],
                                   rtol=1e-10, atol=1e-12)

    rng = np.random.default_rng(SEED)
    pulse = calls.dropna(subset=['PulseRate'])
    assert set(pulse.CallType) == {'mod', 'tv'}
    p = np.concatenate([date_permutation_p(calls, SHARED, rng),
                        date_permutation_p(pulse, ['PulseRate'], rng)])
    adjusted = multipletests(p, method='holm')[1]
    false_bay = calls[calls.Location == 'FalseBay']
    seapoint = calls[calls.Location == 'Seapoint']
    longest = calls.nlargest(len(seapoint), 'Duration', keep='all')
    result = dict(
        source=source.name, sha256=digest, n_calls=len(calls), n_dates=calls.Date.nunique(),
        n_by_site=calls.Location.value_counts().to_dict(),
        seapoint_dates=seapoint.Date.unique().tolist(),
        seapoint_types=seapoint.CallType.value_counts().to_dict(),
        seapoint_durations_s=sorted(seapoint.Duration),
        seapoint_are_longest=set(longest.index) == set(seapoint.index),
        two_voice_mean_duration_s={name: frame.loc[frame.CallType == 'tv', 'Duration'].mean()
                                   for name, frame in [('all', calls), ('FalseBay', false_bay)]},
        false_bay_call_level=call_level_tests([false_bay[false_bay.CallType == t] for t in TYPES]),
        within_date=dict(permutations=PERMUTATIONS, seed=SEED, batch_size=BATCH_SIZE, n_pulse=len(pulse),
                         tests=[dict(feature=f, p=raw, p_holm_7=adj)
                                for f, raw, adj in zip([*SHARED, 'PulseRate'], p, adjusted)]),
    )
    target = results / 'sensitivity/frozen_numbers.json'
    target.parent.mkdir(exist_ok=True)
    target.write_text(json.dumps(result, indent=2, allow_nan=False) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
