from __future__ import annotations
from pathlib import Path
import json
import numpy as np
import pandas as pd
from scipy import sparse
import joblib
from .io import read_10x_h5


def _normalize_log1p(X: sparse.csr_matrix, target_sum: float=1e4) -> sparse.csr_matrix:
    X=X.astype(np.float64,copy=True).tocsr()
    totals=np.asarray(X.sum(axis=1)).ravel()
    scale=np.divide(target_sum,totals,out=np.zeros_like(totals,dtype=float),where=totals>0)
    X=sparse.diags(scale).dot(X).tocsr(); X.data=np.log1p(X.data)
    return X


def _align_query(tenx, selected_genes:list[str]) -> tuple[sparse.csr_matrix,int]:
    gene_to_idx={str(g):i for i,g in enumerate(tenx.genes)}
    qidx=[]; midx=[]
    for j,g in enumerate(selected_genes):
        i=gene_to_idx.get(str(g))
        if i is not None:
            qidx.append(i); midx.append(j)
    if not qidx:
        raise ValueError('No reference genes overlap query matrix')
    Xq=tenx.matrix[qidx,:].T.tocsr()
    # Place query genes into the complete model feature order.
    X=sparse.csr_matrix((Xq.shape[0],len(selected_genes)),dtype=Xq.dtype)
    X=X.tolil(); X[:,midx]=Xq; X=X.tocsr()
    return X,len(qidx)


def transfer_query_h5(model_path:str|Path, query_h5:str|Path, output_dir:str|Path, min_gene_overlap:float=0.65)->dict:
    art=joblib.load(model_path)
    tenx=read_10x_h5(query_h5)
    selected=art['selected_genes']
    # Normalize using the complete query library, matching the reference preprocessing, then align selected genes.
    Xall=_normalize_log1p(tenx.matrix.T.tocsr(),art['normalization']['target_sum'])
    gene_to_idx={str(g):i for i,g in enumerate(tenx.genes)}
    qidx=[]; midx=[]
    for j,g in enumerate(selected):
        i=gene_to_idx.get(str(g))
        if i is not None:
            qidx.append(i); midx.append(j)
    overlap=len(qidx); frac=overlap/len(selected)
    if frac<min_gene_overlap:
        raise ValueError(f'Reference gene overlap {frac:.3f} is below required {min_gene_overlap:.3f}')
    X=sparse.csr_matrix((Xall.shape[0],len(selected)),dtype=Xall.dtype).tolil()
    X[:,midx]=Xall[:,qidx]
    X=X.tocsr()
    Z=art['scaler'].transform(art['svd'].transform(X))
    clf=art['classifier']; labels=clf.classes_.astype(str)
    proba=clf.predict_proba(Z); pred=labels[np.argmax(proba,axis=1)]
    df=pd.DataFrame({'barcode':tenx.barcodes.astype(str),'predicted_state':pred,'max_probability':proba.max(axis=1)})
    for j,lab in enumerate(labels): df[f'p_{lab}']=proba[:,j]
    out=Path(output_dir); out.mkdir(parents=True,exist_ok=True)
    df.to_csv(out/'cell_state_transfer.csv',index=False)
    dist=df.predicted_state.value_counts(normalize=True).reindex(labels,fill_value=0).to_dict()
    summary={
        'reference_accession':art['reference_accession'],
        'query_file':Path(query_h5).name,
        'n_query_cells':int(len(df)),
        'reference_genes_total':int(len(selected)),
        'reference_genes_overlapping':int(overlap),
        'reference_gene_overlap_fraction':float(frac),
        'predicted_state_distribution':{str(k):float(v) for k,v in dist.items()},
        'mean_max_probability':float(df.max_probability.mean()),
        'transfer_is_state_annotation_not_temporal_prediction':True,
    }
    (out/'transfer_summary.json').write_text(json.dumps(summary,indent=2,sort_keys=True))
    return summary
