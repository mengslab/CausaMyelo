from __future__ import annotations
import argparse,json
from pathlib import Path
from causamyelo.app_v110.jobs import JobManager
from .service import GenAIStudio

def main():
 ap=argparse.ArgumentParser()
 ap.add_argument('--root',default='.')
 sub=ap.add_subparsers(dest='cmd',required=True)
 sub.add_parser('status'); d=sub.add_parser('discover'); i=sub.add_parser('install'); i.add_argument('model_id');i.add_argument('archive')
 p=sub.add_parser('preview');p.add_argument('model_id');p.add_argument('--input');p.add_argument('--task',default='design');p.add_argument('--profile',default='auto')
 args=ap.parse_args();root=Path(args.root).resolve(); studio=GenAIStudio(root,JobManager(root/'workspace/jobs'))
 if args.cmd in ('status','discover'):print(json.dumps(studio.environment_report(),indent=2,default=str))
 elif args.cmd=='install':print(json.dumps(studio.install_archive(args.model_id,args.archive),indent=2,default=str))
 else:print(json.dumps(studio.preview({'model_id':args.model_id,'input_path':args.input,'task':args.task,'execution_profile':args.profile}),indent=2,default=str))
if __name__=='__main__':main()
