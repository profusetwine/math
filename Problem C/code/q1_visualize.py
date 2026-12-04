"""Rebuild Q1 figures: raw measurements, Spearman correlations and standardized PCA."""
from pathlib import Path
from hashlib import sha256
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'paper/figures'
OUT.mkdir(exist_ok=True)
src = ROOT / 'processed/Data01_clean.csv'
d = pd.read_csv(src)
frozen = json.loads((ROOT/'results/Q1/frozen_numbers.json').read_text())
assert frozen['sha256'] == sha256(src.read_bytes()).hexdigest(), 'Check input against the descriptive table first.'
plt.rcParams.update({'font.size':9, 'axes.spines.right':False, 'axes.spines.top':False,'pdf.fonttype':42, 'svg.fonttype':'none'})
types = ['flat','mod','tv']; labels = ['Flat','Modulated','Two-voice']; colors=['#206097','#AA502A','#17755F']; marks=['o','^','s']
shared = ['Duration','F01','Fpeak','Q25','Q50','Q75']; rng=np.random.default_rng(204)
titles=['Duration (s)','First fundamental (Hz)','Peak frequency (Hz)','Spectral Q25 (Hz)','Spectral Q50 (Hz)','Spectral Q75 (Hz)','Second fundamental (Hz)','Pulse rate (pulses/s)']
expected={(r['feature'],r['call_type']):r for r in frozen['stats']}
def save(fig,name):
    fig.savefig(OUT/(name+'.pdf'),metadata={'CreationDate':None}); fig.savefig(OUT/(name+'.png'),dpi=180); plt.close(fig)

def panels(keys, names, name, shape, size):
    fig, axs=plt.subplots(*shape,figsize=size,layout='constrained',squeeze=False)
    for i,(ax,key,title) in enumerate(zip(axs.flat,keys,names)):
        xt=[]
        for j,(typ,label,color,marker) in enumerate(zip(types,labels,colors,marks)):
            v=d.loc[d.CallType.eq(typ),key].dropna().to_numpy(); st=expected[key,typ]; assert len(v)==st['n']; xt.append(f'{label}\n(n={len(v)})' if len(keys)==2 else label)
            if not len(v):
                ax.text(j,.46,'No data',ha='center',va='center',color='#555555',fontsize=8,transform=ax.get_xaxis_transform()); continue
            assert np.isclose(np.median(v),st['median'])
            ax.boxplot(v, positions=[j], widths=.5, showfliers=False, patch_artist=True,
                       manage_ticks=False, boxprops={'facecolor':color+'26', 'edgecolor':color},
                       medianprops={'color':'#202020', 'linewidth':1.4, 'zorder':4},
                       whiskerprops={'color':'#444444'}, capprops={'color':'#444444'})
            ax.scatter(j+rng.uniform(-.16,.16,len(v)), v, s=10, c=color, marker=marker,
                       alpha=.68, linewidths=0, zorder=3)
        ax.set(ylabel=title, xlim=(-.50,2.50), xticks=range(3), xticklabels=xt)
        ax.set_title(f'({chr(97+i)})', loc='left', fontsize=8)
        ax.grid(axis='y',alpha=.13); ax.set_axisbelow(True); ax.tick_params(axis='x',length=0,labelsize=8)
    save(fig,name)
panels(shared,titles[:6],'q1_shared',(2,3),(7.6,4.6))
panels(['F02','PulseRate'],titles[6:],'q1_partial',(1,2),(6.4,2.65))
x=d[shared]; assert x.notna().all().all(); rho=x.corr(method='spearman').to_numpy(); fig,ax=plt.subplots(figsize=(4.8,3.65),layout='constrained'); im=ax.imshow(rho,vmin=-1,vmax=1,cmap='RdBu_r'); ax.set(xticks=range(6),yticks=range(6),xticklabels=shared,yticklabels=shared);ax.tick_params(length=0,labelsize=8);fig.colorbar(im,ax=ax,label='Spearman correlation',shrink=.87)
for (i,j),v in np.ndenumerate(rho): ax.text(j,i,f'{v:.2f}',color='white' if abs(v)>.60 else 'black',ha='center',va='center',fontsize=8)
save(fig,'q1_correlation')
z=(x-x.mean())/x.std(ddof=1); u,s,vt=np.linalg.svd(z,full_matrices=False); scores=u[:,:2]*s[:2]; share=s**2/(s**2).sum(); fig,ax=plt.subplots(figsize=(5.6,3.65),layout='constrained');
for j,t in enumerate(types):
    subset=scores[d.CallType.eq(t)]; ax.scatter(*subset.T,s=24,alpha=.75,marker=marks[j],color=colors[j],label=labels[j],linewidth=0)
ax.set(xlabel=f'PC1 ({share[0]:.1%} of variance)',ylabel=f'PC2 ({share[1]:.1%} of variance)',aspect='equal');ax.legend(frameon=False,fontsize=8);ax.axhline(0,c='.85',lw=.7,zorder=0);ax.axvline(0,c='.85',lw=.7,zorder=0);save(fig,'q1_pca')
print('PCA explained variance',share[:2]);print(x.corr(method='spearman').round(2)); print('All 24 sample counts match the frozen table.')
