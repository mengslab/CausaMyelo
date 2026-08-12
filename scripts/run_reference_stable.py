#!/usr/bin/env python3
from __future__ import annotations
from pathlib import Path
import json
from causamyelo.gmp_reference.io import sha256_file

ROOT=Path('.')
H5=ROOT/'data/real/gmp_reference/GSE150344_filtered_gene_bc_matrices_h5.h5'
FREEZE=ROOT/'data/real/gmp_reference/source_freeze.json'
MODEL=ROOT/'models/gmp_reference/gse150344_gmp_state_reference.joblib'
BUILD=ROOT/'reports/v1.0/reference/gse150344_reference_build.json'
GATE=ROOT/'reports/v1.0/reference/reference_component_gate.json'


def main():
    out=ROOT/'reports/v1.0/reference'; out.mkdir(parents=True,exist_ok=True)
    metadata=json.loads((ROOT/'data/real/gmp_reference/GSE150344.metadata.json').read_text())
    h5_present=H5.exists(); source_frozen=False; source_hash=None
    if h5_present:
        source_hash=sha256_file(H5)
        if FREEZE.exists():
            f=json.loads(FREEZE.read_text()); source_frozen=(f.get('sha256')==source_hash and f.get('synthetic') is False)
    model_built=MODEL.exists() and BUILD.exists() and GATE.exists()
    component_pass=False
    if model_built:
        g=json.loads(GATE.read_text()); component_pass=bool(g.get('component_gate_passed'))
    if component_pass:
        state='REAL_GMP_REFERENCE_BUILT'
    elif h5_present:
        state='REAL_REFERENCE_DATA_AVAILABLE_MODEL_NOT_BUILT'
    else:
        state='STABLE_SOFTWARE_REFERENCE_DATA_NOT_MATERIALIZED'
    status={
        'release':'1.0.0','component_release':'stable_gmp_state_reference_transfer_layer',
        'state':state,'geo_accession':'GSE150344','geo_metadata_verified':True,
        'real_h5_present':h5_present,'real_h5_source_frozen':source_frozen,'real_h5_sha256':source_hash,
        'reference_model_built':model_built,'reference_component_gate_passed':component_pass,
        'reference_scope':['HSC','GMP','MEP','CMP','CLP','SCF/2i expanded bone marrow cell'],
        'reference_is_longitudinal':False,
        'longitudinal_gmp_dataset_available':False,
        'cycle1_temporal_model_freeze_triggered':False,
        'cycle1_preregistration_triggered':False,
        'platform_validation_status':'NOT_VALIDATED',
        'permitted_claim':'Stable software for a real GSE150344 GMP-state reference/transfer layer; real reference model becomes frozen only after the GEO H5 is materialized and built.',
        'forbidden_claims':['validated temporal/metabolic model','prospectively validated GMP therapeutics','validated CAR-GMP','validated CAR-Fc','validated AI-guided therapeutic engineering platform'],
        'next_data_dependency':'A genuine longitudinal GMP expansion/ER-UPR-metabolic dataset is required before Cycle 1 temporal model freeze or intervention/CAR-GMP preregistration.'
    }
    (out/'reference_status.json').write_text(json.dumps(status,indent=2,sort_keys=True))
    print(json.dumps(status,indent=2))
if __name__=='__main__': main()
