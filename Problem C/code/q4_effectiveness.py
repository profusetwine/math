"""Combine the frozen Q2 and Q3 fits; project, not estimate, adverse-sea effects."""
import json
from hashlib import sha256
from pathlib import Path

import numpy as np
from scipy.special import expit, softmax

root = Path(__file__).resolve().parents[1]
files = [root/'results'/p/'frozen_numbers.json' for p in
         ['Q2', 'Q3/behavior_combinations', 'Q3/response_latency']]
ac, model, timing = [json.loads(p.read_bytes()) for p in files]
assert ac['selected_model'] == 'hill'
assert model['outcomes'] == ['none', 'H', 'V', 'HV', 'any_A']
types = ['flat','mod','tv']
contexts = ['commuting','searching','after']
mix = np.array([timing['context_weights'][c] for c in contexts])
assert np.isclose(mix.sum(),1) and timing['size_median'] == 8
assert model['features'] == ['control', *types, 'searching','after','(Distance-80)/50','log2(Npenguins/8)']
utilities = {'contact':[0,.25,.75,1,.75], 'orientation':[0,.75,.5,1,.5], 'recruitment':[0,.25,.5,.75,1]}
lo,hi = min(ac['distances_m']),max(ac['distances_m'])


def probs(s, d, N=8):
    X = [[int(s==k) for k in ['control',*types]] + [c=='searching', c=='after', (d-80)/50, np.log2(N/8)] for c in contexts]
    P = softmax(np.array(X) @ np.array(model['coefficients']).T + model['intercepts'],axis=1)
    assert np.allclose(P.sum(axis=1),1)
    return P


def fidelity(s,d):
    a,L,b = ac['model_fits'][s]['hill']['params']
    return a/(1+(d/L)**b)


def radius(s, cutoff):
    if fidelity(s,lo)<cutoff:
        return None
    if fidelity(s,hi)>=cutoff:
        return float(hi)
    a,L,b = ac['model_fits'][s]['hill']['params']
    r = L*(a/cutoff-1)**(1/b)
    assert np.isclose(fidelity(s,r),cutoff)
    return float(r)


def result(s,t=.5,loss=0.,ref=80,u='contact',mix=mix,k=.25,h=.05,d=100,N=8):
    assert 0<=loss<1 and t>=.5 and np.isclose(sum(mix),1)
    scores = probs(s,ref,N) @ utilities[u]
    U = float(mix @ scores)
    r = radius(s,max(t,k/U)/(1-loss))
    # This link attenuates only the contrast above the matched control background.
    F = fidelity(s,d)
    retention = expit((F-t/(1-loss))/h)/expit((F-.5)/h)
    p = float(1-mix@probs(s,d,N)[:,0]); background = float(1-mix@probs('control',d,N)[:,0]); noisy = background+(p-background)*retention
    assert 0 <= background <= p <= 1 and background-1e-12 <= noisy <= p+1e-12
    if t==.5 and loss==0: assert np.isclose(noisy,p)
    return dict(utility=U,utility_by_context=dict(zip(contexts,scores)), acoustic_radius_m=radius(s,t/(1-loss)),
                index_radius_m=r, exceeds_upper_domain=bool((1-loss)*fidelity(s,hi)>=max(t,k/U)),
                fidelity=F,index_at_distance=(1-loss)*F*U, response_baseline=p, control=background,
                retention=float(retention), scenario_p=float(noisy), change_pp=100*(noisy-p),
                equally_independent=N*(1-(1-noisy)**(1/N)),
                expected_responders={str(alpha):N*alpha*noisy for alpha in [1/N,.5,1.]})


for s in ['control',*types]:
    assert np.allclose(probs(s,80)[0], [model['fitted'][s][k] for k in model['outcomes']])
scenarios = [(t,loss) for t in [.5,.6,.7] for loss in [0,.05,.1,.15,.2]]
rows = [dict(t=t, loss=loss, call=s, **result(s,t,loss)) for t,loss in scenarios for s in types]
for s in types:
    for t in [.5,.6,.7]:
        by_loss=[r for r in rows if r['call']==s and r['t']==t]
        assert np.all(np.diff([r['index_radius_m'] or 0 for r in by_loss])<=0)
        assert np.all(np.diff([r['scenario_p'] for r in by_loss])<=1e-12)
sens={name:{s:result(s,**args) for s in types} for name,args in [
    *[(f'utility_{u}',dict(u=u)) for u in utilities], *[(f'ref_{d}',dict(ref=d)) for d in [50,100]],
    *[(f'context_{c}',dict(mix=np.eye(3)[i])) for i,c in enumerate(contexts)],
    *[(f'criterion_{k}',dict(k=k)) for k in [.20,.30]],
    *[(f'size_{N}',dict(N=N)) for N in [2,20]], ('equal_context',dict(mix=np.ones(3)/3)),
    *[(f'width_{h}',dict(h=h,loss=.2)) for h in [.025,.10]] ]}
out=dict(inputs={p.relative_to(root).as_posix():sha256(p.read_bytes()).hexdigest() for p in files},
         contexts=dict(zip(contexts,mix)), group_size=8, weights=utilities, ref_m=80, criterion=.25,
         measured_domain=[lo,hi], example_distance_m=100, response_width=.05, scenarios=rows, sensitivity=sens,
         radius_note='None: criterion not reached from 4 m onward; not a zero hearing radius. 256 if right-censored.',
         counts_note=('expected_responders uses N*alpha*p, with participation alpha conditional on group response. '
                      'equally_independent inverts the context-averaged group probability under one common individual rate. '
                      'The within-context independence calculation in Section 7.2 averages the counts obtained from each p_c. '
                      'Its baseline estimates are in robustness/frozen_numbers.json.'))
target=root/'results/Q4/frozen_numbers.json'
target.write_text(json.dumps(out,indent=2,allow_nan=False)+'\n',encoding='utf8',newline='\n')
