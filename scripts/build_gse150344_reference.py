#!/usr/bin/env python3
from __future__ import annotations
from pathlib import Path
import argparse,json
from causamyelo.gmp_reference import read_10x_h5, load_sample_map, map_barcodes_to_samples, build_reference, sha256_file

DEFAULT_H5='data/real/gmp_reference/GSE150344_filtered_gene_bc_matrices_h5.h5'
DEFAULT_MAP='data/real/gmp_reference/sample_map.csv'

def main():
    ap=argparse.ArgumentParser(description='Build the real GSE150344 GMP-state reference/transfer model.')
    ap.add_argument('--h5',default=DEFAULT_H5)
    ap.add_argument('--sample-map',default=DEFAULT_MAP)
    ap.add_argument('--output-dir',default='models/gmp_reference')
    ap.add_argument('--confirm-series-order-map',action='store_true',help='Confirm that bundled gem_group mapping is accepted as the Cell Ranger aggr library-order assumption.')
    ap.add_argument('--min-features',type=int,default=200)
    ap.add_argument('--max-pct-mito',type=float,default=20.0)
    ap.add_argument('--n-hvg',type=int,default=1500)
    args=ap.parse_args()
    if Path(args.sample_map).resolve()==Path(DEFAULT_MAP).resolve() and not args.confirm_series_order_map:
        raise SystemExit('Refusing to build from the bundled sample_map without --confirm-series-order-map. The mapping follows GEO series sample order and is an explicit assumption.')
    h5=Path(args.h5)
    source_sha=sha256_file(h5)
    freeze_path=Path('data/real/gmp_reference/source_freeze.json')
    source_verified=False
    if freeze_path.exists():
        try:
            f=json.loads(freeze_path.read_text())
            source_verified=(f.get('accession')=='GSE150344' and f.get('synthetic') is False and f.get('sha256')==source_sha and 'ncbi.nlm.nih.gov/geo' in str(f.get('url','')))
        except Exception:
            source_verified=False
    tenx=read_10x_h5(h5)
    sm=load_sample_map(args.sample_map)
    cell_meta=map_barcodes_to_samples(tenx.barcodes,sm)
    result=build_reference(tenx,cell_meta,args.output_dir,h5,args.min_features,args.max_pct_mito,args.n_hvg)
    report={
        'release_component':'CausaMyelo v1.0.0 stable GMP-state reference/transfer layer',
        'reference_accession':'GSE150344',
        'source_h5':str(h5),'source_h5_sha256':source_sha,'source_provenance_verified':source_verified,
        'sample_map':str(args.sample_map),'sample_map_confirmed':True,
        'model_path':str(result.model_path),'model_sha256':result.model_sha256,
        'metrics':result.metrics,'expanded_transfer':result.transfer_summary,
        'qc':result.qc_summary,'sample_counts':result.sample_counts,
        'reference_state_model_built_from_verified_real_data':source_verified,
        'longitudinal_model_built':False,'cycle1_model_freeze_triggered':False,
        'platform_validation_status':'NOT_VALIDATED',
        'truthfulness':'This is a real-data GMP-state reference/transfer model. GSE150344 is not longitudinal, has no donor replication suitable for a donor holdout, and cannot validate temporal/intervention/CAR-GMP predictions.'
    }
    out=Path('reports/v1.0/reference'); out.mkdir(parents=True,exist_ok=True)
    (out/'gse150344_reference_build.json').write_text(json.dumps(report,indent=2,sort_keys=True))
    # Component gate is intentionally narrower than platform validation.
    bal=result.metrics['fresh_cell_holdout_balanced_accuracy']
    gmp=result.transfer_summary['fraction_top1_GMP']
    gate={
        'component':'real_gmp_state_reference_transfer_layer',
        'reference_accession':'GSE150344',
        'real_source_frozen':source_verified,
        'fresh_holdout_balanced_accuracy':bal,
        'minimum_fresh_holdout_balanced_accuracy':0.70,
        'expanded_fraction_top1_GMP':gmp,
        'minimum_expanded_fraction_top1_GMP_consistency':0.50,
        'expanded_cells_excluded_from_fit':result.transfer_summary['expanded_cells_excluded_from_model_fit'],
        'donor_holdout_available':False,
        'component_gate_passed':bool(source_verified and bal>=0.70 and gmp>=0.50 and result.transfer_summary['expanded_cells_excluded_from_model_fit']),
        'platform_validation_status':'NOT_VALIDATED',
        'temporal_validation_status':'NOT_AVAILABLE_NO_LONGITUDINAL_DATA'
    }
    (out/'reference_component_gate.json').write_text(json.dumps(gate,indent=2,sort_keys=True))
    print(json.dumps(gate,indent=2))
if __name__=='__main__': main()
