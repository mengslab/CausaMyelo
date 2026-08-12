from pathlib import Path
import time
from causamyelo.app_v110.jobs import JobManager
from causamyelo.genai.execution import EnvironmentBlocked


def test_job_manager_preserves_blocked_environment_state(tmp_path):
    jm=JobManager(tmp_path/'jobs',workers=1)
    def blocked(): raise EnvironmentBlocked('missing runtime')
    j=jm.submit('genai:test',blocked,{'model_id':'NA-MPNN'})
    jid=j['job_id']
    for _ in range(80):
        s=jm.get(jid)
        if s['status'] not in ('QUEUED','RUNNING'): break
        time.sleep(.02)
    assert s['status']=='BLOCKED_ENVIRONMENT'
    assert 'missing runtime' in s['error']
