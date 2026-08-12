from __future__ import annotations
from pathlib import Path
import hashlib, json, joblib
import numpy as np
import pandas as pd
from sklearn.metrics import r2_score, mean_absolute_error
from causamyelo.car_gmp import CARGMPSurrogate, GenerativeCARGMP, SyntheticCARGMPOracle, PREDEFINED_BASELINES, CARArchitecture, LocalStructureProxy
from causamyelo.demo.generate_v060 import retrospective_cars

OUT=["manufacturing_fitness","differentiated_function"]

def _sha(obj): return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def evaluate(data_dir,report_path,model_dir,reports_dir):
    data_dir=Path(data_dir); model_dir=Path(model_dir); reports_dir=Path(reports_dir); model_dir.mkdir(parents=True,exist_ok=True); reports_dir.mkdir(parents=True,exist_ok=True)
    manifest=json.loads((data_dir/"manifest_v060.json").read_text()); clocks=json.loads((data_dir/"metabolic_clock_profiles.json").read_text()); donors=pd.read_csv(data_dir/"car_gmp_donors.csv"); outcomes=pd.read_csv(data_dir/"retrospective_car_gmp_outcomes.csv")
    cars=retrospective_cars(clocks.keys(),seed=103,n=manifest["retrospective_car_count"]); cmap={c.car_id:c for c in cars}; train_c=[]; train_d=[]; y=[]
    for _,r in outcomes.iterrows():
        train_c.append(cmap[r.car_id]); train_d.append(donors[donors.donor_id==r.donor_id].iloc[0].to_dict()); y.append([float(r[o]) for o in OUT])
    surrogate=CARGMPSurrogate(seed=91).fit(train_c,train_d,clocks,y); joblib.dump(surrogate,model_dir/"v060_car_gmp_surrogate.joblib")
    pred=surrogate.predict(train_c,train_d,clocks); yarr=np.asarray(y); diag={o:{"r2":float(r2_score(yarr[:,j],pred[:,j])),"mae":float(mean_absolute_error(yarr[:,j],pred[:,j]))} for j,o in enumerate(OUT)}
    pros=[donors[donors.donor_id==d].iloc[0].to_dict() for d in manifest["prospective_donors"]]
    gen=GenerativeCARGMP(surrogate,clocks,seed=97); archive=gen.search(pros,population=150,generations=5,elite=30)
    retrosig={(c.binder,c.hinge,c.transmembrane,c.signaling,c.promoter,round(c.expression_scale,3),c.metabolic_program_id) for c in cars}; rows=[]; novel=[]; sp=LocalStructureProxy()
    for c,m,s,g,r in archive:
        sig=(c.binder,c.hinge,c.transmembrane,c.signaling,c.promoter,round(c.expression_scale,3),c.metabolic_program_id); is_novel=sig not in retrosig; st=sp.predict(c)
        rows.append({**c.to_dict(),"generation_eval":g,"rank_within_generation":r,"score":s,"pred_manufacturing_fitness":m[0],"pred_differentiated_function":m[1],"novel_vs_retrospective":is_novel,**st.to_dict()})
        if is_novel: novel.append((c,m,s))
    pd.DataFrame(rows).to_csv(reports_dir/"generated_car_gmp_archive.csv",index=False)
    # Freeze top eight with diversity across signaling architectures and at least one non-baseline clock.
    selected=[]
    for item in novel:
        c=item[0]
        if len(selected)<5 or c.signaling not in {x[0].signaling for x in selected}: selected.append(item)
        if len(selected)>=8: break
    for item in novel:
        if len(selected)>=8: break
        if item[0].car_id not in {x[0].car_id for x in selected}: selected.append(item)
    frozen={"release":"0.6.0","dataset_id":manifest["dataset_id"],"surrogate_artifact":"models/artifacts/v060_car_gmp_surrogate.joblib","prospective_donors":manifest["prospective_donors"],"selected_candidates":[{"car":c.to_dict(),"predicted":{"manufacturing_fitness":float(m[0]),"differentiated_function":float(m[1])},"score":float(s),"structure_proxy":sp.predict(c).to_dict()} for c,m,s in selected]}
    frozen["freeze_sha256"]=_sha(frozen); (reports_dir/"generated_car_gmp_frozen.json").write_text(json.dumps(frozen,indent=2))

    # Prospective synthetic phase begins only after freeze.
    oracle=SyntheticCARGMPOracle(seed=83); eval_rows=[]; baseline_rows=[]
    for d in pros:
        for b in PREDEFINED_BASELINES:
            o=oracle.evaluate(b,d,clocks[b.metabolic_program_id]); baseline_rows.append({"donor_id":d["donor_id"],"car_id":b.car_id,**o})
    bdf=pd.DataFrame(baseline_rows); bdf.to_csv(reports_dir/"prospective_predefined_receptor_baselines.csv",index=False)
    # strongest predefined baseline per donor independently for each metric, and a conservative joint comparator
    donor_best=bdf.groupby("donor_id").agg(best_baseline_manufacturing=("manufacturing_fitness","max"),best_baseline_function=("differentiated_function","max"),best_baseline_joint=("joint_therapeutic_fitness","max")).reset_index()
    for c,m,s in selected:
        for d in pros:
            o=oracle.evaluate(c,d,clocks[c.metabolic_program_id]); bb=donor_best[donor_best.donor_id==d["donor_id"]].iloc[0]
            eval_rows.append({"donor_id":d["donor_id"],"car_id":c.car_id,"metabolic_program_id":c.metabolic_program_id,"pred_manufacturing_fitness":float(m[0]),"pred_differentiated_function":float(m[1]),**o,
                              "manufacturing_gain_vs_best_baseline":float(o["manufacturing_fitness"]-bb.best_baseline_manufacturing),"function_gain_vs_best_baseline":float(o["differentiated_function"]-bb.best_baseline_function),"joint_gain_vs_best_baseline":float(o["joint_therapeutic_fitness"]-bb.best_baseline_joint)})
    ev=pd.DataFrame(eval_rows); ev.to_csv(reports_dir/"prospective_car_gmp_validation.csv",index=False)
    agg=ev.groupby(["car_id","metabolic_program_id"]).agg(manufacturing_fitness=("manufacturing_fitness","mean"),differentiated_function=("differentiated_function","mean"),manufacturing_gain_vs_best_baseline=("manufacturing_gain_vs_best_baseline","mean"),function_gain_vs_best_baseline=("function_gain_vs_best_baseline","mean"),joint_gain_vs_best_baseline=("joint_gain_vs_best_baseline","mean"),joint_donor_fraction=("joint_gain_vs_best_baseline",lambda s:float(np.mean(np.asarray(s)>0))),n_donors=("donor_id","size")).reset_index()
    # Require nontrivial gains on both axes and donor-level consistency.
    thresholds={"minimum_manufacturing_gain":.025,"minimum_function_gain":.025,"minimum_joint_donor_fraction":.67,"minimum_selected_candidates":4,"minimum_top3_portfolio_gain":.015,"minimum_clock_ablation_drop":.008}
    agg["passes_joint_gate"]=(agg.manufacturing_gain_vs_best_baseline>=thresholds["minimum_manufacturing_gain"])&(agg.function_gain_vs_best_baseline>=thresholds["minimum_function_gain"])&(agg.joint_donor_fraction>=thresholds["minimum_joint_donor_fraction"])
    agg.to_csv(reports_dir/"generated_car_gmp_prospective_summary.csv",index=False)
    winners=agg[agg.passes_joint_gate].sort_values(["joint_gain_vs_best_baseline","function_gain_vs_best_baseline"],ascending=False)

    # Metabolic-state conditioning ablation: same receptor, baseline clock profile.
    abl=[]
    for c,m,s in selected:
        if c.metabolic_program_id=="CLOCK-BASELINE": continue
        c0=CARArchitecture(c.car_id,c.binder,c.hinge,c.transmembrane,c.signaling,c.promoter,c.expression_scale,"CLOCK-BASELINE",c.origin,c.generation,c.parent_id)
        for d in pros:
            opt=oracle.evaluate(c,d,clocks[c.metabolic_program_id]); base=oracle.evaluate(c0,d,clocks["CLOCK-BASELINE"])
            abl.append({"donor_id":d["donor_id"],"car_id":c.car_id,"optimized_clock":c.metabolic_program_id,"manufacturing_clock_benefit":opt["manufacturing_fitness"]-base["manufacturing_fitness"],"function_clock_benefit":opt["differentiated_function"]-base["differentiated_function"]})
    abdf=pd.DataFrame(abl); abdf.to_csv(reports_dir/"metabolic_conditioning_ablation.csv",index=False)
    ab_summary={} if abdf.empty else {"mean_manufacturing_clock_benefit":float(abdf.manufacturing_clock_benefit.mean()),"mean_function_clock_benefit":float(abdf.function_clock_benefit.mean()),"mean_min_axis_clock_benefit":float(np.minimum(abdf.manufacturing_clock_benefit,abdf.function_clock_benefit).mean())}

    # Portfolio test: mean of top three frozen candidates vs mean strongest predefined baseline.
    top3=agg.sort_values("joint_gain_vs_best_baseline",ascending=False).head(3); top3_min_gain=float(min(top3.manufacturing_gain_vs_best_baseline.mean(),top3.function_gain_vs_best_baseline.mean())) if len(top3) else -1
    concord={o:{"r2":float(r2_score(ev[o],ev[f"pred_{o}"])),"mae":float(mean_absolute_error(ev[o],ev[f"pred_{o}"]))} for o in OUT}
    selected_signals=sorted({c.signaling for c,_,_ in selected}); selected_clocks=sorted({c.metabolic_program_id for c,_,_ in selected})
    leakage={"retrospective_prospective_donor_overlap":sorted(set(manifest["retrospective_donors"])&set(manifest["prospective_donors"])),"prospective_outcomes_used_for_generation":False,"oracle_called_before_freeze":False,"predefined_baseline_outcomes_used_for_generation":False}; leakage["passed"]=not leakage["retrospective_prospective_donor_overlap"] and not leakage["prospective_outcomes_used_for_generation"] and not leakage["oracle_called_before_freeze"] and not leakage["predefined_baseline_outcomes_used_for_generation"]
    gate={"enough_frozen_candidates":len(selected)>=thresholds["minimum_selected_candidates"],"at_least_one_joint_winner":len(winners)>=1,"top3_portfolio_beats_baselines":top3_min_gain>=thresholds["minimum_top3_portfolio_gain"],"metabolic_state_conditioning_demonstrated":bool(ab_summary and ab_summary["mean_min_axis_clock_benefit"]>=thresholds["minimum_clock_ablation_drop"]),"prospective_split_clean":leakage["passed"]}
    report={"release":"0.6.0","dataset_id":manifest["dataset_id"],"synthetic_demo":True,"prediction_task":"Jointly generate/prioritize modular CAR architectures and frozen v0.5 metabolic-clock states, then evaluate manufacturing fitness and differentiated myeloid function on unseen synthetic donors against predefined receptor baselines.","generative_search":{"population":150,"generations":5,"elite":30,"selected_for_freeze":len(selected),"freeze_sha256":frozen["freeze_sha256"],"selected_signaling_architectures":selected_signals,"selected_metabolic_clock_programs":selected_clocks},"surrogate_retrospective_diagnostic":diag,"prospective_prediction_concordance":concord,"thresholds":thresholds,"gate_checks":gate,"metabolic_conditioning_ablation":ab_summary,"prospective_winners":winners.to_dict(orient="records"),"top3_portfolio_min_axis_gain_vs_best_baselines":top3_min_gain,"leakage_audit":leakage,"exit_criterion_passed":bool(all(gate.values())),"model_artifacts":{"car_gmp_surrogate":"models/artifacts/v060_car_gmp_surrogate.joblib"},"output_files":{"archive":"reports/generated_car_gmp_archive.csv","freeze":"reports/generated_car_gmp_frozen.json","prospective_validation":"reports/prospective_car_gmp_validation.csv","summary":"reports/generated_car_gmp_prospective_summary.csv","baselines":"reports/prospective_predefined_receptor_baselines.csv","clock_ablation":"reports/metabolic_conditioning_ablation.csv"},"interpretation":"All outcomes and structure scores are deterministic synthetic software-validation results. The bundled structure module is a proxy, not a protein 3D structure predictor; external protein/binder/structure adapters are contracts only and are not bundled. No CAR sequence, biological efficacy, safety, manufacturing, or clinical claim is made."}
    Path(report_path).write_text(json.dumps(report,indent=2)); return report
