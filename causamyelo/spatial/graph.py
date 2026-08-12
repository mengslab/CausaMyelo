from __future__ import annotations
import numpy as np
import pandas as pd
from sklearn.neighbors import NearestNeighbors


def build_knn_graph(cells: pd.DataFrame, k: int = 6) -> pd.DataFrame:
    """Build an undirected kNN cell-cell graph from x/y coordinates."""
    if len(cells) < 2:
        return pd.DataFrame(columns=["context_id","source_cell_id","target_cell_id","distance"])
    n_neighbors=min(k+1,len(cells))
    nbrs=NearestNeighbors(n_neighbors=n_neighbors,algorithm="auto").fit(cells[["x","y"]].to_numpy())
    dist,ind=nbrs.kneighbors(cells[["x","y"]].to_numpy())
    rows=[]; seen=set(); ids=cells.cell_id.astype(str).to_numpy(); ctx=str(cells.context_id.iloc[0])
    for i in range(len(cells)):
        for d,j in zip(dist[i,1:],ind[i,1:]):
            a,b=sorted((ids[i],ids[j])); key=(a,b)
            if key in seen: continue
            seen.add(key); rows.append((ctx,a,b,float(d)))
    return pd.DataFrame(rows,columns=["context_id","source_cell_id","target_cell_id","distance"])


def context_spatial_summary(cells: pd.DataFrame, edges: pd.DataFrame) -> dict[str,float]:
    """Summarize graph topology and microenvironment distributions without therapy outcomes."""
    c=cells.set_index("cell_id")
    n=max(len(cells),1)
    def frac(t): return float((cells.cell_type==t).mean())
    tumor_apc=0; tumor_vasc=0; tumor_stroma=0; apc_antigen=[]; chem_edges=[]
    for r in edges.itertuples(index=False):
        ta=c.loc[r.source_cell_id]; tb=c.loc[r.target_cell_id]; pair={ta.cell_type,tb.cell_type}
        if pair=={"tumor","host_apc"}: tumor_apc+=1; apc=ta if ta.cell_type=="host_apc" else tb; tum=tb if ta.cell_type=="host_apc" else ta; apc_antigen.append(float(tum.antigen))
        if pair=={"tumor","vascular"}: tumor_vasc+=1
        if pair=={"tumor","stromal"}: tumor_stroma+=1
        if "host_apc" in pair or "tumor" in pair: chem_edges.append(float((ta.chemokine+tb.chemokine)/2))
    e=max(len(edges),1)
    # Spatial heterogeneity/gradient features intentionally go beyond global means.
    x=cells.x.to_numpy(); y=cells.y.to_numpy(); antigen=cells.antigen.to_numpy(); oxygen=cells.oxygen.to_numpy(); lactate=cells.lactate.to_numpy()
    def axis_corr(v,coord):
        if np.std(v)<1e-9 or np.std(coord)<1e-9: return 0.0
        return float(abs(np.corrcoef(v,coord)[0,1]))
    return {
        "tumor_fraction":frac("tumor"),"apc_fraction":frac("host_apc"),"tcell_fraction":frac("t_cell"),"stromal_fraction":frac("stromal"),"vascular_fraction":frac("vascular"),
        "mean_antigen":float(cells.antigen.mean()),"mean_oxygen":float(cells.oxygen.mean()),"mean_lactate":float(cells.lactate.mean()),"mean_lipid":float(cells.lipid.mean()),"mean_chemokine":float(cells.chemokine.mean()),
        "antigen_heterogeneity":float(cells.antigen.std(ddof=0)),"oxygen_gradient_strength":max(axis_corr(oxygen,x),axis_corr(oxygen,y)),"lactate_gradient_strength":max(axis_corr(lactate,x),axis_corr(lactate,y)),
        "hypoxic_fraction":float((cells.oxygen<0.35).mean()),"high_lactate_fraction":float((cells.lactate>0.62).mean()),"lipid_hotspot_fraction":float((cells.lipid>0.62).mean()),
        "tumor_apc_contact":float(tumor_apc/e),"tumor_vascular_contact":float(tumor_vasc/e),"stromal_barrier_index":float(tumor_stroma/e),
        "antigen_apc_colocalization":float(np.mean(apc_antigen) if apc_antigen else 0.0),"chemokine_edge_alignment":float(np.mean(chem_edges) if chem_edges else 0.0),
        "edge_density_per_cell":float(len(edges)/n),"mean_edge_distance":float(edges.distance.mean() if len(edges) else 0.0),
    }
