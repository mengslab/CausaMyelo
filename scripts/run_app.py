#!/usr/bin/env python3
from __future__ import annotations
import argparse,threading,time,webbrowser,uvicorn

def main():
 ap=argparse.ArgumentParser(description='Launch CausaMyelo v1.1.0 Stable GitHub Research Platform.')
 ap.add_argument('--host',default='127.0.0.1');ap.add_argument('--port',type=int,default=8765);ap.add_argument('--no-browser',action='store_true');ap.add_argument('--reload',action='store_true');a=ap.parse_args()
 base=f'http://{a.host if a.host not in ("0.0.0.0","::") else "127.0.0.1"}:{a.port}';url=base+'/?build=1.1.0'
 if not a.no_browser:
  def open_browser():
   time.sleep(1.1)
   try:webbrowser.open(url,new=2)
   except Exception:pass
  threading.Thread(target=open_browser,daemon=True).start()
 print(f'[CausaMyelo] UI: {url}');print(f'[CausaMyelo] Frontend diagnostics: {base}/api/frontend-diagnostics');print(f'[CausaMyelo] GenAI environment: {base}/api/genai/environment');print('[CausaMyelo] Application framework: v1.1.0 STABLE | Biological platform: NOT_VALIDATED')
 uvicorn.run('causamyelo.app_v110.api:app',host=a.host,port=a.port,reload=a.reload,log_level='info')
if __name__=='__main__':main()
