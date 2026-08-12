import pandas as pd
from causamyelo.spatial.graph import build_knn_graph, context_spatial_summary

def test_knn_graph_is_undirected_unique():
    cells=pd.DataFrame({'context_id':['X']*4,'cell_id':['a','b','c','d'],'cell_type':['tumor','host_apc','stromal','vascular'],'x':[0,.1,.9,1.0],'y':[0,.1,.9,1.0],'antigen':[.8,.2,.4,.3],'oxygen':[.2,.4,.6,.9],'lactate':[.8,.6,.4,.2],'lipid':[.5,.4,.7,.2],'chemokine':[.6,.8,.3,.4]})
    e=build_knn_graph(cells,k=2)
    assert len(e)>0
    assert not e.duplicated(['source_cell_id','target_cell_id']).any()
    assert all(e.source_cell_id < e.target_cell_id)
    s=context_spatial_summary(cells,e)
    assert 'tumor_apc_contact' in s and 'oxygen_gradient_strength' in s
