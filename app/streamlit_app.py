from pathlib import Path
import json
import pandas as pd
import streamlit as st
ROOT=Path(__file__).resolve().parents[1]
REF=ROOT/'reports/v1.0/reference/reference_status.json'
GATE=ROOT/'reports/v1.0/reference/reference_component_gate.json'
BUILD=ROOT/'reports/v1.0/reference/gse150344_reference_build.json'
META=ROOT/'data/real/gmp_reference/GSE150344.metadata.json'
SMAP=ROOT/'data/real/gmp_reference/sample_map.csv'
PLATFORM=ROOT/'reports/v1.0/v1.0.0_release_gate.json'
TRANSFER=ROOT/'reports/v1.0/reference/query_transfer/transfer_summary.json'

st.set_page_config(page_title='CausaMyelo v1.0 — GMP Reference',layout='wide')
st.title('CausaMyelo v1.0 — Stable GMP-State Reference / Transfer Layer')
st.caption('GSE150344 real-data state anchor; no longitudinal Cycle-1 model freeze')
if not REF.exists():
    st.error('Run `sh run.sh` first.'); st.stop()
r=json.loads(REF.read_text()); meta=json.loads(META.read_text())
platform=json.loads(PLATFORM.read_text()) if PLATFORM.exists() else {'platform_validation_status':'NOT_VALIDATED'}

if r['state']=='REAL_GMP_REFERENCE_BUILT':
    st.success('REAL GSE150344 GMP REFERENCE BUILT AND FROZEN')
elif r['state']=='REAL_REFERENCE_DATA_AVAILABLE_MODEL_NOT_BUILT':
    st.warning('GSE150344 H5 is present; reference model has not yet been built/frozen')
else:
    st.info('Stable software release is ready; the ~283 MB GEO reference H5 is not bundled')
st.error(f"Overall therapeutic platform: {platform.get('platform_validation_status','NOT_VALIDATED')}")

cols=st.columns(6)
cols[0].metric('GEO accession','GSE150344')
cols[1].metric('Real H5','YES' if r['real_h5_present'] else 'NO')
cols[2].metric('Reference model','BUILT' if r['reference_model_built'] else 'NOT BUILT')
cols[3].metric('Component gate','PASS' if r['reference_component_gate_passed'] else 'PENDING')
cols[4].metric('Longitudinal data','NO')
cols[5].metric('Cycle 1 freeze','NO')

tabs=st.tabs(['Reference status','GEO reference','Sample map','Model/transfer','Query transfer','Boundary','How to build'])
with tabs[0]:
    st.json(r)
with tabs[1]:
    st.json(meta)
    st.markdown('The six populations are HSC, GMP, MEP, CMP, CLP, and SCF/2i-expanded bone-marrow cells. The expanded population is used as a held-out transfer query, not as a training class.')
with tabs[2]:
    st.dataframe(pd.read_csv(SMAP),use_container_width=True)
    st.warning('The bundled gem-group mapping follows GEO series sample order and must be explicitly confirmed when building the real reference.')
with tabs[3]:
    if BUILD.exists(): st.json(json.loads(BUILD.read_text()))
    else: st.info('Build the real reference with `sh run.sh --fetch-reference --build-reference --confirm-series-order-map`.')
    if GATE.exists(): st.json(json.loads(GATE.read_text()))
with tabs[4]:
    if TRANSFER.exists(): st.json(json.loads(TRANSFER.read_text()))
    else: st.info('After the reference is built, transfer a query with `sh run.sh --query-h5 /path/to/query.h5`.')
with tabs[5]:
    st.error('GSE150344 is not longitudinal. This release does not fit or freeze a temporal/metabolic model, does not preregister an intervention/CAR-GMP experiment, and does not earn the validated-platform label.')
    st.markdown('**Permitted:** stable real-data GMP-state reference/transfer software.  \n**Not permitted:** prospective temporal, intervention, CAR-GMP, CAR-Fc, or therapeutic validation claims.')
with tabs[6]:
    st.code('sh run.sh --fetch-reference --build-reference --confirm-series-order-map',language='bash')
    st.code('sh run.sh --query-h5 /path/to/query_filtered_feature_bc_matrix.h5',language='bash')
