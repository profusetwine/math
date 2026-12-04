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
tex=[r'\subsection{Descriptive Statistics of Sea-Surface Calls}',r'\label{sec:q1-descriptive}', '',
     r'Table~\ref{tab:q1-descriptive} summarises each acoustic feature using all available observations within each call type. Missing measurements were not replaced with zero.', '',
     r'\begin{table}[htbp]',r'\centering',r'\caption{Acoustic features by call type.}',r'\label{tab:q1-descriptive}',r'\small',r'\setlength{\tabcolsep}{3pt}',r'\begin{tabular}{@{}llrrrrrr@{}}',r'\hline',r'Feature & Call type & $n$ & Missing & Mean $\pm$ SD & Median & [Q1, Q3] & IQR \\',r'\hline']
for row in rows:
    name=row['feature']; prec=3 if name=='Duration' else 1
    def fmt(k): return '--' if row[k] is None else f'{row[k]:.{prec}f}'
    first=row['call_type']=='flat'; label=(name+' ('+row['unit']+')') if first else ''
    avg=fmt('mean')+r' $\pm$ '+fmt('sample_sd') if row['n'] else '--'
    interval=f"[{fmt('q1')}, {fmt('q3')}]" if row['n'] else '--'
    tex.append(' & '.join([label,labels[row['call_type']],str(row['n']),str(row['missing']),avg,fmt('median'),interval,fmt('iqr')])+r' \\')
tex += [r'\hline',r'\end{tabular}',r'\par\smallskip',r'\begin{minipage}{0.97\linewidth}\footnotesize',r'$n$ counts nonmissing calls for each feature. SD is the sample standard deviation; Q1 and Q3 are within-group quartiles (linear interpolation), and IQR is their difference. Dashes denote no observations. The acoustic features Q25, Q50 and Q75 are frequency measurements, not the summary quartiles in the last two columns.',r'\end{minipage}',r'\end{table}', '', 'Flat calls had the highest median peak frequency, whereas the interquartile intervals for call duration overlapped across all three groups. The second fundamental frequency (F02) was recorded only for two-voice calls. Pulse rate was not recorded for flat calls; its summaries therefore describe only the available modulated and two-voice calls.']
(TEX/'q1_descriptive.tex').write_text('\n'.join(tex)+'\n', encoding='utf-8')
