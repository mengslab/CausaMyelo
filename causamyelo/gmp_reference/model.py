from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import json, hashlib
import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.decomposition import TruncatedSVD
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score, f1_score, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
import joblib

from .io import TenXMatrix, qc_metrics, map_barcodes_to_samples, sha256_file

FRESH_LABELS=('HSC','GMP','MEP','CMP','CLP')
EXPANDED_LABEL='SCF/2i expanded bone marrow cell'

@dataclass
class ReferenceBuildResult:
    model_path: Path
    model_sha256: str
    metrics: dict
    transfer_summary: dict
    qc_summary: dict
    selected_genes: list[str]
    sample_counts: dict


def _normalize_log1p(X: sparse.csr_matrix, target_sum: float=1e4) -> sparse.csr_matrix:
    X=X.astype(np.float64, copy=True).tocsr()
    totals=np.asarray(X.sum(axis=1)).ravel()
    scale=np.divide(target_sum, totals, out=np.zeros_like(totals,dtype=float), where=totals>0)
    X=sparse.diags(scale).dot(X).tocsr()
    X.data=np.log1p(X.data)
    return X


def _select_hvg(X: sparse.csr_matrix, genes: np.ndarray, n_top: int=1500) -> np.ndarray:
    mean=np.asarray(X.mean(axis=0)).ravel()
    sq=np.asarray(X.power(2).mean(axis=0)).ravel()
    var=np.maximum(sq-mean*mean, 0)
    expressed=np.asarray((X>0).sum(axis=0)).ravel() >= max(10, int(0.01*X.shape[0]))
    score=np.where(expressed, var, -np.inf)
    n=min(n_top, int(np.isfinite(score).sum()))
    if n < 50:
        raise ValueError('Too few informative genes after filtering')
    idx=np.argpartition(score, -n)[-n:]
    idx=idx[np.argsort(score[idx])[::-1]]
    return idx


def _softmax_entropy(proba: np.ndarray) -> np.ndarray:
    p=np.clip(proba,1e-12,1)
    return -(p*np.log(p)).sum(axis=1)


def build_reference(
    tenx: TenXMatrix,
    cell_meta: pd.DataFrame,
    output_dir: str | Path,
    source_h5: str | Path,
    min_features: int=200,
    max_pct_mito: float=20.0,
    n_hvg: int=1500,
    n_components: int=30,
    seed: int=41,
) -> ReferenceBuildResult:
    output_dir=Path(output_dir); output_dir.mkdir(parents=True,exist_ok=True)
    qc=qc_metrics(tenx)
    meta=cell_meta.merge(qc,on='barcode',how='left',validate='one_to_one')
    meta['qc_pass']=(meta.n_features>=min_features)&(meta.pct_mito<=max_pct_mito)&(meta.n_counts>0)
    kept=meta.index[meta.qc_pass].to_numpy()
    X=tenx.matrix[:,kept].T.tocsr()  # cells x genes
    m=meta.loc[kept].reset_index(drop=True)
    X=_normalize_log1p(X)

    fresh_mask=m.label.isin(FRESH_LABELS).to_numpy()
    expanded_mask=(m.label==EXPANDED_LABEL).to_numpy()
    if fresh_mask.sum()<100 or expanded_mask.sum()<20:
        raise ValueError('GSE150344 reference requires fresh HSPC and SCF/2i-expanded cells after QC')

    fresh_idx=np.flatnonzero(fresh_mask)
    y=m.loc[fresh_mask,'label'].astype(str).to_numpy()
    train_local,test_local=train_test_split(np.arange(len(fresh_idx)),test_size=0.20,random_state=seed,stratify=y)
    train_idx=fresh_idx[train_local]; test_idx=fresh_idx[test_local]
    y_train=m.loc[train_idx,'label'].astype(str).to_numpy(); y_test=m.loc[test_idx,'label'].astype(str).to_numpy()

    # HVGs are selected using fresh training cells only; the expanded group is never used to fit the classifier.
    hvg_idx=_select_hvg(X[train_idx],np.asarray(tenx.genes),n_hvg)
    genes=np.asarray(tenx.genes,dtype=str)[hvg_idx]
    Xh=X[:,hvg_idx]
    max_comp=max(2,min(n_components,Xh[train_idx].shape[1]-1,Xh[train_idx].shape[0]-1))
    svd=TruncatedSVD(n_components=max_comp,random_state=seed,n_iter=7)
    Z_train=svd.fit_transform(Xh[train_idx])
    scaler=StandardScaler().fit(Z_train)
    Zs_train=scaler.transform(Z_train)
    clf=LogisticRegression(max_iter=1000,class_weight='balanced',random_state=seed,C=2.0)
    clf.fit(Zs_train,y_train)

    Z_test=scaler.transform(svd.transform(Xh[test_idx]))
    pred=clf.predict(Z_test); proba=clf.predict_proba(Z_test)
    bal=float(balanced_accuracy_score(y_test,pred)); f1=float(f1_score(y_test,pred,average='macro'))
    labels=clf.classes_.astype(str)
    cm=confusion_matrix(y_test,pred,labels=labels)

    exp_idx=np.flatnonzero(expanded_mask)
    Z_exp=scaler.transform(svd.transform(Xh[exp_idx]))
    exp_pred=clf.predict(Z_exp); exp_proba=clf.predict_proba(Z_exp)
    gmp_col=int(np.where(labels=='GMP')[0][0])
    distribution=pd.Series(exp_pred).value_counts(normalize=True).reindex(labels,fill_value=0.0).to_dict()
    transfer_summary={
        'expanded_cells_n':int(len(exp_idx)),
        'top1_distribution':{str(k):float(v) for k,v in distribution.items()},
        'fraction_top1_GMP':float(np.mean(exp_pred=='GMP')),
        'mean_GMP_probability':float(exp_proba[:,gmp_col].mean()),
        'median_GMP_probability':float(np.median(exp_proba[:,gmp_col])),
        'mean_prediction_entropy':float(_softmax_entropy(exp_proba).mean()),
        'expanded_cells_excluded_from_model_fit':True,
    }

    # Latent centroids of fresh training populations, for auditable similarity scoring.
    centroids={}
    for lab in labels:
        z=Zs_train[y_train==lab]
        centroids[str(lab)]=z.mean(axis=0).tolist()

    artifact={
        'reference_accession':'GSE150344',
        'source_h5_sha256':sha256_file(source_h5),
        'source_h5_name':Path(source_h5).name,
        'selected_genes':genes.tolist(),
        'gene_indices':hvg_idx.tolist(),
        'normalization':{'method':'library_size_1e4_log1p','target_sum':1e4},
        'svd':svd,'scaler':scaler,'classifier':clf,
        'classes':labels.tolist(),'centroids':centroids,
        'fresh_labels':list(FRESH_LABELS),'expanded_label':EXPANDED_LABEL,
        'training_policy':'fresh HSC/GMP/MEP/CMP/CLP cells only; SCF/2i-expanded cells held out from fit and used only for transfer evaluation',
        'qc_policy':{'min_features':min_features,'max_pct_mito':max_pct_mito},
        'seed':seed,
    }
    model_path=output_dir/'gse150344_gmp_state_reference.joblib'
    joblib.dump(artifact,model_path)
    model_sha=sha256_file(model_path)

    metrics={
        'fresh_cell_holdout_balanced_accuracy':bal,
        'fresh_cell_holdout_macro_f1':f1,
        'n_fresh_train':int(len(train_idx)),
        'n_fresh_test':int(len(test_idx)),
        'labels':labels.tolist(),
        'confusion_matrix':cm.tolist(),
        'cell_level_holdout_only':True,
        'donor_holdout_available':False,
        'biological_validation_claim':False,
    }
    qc_summary={
        'n_cells_total':int(len(meta)),
        'n_cells_qc_pass':int(meta.qc_pass.sum()),
        'qc_pass_fraction':float(meta.qc_pass.mean()),
        'median_n_counts':float(meta.n_counts.median()),
        'median_n_features':float(meta.n_features.median()),
        'median_pct_mito':float(meta.pct_mito.median()),
    }
    sample_counts=m.label.value_counts().to_dict()

    # Compact auditable outputs; avoid bundling millions of cell-level probabilities.
    pd.DataFrame({'label':labels,'count_train':[int(np.sum(y_train==x)) for x in labels],
                  'count_test':[int(np.sum(y_test==x)) for x in labels]}).to_csv(output_dir/'fresh_reference_split_counts.csv',index=False)
    pd.DataFrame(cm,index=labels,columns=labels).to_csv(output_dir/'fresh_holdout_confusion_matrix.csv')
    pd.DataFrame({'label':labels,'expanded_top1_fraction':[distribution[x] for x in labels]}).to_csv(output_dir/'expanded_transfer_distribution.csv',index=False)
    pd.DataFrame({'gene':genes}).to_csv(output_dir/'selected_reference_genes.csv',index=False)
    (output_dir/'reference_metrics.json').write_text(json.dumps(metrics,indent=2,sort_keys=True))
    (output_dir/'expanded_transfer_summary.json').write_text(json.dumps(transfer_summary,indent=2,sort_keys=True))
    (output_dir/'qc_summary.json').write_text(json.dumps(qc_summary,indent=2,sort_keys=True))
    return ReferenceBuildResult(model_path,model_sha,metrics,transfer_summary,qc_summary,genes.tolist(),{str(k):int(v) for k,v in sample_counts.items()})
