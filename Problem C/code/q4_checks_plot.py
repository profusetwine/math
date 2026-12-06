"""Validate group contact scores, check the two fitted inputs and plot the scenarios."""
import json
from pathlib import Path
from hashlib import sha256

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.optimize import brentq, curve_fit
from scipy.stats import norm, spearmanr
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
X=np.column_stack(cols); Xref=X.copy(); Xref[:,-2]=(j['ref_m']-80)/50
y=np.where(x.ApproachYesNo,4,x.HeadsUpYesNo+2*x.VocalYesNo)
u=np.array(j['weights']['contact']); obs=u[y]
seed=20261205; cv=GroupKFold(5,shuffle=True,random_state=seed)
natural=x.loc[nat].set_index('expID')
assert natural.index.is_unique and x.groupby('expID').Type.nunique().eq(2).all()
tracks=x.expID.map(natural.PlaybackTrack).to_numpy()
dates=x.expID.map(natural.Date).to_numpy()
assert (dates == x.Date).all()
ac=json.loads((root/'results/Q2/frozen_numbers.json').read_bytes())
for path, digest in j['inputs'].items():
    assert sha256((root/path).read_bytes()).hexdigest() == digest


def hill(d, a, scale, shape):
    return a / (1 + (d / scale) ** shape)


trial_fidelity=np.full(len(x),np.nan)
for kind in types:
    rows=x.CallType.eq(kind)
    trial_fidelity[rows]=hill(x.loc[rows,'Distance'],*ac['model_fits'][kind]['hill']['params'])
assert np.isfinite(trial_fidelity[nat]).all()


def fit(rows,C):
    assert X[rows,:4].any(axis=0).all()
    m=LogisticRegression(C=C,max_iter=500,tol=1e-8).fit(X[rows],y[rows]);assert list(m.classes_)==list(range(5)) and m.n_iter_.max()<500
    return m


def inner_loss(a,b,C):
    return -np.log(fit(a,C).predict_proba(X[b])[np.arange(len(b)),y[b]])


def validate(units):
    predictions=np.full((len(y),3),np.nan)
    overlap=0
    chosen=[]
    for train,test in cv.split(X,groups=units):
        assert not np.intersect1d(units[train],units[test]).size
        assert not np.intersect1d(groups[train],groups[test]).size
        overlap+=int(np.isin(tracks[test[nat[test]]],tracks[train[nat[train]]]).sum())
        inner=[(train[a],train[b]) for a,b in cv.split(X[train],groups=units[train])]
        C=min(map(float,old['grouped_cv']['full']),
              key=lambda c:np.concatenate([inner_loss(a,b,c) for a,b in inner]).mean())
        chosen.append(C)
        model=fit(train,C)
        predictions[test,0]=obs[train[nat[train]]].mean()
        predictions[test,1]=model.predict_proba(Xref[test])@u
        predictions[test,2]=model.predict_proba(X[test])@u
    assert np.isfinite(predictions).all() and nat.sum()==139
    rmse=np.mean((predictions[nat]-obs[nat,None])**2,axis=0)**.5
    names=['training_natural_mean','reference80','actual_distance']
    # Trial-specific context and size, with behaviour standardised to 80 m.
    index=trial_fidelity[nat]*predictions[nat,1]
    return dict(groups=int(len(np.unique(units))),selected_C=chosen,
                natural_test_rows_with_track_in_training=overlap,
                score_rmse=dict(zip(names,rmse)),predicted_mean=float(predictions[nat,1].mean()),
                index_rank_correlation=float(spearmanr(index,obs[nat]).statistic),
                reference_rank_correlation=float(spearmanr(predictions[nat,1],obs[nat]).statistic))


with threadpool_limits(limits=1):
    validation={name:validate(units) for name,units in
                [('experiment',groups),('natural_track',tracks),('field_date',dates)]}
experiment=validation['experiment']
counts=x[nat].groupby('CallType').ApproachYesNo.agg(['sum','size']); p1,p2=(counts.loc[k,'sum']/counts.loc[k,'size'] for k in ['flat','mod']); avg=(p1+p2)/2
planning=int(np.ceil(((norm.ppf(.975)*np.sqrt(2*avg*(1-avg))+norm.ppf(.8)*np.sqrt(p1*(1-p1)+p2*(1-p2)))/(p1-p2))**2))
out=dict(data_sha256=old['sha256'],n=int(nat.sum()),n_far=int((nat & x.Distance.ge(150)).sum()),approach_counts=counts.to_dict('index'), planning_independent_n_per_type=planning,
         cv='Nested 5 by 5 whole experiments; RMSE per natural playback against its observed group contact utility. Not validation of hearing or noise response.',
         score_rmse=experiment['score_rmse'],observed_mean=float(obs[nat].mean()),predicted_mean=experiment['predicted_mean'])
(folder/'checks.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n',encoding='utf8')

# Cross propagation and playback omissions while retaining both measured distance endpoints.
distances=np.array(ac['distances_m'])
contexts=list(j['contexts'])
mix=np.array([j['contexts'][c] for c in contexts])
reference=np.array([[int(kind==s) for s in ['control',*types]]+
                    [c=='searching',c=='after',(j['ref_m']-80)/50,np.log2(j['group_size']/8)]
                    for kind in types for c in contexts])


def type_utilities(model):
    scores=model.predict_proba(reference) @ u
    return scores.reshape(len(types),len(contexts)) @ mix


def contact_radius(params, utility):
    target=max(.5,j['criterion']/utility)
    low,high=j['measured_domain']
    if hill(low,*params)<target:
        return None
    if hill(high,*params)>=target:
        return float(high)
    return brentq(lambda d: hill(d,*params)-target,low,high)


hill_refits={}
for d in distances[1:-1]:
    keep=distances!=d
    fits=[]
    for kind in types:
        y_acoustic=np.array(ac['summaries'][kind]['fidelity'])
        params,_=curve_fit(hill,distances[keep],y_acoustic[keep],p0=[.85,150.,1.5],
                           bounds=([.01,1.,.15],[1.,3000.,10.]),x_scale='jac',max_nfev=500)
        fits.append(params.tolist())
    hill_refits[int(d)]=fits

baseline=[r for r in j['scenarios'] if r['t']==.5 and r['loss']==0]
assert [r['call'] for r in baseline]==types
full=fit(np.arange(len(x)),old['grouped_cv']['C'])
assert np.allclose(type_utilities(full),[r['utility'] for r in baseline])
joint={}
with threadpool_limits(limits=1):
    for unit,labels in [('natural_track',tracks),('field_date',dates)]:
        utilities={}
        for held in np.unique(labels):
            kept=np.flatnonzero(labels!=held)
            utilities[str(held)]=type_utilities(fit(kept,old['grouped_cv']['C'])).tolist()
        radii=np.array([[contact_radius(params,score) for params,score in zip(fits,values)]
                        for fits in hill_refits.values() for values in utilities.values()],dtype=float)
        ordered=np.all(np.diff(radii,axis=1)>0,axis=1)
        longest=np.nanmax(radii,axis=1,keepdims=True)
        joint[unit]=dict(utilities=utilities,refits=len(radii),baseline_order=int(ordered.sum()),
                         longest_by_type=(radii==longest).sum(axis=0).tolist(),
                         min_m=np.nanmin(radii,axis=0).tolist(),max_m=np.nanmax(radii,axis=0).tolist(),
                         no_radius_by_type=np.isnan(radii).sum(axis=0).tolist(),
                         upper_bound_reached_by_type=(radii==distances[-1]).sum(axis=0).tolist())

target=reference.copy()
target[:,-2]=(j['example_distance_m']-80)/50
group_probability=(1-full.predict_proba(target)[:,0]).reshape(len(types),len(contexts))
N=j['group_size']
assert np.allclose(group_probability@mix,[r['response_baseline'] for r in baseline])
conditional_counts=(N*(1-(1-group_probability)**(1/N)))@mix
loss20=[r for r in j['scenarios'] if r['t']==.5 and r['loss']==.20]
assert [r['call'] for r in loss20]==types
supplement=dict(scenario_sha256=sha256((folder/'frozen_numbers.json').read_bytes()).hexdigest(),
                data_sha256=out['data_sha256'],seed=seed,call_order=types,context_order=contexts,
                validation=validation,observed_score_mean=out['observed_mean'],
                group_size_by_context=natural.groupby('Context').Npenguins.agg(['min','median','max']).to_dict('index'),
                shared_control_track=x.loc[~nat,'PlaybackTrack'].unique().tolist(),
                radius_check='Omit one interior acoustic distance across all types and one whole natural-track or date block, including paired controls. Fixed Hill family, C, context mix, N and decision thresholds. Extrema across refits.',
                omitted_distance_hill_params=hill_refits,joint_radius=joint,
                group_probabilities_by_context=group_probability.tolist(),
                expected_independent_within_context=conditional_counts.tolist(),
                radius_loss_percent_at_20=[100*(1-r['index_radius_m']/b['index_radius_m']) for r,b in zip(loss20,baseline)])
robustness=folder/'robustness'
robustness.mkdir(exist_ok=True)
(robustness/'frozen_numbers.json').write_text(json.dumps(supplement,indent=2,allow_nan=False)+'\n',encoding='utf8',newline='\n')
with plt.rc_context({'pdf.fonttype':42,'font.size':9}):
    fig,axes=plt.subplots(1,3,figsize=(7.1,2.0),sharey=True,layout='constrained')
    for ax,s,title in zip(axes,types,['Flat','Modulated','Two-voice']):
        rows=[r for r in j['scenarios'] if r['call']==s]; vals=np.array([r['index_radius_m'] if r['index_radius_m'] is not None else np.nan for r in rows]).reshape(3,5)
        heatmap=ax.imshow(np.ma.masked_invalid(vals),vmin=0,vmax=185,cmap='Blues',aspect='auto',interpolation='nearest');ax.set_title(title,fontsize=10)
        for (i,k),v in np.ndenumerate(vals):
            color='black'
            if np.isfinite(v):
                rgb=np.array(heatmap.to_rgba(v)[:3])
                linear=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
                luminance=linear @ [.2126,.7152,.0722]
                color='white' if 1.05/(luminance+.05)>(luminance+.05)/.05 else 'black'
            ax.text(k,i,f'{v:.0f}' if np.isfinite(v) else 'NR',ha='center',va='center',color=color,fontsize=8)
        ax.set_xticks(range(5),['0','5','10','15','20']);ax.set_yticks(range(3),['0.50','0.60','0.70']);ax.tick_params(length=0,pad=3)
    axes[0].set_ylabel('Criterion');fig.supxlabel('Fidelity loss (%)',fontsize=9)
    fig.savefig(root/'paper/figures/q4_joint_radius.pdf',metadata={'CreationDate':None,'ModDate':None});plt.close(fig)
