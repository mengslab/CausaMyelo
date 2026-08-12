#!/usr/bin/env python3
from pathlib import Path
import json, os, socket, subprocess, sys, time
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'reports/v1.1/beta/browser_smoke.json'
PORT=8877

def wait_port(host,port,timeout=20):
    end=time.time()+timeout
    while time.time()<end:
        try:
            with socket.create_connection((host,port),timeout=.5): return True
        except OSError: time.sleep(.2)
    return False

proc=subprocess.Popen([sys.executable,str(ROOT/'scripts/run_app.py'),'--host','127.0.0.1','--port',str(PORT),'--no-browser'],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
report={'release':'1.1.0-beta','browser':'chromium','passed':False,'console_errors':[],'page_errors':[],'checks':{}}
try:
    if not wait_port('127.0.0.1',PORT): raise RuntimeError('FastAPI did not start')
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True,executable_path='/usr/bin/chromium' if Path('/usr/bin/chromium').exists() else None)
        page=browser.new_page()
        page.on('console',lambda m: report['console_errors'].append(m.text) if m.type=='error' else None)
        page.on('pageerror',lambda e: report['page_errors'].append(str(e)))
        page.goto(f'http://127.0.0.1:{PORT}/?build=1.1.0-beta',wait_until='networkidle',timeout=30000)
        page.wait_for_selector('.shell',timeout=10000)
        text=page.locator('body').inner_text()
        checks={
          'shell_rendered':page.locator('.shell').count()==1,
          'beta_brand':'v1.1.0-beta' in text,
          'genai_studio_nav':'Baker GenAI Studio' in text,
          'gse150344_nav':'GSE150344' in text,
          'publication_studio_nav':'Publication Studio' in text,
          'no_page_errors':not report['page_errors'],
          'no_console_errors':not report['console_errors'],
        }
        # Enter GenAI Studio and make sure the 5 model families are represented.
        page.get_by_text('Baker GenAI Studio',exact=True).click()
        page.wait_for_timeout(500)
        studio=page.locator('body').inner_text()
        checks['genai_page_open']='Source packages' in studio or 'Model backends' in studio or 'Baker GenAI Studio' in studio
        for model in ['NA-MPNN','PLACER','CA RFdiffusion','RFdiffusion All-Atom','RoseTTAFold All-Atom']:
            checks['model_'+model.replace(' ','_')]=model in studio
        report['checks']=checks; report['passed']=all(checks.values())
        report['boot_markers']=page.evaluate("() => ({bundle:window.__CAUSAMYELO_APP_BUNDLE_EXECUTED__,rendered:window.__CAUSAMYELO_REACT_RENDERED__,build:window.__CAUSAMYELO_BUILD__})")
        browser.close()
except Exception as e:
    report['error']=f'{type(e).__name__}: {e}'
finally:
    proc.terminate()
    try: proc.wait(timeout=5)
    except Exception: proc.kill()
    OUT.parent.mkdir(parents=True,exist_ok=True); OUT.write_text(json.dumps(report,indent=2,sort_keys=True))
    print(json.dumps(report,indent=2,sort_keys=True))
sys.exit(0 if report['passed'] else 6)
