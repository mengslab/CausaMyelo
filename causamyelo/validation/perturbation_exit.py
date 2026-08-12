from __future__ import annotations
from pathlib import Path
import json
import numpy as np
import pandas as pd
import joblib
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import r2_score, mean_absolute_error

from causamyelo.perturb import CausalPerturbationEngine, CausalPerturbationConfig, ExpressionMatchingBaseline, NearestInterventionBaseline, AdditiveComponentBaseline, SignedCausalGraph

STATE_COLS=["mpo_activity","ros","redox_balance","xbp1s","perk","chop","atf6","nrf2","ampk","mtor","mitochondrial_state","lipid_stress","resilience_index","expansion_fold","differentiation_score","lineage_fidelity"]
TARGETS=STATE_COLS.copy()
PRIMARY=["expansion_fold","differentiation_score","resilience_index"]

def _split_donors(donors,seed=41):
    a=np.array(sorted(donors)); rng=np.random.default_rng(seed); rng.shuffle(a); n=max(4,int(round(.25*len(a)))); return list(a[:-n]),list(a[-n:])

def _donor_latents(df,train_donors,n_components=4):
    base=df[(df.intervention_id=="CTRL")&(df.time_h<=12)].groupby("donor_id")[STATE_COLS].mean()
    scaler=StandardScaler().fit(base.loc[base.index.intersection(train_donors)])
    X=scaler.transform(base); pca=PCA(n_components=min(n_components,len(train_donors)-1,len(STATE_COLS)),random_state=41).fit(scaler.transform(base.loc[base.index.intersection(train_donors)]))
    Z=pca.transform(X); out=pd.DataFrame({"donor_id":base.index})
    for j in range(Z.shape[1]): out[f"donor_z{j}"]=Z[:,j]
    return out.reset_index(drop=True),{"scaler":scaler,"pca":pca}

def _pairs(df,donor_lat):
    rows=[]
    for (d,iv),g in df.groupby(["donor_id","intervention_id"],sort=False):
        g=g.sort_values("time_h").reset_index(drop=True)
        for i in range(len(g)-1):
            a=g.iloc[i]; b=g.iloc[i+1]; dt=float(b.time_h-a.time_h)
            if dt<=0: continue
            r=a.to_dict(); r["next_time_h"]=float(b.time_h); r["delta_t_h"]=dt
            r["sin12"]=float(np.sin(2*np.pi*a.time_h/12)); r["cos12"]=float(np.cos(2*np.pi*a.time_h/12)); r["sin24"]=float(np.sin(2*np.pi*a.time_h/24)); r["cos24"]=float(np.cos(2*np.pi*a.time_h/24))
            for t in TARGETS: r[f"next__{t}"]=float(b[t]); r[f"delta__{t}"]=float(b[t]-a[t])
            rows.append(r)
    return pd.DataFrame(rows).merge(donor_lat,on="donor_id",how="left",validate="many_to_one")

def _metric(y,p):
    return {"r2":float(r2_score(y,p)),"mae":float(mean_absolute_error(y,p)),"n":int(len(y))}

def _score_deltas(df,pred,targets=TARGETS):
    out={}
    for j,t in enumerate(targets): out[t]=_metric(df[f"delta__{t}"].to_numpy(float),pred[:,j])
    out["primary_mean_r2"]=float(np.mean([out[t]["r2"] for t in PRIMARY])); out["primary_mean_mae"]=float(np.mean([out[t]["mae"] for t in PRIMARY]))
    return out

def _per_intervention(df,pred,label):
    x=df[["donor_id","intervention_id","time_h","next_time_h"]+[f"delta__{t}" for t in TARGETS]].copy()
    for j,t in enumerate(TARGETS): x[f"pred_delta__{t}"]=pred[:,j]
    rows=[]
    for iv,g in x.groupby("intervention_id"):
        r={"model":label,"intervention_id":iv,"n":len(g)}
        for t in PRIMARY:
            truth=g[f"delta__{t}"].to_numpy(); pp=g[f"pred_delta__{t}"].to_numpy()
            r[f"r2__{t}"]=float(r2_score(truth,pp)); r[f"mae__{t}"]=float(mean_absolute_error(truth,pp))
        r["mean_primary_r2"]=float(np.mean([r[f"r2__{t}"] for t in PRIMARY])); rows.append(r)
    return pd.DataFrame(rows)

def _rollout(engine,test_pairs):
    rows=[]
    for (donor,iv),g in test_pairs.groupby(["donor_id","intervention_id"],sort=False):
        g=g.sort_values("time_h").reset_index(drop=True); current={c:float(g.iloc[0][c]) for c in STATE_COLS}
        for i,r in g.iterrows():
            row=r.copy()
            for c in STATE_COLS: row[c]=current[c]
            one=pd.DataFrame([row])
            d=engine.predict_delta(one)[0]
            out={"donor_id":donor,"intervention_id":iv,"time_h":float(r.time_h),"next_time_h":float(r.next_time_h)}
            for j,t in enumerate(TARGETS):
                truth=float(r[f"next__{t}"]); pred=float(current[t]+d[j]); out[f"true_next__{t}"]=truth; out[f"pred_next__{t}"]=pred
                current[t]=pred
            rows.append(out)
    return pd.DataFrame(rows)

def evaluate(data_dir:str|Path,report_path:str|Path,model_dir:str|Path,prediction_path:str|Path):
    data_dir=Path(data_dir); model_dir=Path(model_dir); model_dir.mkdir(parents=True,exist_ok=True)
    df=pd.read_csv(data_dir/"perturbation_trajectories.csv"); manifest=json.loads((data_dir/"manifest.json").read_text())
    held=set(manifest["heldout_interventions"]); train_donors,test_donors=_split_donors(df.donor_id.unique(),manifest["perturbation_seed"])
    donor_lat,donor_art=_donor_latents(df,train_donors); pairs=_pairs(df,donor_lat)
    train=pairs[pairs.donor_id.isin(train_donors)&(~pairs.intervention_id.isin(held))].reset_index(drop=True)
    test=pairs[pairs.donor_id.isin(test_donors)&(pairs.intervention_id.isin(held))].reset_index(drop=True)
    # A donor-only known-intervention diagnostic is also retained to ensure the engine still behaves on the v0.3 regime.
    donor_holdout=pairs[pairs.donor_id.isin(test_donors)&(~pairs.intervention_id.isin(held))].reset_index(drop=True)

    graph_cols=sorted([c for c in pairs.columns if c.startswith("graph__")])
    tx_cols=sorted([c for c in pairs.columns if c.startswith("tx__")])
    direct_cols=sorted([c for c in pairs.columns if c.startswith("direct__")])
    donor_cols=sorted([c for c in pairs.columns if c.startswith("donor_z")])
    engine=CausalPerturbationEngine(STATE_COLS,graph_cols,tx_cols,donor_cols,CausalPerturbationConfig(n_estimators=128,min_samples_leaf=2,random_state=41)).fit(train,TARGETS)
    causal_pred=engine.predict_delta(test); donor_pred=engine.predict_delta(donor_holdout)

    expr=ExpressionMatchingBaseline(STATE_COLS,TARGETS).fit(train); expr_pred=expr.predict_delta(test)
    nn=NearestInterventionBaseline(STATE_COLS,direct_cols,TARGETS).fit(train); nn_pred=nn.predict_delta(test)
    additive=AdditiveComponentBaseline(STATE_COLS,direct_cols,TARGETS).fit(train); add_pred=additive.predict_delta(test)

    metrics={"causal_engine":_score_deltas(test,causal_pred),"expression_matching":_score_deltas(test,expr_pred),"nearest_neighbor":_score_deltas(test,nn_pred),"additive_component":_score_deltas(test,add_pred),"heldout_donor_known_interventions":_score_deltas(donor_holdout,donor_pred)}
    per=pd.concat([_per_intervention(test,causal_pred,"causal_engine"),_per_intervention(test,expr_pred,"expression_matching"),_per_intervention(test,nn_pred,"nearest_neighbor"),_per_intervention(test,add_pred,"additive_component")],ignore_index=True)

    pred=test[["donor_id","intervention_id","time_h","next_time_h","delta_t_h"]].copy()
    for j,t in enumerate(TARGETS):
        pred[f"true_delta__{t}"]=test[f"delta__{t}"].to_numpy(); pred[f"causal_delta__{t}"]=causal_pred[:,j]; pred[f"expression_delta__{t}"]=expr_pred[:,j]; pred[f"nn_delta__{t}"]=nn_pred[:,j]; pred[f"additive_delta__{t}"]=add_pred[:,j]
    Path(prediction_path).parent.mkdir(parents=True,exist_ok=True); pred.to_csv(prediction_path,index=False); per.to_csv(Path(prediction_path).with_name("unseen_intervention_metrics_by_program.csv"),index=False)

    rollout=_rollout(engine,test); rollout.to_csv(Path(prediction_path).with_name("unseen_intervention_counterfactual_rollouts.csv"),index=False)
    rollout_metrics={t:_metric(rollout[f"true_next__{t}"],rollout[f"pred_next__{t}"]) for t in PRIMARY}

    graph=SignedCausalGraph.load(data_dir/"causal_graph.json"); comps=pd.read_csv(data_dir/"perturbation_components.csv")
    attr=[]
    for iv in manifest["heldout_interventions"]:
        g=comps[comps.intervention_id==iv]; direct={}
        for _,r in g.iterrows(): direct[r.target]=direct.get(r.target,0.0)+float(r.direction*r.dose)
        for rank,a in enumerate(graph.path_attribution(direct,top_k=10),1): attr.append({"intervention_id":iv,"rank":rank,**a})
    pd.DataFrame(attr).to_csv(Path(prediction_path).with_name("causal_graph_attributions.csv"),index=False)

    model_path=model_dir/"v040_causal_perturbation_engine.joblib"; engine.save(model_path)
    joblib.dump(expr,model_dir/"v040_expression_matching_baseline.joblib"); joblib.dump(nn,model_dir/"v040_nearest_neighbor_baseline.joblib"); joblib.dump(additive,model_dir/"v040_additive_baseline.joblib"); joblib.dump(donor_art,model_dir/"v040_donor_latent_encoder.joblib")

    c=metrics["causal_engine"]; e=metrics["expression_matching"]; n=metrics["nearest_neighbor"]
    thresholds={"minimum_primary_mean_r2":.45,"minimum_r2_gain_vs_expression":.12,"minimum_r2_gain_vs_nearest_neighbor":.08,"require_lower_mae":True,"minimum_counterfactual_rollout_r2":.35}
    gate={
      "unseen_intervention_accuracy":c["primary_mean_r2"]>=thresholds["minimum_primary_mean_r2"],
      "beats_expression_matching_r2":c["primary_mean_r2"]-e["primary_mean_r2"]>=thresholds["minimum_r2_gain_vs_expression"],
      "beats_nearest_neighbor_r2":c["primary_mean_r2"]-n["primary_mean_r2"]>=thresholds["minimum_r2_gain_vs_nearest_neighbor"],
      "beats_expression_matching_mae":c["primary_mean_mae"]<e["primary_mean_mae"],
      "beats_nearest_neighbor_mae":c["primary_mean_mae"]<n["primary_mean_mae"],
      "counterfactual_rollout":float(np.mean([rollout_metrics[t]["r2"] for t in PRIMARY]))>=thresholds["minimum_counterfactual_rollout_r2"],
    }
    unseen_single=[x for x in manifest["heldout_interventions"] if "U_SINGLE" in x]; unseen_combo=[x for x in manifest["heldout_interventions"] if "U_COMBO" in x]
    pcausal=per[per.model=="causal_engine"]
    gate["unseen_single_supported"]=bool((pcausal[pcausal.intervention_id.isin(unseen_single)].mean_primary_r2>.20).all())
    gate["unseen_combination_supported"]=bool((pcausal[pcausal.intervention_id.isin(unseen_combo)].mean_primary_r2>.20).all())
    leakage={"train_test_donor_overlap":sorted(set(train_donors)&set(test_donors)),"heldout_interventions_in_training":sorted(set(train.intervention_id)&held),"forward_only":bool((pairs.next_time_h>pairs.time_h).all()),"donor_id_used_as_feature":False,"heldout_flag_used_as_feature":False}
    leakage["passed"]=not leakage["train_test_donor_overlap"] and not leakage["heldout_interventions_in_training"] and leakage["forward_only"]
    report={
      "release":"0.4.0","dataset_id":manifest["dataset_id"],"synthetic_demo":True,
      "prediction_task":"Predict next-state and recursive trajectory responses for interventions withheld by program identity across held-out donors using CRISPRi/a, pharmacology, dose, timing, combination history and a signed causal-graph representation.",
      "split_provenance":{"seed":manifest["perturbation_seed"],"train_donors":train_donors,"test_donors":test_donors,"known_interventions":manifest["known_interventions"],"heldout_interventions":manifest["heldout_interventions"]},
      "feature_contract":{"state_columns":STATE_COLS,"causal_graph_feature_count":len(graph_cols),"history_feature_count":len(tx_cols),"direct_descriptor_count":len(direct_cols),"donor_latent_columns":donor_cols,"targets":TARGETS,"adapters":{"GEARS_style":"CausaMyelo signed-graph adapter; not the external GEARS model","TxPert_style":"CausaMyelo dose/history/composition adapter; not the external TxPert model"}},
      "metrics":metrics,"counterfactual_rollout_metrics":rollout_metrics,"thresholds":thresholds,"gate_checks":gate,"leakage_audit":leakage,
      "exit_criterion_passed":bool(all(gate.values()) and leakage["passed"]),
      "model_artifacts":{"causal_perturbation_engine":"models/artifacts/v040_causal_perturbation_engine.joblib","expression_matching":"models/artifacts/v040_expression_matching_baseline.joblib","nearest_neighbor":"models/artifacts/v040_nearest_neighbor_baseline.joblib","additive":"models/artifacts/v040_additive_baseline.joblib","donor_latent":"models/artifacts/v040_donor_latent_encoder.joblib"},
      "output_files":{"predictions":"reports/unseen_intervention_predictions.csv","per_program_metrics":"reports/unseen_intervention_metrics_by_program.csv","counterfactual_rollouts":"reports/unseen_intervention_counterfactual_rollouts.csv","causal_attributions":"reports/causal_graph_attributions.csv"},
      "interpretation":"Synthetic software-validation only. Causal edges, intervention effects and benchmark outcomes are simulated and do not establish biological causality, efficacy, or safety."
    }
    Path(report_path).write_text(json.dumps(report,indent=2)); return report
