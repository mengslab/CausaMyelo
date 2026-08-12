from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import re
import hashlib
import numpy as np
import pandas as pd
import h5py
from scipy import sparse

@dataclass
class TenXMatrix:
    matrix: sparse.csc_matrix  # genes x cells
    genes: np.ndarray
    gene_ids: np.ndarray
    barcodes: np.ndarray
    genome: str | None = None


def sha256_file(path: str | Path, chunk_size: int = 1024 * 1024) -> str:
    path = Path(path)
    h = hashlib.sha256()
    with path.open('rb') as f:
        while True:
            b = f.read(chunk_size)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def _decode(arr) -> np.ndarray:
    out=[]
    for x in np.asarray(arr):
        if isinstance(x, (bytes, np.bytes_)):
            out.append(x.decode('utf-8'))
        else:
            out.append(str(x))
    return np.asarray(out, dtype=object)


def read_10x_h5(path: str | Path) -> TenXMatrix:
    """Read Cell Ranger 10x feature-barcode HDF5 in v2 or v3 layout.

    Returns a sparse CSC matrix in gene x cell orientation.
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(path)
    with h5py.File(path, 'r') as h:
        if 'matrix' in h:  # Cell Ranger v3+
            g = h['matrix']
            data = g['data'][()]
            indices = g['indices'][()]
            indptr = g['indptr'][()]
            shape = tuple(int(x) for x in g['shape'][()])
            mat = sparse.csc_matrix((data, indices, indptr), shape=shape)
            feats = g['features']
            genes = _decode(feats['name'][()] if 'name' in feats else feats['id'][()])
            gene_ids = _decode(feats['id'][()] if 'id' in feats else genes)
            barcodes = _decode(g['barcodes'][()])
            genome = None
            if 'genome' in feats:
                gs = _decode(feats['genome'][()])
                genome = str(gs[0]) if len(gs) else None
            return TenXMatrix(mat, genes, gene_ids, barcodes, genome)

        # Cell Ranger v2: one genome group at top level
        candidates=[]
        for key in h.keys():
            obj=h[key]
            if isinstance(obj, h5py.Group) and {'data','indices','indptr','shape','barcodes'}.issubset(set(obj.keys())):
                candidates.append(key)
        if not candidates:
            raise ValueError(f'Unsupported 10x H5 layout: {path}')
        # Prefer mm10 for GSE150344; otherwise first genome group deterministically.
        key = 'mm10' if 'mm10' in candidates else sorted(candidates)[0]
        g=h[key]
        data=g['data'][()]; indices=g['indices'][()]; indptr=g['indptr'][()]
        shape=tuple(int(x) for x in g['shape'][()])
        mat=sparse.csc_matrix((data,indices,indptr),shape=shape)
        if 'gene_names' in g:
            genes=_decode(g['gene_names'][()])
        elif 'genes' in g:
            genes=_decode(g['genes'][()])
        else:
            raise ValueError('10x v2 H5 lacks gene_names/genes')
        gene_ids=_decode(g['genes'][()] if 'genes' in g else genes)
        barcodes=_decode(g['barcodes'][()])
        return TenXMatrix(mat, genes, gene_ids, barcodes, key)


def barcode_gem_group(barcode: str) -> int | None:
    m=re.search(r'-(\d+)$', str(barcode))
    return int(m.group(1)) if m else None


def barcode_group_series(barcodes: np.ndarray) -> pd.Series:
    return pd.Series([barcode_gem_group(x) for x in barcodes], name='gem_group', dtype='Int64')


def load_sample_map(path: str | Path) -> pd.DataFrame:
    df=pd.read_csv(path)
    req={'gem_group','gsm','label','role'}
    missing=req-set(df.columns)
    if missing:
        raise ValueError(f'sample map missing columns: {sorted(missing)}')
    if df.gem_group.duplicated().any():
        raise ValueError('sample map gem_group values must be unique')
    return df


def map_barcodes_to_samples(barcodes: np.ndarray, sample_map: pd.DataFrame) -> pd.DataFrame:
    mapper=sample_map.set_index('gem_group').to_dict('index')
    rows=[]
    for bc in barcodes:
        gg=barcode_gem_group(str(bc))
        meta=mapper.get(gg, {})
        rows.append({
            'barcode':str(bc), 'gem_group':gg,
            'gsm':meta.get('gsm'), 'label':meta.get('label'), 'role':meta.get('role'),
        })
    out=pd.DataFrame(rows)
    unknown=out['label'].isna().sum()
    if unknown:
        raise ValueError(f'{unknown} barcodes could not be mapped to a GEO sample; verify sample_map.csv')
    return out


def qc_metrics(tenx: TenXMatrix) -> pd.DataFrame:
    X=tenx.matrix.tocsr().T.tocsr()  # cells x genes
    counts=np.asarray(X.sum(axis=1)).ravel()
    detected=np.diff(X.indptr)
    genes=np.asarray(tenx.genes, dtype=str)
    mito=np.char.startswith(np.char.upper(genes.astype(str)), 'MT-')
    if mito.any():
        mito_counts=np.asarray(X[:,mito].sum(axis=1)).ravel()
        pct=np.divide(mito_counts, counts, out=np.zeros_like(mito_counts,dtype=float), where=counts>0)*100
    else:
        pct=np.zeros(X.shape[0],dtype=float)
    return pd.DataFrame({'barcode':tenx.barcodes.astype(str),'n_counts':counts,'n_features':detected,'pct_mito':pct})
