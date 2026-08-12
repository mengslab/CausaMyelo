from __future__ import annotations
from pathlib import Path
import json, hashlib
import numpy as np
import pandas as pd
from causamyelo.spatial.graph import build_knn_graph, context_spatial_summary
from causamyelo.spatial.migration import treatment_spatial_features
from causamyelo.spatial.oracle import SyntheticSpatialTumorOracle


def load_therapies(frozen_path:str|Path):
    raw=json.loads(Path(frozen_path).read_text()); out={}
    for item in raw["selected_whole_cell_candidates"]:
        d=item["design"]; p=item["predicted"]; q=item["quality"]
        out[d["therapy_id"]]={"therapy_id":d["therapy_id"],"parent_car_fc_id":d["parent_car_fc_id"],"metabolic_program_id":d["metabolic_program_id"],**{k:float(v) for k,v in p.items()},"aggregate_property_score":float(q["aggregate_property_score"]),"aggregate_manufacturability":float(q["aggregate_manufacturability"])}
    return out


def _cell_types(rng,n,ctx):
    props=np.array([ctx["tumor_prop"],ctx["apc_prop"],ctx["tcell_prop"],ctx["stromal_prop"],ctx["vascular_prop"]],float); props=props/props.sum()
    return rng.choice(["tumor","host_apc","t_cell","stromal","vascular"],size=n,p=props)


def generate_context(context_id:str,seed:int,n_cells:int=150):
    rng=np.random.default_rng(seed)
    # Context-level composition and geometric programs are independent latent variables.
    tumor_prop=float(rng.uniform(.38,.58)); apc_prop=float(rng.uniform(.08,.18)); tcell_prop=float(rng.uniform(.06,.16)); stromal_prop=float(rng.uniform(.12,.26)); vascular_prop=float(rng.uniform(.05,.12))
    ctx={"context_id":context_id,"tumor_prop":tumor_prop,"apc_prop":apc_prop,"tcell_prop":tcell_prop,"stromal_prop":stromal_prop,"vascular_prop":vascular_prop,"antigen_axis":float(rng.uniform(0,2*np.pi)),"oxygen_axis":float(rng.uniform(0,2*np.pi)),"chem_axis":float(rng.uniform(0,2*np.pi)),"heterogeneity_latent":float(rng.uniform(.35,.9)),"barrier_latent":float(rng.uniform(.25,.85)),"hypoxia_latent":float(rng.uniform(.20,.78))}
    # Spatial positions include a tumor core and a stromal shell, creating topology beyond composition.
    types=_cell_types(rng,n_cells,ctx); x=np.empty(n_cells); y=np.empty(n_cells)
    center=np.array([rng.uniform(.38,.62),rng.uniform(.38,.62)])
    for i,t in enumerate(types):
        if t=="tumor":
            pt=center+rng.normal(0,.17,2)
        elif t=="stromal":
            ang=rng.uniform(0,2*np.pi); rad=rng.normal(.30,.055); pt=center+rad*np.array([np.cos(ang),np.sin(ang)])+rng.normal(0,.025,2)
        elif t=="vascular":
            # Vascular cells lie near a random diagonal corridor.
            s=rng.uniform(0,1); pt=np.array([s,np.clip(.20+.62*s+rng.normal(0,.045),0,1)])
        else:
            pt=rng.uniform(0,1,2)
        x[i],y[i]=np.clip(pt,0,1)
    # Gradient fields. Their means vary little, but spatial orientation/topology varies strongly.
    ax=ctx["antigen_axis"]; ox=ctx["oxygen_axis"]; cx=ctx["chem_axis"]
    antigen_base=.48+.14*np.sin(2*np.pi*(x*np.cos(ax)+y*np.sin(ax)))
    oxygen=.52+.24*np.cos(2*np.pi*(x*np.cos(ox)+y*np.sin(ox)))-.20*ctx["hypoxia_latent"]
    chem=.45+.20*np.sin(2*np.pi*(x*np.cos(cx)+y*np.sin(cx)))
    tumor_mask=(types=="tumor").astype(float); apc_mask=(types=="host_apc").astype(float); stromal_mask=(types=="stromal").astype(float)
    antigen=np.clip(antigen_base+.24*tumor_mask*ctx["heterogeneity_latent"]+rng.normal(0,.035,n_cells),0,1)
    oxygen=np.clip(oxygen+.17*(types=="vascular")-.13*tumor_mask+rng.normal(0,.025,n_cells),0,1)
    lactate=np.clip(.38+.36*tumor_mask+.23*(1-oxygen)+rng.normal(0,.03,n_cells),0,1)
    lipid=np.clip(.36+.24*stromal_mask+.12*tumor_mask+.10*np.sin(2*np.pi*y)+rng.normal(0,.03,n_cells),0,1)
    chem=np.clip(chem+.18*apc_mask+.10*tumor_mask+rng.normal(0,.03,n_cells),0,1)
    cells=pd.DataFrame({"context_id":context_id,"cell_id":[f"{context_id}-C{i:04d}" for i in range(n_cells)],"cell_type":types,"x":x,"y":y,"antigen":antigen,"oxygen":oxygen,"lactate":lactate,"lipid":lipid,"chemokine":chem})
    edges=build_knn_graph(cells,k=6); summary=context_spatial_summary(cells,edges); summary["context_id"]=context_id
    # Add latent-derived terms only through observable spatial summaries; latent variables themselves are not model features.
    return cells,edges,summary


def generate_spatial_benchmark(outdir:str|Path, therapy_frozen:str|Path, seed:int=251, n_contexts:int=28, n_cells:int=150):
    outdir=Path(outdir); outdir.mkdir(parents=True,exist_ok=True)
    therapies=load_therapies(therapy_frozen); tids=list(therapies)
    rng=np.random.default_rng(seed); ids=[f"TCTX-{i:02d}" for i in range(n_contexts)]; rng.shuffle(ids)
    retrospective=ids[:18]; prospective=ids[18:24]; closed_pool=ids[24:]
    all_cells=[]; all_edges=[]; summaries=[]
    for i,cid in enumerate(ids):
        cells,edges,summary=generate_context(cid,seed+1000+i*37,n_cells=n_cells); all_cells.append(cells); all_edges.append(edges); summaries.append(summary)
    cells=pd.concat(all_cells,ignore_index=True); edges=pd.concat(all_edges,ignore_index=True); contexts=pd.DataFrame(summaries)
    cohort={**{x:"retrospective" for x in retrospective},**{x:"prospective_validation" for x in prospective},**{x:"closed_loop_pool" for x in closed_pool}}; contexts["cohort"]=contexts.context_id.map(cohort)
    cells.to_csv(outdir/"spatial_cells.csv",index=False); edges.to_csv(outdir/"cell_cell_graph_edges.csv",index=False); cells[["context_id","cell_id","x","y","antigen","oxygen","lactate","lipid","chemokine"]].to_csv(outdir/"microenvironment_gradients.csv",index=False); contexts.to_csv(outdir/"spatial_context_features.csv",index=False); contexts.to_csv(outdir/"tumor_contexts.csv",index=False)
    # Build treatment-conditioned feature table for all contexts, but reveal outcomes only according to split protocol.
    feature_rows=[]
    for cid in ids:
        ctx=contexts[contexts.context_id==cid].iloc[0].to_dict()
        for tid,t in therapies.items():
            derived=treatment_spatial_features(t,ctx); feature_rows.append({"experiment_id":f"EXP-{cid}-{tid}","context_id":cid,"therapy_id":tid,**t,**ctx,**derived})
    features=pd.DataFrame(feature_rows); features.to_csv(outdir/"spatial_experiment_features.csv",index=False)
    # Retrospective outcomes are available for model fitting. Prospective and closed-loop outcomes remain hidden until later phases.
    oracle=SyntheticSpatialTumorOracle(); rows=[]
    for r in features[features.context_id.isin(retrospective)].to_dict(orient="records"):
        o=oracle.evaluate(r,r,r); rows.append({"experiment_id":r["experiment_id"],"context_id":r["context_id"],"therapy_id":r["therapy_id"],**o})
    pd.DataFrame(rows).to_csv(outdir/"retrospective_spatial_outcomes.csv",index=False)
    manifest={"release":"0.9.0","parent_release":"0.8.0","dataset_id":"causamyelo_demo_v0.9.0","synthetic_demo":True,"retrospective_contexts":retrospective,"prospective_validation_contexts":prospective,"closed_loop_pool_contexts":closed_pool,"therapy_ids":tids,"n_cells_per_context":n_cells,"cell_cell_graph":"kNN_k6","prospective_outcomes_hidden_until_model_freeze":True,"closed_loop_outcomes_hidden_until_experiment_freeze":True,"truth_boundary":"All tumor contexts, gradients, cell-cell graphs, migration/APC interactions, therapeutic outcomes, active-learning results and LIMS/ELN records are deterministic synthetic software-validation artifacts. No biological efficacy, safety, spatial mechanism, laboratory integration, or clinical claim is made."}
    (outdir/"manifest_v090.json").write_text(json.dumps(manifest,indent=2)); return manifest,therapies
