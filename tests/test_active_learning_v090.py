import numpy as np, pandas as pd
from causamyelo.closed_loop.active import select_experiments

def test_active_learning_freeze_is_deterministic():
    p=pd.DataFrame({'experiment_id':[f'E{i}' for i in range(10)],'context_id':[f'C{i%3}' for i in range(10)],'therapy_id':[f'T{i%2}' for i in range(10)]})
    mean=np.column_stack([np.linspace(.2,.8,10)]*4); std=np.column_stack([np.linspace(.05,.2,10)]*4)
    a,h1=select_experiments(p,mean,std,['a','b','c','spatial_therapeutic_score'],n=5); b,h2=select_experiments(p,mean,std,['a','b','c','spatial_therapeutic_score'],n=5)
    assert h1==h2 and a.experiment_id.tolist()==b.experiment_id.tolist()
