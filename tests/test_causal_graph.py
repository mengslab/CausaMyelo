from causamyelo.perturb import SignedCausalGraph

def test_signed_causal_graph_propagates_mpo_to_ros_and_resilience():
    g=SignedCausalGraph.default(); e=g.propagate({"MPO":-0.5})
    assert e["MPO"]<0
    assert e["ROS"]<0
    assert e["RESILIENCE"]>0
