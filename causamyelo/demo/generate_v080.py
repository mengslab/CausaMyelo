from __future__ import annotations
from pathlib import Path
import json
import numpy as np
import pandas as pd
from causamyelo.demo.generate_v060 import build_clock_profiles, donor_table
from causamyelo.demo.generate_v070 import augment_host_context
from causamyelo.car_gmp.spec import CARArchitecture
from causamyelo.car_fc.spec import CARFcArchitecture
from causamyelo.therapeutics.spec import GenerativeTherapeuticDesign, TherapeuticComponent, TARGET_AXES, SMALL_MOLECULE_SCAFFOLDS, PROTEIN_FORMATS, REGULATORY_ARCHITECTURES, SCHEDULE_TYPES
from causamyelo.therapeutics.oracle import SyntheticTherapeuticsOracle


def load_parent_car_fc(path:str|Path):
    raw=json.loads(Path(path).read_text()); out={}
    for item in raw["selected_candidates"]:
        d=item["design"]; c=d["car"]
        car=CARArchitecture(car_id=c["car_id"],binder=c["binder"],hinge=c["hinge"],transmembrane=c["transmembrane"],signaling=c["signaling"],promoter=c["promoter"],expression_scale=float(c["expression_scale"]),metabolic_program_id=c["metabolic_program_id"],origin=c.get("origin","generated"),generation=int(c.get("generation",0)),parent_id=c.get("parent_id"))
        arch=CARFcArchitecture(car_fc_id=d["car_fc_id"],car=car,fc_architecture=d["fc_architecture"],fc_linker=d["fc_linker"],glyco_state=d["glyco_state"],receptor_density=float(d["receptor_density"]),persistence_program=d["persistence_program"],origin=d.get("origin","generated"),generation=int(d.get("generation",0)),parent_id=d.get("parent_id"))
        out[d["car_fc_id"]]={"architecture":arch,"predicted":item["predicted"]}
    return out


def _component(rng, cid):
    modality=str(rng.choice(["small_molecule","protein","regulatory_element"],p=[.45,.28,.27])); lib=SMALL_MOLECULE_SCAFFOLDS if modality=="small_molecule" else PROTEIN_FORMATS if modality=="protein" else REGULATORY_ARCHITECTURES
    variant=str(rng.choice(list(lib))); target=str(rng.choice(list(TARGET_AXES))); good=TARGET_AXES[target]["beneficial_direction"]; direction=good if rng.random()<.58 else ("activate" if good=="inhibit" else "inhibit")
    schedule=str(rng.choice(SCHEDULE_TYPES,p=[.52,.31,.17])); start=float(rng.choice([0,6,12,18,24,36])); dur=float(rng.choice([12,18,24,36,48,60,72])); period=None if schedule=="continuous" else float(rng.choice([12,24])); width=float(rng.choice([3,6,9])) if schedule=="pulsed" else None; phase=None if schedule=="continuous" else float(rng.choice([0,3,6,9,12]))
    return TherapeuticComponent(cid,modality,variant,target,direction,float(rng.uniform(.40,1.06)),start,dur,schedule,period,width,phase)


def retrospective_designs(parents,clock_ids,seed=181,n=144):
    rng=np.random.default_rng(seed); out=[]
    # Predefined property-biased baselines exercise each modality without using cell-state optimization.
    p0=list(parents)[0]; c0=list(clock_ids)[0]
    anchors=[
        TherapeuticComponent("BASE-SM-C1","small_molecule","SM-C","IRE1A_XBP1","inhibit",.96,0,48,"continuous"),
        TherapeuticComponent("BASE-PROT-C1","protein","PROT-domain","MYELOID_DIFFERENTIATION","activate",.92,0,48,"continuous"),
        TherapeuticComponent("BASE-REG-C1","regulatory_element","REG-constitutive","MYELOID_DIFFERENTIATION","activate",.90,0,60,"continuous"),
    ]
    out.append(GenerativeTherapeuticDesign("BASE-THER-SM",p0,c0,(anchors[0],),"predefined"))
    out.append(GenerativeTherapeuticDesign("BASE-THER-PROT",p0,c0,(anchors[1],),"predefined"))
    out.append(GenerativeTherapeuticDesign("BASE-THER-REG",p0,c0,(anchors[2],),"predefined"))
    out.append(GenerativeTherapeuticDesign("BASE-THER-COMBO",p0,c0,(anchors[0],anchors[1]),"predefined"))
    i=0
    while len(out)<n:
        parent=str(rng.choice(list(parents))); clock=str(rng.choice(list(clock_ids))); k=int(rng.choice([1,2,3],p=[.34,.46,.20])); comps=tuple(_component(rng,f"RET-C-{i:03d}-{j}") for j in range(k)); out.append(GenerativeTherapeuticDesign(f"RET-THER-{i:03d}",parent,clock,comps,"retrospective")); i+=1
    return out


def generate_therapeutics_benchmark(outdir:str|Path,parent_car_fc_frozen:str|Path,parent_clock_frozen:str|Path,seed=181,n_donors=26):
    outdir=Path(outdir); outdir.mkdir(parents=True,exist_ok=True)
    parents=load_parent_car_fc(parent_car_fc_frozen); clocks=build_clock_profiles(Path(parent_clock_frozen)); (outdir/"metabolic_clock_profiles_v080.json").write_text(json.dumps(clocks,indent=2))
    donor=augment_host_context(donor_table(n_donors,seed),seed+1); ids=donor.donor_id.to_numpy().copy(); rng=np.random.default_rng(seed+17); rng.shuffle(ids); prospective=list(ids[-6:]); retrospective=list(ids[:-6]); donor.to_csv(outdir/"therapeutics_donors.csv",index=False)
    designs=retrospective_designs(parents.keys(),clocks.keys(),seed+7,144); pd.DataFrame([d.to_dict() for d in designs]).to_json(outdir/"retrospective_therapeutic_catalog.json",orient="records",indent=2)
    oracle=SyntheticTherapeuticsOracle(seed=211); rows=[]
    for did in retrospective:
        dd=donor[donor.donor_id==did].iloc[0].to_dict()
        for d in designs:
            o=oracle.evaluate(d,parents[d.parent_car_fc_id]["architecture"],dd,clocks[d.metabolic_program_id]); rows.append({"donor_id":did,"therapy_id":d.therapy_id,**o})
    pd.DataFrame(rows).to_csv(outdir/"retrospective_therapeutic_outcomes.csv",index=False)
    pd.DataFrame([d.to_dict() for d in designs if d.origin=="predefined"]).to_json(outdir/"predefined_therapeutic_property_baselines.json",orient="records",indent=2)
    parent_export={k:{"design":v["architecture"].to_dict(),"predicted":v["predicted"]} for k,v in parents.items()}; (outdir/"parent_car_fc_conditioning.json").write_text(json.dumps(parent_export,indent=2))
    manifest={"release":"0.8.0","parent_release":"0.7.0","dataset_id":"causamyelo_demo_v0.8.0","synthetic_demo":True,"retrospective_donors":retrospective,"prospective_donors":prospective,"retrospective_design_count":len(designs),"parent_car_fc_count":len(parents),"clock_profile_count":len(clocks),"parent_car_fc_freeze_ref":"reports/generated_car_fc_frozen.json","parent_metabolic_clock_freeze_ref":"reports/generated_programs_frozen.json","prospective_cell_state_outcomes_hidden_from_generator":True,"property_scores_not_used_as_efficacy_release_gate":True,"truth_boundary":"All small-molecule, protein/peptide, regulatory, combination, schedule, cell-state, efficacy, manufacturability and prospective outcomes are abstract deterministic synthetic software-validation outputs. No real chemical structure, protein sequence, regulatory DNA sequence, biological efficacy, safety, or clinical claim is made."}
    (outdir/"manifest_v080.json").write_text(json.dumps(manifest,indent=2)); return manifest,designs,parents,clocks
