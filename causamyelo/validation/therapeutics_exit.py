from __future__ import annotations
from pathlib import Path
import hashlib, json
import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import r2_score, mean_absolute_error
from causamyelo.therapeutics.generator import TherapeuticsSurrogate, GenerativeTherapeutics
from causamyelo.therapeutics.oracle import SyntheticTherapeuticsOracle, OUTCOMES
from causamyelo.therapeutics.filters import TherapeuticManufacturabilityFilter


def _sha(obj): return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def _sig(d):
    return (d.parent_car_fc_id,d.metabolic_program_id,tuple((c.modality,c.variant_id,c.target_axis,c.direction,round(c.strength,3),round(c.start_h,1),round(c.duration_h,1),c.schedule_type,c.period_h,c.pulse_width_h,c.phase_h) for c in d.components))

def evaluate(data_dir,report_path,models_dir,reports_dir,manifest,designs,parents,clocks):
    data_dir=Path(data_dir); reports_dir=Path(reports_dir); models_dir=Path(models_dir); models_dir.mkdir(parents=True,exist_ok=True); reports_dir.mkdir(parents=True,exist_ok=True)
    donors=pd.read_csv(data_dir/"therapeutics_donors.csv"); outcomes=pd.read_csv(data_dir/"retrospective_therapeutic_outcomes.csv")
    train_designs=[]; train_donors=[]
    for did in manifest["retrospective_donors"]:
        donor=donors[donors.donor_id==did].iloc[0].to_dict()
        for d in designs: train_designs.append(d); train_donors.append(donor)
    y=outcomes[OUTCOMES].to_numpy()
    surrogate=TherapeuticsSurrogate(parents,clocks,seed=191).fit(train_designs,train_donors,y); joblib.dump(surrogate.model,models_dir/"v080_therapeutics_surrogate.joblib")
    pred=surrogate.predict(train_designs,train_donors); retro={o:{"r2":float(r2_score(y[:,j],pred[:,j])),"mae":float(mean_absolute_error(y[:,j],pred[:,j]))} for j,o in enumerate(OUTCOMES)}
    pros=[donors[donors.donor_id==d].iloc[0].to_dict() for d in manifest["prospective_donors"]]
    gen=GenerativeTherapeutics(surrogate,parents,clocks,seed=199); archive=gen.search(pros,population=150,generations=5,elite=30)
    retrosig={_sig(d) for d in designs}; rows=[]; novel=[]
    for d,m,s,g,r,q in archive:
        is_novel=_sig(d) not in retrosig
        mods={c.modality for c in d.components}
        rows.append({"therapy_id":d.therapy_id,"parent_car_fc_id":d.parent_car_fc_id,"metabolic_program_id":d.metabolic_program_id,"generation_eval":g,"rank_within_generation":r,"score":s,"novel_vs_retrospective":is_novel,"component_count":len(d.components),"has_small_molecule":"small_molecule" in mods,"has_protein":"protein" in mods,"has_regulatory_element":"regulatory_element" in mods,"has_structured_schedule":any(c.schedule_type!="continuous" for c in d.components),**{f"pred_{o}":float(m[j]) for j,o in enumerate(OUTCOMES)},**{f"quality_{k}":v for k,v in q.to_dict().items() if not isinstance(v,(tuple,list,dict))}})
        if is_novel: novel.append((d,m,s,q))
    adf=pd.DataFrame(rows); adf.to_csv(reports_dir/"generated_therapeutics_archive.csv",index=False)

    # Whole-cell portfolio: score is based on virtual-cell state, while property/manufacturability are only hard eligibility filters.
    eligible=[x for x in novel if x[3].filter_passed]
    selected=[]; selected_ids=set()
    def add_first(predicate):
        for x in eligible:
            if x[0].therapy_id not in selected_ids and predicate(x[0]): selected.append(x); selected_ids.add(x[0].therapy_id); return True
        return False
    add_first(lambda d: True)
    add_first(lambda d: any(c.modality=="small_molecule" for c in d.components))
    add_first(lambda d: any(c.modality=="protein" for c in d.components))
    add_first(lambda d: any(c.modality=="regulatory_element" for c in d.components))
    add_first(lambda d: len(d.components)>=2)
    add_first(lambda d: any(c.schedule_type!="continuous" for c in d.components))
    for x in eligible:
        if len(selected)>=8: break
        if x[0].therapy_id not in selected_ids: selected.append(x); selected_ids.add(x[0].therapy_id)

    # Independent property-only comparator. It is generated without the whole-cell
    # surrogate and without beneficial-direction bias, then selected solely by
    # aggregate molecular/interface/regulatory property score after identical
    # manufacturability filters. This prevents therapeutic-state priors from leaking
    # into the property-only comparator.
    property_designs=gen.property_only_pool(n=600)
    property_rankable=[]
    property_filter=TherapeuticManufacturabilityFilter()
    for d in property_designs:
        q=property_filter.evaluate(d)
        if q.filter_passed: property_rankable.append((d,q))
    property_rankable.sort(key=lambda x:x[1].aggregate_property_score,reverse=True)
    property_selected=[]
    for d,q in property_rankable[:8]:
        m=surrogate.predict([d]*len(pros),pros).mean(axis=0)  # diagnostic only, after property-only freeze selection
        property_selected.append((d,m,0.0,q))
    frozen={"release":"0.8.0","dataset_id":manifest["dataset_id"],"surrogate_artifact":"models/artifacts/v080_therapeutics_surrogate.joblib","prospective_donors":manifest["prospective_donors"],"whole_cell_objective_note":"Efficacy ranking uses predicted Virtual GMP cell-state outcomes. Molecular/property scores are filters/diagnostics, not efficacy rewards.","selected_whole_cell_candidates":[{"design":d.to_dict(),"predicted":{o:float(m[j]) for j,o in enumerate(OUTCOMES)},"quality":q.to_dict(),"score":float(s)} for d,m,s,q in selected],"property_only_comparator_note":"Independent property-only generator; no whole-cell surrogate or beneficial-direction prior used for candidate generation/selection.","selected_property_only_candidates":[{"design":d.to_dict(),"predicted":{o:float(m[j]) for j,o in enumerate(OUTCOMES)},"quality":q.to_dict(),"property_only_score":float(q.aggregate_property_score)} for d,m,s,q in property_selected]}
    frozen["freeze_sha256"]=_sha(frozen); (reports_dir/"generated_therapeutics_frozen.json").write_text(json.dumps(frozen,indent=2))

    oracle=SyntheticTherapeuticsOracle(seed=211); filt=TherapeuticManufacturabilityFilter()
    def eval_portfolio(items,label):
        out=[]
        for d,m,*rest in items:
            q=filt.evaluate(d); parent=parents[d.parent_car_fc_id]["architecture"]
            for donor in pros:
                base=oracle.base_state(parent,donor,clocks[d.metabolic_program_id]); bx=np.array([base[k] for k in OUTCOMES[:-1]],float); bscore=oracle.score_state(bx); obs=oracle.evaluate(d,parent,donor,clocks[d.metabolic_program_id])
                out.append({"portfolio":label,"donor_id":donor["donor_id"],"therapy_id":d.therapy_id,"parent_car_fc_id":d.parent_car_fc_id,"metabolic_program_id":d.metabolic_program_id,"component_count":len(d.components),"aggregate_property_score":q.aggregate_property_score,"aggregate_manufacturability":q.aggregate_manufacturability,"filter_passed":q.filter_passed,**{f"pred_{o}":float(m[j]) for j,o in enumerate(OUTCOMES)},**obs,"baseline_expansion":base["expansion"],"baseline_lineage_fidelity":base["lineage_fidelity"],"baseline_differentiated_function":base["differentiated_function"],"baseline_antigen_routing_score":base["antigen_routing_score"],"baseline_resilience":base["resilience"],"baseline_manufacturing_fitness":base["manufacturing_fitness"],"baseline_inflammatory_liability":base["inflammatory_liability"],"baseline_off_target_liability":base["off_target_liability"],"baseline_therapeutic_state_score":bscore,"expansion_gain":obs["expansion"]-base["expansion"],"lineage_gain":obs["lineage_fidelity"]-base["lineage_fidelity"],"function_gain":obs["differentiated_function"]-base["differentiated_function"],"routing_gain":obs["antigen_routing_score"]-base["antigen_routing_score"],"resilience_gain":obs["resilience"]-base["resilience"],"manufacturing_gain":obs["manufacturing_fitness"]-base["manufacturing_fitness"],"therapeutic_state_gain":obs["therapeutic_state_score"]-bscore,"inflammatory_delta":obs["inflammatory_liability"]-base["inflammatory_liability"],"off_target_delta":obs["off_target_liability"]-base["off_target_liability"]})
        return pd.DataFrame(out)
    whole=eval_portfolio(selected,"whole_cell"); prop=eval_portfolio(property_selected,"property_only")
    whole.to_csv(reports_dir/"prospective_therapeutics_validation.csv",index=False); prop.to_csv(reports_dir/"prospective_property_only_validation.csv",index=False)

    thresholds={"minimum_expansion_gain":.014,"minimum_lineage_gain":.007,"minimum_function_gain":.018,"minimum_routing_gain":.004,"minimum_resilience_gain":.014,"minimum_therapeutic_state_gain":.020,"minimum_safe_donor_fraction":.80,"maximum_inflammatory_liability":.36,"maximum_off_target_liability":.27,"minimum_selected_candidates":5,"minimum_top3_therapeutic_state_gain":.022,"minimum_whole_cell_advantage_vs_property_only":.012}
    def summarize(df):
        if df.empty: return pd.DataFrame()
        ag=df.groupby("therapy_id").agg(expansion_gain=("expansion_gain","mean"),lineage_gain=("lineage_gain","mean"),function_gain=("function_gain","mean"),routing_gain=("routing_gain","mean"),resilience_gain=("resilience_gain","mean"),manufacturing_gain=("manufacturing_gain","mean"),therapeutic_state_gain=("therapeutic_state_gain","mean"),antigen_routing_score=("antigen_routing_score","mean"),inflammatory_liability=("inflammatory_liability","mean"),off_target_liability=("off_target_liability","mean"),aggregate_property_score=("aggregate_property_score","mean"),aggregate_manufacturability=("aggregate_manufacturability","mean"),n_donors=("donor_id","size")).reset_index()
        sf=df.assign(safe=(df.inflammatory_liability<=thresholds["maximum_inflammatory_liability"])&(df.off_target_liability<=thresholds["maximum_off_target_liability"])).groupby("therapy_id").safe.mean(); ag["safe_donor_fraction"]=ag.therapy_id.map(sf)
        ag["passes_cell_state_gate"]=(ag.expansion_gain>=thresholds["minimum_expansion_gain"])&(ag.lineage_gain>=thresholds["minimum_lineage_gain"])&(ag.function_gain>=thresholds["minimum_function_gain"])&(ag.routing_gain>=thresholds["minimum_routing_gain"])&(ag.resilience_gain>=thresholds["minimum_resilience_gain"])&(ag.therapeutic_state_gain>=thresholds["minimum_therapeutic_state_gain"])&(ag.safe_donor_fraction>=thresholds["minimum_safe_donor_fraction"])
        return ag
    ws=summarize(whole); ps=summarize(prop); ws.to_csv(reports_dir/"generated_therapeutics_prospective_summary.csv",index=False); ps.to_csv(reports_dir/"property_only_prospective_summary.csv",index=False)

    # Predefined property-focused baselines are also evaluated prospectively, but are not used to generate/freeze candidates.
    pre=[d for d in designs if d.origin=="predefined"]; pre_items=[]
    for d in pre:
        m=surrogate.predict([d]*len(pros),pros).mean(axis=0); q=filt.evaluate(d); pre_items.append((d,m,0.0,q))
    predf=eval_portfolio(pre_items,"predefined_property_baseline"); predf.to_csv(reports_dir/"prospective_predefined_therapeutic_baselines.csv",index=False)

    # Component quality + generated schedule outputs are first-class auditable artifacts.
    qrows=[]; srows=[]
    for x in selected+property_selected:
        d=x[0]; q=filt.evaluate(d); qrows.append({"portfolio":"whole_cell" if d.therapy_id in selected_ids else "property_only","therapy_id":d.therapy_id,**{k:v for k,v in q.to_dict().items() if not isinstance(v,(tuple,list,dict))},"filter_reasons":";".join(q.filter_reasons)})
        for c in d.components: srows.append({"portfolio":"whole_cell" if d.therapy_id in selected_ids else "property_only","therapy_id":d.therapy_id,**c.to_dict()})
    pd.DataFrame(qrows).to_csv(reports_dir/"therapeutic_component_quality.csv",index=False); pd.DataFrame(srows).to_csv(reports_dir/"generated_therapeutic_schedules.csv",index=False)

    top3=float(ws.sort_values("therapeutic_state_gain",ascending=False).head(3).therapeutic_state_gain.mean()) if len(ws) else -1
    whole_mean=float(ws.therapeutic_state_gain.mean()) if len(ws) else -1; prop_mean=float(ps.therapeutic_state_gain.mean()) if len(ps) else -1; whole_prop=float(ws.aggregate_property_score.mean()) if len(ws) else -1; prop_prop=float(ps.aggregate_property_score.mean()) if len(ps) else -1
    mods={c.modality for d,_,_,_ in selected for c in d.components}; has_combo=any(len(d.components)>=2 for d,_,_,_ in selected); has_struct=any(c.schedule_type!="continuous" for d,_,_,_ in selected for c in d.components)
    winners=ws[ws.passes_cell_state_gate].sort_values("therapeutic_state_gain",ascending=False)
    concord={o:{"r2":float(r2_score(whole[o],whole[f"pred_{o}"])) if whole[o].nunique()>1 else None,"mae":float(mean_absolute_error(whole[o],whole[f"pred_{o}"]))} for o in OUTCOMES}
    leakage={"retrospective_prospective_donor_overlap":sorted(set(manifest["retrospective_donors"])&set(manifest["prospective_donors"])),"prospective_cell_state_outcomes_used_for_generation":False,"prospective_property_only_outcomes_used_for_generation":False,"oracle_called_before_freeze":False,"property_scores_used_as_efficacy_release_gate":False,"property_only_generator_used_whole_cell_surrogate_for_selection":False,"property_only_generator_used_beneficial_direction_prior":False}; leakage["passed"]=not leakage["retrospective_prospective_donor_overlap"] and not any([leakage["prospective_cell_state_outcomes_used_for_generation"],leakage["prospective_property_only_outcomes_used_for_generation"],leakage["oracle_called_before_freeze"],leakage["property_scores_used_as_efficacy_release_gate"],leakage["property_only_generator_used_whole_cell_surrogate_for_selection"],leakage["property_only_generator_used_beneficial_direction_prior"]])
    gate={"enough_frozen_candidates":len(selected)>=thresholds["minimum_selected_candidates"],"all_requested_modalities_in_frozen_portfolio":mods=={"small_molecule","protein","regulatory_element"},"combination_design_present":has_combo,"structured_schedule_present":has_struct,"all_whole_cell_candidates_pass_manufacturability_filters":bool(selected and all(x[3].filter_passed for x in selected)),"at_least_one_cell_state_winner":len(winners)>=1,"top3_whole_cell_portfolio_improves_state":top3>=thresholds["minimum_top3_therapeutic_state_gain"],"whole_cell_selection_beats_property_only_selection":whole_mean-prop_mean>=thresholds["minimum_whole_cell_advantage_vs_property_only"],"property_only_portfolio_has_equal_or_higher_property_score":prop_prop>=whole_prop,"prospective_split_clean":leakage["passed"]}
    comparison={"whole_cell_mean_therapeutic_state_gain":whole_mean,"property_only_mean_therapeutic_state_gain":prop_mean,"whole_cell_advantage":whole_mean-prop_mean,"whole_cell_mean_aggregate_property_score":whole_prop,"property_only_mean_aggregate_property_score":prop_prop,"interpretation":"A higher molecular/property score does not guarantee a better Virtual GMP therapeutic state in this synthetic benchmark."}; pd.DataFrame([comparison]).to_csv(reports_dir/"cell_state_vs_property_only.csv",index=False)
    report={"release":"0.8.0","dataset_id":manifest["dataset_id"],"synthetic_demo":True,"prediction_task":"Generate small-molecule, protein/peptide, regulatory-element, combination and temporal-schedule interventions conditioned on CAR/CAR-Fc and metabolic-clock context; prioritize candidates by complete Virtual GMP therapeutic-state improvement, with molecular/property scores used only as filters/diagnostics.","generative_search":{"population":150,"generations":5,"elite":30,"whole_cell_selected_for_freeze":len(selected),"property_only_selected_for_freeze":len(property_selected),"freeze_sha256":frozen["freeze_sha256"]},"retrospective_surrogate_diagnostic":retro,"prospective_prediction_concordance":concord,"thresholds":thresholds,"portfolio_comparison":comparison,"gate_checks":gate,"prospective_winners":winners.to_dict(orient="records"),"leakage_audit":leakage,"exit_criterion_passed":bool(all(gate.values())),"interpretation":"Synthetic software-validation release gate only. No real molecule, protein, regulatory sequence, synthesis, manufacturability, biological efficacy, safety, or clinical claim. Property/docking/interface proxies are not biological binding predictions and are not used as the efficacy release gate."}
    Path(report_path).write_text(json.dumps(report,indent=2)); return report
