"""Reproduce section 4.1.2 from the same call-level input as Table 1."""
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests

root = Path(__file__).resolve().parents[1]
out = root/'results/Q1'
src = root/'processed/Data01_clean.csv'
hash_ = sha256(src.read_bytes()).hexdigest()
assert hash_ == json.loads((out/'frozen_numbers.json').read_text())['sha256']
d = pd.read_csv(src)
types = ['flat','mod','tv']
shared = ['Duration','F01','Fpeak','Q25','Q50','Q75']
groups = [d[d.CallType == t] for t in types]
assert [len(g) for g in groups] == [44,40,24] and d[shared].notna().all().all()
assert [g.F02.count() for g in groups] == [0,0,24]
assert [g.PulseRate.count() for g in groups] == [0,34,20]
primary = []
for k in shared:
    h,p = stats.kruskal(*(g[k] for g in groups))
    primary.append(dict(feature=k,test='Kruskal-Wallis H',statistic=h,p=p))
a,b = (g.PulseRate.dropna() for g in groups[1:]); u,p = stats.mannwhitneyu(a,b,alternative='two-sided',method='asymptotic')
primary.append(dict(feature='PulseRate',test='Mann-Whitney U (mod vs tv)',statistic=u,p=p))
for row,padj in zip(primary,multipletests([r['p'] for r in primary],method='holm')[1]):
    row['p_holm_7'] = padj
pairs = []
for row in primary:
    k = row['feature']
    if k not in shared or row['p_holm_7'] >= .05: continue
    ranks = d[k].rank(); n=len(ranks); variance=ranks.var(ddof=1) # midrank variance accounts for ties
    family=[]
    for i,j in combinations(range(3),2):
        a,b=groups[i][k],groups[j][k]; z=(ranks.loc[a.index].mean()-ranks.loc[b.index].mean())/np.sqrt(variance*(1/len(a)+1/len(b)))
        delta=np.sign(a.to_numpy()[:,None]-b.to_numpy()).mean()
        family.append(dict(feature=k,left=types[i],right=types[j],z=z,p=2*stats.norm.sf(abs(z)),cliffs_delta=delta,median_difference=a.median()-b.median()))
    for r,adj in zip(family,multipletests([r['p'] for r in family],method='holm')[1]): r['p_holm_3']=adj
    pairs.extend(family)
tv=groups[2].dropna(subset=['F01','F02','PulseRate']); beat=(tv.F02-tv.F01).abs(); pulse=tv.PulseRate
fig, (ax,bx)=plt.subplots(1,2,figsize=(7.3,2.6),layout='constrained',gridspec_kw={'width_ratios':[1.3,1]})
colors=['#206097','#AA502A','#17755F']; ratios=d.Fpeak/d.F01; bins=np.arange(.375,5.631,.25); assert ratios.between(bins[0],bins[-1]).all()
for g,label,color,style in zip(groups,['Flat','Modulated','Two-voice'],colors,['-','--',':']):
    v=ratios.loc[g.index]; ax.stairs(np.histogram(v,bins=bins)[0]/len(v),bins,label=label,color=color,linestyle=style,linewidth=1.7)
ax.set(xlabel='Peak / first fundamental frequency',ylabel='Proportion of calls',xticks=range(1,6)); ax.legend(frameon=False,fontsize=8); ax.set_title('(a)',loc='left',fontsize=10)
bx.plot([0,65],[0,65],'--',color='.45',linewidth=1);bx.scatter(beat,pulse,s=21,alpha=.78,color=colors[2]); bx.set(xlim=(0,65),ylim=(0,65),aspect='equal',xticks=[0,20,40,60],yticks=[0,20,40,60],xlabel='Predicted beat frequency (Hz)',ylabel='Pulse rate (pulses/s)'); bx.set_title('(b)',loc='left',fontsize=10)
for axis in (ax,bx): axis.spines[['top','right']].set_visible(False)
fig.savefig(root/'paper/figures/q1_frequency_structure.pdf',metadata={'CreationDate':None}); fig.savefig(root/'paper/figures/q1_frequency_structure.png',dpi=180);plt.close(fig)
summary=dict(sha256=hash_,unit='one recorded call; no individual IDs',primary=primary,dunn=pairs,peak_medians={t:g.Fpeak.median() for t,g in zip(types,groups)},peak_iqrs={t:g.Fpeak.quantile(.75)-g.Fpeak.quantile(.25) for t,g in zip(types,groups)},beat=dict(n=len(tv),within_5=int(((beat-pulse).abs()<5).sum()),median_absolute_difference=(beat-pulse).abs().median()))
(out/'group_differences.json').write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n',encoding='utf-8'); print(json.dumps(summary,indent=2))
