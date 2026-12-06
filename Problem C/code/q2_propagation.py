"""Problem 2: distance-level fits, inverse ranges and conditional uncertainty."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.optimize import isotonic_regression, least_squares

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'results/Q2'
OUT.mkdir(exist_ok=True)
D = np.array([4, 8, 16, 32, 64, 128, 256])
TYPES = ['flat', 'mod', 'tv']
METRICS = ['spectrogram', 'spectrum', 'envelope']
MODELS = ['exponential', 'stretched', 'hill', 'snr']
THRESHOLDS = [.5, .7]


def predict(name, d, params):
    a, scale = params[:2]
    shape = params[2] if len(params) == 3 else 1.
    z = (np.asarray(d) / scale) ** shape
    if name == 'snr':
        return a / np.sqrt(1 + z**2)
    return a / (1 + z) if name == 'hill' else a * np.exp(-z)


def fit(name, d, y):
    initial, lower, upper = [0.85, 150.], [0.01, 1.], [1., 3000.]
    if name != 'exponential':
        initial += [1.5]; lower += [0.15]; upper += [10.]
    return least_squares(lambda p: predict(name, d, p) - y, initial,
                         bounds=(lower, upper), x_scale='jac', max_nfev=500).x


def inverse(name, params, threshold):
    a, scale = params[:2]
    if threshold >= a:
        return 0.  # internal marker for no positive crossing
    shape = params[2] if len(params) == 3 else 1.
    if name == 'snr':
        return float(scale * ((a/threshold)**2 - 1)**(1/(2*shape)))
    z = a/threshold - 1 if name == 'hill' else np.log(a/threshold)
    return float(scale * z ** (1/shape))


def measured_range(crossing):
    """Farthest qualifying distance supported by the measured domain."""
    return min(crossing, float(D[-1])) if crossing >= D[0] else None


def isotonic_ranges(y, threshold):
    """Interpolate the last qualifying interval on the metre and log-distance scales."""
    eligible = np.flatnonzero(y >= threshold)
    if not len(eligible):
        return dict(linear_m=None, log2_m=None)
    i = eligible[-1]
    if i == len(D) - 1:
        return dict(linear_m=float(D[-1]), log2_m=float(D[-1]))
    fraction = (y[i] - threshold) / (y[i] - y[i + 1])
    return dict(linear_m=float(D[i] + fraction * (D[i + 1] - D[i])),
                log2_m=float(D[i] * (D[i + 1] / D[i]) ** fraction))


def load(i):
    path = ROOT / f'processed/Data{i:02d}_clean.csv'
    hashes[path.name] = sha256(path.read_bytes()).hexdigest()
    return pd.read_csv(path)


hashes, summary, validation = {}, {}, {}
for j, kind in enumerate(TYPES):
    means, counts, block_means = [], [], []
    for m in range(3):
        values = load(3 + 3*m + j)
        assert list(values) == [f'{d}m' for d in D] and values.stack().dropna().between(-1, 1).all()
        means.append(values.mean().to_numpy()); counts.append(values.count().tolist())
        assert len(values) == 300
        block_means.append(values.groupby(np.arange(300) // 100).mean().to_numpy())
    curves = np.array(means); y = curves.mean(axis=0)
    summary[kind] = dict(component_means=curves.tolist(), counts=counts, fidelity=y.tolist())
    blocks = np.mean(block_means, axis=0)
    assert blocks.shape == (3, len(D)) and np.isfinite(blocks).all()
    block_fits = [fit('hill', D, block) for block in blocks]
    summary[kind]['row_block_ranges_m'] = [
        [measured_range(inverse('hill', p, t)) for t in THRESHOLDS] for p in block_fits]
    monotone = isotonic_regression(y, increasing=False).x
    summary[kind]['isotonic_ranges_m'] = {str(t): isotonic_ranges(monotone, t) for t in THRESHOLDS}
    validation[kind] = {}
    for name in MODELS:
        params = fit(name, D, y)
        errors = []
        for i, distance in enumerate(D):
            keep = D != distance
            p = fit(name, D[keep], y[keep]); errors.append(float(predict(name, distance, p)-y[i]))
        residuals = y-predict(name, D, params)
        n, k = len(y), len(params) + 1  # count residual variance for Gaussian AICc
        aicc = n*np.log(np.mean(residuals**2)) + 2*k + 2*k*(k+1)/(n-k-1)
        validation[kind][name] = dict(aicc=float(aicc),params=params.tolist(), residuals=residuals.tolist(),
                                      heldout_errors=errors, rmse=float(np.mean(residuals**2)**.5),
                                      ranges=[inverse(name, params, t) for t in THRESHOLDS])

# Compare interpolation independently of extrapolation beyond either endpoint.
scores = {name: float(np.mean([np.square(validation[k][name]['heldout_errors'][1:-1])
                               for k in TYPES])**.5) for name in MODELS}
# Retain the original Hill estimand for intervals, weights and playback predictions.
best = 'hill'
print('Interior CV RMSE:', scores, 'primary curve:', best)

# Seven distance-level residuals per type: shared sign flips preserve same-distance
# co-movement across types. This is conditional on independent distance errors.
signs = np.array(list(product([-1, 1], repeat=len(D))))
boot = np.empty((len(signs), len(TYPES), len(THRESHOLDS)))
for j, kind in enumerate(TYPES):
    result = summary[kind]; y = np.array(result['fidelity']); curves = np.array(result['component_means'])
    params = np.array(validation[kind][best]['params']); fitted = predict(best, D, params)
    jac = np.column_stack([(predict(best, D, params + step)-predict(best, D, params-step))/(2*delta)
                           for step, delta in zip(np.diag(params*1e-5), params*1e-5)])
    leverage = np.diag(jac @ np.linalg.pinv(jac)); residual = (y-fitted)/np.sqrt(1-leverage)
    for i, direction in enumerate(signs):
        p = fit(best, D, fitted + direction*residual)
        boot[i,j] = [inverse(best, p, t) for t in THRESHOLDS]
    result['conditional_95'] = np.quantile(boot[:,j,:], [.025,.975], axis=0).T.tolist()
    result['unbracketed_boot_counts'] = ((boot[:,j,:]<D.min()) | (boot[:,j,:]>D.max())).sum(axis=0).tolist()
    result['threshold_sweep'] = {str(t): measured_range(inverse(best, params, t))
                                 for t in [.3,.45,.5,.55,.6,.65,.7,.75]}
    if best == 'hill':
        a, _, p = params
        result['threshold_elasticity'] = {str(t): float(-a/(p*(a-t))) for t in THRESHOLDS if t < a}
    result['omit_distance'] = {}
    for d in D:
        keep = D!=d; p = fit(best,D[keep],y[keep]); result['omit_distance'][str(d)] = [inverse(best,p,t) for t in THRESHOLDS]
    result['weight_sweep'] = []
    for s in range(11):
        for a in range(11-s):
            w = np.array([s,a,10-s-a])/10; p = fit(best,D,w@curves)
            ranges = [measured_range(inverse(best, p, t)) for t in THRESHOLDS]
            result['weight_sweep'].append(dict(weights=w.tolist(), ranges=ranges))

play = load(2); natural = play[play.Type=='call'].copy(); playback_context = {}
for kind, trials in natural.groupby('CallType'):
    yhat = predict(best,trials.Distance.to_numpy(),validation[kind][best]['params'])
    assert trials.Distance.between(D.min(),D.max()).all()
    natural.loc[trials.index, 'fitted_fidelity'] = yhat
    playback_context[kind] = dict(n=len(trials),distance_span=[int(trials.Distance.min()),int(trials.Distance.max())],
                                  at_200m=int(trials.Distance.eq(200).sum()),
                                  at_or_above=[int((yhat>=t).sum()) for t in THRESHOLDS])
assert natural.fitted_fidelity.notna().all()
groups = {'below_0.50': natural.fitted_fidelity < THRESHOLDS[0],
          'at_or_above_0.50': natural.fitted_fidelity >= THRESHOLDS[0],
          'at_200m': natural.Distance == 200}
behaviour = {key: dict(n=int(mask.sum()), vocal=int(natural.loc[mask,'VocalYesNo'].sum()),
                       approach=int(natural.loc[mask,'ApproachYesNo'].sum())) for key, mask in groups.items()}
# 0 and crossings outside [4,256] are computational diagnostics only.
ranking = np.all((boot>=4)&(boot<=256),axis=1)
order_fraction = []
for j in range(2):
    selected = boot[ranking[:,j],:,j]; order_fraction.append(dict(valid=len(selected),
       ordered=int(np.sum((selected[:,2]>selected[:,1]) & (selected[:,1]>selected[:,0])))))
# A type below criterion even at 4 m cannot outrank a qualifying type.
weights = np.array([row['weights'] for row in summary[TYPES[0]]['weight_sweep']])
weighted_ranges = np.array([[row['ranges'] for row in summary[k]['weight_sweep']] for k in TYPES], dtype=float)
weight_leaders = {}
for i, t in enumerate(THRESHOLDS):
    ranges = np.nan_to_num(weighted_ranges[:, :, i], nan=-1.)
    longest = ranges.max(axis=0)
    leaders = np.asarray(TYPES)[ranges.argmax(axis=0)].astype(object)
    leaders[np.isclose(ranges, longest, rtol=1e-8, atol=1e-8).sum(axis=0) > 1] = 'tie'
    leaders[longest < D[0]] = 'none'
    weight_leaders[str(t)] = leaders.tolist()
frozen = dict(weight_sweep_leaders=weight_leaders, distances_m=D.tolist(),reference_m=1,metric_order=METRICS,source_sha256=hashes,
              thresholds=THRESHOLDS,selected_model=best,interior_cv_rmse=scores,model_fits=validation,
              summaries=summary,playback=playback_context,playback_behaviour=behaviour,conditional_order=order_fraction,
              domain_note='Threshold, weight, row-block and isotonic sweeps report reach within 4-256 m. Null means below criterion throughout. A capped 256 m is a lower bound on the unconstrained reach. Model fits and omitted-distance checks give algebraic crossings.',
              row_block_note='Same consecutive 100-row positions in each component file, in original order. The files contain no exemplar or individual IDs. The three estimates describe sensitivity to row block.')
(OUT/'frozen_numbers.json').write_text(json.dumps(frozen,indent=2,allow_nan=False)+'\n',encoding='utf8',newline='\n')

fig, axes = plt.subplots(1,3,figsize=(7.2,2.72),sharey=True,layout='constrained'); grid=np.geomspace(4,256,250)
for ax,kind,title in zip(axes,TYPES,['Flat','Modulated','Two-voice']):
    for level in THRESHOLDS: ax.axhline(level,color='0.65',linestyle=':',linewidth=.8)
    for curve,style,color,label in zip(summary[kind]['component_means'],['--','-.',':'],['#326B93','#79552E','#46764F'],['Spectrogram','Spectrum','Envelope']):
        ax.plot(D,curve,style,color=color,lw=1.15,label=label)
    ax.plot(grid,predict(best,grid,validation[kind][best]['params']),color='#191919',lw=1.6,label='Fitted fidelity')
    ax.plot(D,summary[kind]['fidelity'],'o',color='#191919',ms=3,label='Observed mean')
    for t, distance in zip(THRESHOLDS, validation[kind][best]['ranges']):
        ax.plot(distance, t, 'D', ms=4.5, mfc='white', mec='#191919', zorder=5)
        label = ax.annotate(f'{distance:.0f} m', (distance, t), xytext=(-4, 6 if t == .7 else -11),
                            textcoords='offset points', ha='right', fontsize=8, zorder=6)
        label.set_path_effects([pe.withStroke(linewidth=2.4, foreground='white')])
    ax.set(xscale='log',ylim=(0,1),title=title,xticks=[4,16,64,256],xticklabels=['4','16','64','256'],xlabel='Distance (m)'); ax.minorticks_off(); ax.spines[['right','top']].set_visible(False)
axes[0].set_ylabel('Correlation / fidelity');fig.legend(*axes[0].get_legend_handles_labels(),loc='outside lower center',ncol=5,fontsize=8,frameon=False)
fig.savefig(ROOT/'paper/figures/q2_decay.pdf',metadata={'CreationDate':None}); plt.close(fig)

# Each horizontal row increases the envelope weight by 0.1 toward the apex.
height = np.sqrt(3)/2
vertices = np.array([[0, 0], [1, 0], [.5, height]])
fig, ax = plt.subplots(figsize=(5.5, 1.88))
ax.set_position([.08, .16, .46, .72])
for i, vertex in enumerate(vertices):
    others = np.delete(vertices, i, axis=0)
    for fraction in [0, .2, .4, .6, .8]:
        segment = fraction*vertex + (1-fraction)*others
        ax.plot(*segment.T, lw=.55, color='0.82', zorder=0)
xy = weights @ vertices
leaders = np.array(weight_leaders['0.7'])
styles = [('tv', 'Two-voice leads', 'o', '#216389'), ('mod', 'Modulated leads', '^', '#A34915'),
          ('flat', 'Flat leads', 's', '#4D743D'), ('tie', 'Tied longest range', 'D', '#755487'),
          ('none', 'No type reaches threshold', 'o', '#585858')]
for category, label, marker, color in styles:
    subset = xy[leaders == category]
    if len(subset):
        ax.scatter(*subset.T, s=22, marker=marker, edgecolors=color, linewidths=.85,
                   facecolors='white' if category == 'none' else color,
                   label=f'{label} ({len(subset)})')
for (x, y), label, dy in zip(vertices, METRICS, [-9, -9, 7]):
    ax.annotate(label.capitalize(), (x, y), xytext=(0, dy), textcoords='offset points',
                ha='center', va='center', fontsize=9)
ax.set_aspect('equal')
ax.axis('off')
ax.legend(loc='center left', bbox_to_anchor=(1.16, .50), fontsize=9, frameon=False,
          title='Longest range at $t=0.70$', title_fontsize=10, labelspacing=.7, handletextpad=.25)
fig.savefig(ROOT/'paper/figures/q2_weights.pdf', bbox_inches='tight', pad_inches=.04,
            metadata={'CreationDate':None})
plt.close(fig)
