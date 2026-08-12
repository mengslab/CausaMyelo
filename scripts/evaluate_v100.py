from __future__ import annotations
from pathlib import Path
import argparse, datetime, hashlib, json, platform, sys
import pandas as pd
from causamyelo.real_world.contracts import EvidenceBundle
from causamyelo.validation_v100.gate import evaluate
from causamyelo.schemas.candidate import TherapeuticCandidate, RealWorldDataLink, PlatformValidationStatus, ValidationCriterionStatus

ROOT=Path(__file__).resolve().parents[1]
CFG=ROOT/'configs'/'evidence_bundle_v1.0.0.json'
LEDGER=ROOT/'evidence'/'v1.0.0_ledger.jsonl'
REPORT=ROOT/'reports'/'v1.0'/'v1.0.0_release_gate.json'
READINESS=ROOT/'reports'/'v1.0'/'readiness_matrix.csv'
ENV=ROOT/'reports'/'v1.0'/'environment.json'

def write_ledger(pre):
    rows=[]
    for criterion,info in pre['criteria'].items():
        if criterion=='complete_evidence_ledger':
            continue
        rows.append({
            'record_type':'release_gate_criterion',
            'criterion':criterion,
            'status':'supported' if info.get('passed') else 'not_yet_supported',
            'passed':bool(info.get('passed')),
            'evidence_ids':info.get('evidence_ids',[]),
            'details':info,
            'release':'1.0.0',
            'synthetic_evidence_cannot_satisfy_gate':True
        })
    rows += [
      {'record_type':'public_reference','criterion':None,'status':'reference_only','release':'1.0.0','title':'GSE150344 real public single-cell GMP-state reference','accession':'GSE150344','repository':'NCBI GEO','doi':'10.1016/j.cell.2026.05.043','notes':'Verified real GMP-state anchor; not longitudinal and does not by itself validate CausaMyelo.'},
      {'record_type':'negative_software_history','criterion':None,'status':'recorded','release':'1.0.0','title':'v0.8.0 initial property-only comparator release gate failed and was corrected','notes':'Software negative result retained for audit; does not satisfy the biological negative-experiment criterion.'}
    ]
    c1=ROOT/'reports'/'v1.0'/'cycle1'/'cycle1_status.json'
    if c1.exists():
        st=json.loads(c1.read_text())
        rows.append({
          'record_type':'experimental_cycle_status','cycle_id':'CYCLE1','status':st.get('state'),'release':'1.0.0',
          'real_longitudinal_data_ingested':st.get('real_longitudinal_data_ingested',False),
          'model_frozen':st.get('model_frozen',False),'preregistration_frozen':st.get('preregistration_frozen',False),
          'wetlab_results_ingested':st.get('wetlab_results_ingested',False),
          'failure_reporting_complete':st.get('failure_reporting_complete',False),
          'calibrated_uncertainty':st.get('calibrated_uncertainty',False),
          'cycle1_completed':st.get('cycle1_completed',False),
          'notes':'Cycle 1 state is ledgered even when incomplete; pending steps are evidence, not silently omitted.'
        })
    LEDGER.parent.mkdir(parents=True,exist_ok=True)
    LEDGER.write_text('\n'.join(json.dumps(r,sort_keys=True) for r in rows)+'\n')

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--tests-passed',type=int,default=0)
    ap.add_argument('--tests-total',type=int,default=0)
    ap.add_argument('--evidence',default=str(CFG))
    ap.add_argument('--manifest-verified',action='store_true')
    args=ap.parse_args()
    evidence_path=Path(args.evidence)
    if not evidence_path.is_absolute(): evidence_path=ROOT/evidence_path
    raw=json.loads(evidence_path.read_text())
    raw['generated_at']=datetime.datetime.now(datetime.timezone.utc).isoformat()
    raw['deployment']['tests_passed']=args.tests_passed
    raw['deployment']['tests_total']=args.tests_total
    raw['deployment']['manifest_verified']=bool(args.manifest_verified)
    raw['deployment']['reproducible']=bool(args.tests_total>0 and args.tests_passed==args.tests_total and args.manifest_verified and (ROOT/'release_manifest.json').exists())
    bundle=EvidenceBundle.model_validate(raw)
    # Create preliminary ledger rows, then re-evaluate ledger completeness.
    pre=evaluate(bundle,ROOT)
    write_ledger(pre)
    final=evaluate(bundle,ROOT)
    REPORT.parent.mkdir(parents=True,exist_ok=True)
    REPORT.write_text(json.dumps(final,indent=2))
    pd.DataFrame([{'criterion':k,**v} for k,v in final['criteria'].items()]).to_csv(READINESS,index=False)
    env={'python':sys.version,'platform':platform.platform(),'executable':sys.executable,'tests_passed':args.tests_passed,'tests_total':args.tests_total,'release':'1.0.0'}
    ENV.write_text(json.dumps(env,indent=2))
    # Persist runtime deployment evidence for audit without mutating the source evidence template.
    (ROOT/'reports'/'v1.0'/'runtime_evidence_bundle.json').write_text(bundle.model_dump_json(indent=2))
    links=[RealWorldDataLink(asset_id=a.asset_id,domain=a.domain,source_type=a.source_type,synthetic=a.synthetic,local_path=a.local_path,accession=a.accession,doi=a.doi,sha256=a.sha256,status=a.status) for a in bundle.real_data_assets]
    cstats=[ValidationCriterionStatus(criterion=k,passed=bool(v.get('passed')),evidence_ids=v.get('evidence_ids',[])) for k,v in final['criteria'].items()]
    cand=TherapeuticCandidate(candidate_id='CM-V100-VALIDATION-CANDIDATE',name='CausaMyelo v1.0.0 strict validation candidate',development_status='concept',real_world_data=links,validation_status=PlatformValidationStatus(release='1.0.0',strict_gate=True,status=final['platform_validation_status'],label_allowed=final['label_allowed'],gate_report_ref='reports/v1.0/v1.0.0_release_gate.json',criteria=cstats),evidence_ids=[x.evidence_id for x in bundle.model_validations])
    (ROOT/'examples'/'therapeutic_candidate_v1.0.0.json').write_text(cand.model_dump_json(indent=2))
    print(json.dumps(final,indent=2))

if __name__=='__main__': main()
