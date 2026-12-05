"""Check behavioural scores on unseen experiments and show the joint scenarios."""
import json
from pathlib import Path
from hashlib import sha256

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import norm
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
from threadpoolctl import threadpool_limits

root=Path(__file__).resolve().parents[1]
folder=root/'results/Q4'
j=json.loads((folder/'frozen_numbers.json').read_text())
src=root/'processed/Data02_clean.csv'
x=pd.read_csv(src).sort_values(['expID','Type']).reset_index(drop=True)
old=json.loads((root/'results/Q3/behavior_combinations/frozen_numbers.json').read_text())
assert sha256(src.read_bytes()).hexdigest()==old['sha256']
types=['flat','mod','tv']; nat=x.Type.eq('call').to_numpy(); groups=x.expID.to_numpy()
cols=[x.CallType.eq(k) for k in ['control',*types]]+[x.Context.eq('searching'),x.Context.eq('after'),(x.Distance-80)/50,np.log2(x.Npenguins/8)]
X=np.column_stack(cols); Xref=X.copy(); Xref[:,-2]=0
y=np.where(x.ApproachYesNo,4,x.HeadsUpYesNo+2*x.VocalYesNo)
u=np.array(j['weights']['contact']); obs=u[y]; pred=np.full((len(y),3),np.nan)
seed=20261205; cv=GroupKFold(5,shuffle=True,random_state=seed)


def fit(rows,C):
    m=LogisticRegression(C=C,max_iter=500,tol=1e-8).fit(X[rows],y[rows]);assert list(m.classes_)==list(range(5)) and m.n_iter_.max()<500
    return m


def inner_loss(a,b,C):
    return -np.log(fit(a,C).predict_proba(X[b])[np.arange(len(b)),y[b]])


with threadpool_limits(limits=1):
    for tr,te in cv.split(X,groups=groups):
        inner=[(tr[a],tr[b]) for a,b in cv.split(X[tr],groups=groups[tr])]
        C=min([.1,.3,1,3,10,30,100],key=lambda c:np.concatenate([inner_loss(a,b,c) for a,b in inner]).mean())
        m=fit(tr,C); pred[te,0]=obs[tr[nat[tr]]].mean();pred[te,1]=m.predict_proba(Xref[te])@u;pred[te,2]=m.predict_proba(X[te])@u
assert np.isfinite(pred).all() and nat.sum()==139
rmse=np.mean((pred[nat]-obs[nat,None])**2,axis=0)**.5
counts=x[nat].groupby('CallType').ApproachYesNo.agg(['sum','size']); p1,p2=(counts.loc[k,'sum']/counts.loc[k,'size'] for k in ['flat','mod']); avg=(p1+p2)/2
planning=int(np.ceil(((norm.ppf(.975)*np.sqrt(2*avg*(1-avg))+norm.ppf(.8)*np.sqrt(p1*(1-p1)+p2*(1-p2)))/(p1-p2))**2))
out=dict(data_sha256=old['sha256'],n=int(nat.sum()),n_far=int((nat & x.Distance.ge(150)).sum()),approach_counts=counts.to_dict('index'), planning_independent_n_per_type=planning,
         cv='Nested 5 by 5 whole experiments; RMSE per natural playback against its observed group contact utility. Not validation of hearing or noise response.',
         score_rmse=dict(zip(['training_natural_mean','reference80','actual_distance'],rmse)),observed_mean=float(obs[nat].mean()),predicted_mean=float(pred[nat,1].mean()))
(folder/'checks.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n',encoding='utf8')
with plt.rc_context({'pdf.fonttype':42,'font.size':9}):
    fig,axes=plt.subplots(1,3,figsize=(7.1,2.0),sharey=True,layout='constrained')
    for ax,s,title in zip(axes,types,['Flat','Modulated','Two-voice']):
        rows=[r for r in j['scenarios'] if r['call']==s]; vals=np.array([r['index_radius_m'] if r['index_radius_m'] is not None else np.nan for r in rows]).reshape(3,5)
        ax.imshow(np.ma.masked_invalid(vals),vmin=0,vmax=185,cmap='Blues',aspect='auto',interpolation='nearest');ax.set_title(title,fontsize=10)
        for (i,k),v in np.ndenumerate(vals):
            ax.text(k,i,f'{v:.0f}' if np.isfinite(v) else 'NR',ha='center',va='center',color='white' if v>108 else 'black',fontsize=8)
        ax.set_xticks(range(5),['0','5','10','15','20']);ax.set_yticks(range(3),['0.50','0.60','0.70']);ax.tick_params(length=0,pad=3)
    axes[0].set_ylabel('Criterion');fig.supxlabel('Fidelity loss (%)',fontsize=9)
    fig.savefig(root/'paper/figures/q4_joint_radius.pdf',metadata={'CreationDate':None,'ModDate':None});plt.close(fig)
