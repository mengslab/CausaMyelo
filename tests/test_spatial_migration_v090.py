from causamyelo.spatial.migration import treatment_spatial_features

def test_resilient_therapy_has_more_access_and_less_hypoxic_penalty():
    ctx={'tumor_vascular_contact':.2,'chemokine_edge_alignment':.5,'stromal_barrier_index':.4,'hypoxic_fraction':.6,'tumor_apc_contact':.2,'antigen_apc_colocalization':.5}
    low={'resilience':.3,'antigen_routing_score':.5,'differentiated_function':.5}
    high={'resilience':.9,'antigen_routing_score':.5,'differentiated_function':.5}
    a=treatment_spatial_features(low,ctx); b=treatment_spatial_features(high,ctx)
    assert b['vascular_accessibility'] > a['vascular_accessibility']
    assert b['hypoxic_penalty'] < a['hypoxic_penalty']
