"""Rebuild the Q1 descriptive table from Data01 without imputing missing values."""
import csv
import json
from hashlib import sha256
from pathlib import Path
from statistics import mean, median, quantiles, stdev

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'processed/Data01_clean.csv'
OUT = ROOT / 'results/Q1'
TEX = ROOT / 'paper/sections'
OUT.mkdir(parents=True, exist_ok=True)
TEX.mkdir(parents=True, exist_ok=True)
with SRC.open(encoding='utf-8-sig', newline='') as f:
    data = list(csv.DictReader(f))
units = dict(Duration='s', F01='Hz', F02='Hz', Fpeak='Hz', Q25='Hz', Q50='Hz', Q75='Hz', PulseRate='pulses/s')
labels = {'flat': 'Flat', 'mod': 'Modulated', 'tv': 'Two-voice'}
assert set(labels) == {r['CallType'] for r in data}
stats = []
for feature, unit in units.items():
    for typ in labels:
        group = [r for r in data if r['CallType'] == typ]
        vals = [float(r[feature]) for r in group if r[feature] not in ('', 'NA')]
        n = len(vals)
        q1, _, q3 = quantiles(vals, n=4, method='inclusive') if n > 1 else [vals[0] if n else None]*3
        stats.append(dict(feature=feature, unit=unit, call_type=typ, total=len(group), n=n,
                          missing=len(group)-n, mean=mean(vals) if n else None,
                          sample_sd=stdev(vals) if n>1 else None, median=median(vals) if n else None,
                          q1=q1, q3=q3, iqr=q3-q1 if n else None))
with (OUT/'descriptive_statistics.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f, fieldnames=stats[0], lineterminator='\n'); w.writeheader(); w.writerows(stats)
frozen = OUT/'frozen_numbers.json'
frozen.write_text(json.dumps(dict(source=SRC.name, sha256=sha256(SRC.read_bytes()).hexdigest(),
    method='Available cases per feature; sample SD (n-1); linear quantiles; IQR=Q3-Q1.',
    stats=stats), indent=2, allow_nan=False)+'\n', encoding='utf-8')
rows=json.loads(frozen.read_text(encoding='utf-8'))['stats']
by_key = {(r['feature'], r['call_type']): r for r in rows}
sizes = {t: by_key['Duration', t]['total'] for t in labels}
false_bay_tv_mean = mean(float(r['Duration']) for r in data if r['CallType'] == 'tv' and r['Location'] == 'FalseBay')
tex = [r'\subsubsection{Descriptive Statistics and Visualisation}', r'\label{sec:q1-descriptive}', '',
       r'Mean durations spanned less than 0.05~s (Table~\ref{tab:q1-descriptive}). '
       f"The two-voice mean fell from {by_key['Duration', 'tv']['mean']:.3f}~s overall to {false_bay_tv_mean:.3f}~s in False Bay. "
       r'Flat calls had the highest, least variable Fpeak (Figure~\ref{fig:q1-shared}c). '
       r'Measured pulse rates overlapped (Figure~\ref{fig:q1-partial}).', '',
       r'\begin{figure}[!htbp]', r'    \centering', r'    \includegraphics[width=\linewidth]{figures/q1_shared.pdf}',
       r'    \caption{\textbf{Distributions of six acoustic features across the three call types.} Each point represents one call. Boxes span the middle 50\%; lines mark medians. Whiskers extend to the outermost observations within 1.5 interquartile ranges of the box.}',
       r'    \label{fig:q1-shared}', '', r'\end{figure}', '',
       r'\begin{table}[!htbp]', r'\centering', r'\caption{\textbf{Acoustic features by call type.} Values are means $\pm$ sample standard deviations.}',
       r'\label{tab:q1-descriptive}', r'\small', r'\begin{tabular}{@{}lccc@{}}', r'\hline',
       'Feature & ' + ' & '.join(f'{labels[t]} ($n={sizes[t]}$)' for t in labels) + r' \\', r'\hline']
for name, unit in units.items():
    prec = 3 if name == 'Duration' else 1
    cells = [name + ' (' + unit + ')']
    for t in labels:
        r = by_key[name, t]
        cells.append(f"{r['mean']:.{prec}f} $\\pm$ {r['sample_sd']:.{prec}f}" if r['n'] else '---')
    tex.append(' & '.join(cells) + r' \\')
tex += [r'\hline', r'\end{tabular}', r'\par\smallskip',
        r'\footnotesize Dashes indicate no observations. F02 was recorded only for two-voice calls. '
        f"PulseRate was available for {by_key['PulseRate','mod']['n']} of {sizes['mod']} modulated calls "
        f"and {by_key['PulseRate','tv']['n']} of {sizes['tv']} two-voice calls.",
        r'\end{table}']
(TEX/'q1_descriptive.tex').write_text('\n'.join(tex)+'\n', encoding='utf-8')
