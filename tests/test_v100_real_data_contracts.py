from pathlib import Path
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]

def cols(name): return list(pd.read_csv(ROOT/'data'/'real'/'manifests'/name,nrows=0).columns)

def test_longitudinal_contract_contains_identity_time_and_state():
    c=cols('gmp_longitudinal.template.csv')
    for x in ['donor_id','experiment_id','lab_id','time_h','expansion_fold','lineage_fidelity','differentiated_function','assay_status']: assert x in c

def test_car_fc_contract_preserves_routing_and_liabilities():
    c=cols('car_fc_assays.template.csv')
    for x in ['host_phagocyte_recruitment','cross_presentation','t_cell_activation','inflammatory_liability','off_target_liability']: assert x in c

def test_spatial_contract_has_context_and_coordinates():
    c=cols('spatial_tumor.template.csv')
    for x in ['context_id','tumor_id','x','y','cell_type','therapy_id']: assert x in c
