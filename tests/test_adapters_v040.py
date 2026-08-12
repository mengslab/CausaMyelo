from causamyelo.perturb import SignedCausalGraph, PerturbationComponent, PerturbationProgram, GEARSStyleAdapter, TxPertStyleAdapter

def test_adapter_contracts_expose_graph_and_history():
    g=SignedCausalGraph.default(); p=PerturbationProgram("x",(PerturbationComponent("a","crispra","XBP1",1,.5,schedule_type="pulsed"),))
    a=GEARSStyleAdapter(g).encode(p,0); b=TxPertStyleAdapter(g).encode(p,6)
    assert "graph__XBP1" in a and "graph__RESILIENCE" in a
    assert b["tx__n_components"]==1 and "tx__cum_XBP1" in b
