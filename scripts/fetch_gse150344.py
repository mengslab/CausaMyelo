#!/usr/bin/env python3
from __future__ import annotations
from pathlib import Path
import argparse, json, urllib.request, hashlib, time

URL='https://www.ncbi.nlm.nih.gov/geo/download/?acc=GSE150344&file=GSE150344_filtered_gene_bc_matrices_h5.h5&format=file'
MIN_BYTES=100_000_000

def sha256(path:Path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()

def main():
    ap=argparse.ArgumentParser(description='Fetch the real GSE150344 processed 10x H5 from NCBI GEO.')
    ap.add_argument('--output',default='data/real/gmp_reference/GSE150344_filtered_gene_bc_matrices_h5.h5')
    ap.add_argument('--force',action='store_true')
    args=ap.parse_args(); out=Path(args.output); out.parent.mkdir(parents=True,exist_ok=True)
    if out.exists() and not args.force:
        print(f'[CausaMyelo] Reference file already exists: {out}')
    else:
        tmp=out.with_suffix(out.suffix+'.part')
        if tmp.exists(): tmp.unlink()
        print(f'[CausaMyelo] Downloading GSE150344 processed H5 (~283 MB) from NCBI GEO...')
        req=urllib.request.Request(URL,headers={'User-Agent':'CausaMyelo/1.0 stable-reference'})
        with urllib.request.urlopen(req,timeout=120) as r, tmp.open('wb') as w:
            while True:
                b=r.read(1024*1024)
                if not b: break
                w.write(b)
        if tmp.stat().st_size < MIN_BYTES:
            raise RuntimeError(f'Downloaded file is unexpectedly small: {tmp.stat().st_size} bytes')
        # HDF5 files begin with the standard 8-byte signature.
        with tmp.open('rb') as f:
            if f.read(8) != b'\x89HDF\r\n\x1a\n':
                raise RuntimeError('Downloaded file does not have an HDF5 signature')
        tmp.replace(out)
    rec={
        'accession':'GSE150344','url':URL,'local_path':str(out),
        'bytes':out.stat().st_size,'sha256':sha256(out),
        'downloaded_at_unix':int(time.time()),'synthetic':False,
        'role':'real GMP-state reference; not longitudinal',
    }
    Path('data/real/gmp_reference/source_freeze.json').write_text(json.dumps(rec,indent=2,sort_keys=True))
    print(json.dumps(rec,indent=2))
if __name__=='__main__': main()
