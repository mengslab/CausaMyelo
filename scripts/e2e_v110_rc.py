#!/usr/bin/env python3
from __future__ import annotations
from pathlib import Path
import json, os, socket, subprocess, sys, time, urllib.request
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'reports/v1.1/rc/browser_e2e.json'; OUT.parent.mkdir(parents=True,exist_ok=True)
PORT=8879

def wait(url,timeout=25):
    t=time.time()
    while time.time()-t<timeout:
        try:
            with urllib.request.urlopen(url,timeout=1.5) as r:
                if r.status==200:return True
        except Exception:time.sleep(.25)
    return False

server=subprocess.Popen([sys.executable,str(ROOT/'scripts/run_app.py'),'--host','127.0.0.1','--port',str(PORT),'--no-browser'],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
report={'release':'1.1.0-rc','engine':None,'passed':False,'steps':[],'errors':[]}
try:
    if not wait(f'http://127.0.0.1:{PORT}/api/health'):
        raise RuntimeError('FastAPI server did not become ready')
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        engines=[('system-chromium',p.chromium,{'executable_path':'/usr/bin/chromium','args':['--no-sandbox','--disable-dev-shm-usage']}),('managed-chromium',p.chromium,{})]
        last=None
        for name,engine,kwargs in engines:
            try:
                browser=engine.launch(headless=True,**kwargs)
                page=browser.new_page(viewport={'width':1480,'height':1000})
                console_errors=[];page.on('pageerror',lambda exc:console_errors.append(str(exc)))
                page.goto(f'http://127.0.0.1:{PORT}/?build=1.1.0-rc',wait_until='networkidle',timeout=30000)
                page.get_by_role('button',name='Design Studio').click()
                page.get_by_role('button',name='Run complete no-code session').click()
                page.wait_for_function("document.body.innerText.indexOf('CANDIDATE_FROZEN') >= 0",timeout=90000)
                page.wait_for_function("document.body.innerText.indexOf('Figure gallery') >= 0",timeout=30000)
                text=page.locator('body').inner_text()
                assert 'Pareto design workspace' in text
                assert 'Evidence viewer' in text
                assert 'Run provenance & performance' in text
                page.wait_for_function("Array.from(document.querySelectorAll('.gallery-card img')).length===5 && Array.from(document.querySelectorAll('.gallery-card img')).every(function(x){return x.complete && x.naturalWidth>0})",timeout=30000)
                shot=ROOT/'reports/v1.1/rc/browser_e2e_design_studio.png';page.screenshot(path=str(shot),full_page=True)
                report.update({'engine':name,'passed':not console_errors,'url':page.url,'screenshot':str(shot.relative_to(ROOT)),'console_errors':console_errors,'steps':['UI shell rendered','Design Studio opened','one-button no-code session launched','Pareto evaluation completed','candidate frozen','figure gallery rendered','evidence viewer rendered','provenance rendered']})
                browser.close();
                if report['passed']:break
            except Exception as e:
                last=e; report['errors'].append(f'{name}: {type(e).__name__}: {e}')
        if not report['passed'] and last: raise last
except Exception as e:
    report['errors'].append(f'final: {type(e).__name__}: {e}')
finally:
    server.terminate()
    try: server.wait(timeout=8)
    except Exception: server.kill()
    OUT.write_text(json.dumps(report,indent=2,sort_keys=True))
    print(json.dumps(report,indent=2,sort_keys=True))
sys.exit(0 if report['passed'] else 7)
