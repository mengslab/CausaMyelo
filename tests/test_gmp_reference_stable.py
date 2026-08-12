from pathlib import Path
import json
import numpy as np
import pandas as pd
import h5py
from scipy import sparse

from causamyelo.gmp_reference.io import read_10x_h5, barcode_gem_group, load_sample_map, map_barcodes_to_samples
from causamyelo.gmp_reference.model import build_reference
from causamyelo.gmp_reference.transfer import transfer_query_h5

LABELS=['HSC','GMP','MEP','CMP','CLP','SCF/2i expanded bone marrow cell']


def _write_v3(path:Path, seed=1, cells_per_group=60, genes_n=120):
    rng=np.random.default_rng(seed)
    genes=np.array([f'Gene{i}' for i in range(genes_n)],dtype=object)
    # add marker-like gene names for realism/QC
    genes[:12]=['Kit','Mpo','Elane','Cebpa','Gata1','Klf1','Il7r','Rag1','Hlf','Meis1','Irf8','Cebpb']
    mats=[]; barcodes=[]
    # class-specific blocks, with group 6 deliberately GMP-like (group 2)
    centers={1:10,2:30,3:50,4:70,5:90,6:30}
    for gg in range(1,7):
        X=rng.poisson(0.15,size=(genes_n,cells_per_group)).astype(np.int32)
        c=centers[gg]
        X[c:c+12,:]+=rng.poisson(4.0,size=(12,cells_per_group)).astype(np.int32)
        # shared HSPC signal keeps cells non-empty
        X[0:5,:]+=rng.poisson(1.0,size=(5,cells_per_group)).astype(np.int32)
        mats.append(sparse.csc_matrix(X))
        barcodes.extend([f'BC{gg:01d}{i:04d}-{gg}' for i in range(cells_per_group)])
    mat=sparse.hstack(mats,format='csc')
    with h5py.File(path,'w') as h:
        g=h.create_group('matrix')
        g.create_dataset('data',data=mat.data)
        g.create_dataset('indices',data=mat.indices)
        g.create_dataset('indptr',data=mat.indptr)
        g.create_dataset('shape',data=np.array(mat.shape,dtype=np.int64))
        g.create_dataset('barcodes',data=np.array(barcodes,dtype='S'))
        f=g.create_group('features')
        f.create_dataset('name',data=np.array(genes,dtype='S'))
        f.create_dataset('id',data=np.array([f'ENSMUSG{i:011d}' for i in range(genes_n)],dtype='S'))
        f.create_dataset('genome',data=np.array(['mm10']*genes_n,dtype='S'))
    return path


def _sample_map(path:Path):
    pd.DataFrame({
        'gem_group':range(1,7),
        'gsm':[f'GSM{i}' for i in range(1,7)],
        'label':LABELS,
        'role':['fresh_reference']*5+['transfer_query'],
        'mapping_basis':['test']*6,
    }).to_csv(path,index=False)
    return path


def test_barcode_group_parser():
    assert barcode_gem_group('AAAC-1')==1
    assert barcode_gem_group('AAAC-12')==12
    assert barcode_gem_group('AAAC') is None


def test_read_10x_v3_and_map(tmp_path):
    h5=_write_v3(tmp_path/'x.h5',cells_per_group=10)
    t=read_10x_h5(h5)
    assert t.matrix.shape==(120,60)
    sm=load_sample_map(_sample_map(tmp_path/'map.csv'))
    meta=map_barcodes_to_samples(t.barcodes,sm)
    assert set(meta.label)==set(LABELS)
    assert meta.groupby('label').size().min()==10


def test_real_reference_training_policy_and_transfer(tmp_path):
    h5=_write_v3(tmp_path/'x.h5',cells_per_group=70)
    t=read_10x_h5(h5)
    sm=load_sample_map(_sample_map(tmp_path/'map.csv'))
    meta=map_barcodes_to_samples(t.barcodes,sm)
    res=build_reference(t,meta,tmp_path/'model',h5,min_features=5,max_pct_mito=100,n_hvg=80,n_components=12,seed=7)
    assert res.metrics['fresh_cell_holdout_balanced_accuracy']>0.90
    assert res.transfer_summary['fraction_top1_GMP']>0.80
    assert res.transfer_summary['expanded_cells_excluded_from_model_fit'] is True
    assert res.metrics['donor_holdout_available'] is False


def test_query_transfer_works(tmp_path):
    refh5=_write_v3(tmp_path/'ref.h5',cells_per_group=70)
    t=read_10x_h5(refh5)
    sm=load_sample_map(_sample_map(tmp_path/'map.csv'))
    meta=map_barcodes_to_samples(t.barcodes,sm)
    res=build_reference(t,meta,tmp_path/'model',refh5,min_features=5,max_pct_mito=100,n_hvg=80,n_components=12,seed=7)
    qh5=_write_v3(tmp_path/'query.h5',seed=3,cells_per_group=8)
    summary=transfer_query_h5(res.model_path,qh5,tmp_path/'transfer',min_gene_overlap=0.9)
    assert summary['n_query_cells']==48
    assert summary['reference_gene_overlap_fraction']>=0.9
    assert summary['transfer_is_state_annotation_not_temporal_prediction'] is True


def test_gse150344_metadata_truth_boundary():
    root=Path(__file__).resolve().parents[1]
    d=json.loads((root/'data/real/gmp_reference/GSE150344.metadata.json').read_text())
    assert d['accession']=='GSE150344'
    assert d['not_longitudinal'] is True
    assert d['not_prospective_causamyelo_validation'] is True


def test_default_sample_map_expanded_is_transfer_only():
    root=Path(__file__).resolve().parents[1]
    sm=pd.read_csv(root/'data/real/gmp_reference/sample_map.csv')
    assert (sm[sm.label=='SCF/2i expanded bone marrow cell'].role=='transfer_query').all()
    assert set(sm[sm.role=='fresh_reference'].label)=={'HSC','GMP','MEP','CMP','CLP'}

def test_reference_release_has_no_longitudinal_freeze_by_default():
    root=Path(__file__).resolve().parents[1]
    # The release contains no real longitudinal matrix and the reference module never creates one.
    assert not (root/'data/real/cycle1/input/gmp_longitudinal.csv').exists()

def test_therapeutic_candidate_exposes_gmp_reference():
    from causamyelo.schemas.candidate import TherapeuticCandidate
    c=TherapeuticCandidate(candidate_id='T-REF')
    assert c.gmp_reference.accession=='GSE150344'
    assert c.gmp_reference.longitudinal is False
    assert c.gmp_reference.state_transfer_only is True
