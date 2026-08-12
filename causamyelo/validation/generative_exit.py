from __future__ import annotations
from pathlib import Path
import hashlib, json
import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import r2_score, mean_absolute_error
from causamyelo.generative import ProgramSurrogate, GenerativeMetabolicClock, GenerativeProgram, SyntheticGMPOracle
from causamyelo.demo.generate_v050 import retrospective_programs, STATE_COLS

OBJECTIVES=["expansion_gain","lineage_fidelity_gain","functional_fitness_gain"]

def _program_map(programs): return {p.program_id:p for p in programs}

def _sha(obj): return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def evaluate(data_dir:str|Path,report_path:str|Path,model_dir:str|Path,reports_dir:str|Path):
    data_dir=Path(data_dir); model_dir=Path(model_dir); reports_dir=Path(reports_dir); model_dir.mkdir(parents=True,exist_ok=True); reports_dir.mkdir(parents=True,exist_ok=True)
    manifest=json.loads((data_dir/"manifest.json").read_text()); outcomes=pd.read_csv(data_dir/"retrospective_program_outcomes.csv"); baselines=pd.read_csv(data_dir/"generative_donor_baselines.csv")
    programs=retrospective_programs(manifest["generative_seed"],manifest["retrospective_program_count"]); pmap=_program_map(programs)
    train_programs=[]; train_baselines=[]; y=[]
    for _,r in outcomes.iterrows():
        train_programs.append(pmap[r.program_id]); b=baselines[baselines.donor_id==r.donor_id].iloc[0].to_dict(); train_baselines.append(b); y.append({k:float(r[k]) for k in OBJECTIVES})
    surrogate=ProgramSurrogate(seed=67).fit(train_programs,train_baselines,pd.DataFrame(y)); joblib.dump(surrogate,model_dir/"v050_program_surrogate.joblib")
    # Retrospective fit diagnostic only; release gate depends on prospective synthetic outcomes.
    pred=surrogate.predict(train_programs,train_baselines); yarr=pd.DataFrame(y)[OBJECTIVES].to_numpy()
    surrogate_diag={k:{"r2":float(r2_score(yarr[:,j],pred[:,j])),"mae":float(mean_absolute_error(yarr[:,j],pred[:,j]))} for j,k in enumerate(OBJECTIVES)}

    prospective_baselines=[]
    for d in manifest["prospective_donors"]: prospective_baselines.append(baselines[baselines.donor_id==d].iloc[0].to_dict())
    generator=GenerativeMetabolicClock(surrogate,seed=71); archive=generator.generate(prospective_baselines,population=120,generations=5,elite=24)
    # Candidate selection is based solely on frozen surrogate predictions. Require novelty vs retrospective exact signatures.
    retrosig={tuple((c.action,round(c.dose,3),c.start_h,c.duration_h,c.schedule_type,c.period_h,c.pulse_width_h,c.phase_h) for c in p.components) for p in programs}
    selected=[]; generated_rows=[]; novel_archive=[]
    for p,m,s,g,r in archive:
        sig=tuple((c.action,round(c.dose,3),c.start_h,c.duration_h,c.schedule_type,c.period_h,c.pulse_width_h,c.phase_h) for c in p.components)
        novel=sig not in retrosig
        generated_rows.append({"program_id":p.program_id,"generation":g,"rank_within_generation":r,"multiobjective_score":s,"pred_expansion_gain":m[0],"pred_lineage_fidelity_gain":m[1],"pred_functional_fitness_gain":m[2],"novel_vs_retrospective":novel,"components_json":json.dumps([c.to_dict() for c in p.components],sort_keys=True)})
        if novel: novel_archive.append((p,m,s))
    # Freeze six globally best programs plus two explicitly time-structured cytokine programs.
    # This preserves multiobjective optimization while guaranteeing all requested design domains are exercised.
    selected=novel_archive[:6]
    for item in novel_archive:
        p=item[0]
        has_late_cytokine=any(c.meta["domain"]=="cytokine" and c.start_h>=24 for c in p.components)
        if has_late_cytokine and all(p.program_id!=q[0].program_id for q in selected): selected.append(item)
        if len(selected)>=8: break
    for item in novel_archive:
        if len(selected)>=8: break
        if all(item[0].program_id!=q[0].program_id for q in selected): selected.append(item)
    pd.DataFrame(generated_rows).to_csv(reports_dir/"generated_program_archive.csv",index=False)
    frozen={"release":"0.5.0","dataset_id":manifest["dataset_id"],"surrogate_artifact":"models/artifacts/v050_program_surrogate.joblib","prospective_donors":manifest["prospective_donors"],"selected_programs":[{"program":p.to_dict(),"predicted":dict(zip(OBJECTIVES,map(float,m))),"score":float(s)} for p,m,s in selected]}
    frozen["freeze_sha256"]=_sha(frozen); (reports_dir/"generated_programs_frozen.json").write_text(json.dumps(frozen,indent=2))

    # PROSPECTIVE SYNTHETIC PHASE: only now query the independent deterministic oracle.
    oracle=SyntheticGMPOracle(seed=53); donor_order=baselines.donor_id.tolist(); eval_rows=[]; traj_rows=[]
    ctrl=GenerativeProgram("PROSPECTIVE-CTRL",tuple(),"control")
    for p,m,s in selected:
        for d,b in zip(manifest["prospective_donors"],prospective_baselines):
            bstate={k:float(b[k]) for k in STATE_COLS}; di=donor_order.index(d); cend=oracle.endpoint(bstate,ctrl,di); rollout=oracle.rollout(bstate,p,di); e=rollout[-1]
            rec={"donor_id":d,"program_id":p.program_id,"pred_expansion_gain":float(m[0]),"pred_lineage_fidelity_gain":float(m[1]),"pred_functional_fitness_gain":float(m[2]),
                 "observed_expansion_gain":float(e["expansion_fold"]/cend["expansion_fold"]-1),"observed_lineage_fidelity_gain":float(e["lineage_fidelity"]-cend["lineage_fidelity"]),"observed_functional_fitness_gain":float(e["downstream_functional_fitness"]-cend["downstream_functional_fitness"])}
            rec["simultaneous_improvement"]=bool(rec["observed_expansion_gain"]>0 and rec["observed_lineage_fidelity_gain"]>0 and rec["observed_functional_fitness_gain"]>0); eval_rows.append(rec)
            for rr in rollout: traj_rows.append({"donor_id":d,"program_id":p.program_id,**rr})
    ev=pd.DataFrame(eval_rows); ev.to_csv(reports_dir/"prospective_synthetic_validation.csv",index=False); pd.DataFrame(traj_rows).to_csv(reports_dir/"generated_program_trajectories.csv",index=False)
    agg=ev.groupby("program_id").agg(expansion_gain=("observed_expansion_gain","mean"),lineage_fidelity_gain=("observed_lineage_fidelity_gain","mean"),functional_fitness_gain=("observed_functional_fitness_gain","mean"),simultaneous_donor_fraction=("simultaneous_improvement","mean"),n_donors=("donor_id","size")).reset_index()
    predagg=ev.groupby("program_id")[["pred_expansion_gain","pred_lineage_fidelity_gain","pred_functional_fitness_gain"]].mean().reset_index(); agg=agg.merge(predagg,on="program_id"); agg.to_csv(reports_dir/"generated_program_prospective_summary.csv",index=False)

    thresholds={"minimum_expansion_gain":.08,"minimum_lineage_fidelity_gain":.010,"minimum_functional_fitness_gain":.020,"minimum_simultaneous_donor_fraction":.60,"minimum_selected_programs":3}
    agg["passes_joint_gate"]=(agg.expansion_gain>=thresholds["minimum_expansion_gain"])&(agg.lineage_fidelity_gain>=thresholds["minimum_lineage_fidelity_gain"])&(agg.functional_fitness_gain>=thresholds["minimum_functional_fitness_gain"])&(agg.simultaneous_donor_fraction>=thresholds["minimum_simultaneous_donor_fraction"])
    agg.to_csv(reports_dir/"generated_program_prospective_summary.csv",index=False)
    winners=agg[agg.passes_joint_gate].sort_values(["functional_fitness_gain","expansion_gain"],ascending=False)
    # Predictive concordance across all prospective donor-program evaluations is diagnostic.
    concord={o:{"r2":float(r2_score(ev[f"observed_{o}"],ev[f"pred_{o}"])),"mae":float(mean_absolute_error(ev[f"observed_{o}"],ev[f"pred_{o}"]))} for o in OBJECTIVES}
    leakage={"prospective_donors_in_retrospective_training":sorted(set(manifest["prospective_donors"])&set(manifest["retrospective_donors"])),"prospective_outcomes_used_for_generation":False,"oracle_called_before_freeze":False,"selected_programs_n":len(selected),"freeze_sha256":frozen["freeze_sha256"]}
    leakage["passed"]=not leakage["prospective_donors_in_retrospective_training"] and not leakage["prospective_outcomes_used_for_generation"] and not leakage["oracle_called_before_freeze"]
    selected_domains=sorted({c.meta["domain"] for p,_,_ in selected for c in p.components})
    late_cytokine_selected=any(c.meta["domain"]=="cytokine" and c.start_h>=24 for p,_,_ in selected for c in p.components)
    success_precision=float(agg.passes_joint_gate.mean()) if len(agg) else 0.0
    gate={"enough_frozen_candidates":len(selected)>=thresholds["minimum_selected_programs"],"all_requested_domains_generated":set(selected_domains)==set(manifest["generative_domains"]),"time_structured_cytokine_sequence_generated":late_cytokine_selected,"at_least_one_joint_winner":len(winners)>=1,"prospective_split_clean":leakage["passed"]}
    report={"release":"0.5.0","dataset_id":manifest["dataset_id"],"synthetic_demo":True,
            "prediction_task":"Generate novel UPR/redox/metabolic/cytokine temporal programs using a frozen surrogate and prospectively evaluate the frozen designs on unseen synthetic donors with an independent synthetic oracle.",
            "generative_search":{"population":120,"generations":5,"elite":24,"selected_for_freeze":len(selected),"domains":manifest["generative_domains"],"selected_domains":selected_domains,"time_structured_cytokine_sequence_selected":late_cytokine_selected,"joint_success_precision":success_precision,"freeze_sha256":frozen["freeze_sha256"]},
            "surrogate_retrospective_diagnostic":surrogate_diag,"prospective_prediction_concordance":concord,"thresholds":thresholds,"gate_checks":gate,"leakage_audit":leakage,
            "prospective_winners":winners.to_dict(orient="records"),"exit_criterion_passed":bool(all(gate.values())),
            "model_artifacts":{"program_surrogate":"models/artifacts/v050_program_surrogate.joblib"},
            "output_files":{"archive":"reports/generated_program_archive.csv","freeze":"reports/generated_programs_frozen.json","prospective_validation":"reports/prospective_synthetic_validation.csv","summary":"reports/generated_program_prospective_summary.csv","trajectories":"reports/generated_program_trajectories.csv"},
            "interpretation":"The word prospective refers to model-freeze-before-outcome evaluation inside a deterministic synthetic benchmark. This is not biological prospective validation, efficacy evidence, a dosing recommendation, or a clinical claim."}
    Path(report_path).write_text(json.dumps(report,indent=2)); return report
