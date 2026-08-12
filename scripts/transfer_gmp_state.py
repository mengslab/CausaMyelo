#!/usr/bin/env python3
from __future__ import annotations
import argparse,json
from causamyelo.gmp_reference import transfer_query_h5

def main():
    ap=argparse.ArgumentParser(description='Transfer query single-cell states to the frozen GSE150344 fresh-HSPC reference.')
    ap.add_argument('--query-h5',required=True)
    ap.add_argument('--model',default='models/gmp_reference/gse150344_gmp_state_reference.joblib')
    ap.add_argument('--output-dir',default='reports/v1.0/reference/query_transfer')
    ap.add_argument('--organism',default='Mus musculus')
    args=ap.parse_args()
    if args.organism != 'Mus musculus':
        raise SystemExit('The GSE150344 stable transfer model is mouse-specific. Cross-species transfer is not validated in this release.')
    summary=transfer_query_h5(args.model,args.query_h5,args.output_dir)
    print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
