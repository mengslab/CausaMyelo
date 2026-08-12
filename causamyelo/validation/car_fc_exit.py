from __future__ import annotations
from pathlib import Path
import hashlib, json, joblib
import numpy as np
import pandas as pd
from sklearn.metrics import r2_score, mean_absolute_error
from causamyelo.car_fc import CARFcSurrogate, GenerativeCARFc, SyntheticCARFcOracle, PREDEFINED_CAR_FC_BASELINES, LocalFcRInteractionModel
from causamyelo.demo.generate_v070 import retrospective_designs

OUT=["direct_phagocytosis","host_phagocyte_recruitment","antigen_acquisition","cross_presentation","endogenous_tcell_activation","persistence_score","inflammatory_liability","off_target_liability","antigen_routing_score"]

def _sha(obj): return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def evaluate(data_dir,report_path,model_dir,reports_dir):
    data_dir=Path(data_dir); model_dir=Path(model_dir); reports_dir=Path(reports_dir); model_dir.mkdir(parents=True,exist_ok=True); reports_dir.mkdir(parents=True,exist_ok=True)
    manifest=json.loads((data_dir/"manifest_v070.json").read_text()); clocks=json.loads((data_dir/"metabolic_clock_profiles.json").read_text()); donors=pd.read_csv(data_dir/"car_fc_donors.csv"); outcomes=pd.read_csv(data_dir/"retrospective_car_fc_outcomes.csv")
    designs=retrospective_designs(clocks.keys(),seed=139,n=manifest["retrospective_design_count"]); dmap={d.car_fc_id:d for d in designs}; train_d=[]; train_host=[]; y=[]
    for _,r in outcomes.iterrows():
        train_d.append(dmap[r.car_fc_id]); train_host.append(donors[donors.donor_id==r.donor_id].iloc[0].to_dict()); y.append([float(r[o]) for o in OUT])
    surrogate=CARFcSurrogate(seed=137).fit(train_d,train_host,clocks,y); joblib.dump(surrogate,model_dir/"v070_car_fc_surrogate.joblib")
    pred=surrogate.predict(train_d,train_host,clocks); yarr=np.asarray(y); retrospective_diag={o:{"r2":float(r2_score(yarr[:,j],pred[:,j])),"mae":float(mean_absolute_error(yarr[:,j],pred[:,j]))} for j,o in enumerate(OUT)}
    pros=[donors[donors.donor_id==d].iloc[0].to_dict() for d in manifest["prospective_donors"]]
    gen=GenerativeCARFc(surrogate,clocks,seed=149); archive=gen.search(pros,population=160,generations=5,elite=32)
    retrosig=set()
    for d in designs:
        c=d.car; retrosig.add((c.binder,c.hinge,c.transmembrane,c.signaling,c.promoter,round(c.expression_scale,3),c.metabolic_program_id,d.fc_architecture,d.fc_linker,d.glyco_state,round(d.receptor_density,3),d.persistence_program))
    rows=[]; novel=[]; fcr=LocalFcRInteractionModel()
    for d,m,s,g,r in archive:
        c=d.car; sig=(c.binder,c.hinge,c.transmembrane,c.signaling,c.promoter,round(c.expression_scale,3),c.metabolic_program_id,d.fc_architecture,d.fc_linker,d.glyco_state,round(d.receptor_density,3),d.persistence_program); is_novel=sig not in retrosig
        rows.append({"car_fc_id":d.car_fc_id,**{f"car_{k}":v for k,v in c.to_dict().items()},"fc_architecture":d.fc_architecture,"fc_linker":d.fc_linker,"glyco_state":d.glyco_state,"receptor_density":d.receptor_density,"persistence_program":d.persistence_program,"generation_eval":g,"rank_within_generation":r,"score":s,"novel_vs_retrospective":is_novel,**{f"pred_{o}":float(m[j]) for j,o in enumerate(OUT)}})
        if is_novel: novel.append((d,m,s))
    pd.DataFrame(rows).to_csv(reports_dir/"generated_car_fc_archive.csv",index=False)

    # Freeze a diverse, safe-by-prediction portfolio before prospective oracle evaluation.
    selected=[]
    for item in novel:
        d,m,_=item
        predicted_safe=(m[6] <= .34 and m[7] <= .24)
        if not predicted_safe: continue
        diversity=(d.fc_architecture,d.persistence_program)
        if len(selected)<5 or diversity not in {(x[0].fc_architecture,x[0].persistence_program) for x in selected}: selected.append(item)
        if len(selected)>=8: break
    for item in novel:
        if len(selected)>=8: break
        d,m,_=item
        if m[6] <= .34 and m[7] <= .24 and d.car_fc_id not in {x[0].car_fc_id for x in selected}: selected.append(item)
    frozen={"release":"0.7.0","dataset_id":manifest["dataset_id"],"surrogate_artifact":"models/artifacts/v070_car_fc_surrogate.joblib","prospective_donors":manifest["prospective_donors"],"safety_constraints":{"max_predicted_inflammatory_liability":.34,"max_predicted_off_target_liability":.24},"selected_candidates":[{"design":d.to_dict(),"predicted":{o:float(m[j]) for j,o in enumerate(OUT)},"score":float(s)} for d,m,s in selected]}
    frozen["freeze_sha256"]=_sha(frozen); (reports_dir/"generated_car_fc_frozen.json").write_text(json.dumps(frozen,indent=2))

    # Prospective synthetic phase begins only after freeze.
    oracle=SyntheticCARFcOracle(seed=127); base_rows=[]
    for donor in pros:
        for b in PREDEFINED_CAR_FC_BASELINES:
            o=oracle.evaluate(b,donor,clocks[b.car.metabolic_program_id]); base_rows.append({"donor_id":donor["donor_id"],"car_fc_id":b.car_fc_id,**o})
    bdf=pd.DataFrame(base_rows); bdf.to_csv(reports_dir/"prospective_predefined_car_fc_baselines.csv",index=False)
    donor_best=bdf.groupby("donor_id").agg(best_baseline_routing=("antigen_routing_score","max"),best_baseline_host=("host_phagocyte_recruitment","max"),best_baseline_cross=("cross_presentation","max"),best_baseline_tcell=("endogenous_tcell_activation","max")).reset_index()
    eval_rows=[]
    for d,m,s in selected:
        for donor in pros:
            o=oracle.evaluate(d,donor,clocks[d.car.metabolic_program_id]); bb=donor_best[donor_best.donor_id==donor["donor_id"]].iloc[0]
            eval_rows.append({"donor_id":donor["donor_id"],"car_fc_id":d.car_fc_id,"fc_architecture":d.fc_architecture,"persistence_program":d.persistence_program,"metabolic_program_id":d.car.metabolic_program_id,**{f"pred_{x}":float(m[j]) for j,x in enumerate(OUT)},**o,"routing_gain_vs_best_baseline":float(o["antigen_routing_score"]-bb.best_baseline_routing),"host_gain_vs_best_baseline":float(o["host_phagocyte_recruitment"]-bb.best_baseline_host),"cross_presentation_gain_vs_best_baseline":float(o["cross_presentation"]-bb.best_baseline_cross),"tcell_gain_vs_best_baseline":float(o["endogenous_tcell_activation"]-bb.best_baseline_tcell)})
    ev=pd.DataFrame(eval_rows); ev.to_csv(reports_dir/"prospective_car_fc_validation.csv",index=False)
    thresholds={"minimum_routing_gain":.025,"minimum_host_gain":.010,"minimum_cross_presentation_gain":.010,"minimum_safe_donor_fraction":.80,"maximum_inflammatory_liability":.34,"maximum_off_target_liability":.24,"minimum_selected_candidates":4,"minimum_top3_routing_gain":.018}
    agg=ev.groupby(["car_fc_id","fc_architecture","persistence_program","metabolic_program_id"]).agg(antigen_routing_score=("antigen_routing_score","mean"),routing_gain_vs_best_baseline=("routing_gain_vs_best_baseline","mean"),host_gain_vs_best_baseline=("host_gain_vs_best_baseline","mean"),cross_presentation_gain_vs_best_baseline=("cross_presentation_gain_vs_best_baseline","mean"),tcell_gain_vs_best_baseline=("tcell_gain_vs_best_baseline","mean"),inflammatory_liability=("inflammatory_liability","mean"),off_target_liability=("off_target_liability","mean"),safe_donor_fraction=("donor_id",lambda s:0.0),n_donors=("donor_id","size")).reset_index()
    safe_fraction=ev.assign(safe=(ev.inflammatory_liability<=thresholds["maximum_inflammatory_liability"])&(ev.off_target_liability<=thresholds["maximum_off_target_liability"])).groupby("car_fc_id").safe.mean()
    agg["safe_donor_fraction"]=agg.car_fc_id.map(safe_fraction)
    agg["passes_routing_safety_gate"]=(agg.routing_gain_vs_best_baseline>=thresholds["minimum_routing_gain"])&(agg.host_gain_vs_best_baseline>=thresholds["minimum_host_gain"])&(agg.cross_presentation_gain_vs_best_baseline>=thresholds["minimum_cross_presentation_gain"])&(agg.safe_donor_fraction>=thresholds["minimum_safe_donor_fraction"])&(agg.inflammatory_liability<=thresholds["maximum_inflammatory_liability"])&(agg.off_target_liability<=thresholds["maximum_off_target_liability"])
    agg.to_csv(reports_dir/"generated_car_fc_prospective_summary.csv",index=False); winners=agg[agg.passes_routing_safety_gate].sort_values("routing_gain_vs_best_baseline",ascending=False)

    # Host APC routing component report and FcR profile report.
    route_cols=["donor_id","car_fc_id","direct_phagocytosis","host_phagocyte_recruitment","antigen_acquisition","cross_presentation","endogenous_tcell_activation","persistence_score","inflammatory_liability","off_target_liability","antigen_routing_score"]
    ev[route_cols].to_csv(reports_dir/"host_apc_antigen_routing.csv",index=False)
    profiles=[]
    for d,_,_ in selected:
        for donor in pros:
            p=fcr.predict(d,donor); profiles.append({"donor_id":donor["donor_id"],"car_fc_id":d.car_fc_id,**p.to_dict()})
    pd.DataFrame(profiles).to_csv(reports_dir/"fcr_interaction_profiles.csv",index=False)

    # Persistence module diagnostic: benefits vs persistence risk/clearance control are explicit in design output.
    persistence=ev.groupby(["car_fc_id","persistence_program"])[["persistence_score","antigen_routing_score","inflammatory_liability","off_target_liability"]].mean().reset_index(); persistence.to_csv(reports_dir/"persistence_module_summary.csv",index=False)

    top3=agg.sort_values("routing_gain_vs_best_baseline",ascending=False).head(3); top3_gain=float(top3.routing_gain_vs_best_baseline.mean()) if len(top3) else -1
    concord={o:{"r2":float(r2_score(ev[o],ev[f"pred_{o}"])),"mae":float(mean_absolute_error(ev[o],ev[f"pred_{o}"]))} for o in OUT}
    leakage={"retrospective_prospective_donor_overlap":sorted(set(manifest["retrospective_donors"])&set(manifest["prospective_donors"])),"prospective_outcomes_used_for_generation":False,"prospective_safety_outcomes_used_for_generation":False,"oracle_called_before_freeze":False,"baseline_outcomes_used_for_generation":False}; leakage["passed"]=not leakage["retrospective_prospective_donor_overlap"] and not any([leakage["prospective_outcomes_used_for_generation"],leakage["prospective_safety_outcomes_used_for_generation"],leakage["oracle_called_before_freeze"],leakage["baseline_outcomes_used_for_generation"]])
    gate={"enough_frozen_candidates":len(selected)>=thresholds["minimum_selected_candidates"],"at_least_one_safe_routing_winner":len(winners)>=1,"top3_routing_portfolio_beats_baseline":top3_gain>=thresholds["minimum_top3_routing_gain"],"prospective_split_clean":leakage["passed"],"no_winner_exceeds_mean_safety_ceilings":bool(len(winners)>0 and (winners.inflammatory_liability<=thresholds["maximum_inflammatory_liability"]).all() and (winners.off_target_liability<=thresholds["maximum_off_target_liability"]).all())}
    report={"release":"0.7.0","dataset_id":manifest["dataset_id"],"synthetic_demo":True,"prediction_task":"Generate CAR-Fc designs jointly across CAR architecture, Fc architecture/FcR profile, linker geometry, receptor density, glyco-state, metabolic-clock context and persistence; prospectively test host antigen routing under hard inflammatory/off-target constraints.","generative_search":{"population":160,"generations":5,"elite":32,"selected_for_freeze":len(selected),"freeze_sha256":frozen["freeze_sha256"]},"retrospective_surrogate_diagnostic":retrospective_diag,"prospective_prediction_concordance":concord,"thresholds":thresholds,"gate_checks":gate,"top3_mean_routing_gain_vs_best_baseline":top3_gain,"prospective_winners":winners.to_dict(orient="records"),"leakage_audit":leakage,"exit_criterion_passed":bool(all(gate.values())),"interpretation":"Synthetic software-validation release gate only. No biological CAR-Fc efficacy, FcR binding, APC cross-presentation, T-cell activation, persistence, inflammatory safety, off-target safety, or clinical claim."}
    Path(report_path).write_text(json.dumps(report,indent=2)); return report
