#!/usr/bin/env python3
"""Optional network helper. Not invoked by sh run.sh.

Fetches public reference files only. GSE150344 is a real single-cell GMP-state
reference, NOT a longitudinal Cycle-1 measurement matrix and never auto-satisfies
the temporal/prospective validation gate.
"""
from pathlib import Path
import argparse, hashlib, urllib.request, json, sys
ROOT=Path(__file__).resolve().parents[1]
out=ROOT/'data/real/cycle1/public_reference'; out.mkdir(parents=True,exist_ok=True)

def digest(path,algo='sha256'):
    h=hashlib.new(algo)
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1<<20),b''): h.update(chunk)
    return h.hexdigest()

def fetch(name,url,expected_md5=None):
    p=out/name
    try:
        urllib.request.urlretrieve(url,p)
        if expected_md5:
            got=digest(p,'md5')
            if got!=expected_md5:
                p.unlink(missing_ok=True); raise RuntimeError(f'MD5 mismatch for {name}: {got}')
        sha=digest(p)
        print(f'OK {name} sha256={sha}')
        return p,sha
    except Exception as e:
        print(f'FAILED {name}: {e}',file=sys.stderr); return None,None

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--geo-state',action='store_true',help='also fetch the processed GSE150344 10x H5 (~283 MB)')
    ap.add_argument('--zenodo',action='store_true',help='fetch Zenodo Table S1 and paper PDF')
    args=ap.parse_args()
    if not args.geo_state and not args.zenodo:
        args.zenodo=True
    if args.zenodo:
        files=[
         ('Table S1.xlsx','https://zenodo.org/records/18414128/files/Table%20S1.xlsx?download=1','dbb43a56fabdafccacbc72349755340d'),
         ('Yue et al 2026.pdf','https://zenodo.org/records/18414128/files/Yue%20et%20al%202026.pdf?download=1','ab0b503121e84a38ebf88ffc95ee0201')]
        for rec in files: fetch(*rec)
    if args.geo_state:
        name='GSE150344_filtered_gene_bc_matrices_h5.h5'
        url='https://www.ncbi.nlm.nih.gov/geo/download/?acc=GSE150344&file=GSE150344_filtered_gene_bc_matrices_h5.h5&format=file'
        p,sha=fetch(name,url)
        if p:
            asset={
              'asset_id':'PUB-GSE150344-GMP-STATE','accession':'GSE150344','local_path':str(p.relative_to(ROOT)),
              'sha256':sha,'status':'available','synthetic':False,
              'role':'real single-cell GMP-state reference; not longitudinal and not prospective CausaMyelo validation'
            }
            (out/'GSE150344.local_asset.json').write_text(json.dumps(asset,indent=2))
            print('Wrote GSE150344.local_asset.json. This does not advance the longitudinal Cycle-1 state machine.')

if __name__=='__main__': main()
