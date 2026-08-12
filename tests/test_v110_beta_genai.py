from pathlib import Path
import json, zipfile
import pytest
from fastapi.testclient import TestClient

from causamyelo.app_v110.api import app, ROOT
from causamyelo.genai.base import GenAIRequest, GenAIResult, GenAIArtifact, BackendReadiness
from causamyelo.genai.adapters.na_mpnn import NAMPNNAdapter
from causamyelo.genai.adapters.placer import PLACERAdapter
from causamyelo.genai.execution import ExecutionEngine, EnvironmentBlocked
from causamyelo.genai.environment import EnvironmentManager
from causamyelo.genai.service import GenAIStudio
from causamyelo.app_v110.jobs import JobManager
from causamyelo.schemas.candidate import TherapeuticCandidate

client=TestClient(app)

class FakeEnv:
    def __init__(self, states): self.states=states
    def backend_state(self, model_id): return self.states[model_id]


def _state(source, checkpoints, ready=True):
    return {'source_ready':True,'source_path':str(source),'checkpoint_ready':True,'checkpoint_paths':[str(x) for x in checkpoints],
            'environment_ready':ready,'execution_profiles':['local_current'] if ready else [],'status':'READY' if ready else 'SOURCE_READY_ENV_NEEDED',
            'missing':[] if ready else ['runtime environment'],'upstream_commit':'test','known_archive':True,'conda_env':'test','container_image':None,'database_root':None}


def test_beta_health_and_genai_endpoints():
    h=client.get('/api/health').json()
    assert h['release'] in ('1.1.0-beta','1.1.0-rc','1.1.0') and h['studio'] in ('Baker GenAI Studio','Integrated Therapeutic Design Studio','GitHub Research Platform')
    ids={x['model_id'] for x in client.get('/api/genai/adapters').json()}
    assert {'NA-MPNN','PLACER','CA_RFDiffusion','RFdiffusion_All_Atom','RoseTTAFold_All_Atom'} <= ids
    e=client.get('/api/genai/environment').json()
    assert 'tools' in e and 'backends' in e and 'discovered_archives' in e


def test_beta_ui_contains_genai_studio_and_local_3d_viewer():
    m=json.loads((ROOT/'frontend/dist/asset_manifest.json').read_text())
    text=(ROOT/'frontend/dist'/m['app_asset']).read_text()
    assert 'Baker GenAI Studio' in text
    assert 'MoleculeViewer' in text
    assert 'canvas' in text
    assert '/api/genai/run' in text and '/api/genai/source/install' in text
    assert 'window.__CAUSAMYELO_REACT_RENDERED__=true' in text


def test_na_mpnn_plan_uses_real_upstream_entrypoint_and_bundled_checkpoint(tmp_path):
    src=tmp_path/'NA-MPNN-main'; (src/'inference/examples').mkdir(parents=True); (src/'models/design_model').mkdir(parents=True)
    (src/'inference/run.py').write_text('print("ok")'); (src/'inference/examples/4oqu.pdb').write_text('END\n'); ck=src/'models/design_model/s_19137.pt'; ck.write_bytes(b'weights')
    env=FakeEnv({'NA-MPNN':_state(src,[ck])})
    a=NAMPNNAdapter(tmp_path,env); req=GenAIRequest(model_id='NA-MPNN',task='design',execution_profile='local_current')
    plan=a.plan(req,tmp_path/'run')
    assert str(src/'inference/run.py') in plan.argv
    assert '--checkpoint_na_mpnn' in plan.argv and str(ck) in plan.argv
    assert '--mode' in plan.argv and 'design' in plan.argv


def test_placer_plan_uses_real_upstream_entrypoint_and_weight(tmp_path):
    src=tmp_path/'PLACER-main'; (src/'examples/inputs').mkdir(parents=True); (src/'weights').mkdir(parents=True)
    (src/'run_PLACER.py').write_text('print("ok")'); (src/'examples/inputs/3rgk.pdb').write_text('END\n'); ck=src/'weights/PLACER_model_1.pt'; ck.write_bytes(b'weights')
    env=FakeEnv({'PLACER':_state(src,[ck])})
    a=PLACERAdapter(tmp_path,env); req=GenAIRequest(model_id='PLACER',task='ensemble',execution_profile='local_current',parameters={'nsamples':3})
    plan=a.plan(req,tmp_path/'run')
    assert str(src/'run_PLACER.py') in plan.argv
    assert '--weights' in plan.argv and str(ck) in plan.argv
    assert '-n' in plan.argv and '3' in plan.argv


def test_candidate_record_validates_same_therapeutic_candidate_schema(tmp_path):
    # Build only the lightweight object path; no upstream model is executed.
    jm=JobManager(tmp_path/'jobs')
    # Reuse real root for manifests but direct run output to a temporary directory by constructing object without __init__ side effects.
    studio=object.__new__(GenAIStudio)
    req=GenAIRequest(model_id='NA-MPNN',task='design',execution_profile='conda')
    art=GenAIArtifact('ART-1','structure','outputs/design_1.pdb','chemical/x-pdb','abc',{})
    res=GenAIResult('GENAI-test','NA-MPNN','design','COMPLETED',[art],{'n_sequences':1},evidence_ids=['EV-GENAI-1'],execution_profile='conda',truthfulness='computational')
    payload=studio._candidate_record(req,res,tmp_path)
    obj=TherapeuticCandidate.model_validate(payload)
    assert obj.genai_runs[0].model_id=='NA-MPNN'
    assert obj.genai_runs[0].evidence_ids==['EV-GENAI-1']
    assert (tmp_path/'therapeutic_candidate.json').exists()


def test_execution_engine_blocks_missing_container(tmp_path):
    from causamyelo.genai.base import CommandPlan
    eng=ExecutionEngine(tmp_path)
    plan=CommandPlan('X','apptainer',str(tmp_path),['python','x.py'])
    with pytest.raises(EnvironmentBlocked): eng.wrap(plan,container_image=None)


def test_safe_zip_extraction_rejects_path_traversal(tmp_path):
    root=tmp_path/'repo'; (root/'manifests/genai').mkdir(parents=True)
    (root/'manifests/genai/baker_package_manifest.json').write_text(json.dumps({'packages':[{'model_id':'NA-MPNN','archive_names':['x.zip'],'upstream_commit':'x','known_archive_sha256':'x','bundled_checkpoints':[]}]}))
    em=EnvironmentManager(root)
    z=tmp_path/'bad.zip'
    with zipfile.ZipFile(z,'w') as f:f.writestr('../escape.txt','x')
    with pytest.raises(ValueError): em.install_archive('NA-MPNN',str(z))


def test_upstream_source_contract_report_covers_attached_packages():
    p=ROOT/'reports/v1.1/beta/upstream_source_contracts.json'
    assert p.exists(); r=json.loads(p.read_text())
    ids={x['model_id'] for x in r['source_contracts']}
    assert {'NA-MPNN','PLACER','CA_RFDiffusion','RFdiffusion_All_Atom','RoseTTAFold_All_Atom'} <= ids
    for x in r['source_contracts']:
        assert x['entrypoint_exists'] is True
    for mid in ('NA-MPNN','PLACER'):
        x=next(y for y in r['source_contracts'] if y['model_id']==mid)
        assert x['known_archive'] is True and x['bundled_checkpoints_present'] is True and x['cli_contract_valid'] is True


def test_na_mpnn_output_parser_registers_sequence_and_structure(tmp_path):
    src=tmp_path/'src'; src.mkdir(); env=FakeEnv({'NA-MPNN':_state(src,[])})
    a=NAMPNNAdapter(tmp_path,env); run=tmp_path/'run'; (run/'outputs/seqs').mkdir(parents=True); (run/'outputs/backbones').mkdir(parents=True)
    (run/'outputs/seqs/design.fa').write_text('>design_1\nACGT\n')
    (run/'outputs/backbones/design_1.pdb').write_text('ATOM      1  C   UNK A   1       0.000   0.000   0.000\nEND\n')
    from causamyelo.genai.base import CommandPlan
    plan=CommandPlan('NA-MPNN','local_current',str(src),['python','inference/run.py'])
    r=a.parse_outputs(GenAIRequest(model_id='NA-MPNN',task='design'),'RUN1',run,plan)
    assert r.metrics['n_sequences']==1
    assert any(x.role=='sequence' for x in r.artifacts)
    assert any(x.role=='structure' for x in r.artifacts)


def test_placer_output_parser_registers_structure_and_scores(tmp_path):
    src=tmp_path/'src'; src.mkdir(); env=FakeEnv({'PLACER':_state(src,[])})
    a=PLACERAdapter(tmp_path,env); run=tmp_path/'run'; out=run/'outputs'; out.mkdir(parents=True)
    (out/'sample_1.pdb').write_text('ATOM      1  C   UNK A   1       0.000   0.000   0.000\nEND\n')
    (out/'scores.csv').write_text('model,prmsd\n1,0.2\n')
    from causamyelo.genai.base import CommandPlan
    plan=CommandPlan('PLACER','local_current',str(src),['python','run_PLACER.py'])
    r=a.parse_outputs(GenAIRequest(model_id='PLACER',task='ensemble'),'RUN2',run,plan)
    assert r.metrics['n_structure_files']==1
    assert r.metrics['score_tables'][0]['rows']==1


def test_execution_backends_wrap_gpu_containers(monkeypatch,tmp_path):
    from causamyelo.genai.base import CommandPlan
    import causamyelo.genai.execution as ex
    eng=ExecutionEngine(tmp_path); image=tmp_path/'model.sif'; image.write_text('x')
    monkeypatch.setattr(ex.shutil,'which',lambda n:'/usr/bin/apptainer' if n in ('apptainer','singularity') else ('/usr/bin/docker' if n=='docker' else None))
    ap=CommandPlan('X','apptainer',str(tmp_path),['python','run.py'])
    argv=eng.wrap(ap,container_image=str(image)); assert argv[:3]==['/usr/bin/apptainer','exec','--nv']
    dk=CommandPlan('X','docker',str(tmp_path),['python','run.py'])
    argv=eng.wrap(dk,container_image='image:tag'); assert '--gpus' in argv and 'all' in argv and '-v' in argv
