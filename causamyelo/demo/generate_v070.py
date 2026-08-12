from __future__ import annotations
from pathlib import Path
import json
import numpy as np
import pandas as pd
from causamyelo.demo.generate_v060 import build_clock_profiles, donor_table
from causamyelo.car_gmp.spec import CARArchitecture, BINDERS, HINGES, TMS, SIGNALS, PROMOTERS
from causamyelo.car_fc import CARFcArchitecture, FC_ARCHITECTURES, LINKERS, GLYCO_STATES, PERSISTENCE_PROGRAMS, PREDEFINED_CAR_FC_BASELINES, SyntheticCARFcOracle


def augment_host_context(donors:pd.DataFrame,seed=131)->pd.DataFrame:
    rng=np.random.default_rng(seed); out=donors.copy(); n=len(out); idx=np.arange(n)
    out["host_innate_receptivity"]=np.clip(.70+.08*np.sin(.41*idx)+rng.normal(0,.015,n),.48,.88)
    out["host_inhibitory_tone"]=np.clip(.28+.07*np.cos(.37*idx)+rng.normal(0,.012,n),.12,.48)
    out["host_apc_health"]=np.clip(.72+.07*np.sin(.29*idx+.4)-.05*out["stress_liability"]+rng.normal(0,.012,n),.48,.89)
    out["host_tcell_receptivity"]=np.clip(.68+.08*np.cos(.33*idx+.2)-.04*out["stress_liability"]+rng.normal(0,.014,n),.44,.87)
    out["off_target_susceptibility"]=np.clip(.24+.07*np.sin(.53*idx+.7)+rng.normal(0,.012,n),.08,.43)
    out["inflammation_susceptibility"]=np.clip(.26+.08*np.cos(.47*idx+.1)+rng.normal(0,.014,n),.10,.47)
    return out


def retrospective_designs(clock_ids,seed=139,n=112):
    rng=np.random.default_rng(seed); out=[]
    # Anchor predefined CAR-Fc baselines plus broad component coverage.
    for b in PREDEFINED_CAR_FC_BASELINES:
        c=b.car
        out.append(CARFcArchitecture(f"RET-{b.car_fc_id}",CARArchitecture(f"RET-{c.car_id}",c.binder,c.hinge,c.transmembrane,c.signaling,c.promoter,c.expression_scale,c.metabolic_program_id,"retrospective"),b.fc_architecture,b.fc_linker,b.glyco_state,b.receptor_density,b.persistence_program,"retrospective"))
    i=len(out)
    while len(out)<n:
        car=CARArchitecture(f"RET-CAR-{i:03d}",str(rng.choice(list(BINDERS))),str(rng.choice(list(HINGES))),str(rng.choice(list(TMS))),str(rng.choice(list(SIGNALS))),str(rng.choice(list(PROMOTERS))),float(rng.uniform(.55,1.07)),str(rng.choice(list(clock_ids))),"retrospective")
        out.append(CARFcArchitecture(f"RET-CARFC-{i:03d}",car,str(rng.choice(list(FC_ARCHITECTURES))),str(rng.choice(list(LINKERS))),str(rng.choice(list(GLYCO_STATES))),float(rng.uniform(.42,.98)),str(rng.choice(list(PERSISTENCE_PROGRAMS))),"retrospective")); i+=1
    return out


def generate_car_fc_benchmark(outdir:str|Path,parent_frozen_path:str|Path,seed=131,n_donors=24):
    outdir=Path(outdir); outdir.mkdir(parents=True,exist_ok=True); clocks=build_clock_profiles(Path(parent_frozen_path)); (outdir/"metabolic_clock_profiles.json").write_text(json.dumps(clocks,indent=2))
    donors=augment_host_context(donor_table(n_donors,seed),seed+1); ids=donors.donor_id.to_numpy().copy(); rng=np.random.default_rng(seed+9); rng.shuffle(ids); prospective=list(ids[-6:]); retrospective=list(ids[:-6]); donors.to_csv(outdir/"car_fc_donors.csv",index=False)
    designs=retrospective_designs(clocks.keys(),seed+8,112); pd.DataFrame([d.to_dict() for d in designs]).to_json(outdir/"retrospective_car_fc_catalog.json",orient="records",indent=2)
    oracle=SyntheticCARFcOracle(seed=127); rows=[]
    for did in retrospective:
        donor=donors[donors.donor_id==did].iloc[0].to_dict()
        for d in designs:
            o=oracle.evaluate(d,donor,clocks[d.car.metabolic_program_id]); rows.append({"donor_id":did,"car_fc_id":d.car_fc_id,**o})
    pd.DataFrame(rows).to_csv(outdir/"retrospective_car_fc_outcomes.csv",index=False)
    pd.DataFrame([b.to_dict() for b in PREDEFINED_CAR_FC_BASELINES]).to_json(outdir/"predefined_car_fc_baselines.json",orient="records",indent=2)
    manifest={"release":"0.7.0","parent_release":"0.6.0","dataset_id":"causamyelo_demo_v0.7.0","synthetic_demo":True,"retrospective_donors":retrospective,"prospective_donors":prospective,"retrospective_design_count":len(designs),"clock_profile_count":len(clocks),"parent_car_gmp_freeze_ref":"reports/generated_car_gmp_frozen.json","prospective_outcomes_hidden_from_generator":True,"prospective_safety_outcomes_hidden_from_generator":True,"truth_boundary":"All Fc/FcR, APC routing, T-cell activation, persistence, inflammatory, off-target and prospective outcomes are deterministic synthetic software-validation outputs. No biological efficacy, Fc-binding, immune activation, safety, or clinical claim is made."}
    (outdir/"manifest_v070.json").write_text(json.dumps(manifest,indent=2)); return manifest,designs,clocks
