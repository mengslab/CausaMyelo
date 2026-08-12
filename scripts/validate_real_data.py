from pathlib import Path
import argparse, hashlib, json
import pandas as pd

CONTRACTS={
 'gmp_longitudinal':['donor_id','sample_id','experiment_id','lab_id','time_h','condition','expansion_fold','lineage_fidelity','differentiated_function','assay_status'],
 'car_gmp':['donor_id','experiment_id','lab_id','car_gmp_id','manufacturing_fitness','differentiated_function','assay_status'],
 'car_fc':['donor_id','experiment_id','lab_id','car_fc_id','host_phagocyte_recruitment','cross_presentation','t_cell_activation','inflammatory_liability','off_target_liability','assay_status'],
 'spatial_tumor':['context_id','tumor_id','experiment_id','lab_id','x','y','cell_type','therapy_id','assay_status']
}

def sha256(p):
 h=hashlib.sha256();
 with open(p,'rb') as f:
  for c in iter(lambda:f.read(1<<20),b''): h.update(c)
 return h.hexdigest()

def main():
 ap=argparse.ArgumentParser(description='Validate a real-data CSV against a v1.0 CausaMyelo contract.')
 ap.add_argument('--domain',choices=sorted(CONTRACTS),required=True); ap.add_argument('--file',required=True)
 args=ap.parse_args(); p=Path(args.file); df=pd.read_csv(p)
 missing=[c for c in CONTRACTS[args.domain] if c not in df.columns]
 if missing: raise SystemExit(f'Missing required columns: {missing}')
 out={'domain':args.domain,'path':str(p.resolve()),'rows':len(df),'columns':len(df.columns),'sha256':sha256(p),'synthetic':False,'contract_passed':True}
 print(json.dumps(out,indent=2))
if __name__=='__main__': main()
