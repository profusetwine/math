"""Fit/evaluate Q1 classifiers. Run from any directory; metrics use held-out calls only."""
from hashlib import sha256
import json
from pathlib import Path
import numpy as np
import pandas as pd
import sklearn
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.model_selection import LeaveOneGroupOut, StratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'results/Q1'
source = ROOT / 'processed/Data01_clean.csv'
d = pd.read_csv(source)
assert sha256(source.read_bytes()).hexdigest() == json.loads((OUT/'frozen_numbers.json').read_text())['sha256']
shared = ['Duration','F01','Fpeak','Q25','Q50','Q75']
flags = ['F02_recorded','PulseRate_recorded']
labels = ['flat','mod','tv']
y = d.CallType.to_numpy()
dates = pd.to_datetime(d.Date).dt.strftime('%Y-%m-%d').to_numpy()
X = d[shared].copy()
for name,key in zip(flags,['F02','PulseRate']): X[name] = d[key].notna().astype(int)
assert not X.isna().any().any() and d.CallType.value_counts().reindex(labels).tolist()==[44,40,24]
logo = list(LeaveOneGroupOut().split(X,y,dates))
random_folds = list(StratifiedKFold(5,shuffle=True,random_state=42).split(X,y))
assert len(logo)==16 and all(not set(dates[i]) & set(dates[j]) for i,j in logo)

def estimator(C):
    return make_pipeline(StandardScaler(),LogisticRegression(C=C,solver='lbfgs',max_iter=2000,tol=1e-8))

def predict_oof(cols,folds,C=1.,rbf=False):
    pred = np.empty_like(y); seen = np.zeros(len(y),dtype=int)
    for train,test in folds:
        assert set(y[train])==set(labels)
        m = make_pipeline(StandardScaler(),SVC(C=C,kernel='rbf',gamma='scale')) if rbf else estimator(C)
        m.fit(X.iloc[train][cols],y[train]); pred[test]=m.predict(X.iloc[test][cols]);seen[test]+=1
    assert (seen==1).all()
    return pred

def metrics(p):
    return dict(correct=int((y==p).sum()),accuracy=accuracy_score(y,p),macro_f1=f1_score(y,p,labels=labels,average='macro',zero_division=0),confusion=confusion_matrix(y,p,labels=labels).tolist())

specs={'shared':shared,'flags_only':flags,'augmented':shared+flags}
res=dict(source_sha256=sha256(source.read_bytes()).hexdigest(),sklearn=sklearn.__version__,labels=labels,dates=len(logo),protocol='Hold out each entire date, pool out-of-fold predictions. StandardScaler fit on training only. L2 multinomial logit, fixed C=1, no class weights.',primary={'always_flat':metrics(np.repeat('flat',len(y)))},stratified5={},sensitivity_C={},drop_in_macro_F1={},full_data_parameters={})
oof=pd.DataFrame({'data_row':np.arange(1,len(y)+1),'held_out_date':dates,'actual':y})
for name,cols in specs.items():
    p=predict_oof(cols,logo);oof[name]=p;res['primary'][name]=metrics(p)
    res['stratified5'][name]=metrics(predict_oof(cols,random_folds))
    if name != 'flags_only':
        res['sensitivity_C'][name]={str(c):metrics(predict_oof(cols,logo,c))['macro_f1'] for c in (.1,1.,10.)}
        res['drop_in_macro_F1'][name]={col:res['primary'][name]['macro_f1']-metrics(predict_oof([x for x in cols if x!=col],logo))['macro_f1'] for col in (shared if name=='shared' else flags)}
    scale,reg=estimator(1.).fit(X[cols],y).steps; scale,reg=scale[1],reg[1]
    pars=dict(features=cols,mean=scale.mean_.tolist(),scale=scale.scale_.tolist(),classes=reg.classes_.tolist(),intercepts=reg.intercept_.tolist(),coefficients=reg.coef_.tolist());res['full_data_parameters'][name]=pars
    z=(X[cols].to_numpy()-scale.mean_)/scale.scale_;assert np.array_equal(reg.classes_[(z@reg.coef_.T+reg.intercept_).argmax(axis=1)],reg.predict(z))
oof['shared_rbf_check']=predict_oof(shared,logo,rbf=True)
res['shared_rbf_check']=metrics(oof['shared_rbf_check'])
res['flag_counts']={t:{'total':int((y==t).sum()),**{k:int(X.loc[y==t,k].sum()) for k in flags}} for t in labels}
(OUT/'classification.json').write_text(json.dumps(res,indent=2,allow_nan=False)+'\n',encoding='utf-8');oof.to_csv(OUT/'classification_oof.csv',index=False,lineterminator='\n');print(json.dumps({k:v for k,v in res.items() if k not in ['full_data_parameters','stratified5']},indent=2));print('stratified5:',[(k,v['macro_f1']) for k,v in res['stratified5'].items()])
