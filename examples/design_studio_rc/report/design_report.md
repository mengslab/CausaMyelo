# CausaMyelo v1.1.0-rc Integrated Therapeutic Design Report

**Session:** `DESIGN-49b809e32a`  
**Project:** `gse150344-reference`  
**Stage:** `CANDIDATE_FROZEN`  
**Data anchor:** GSE150344 real public GMP-state reference  
**Biological validation:** **NOT VALIDATED**

## Integrated design

The session connects GMP-state context, CAR/CAR-Fc conditioning, optional Baker GenAI output, structural/molecular evaluation, Virtual GMP whole-cell scoring, Pareto ranking, and computational experiment-candidate freeze.

## Selected candidate

```json
{
  "antigen_routing_score": 0.696970912891132,
  "benefit_index": 0.7768167581575065,
  "candidate_id": "THER-GEN-00392",
  "car_fc_match": true,
  "components": [
    {
      "component_id": "TC-00121-0",
      "direction": "inhibit",
      "duration_h": 24.0,
      "modality": "regulatory_element",
      "period_h": 24.0,
      "phase_h": 6.0,
      "pulse_width_h": 3.0,
      "schedule_type": "pulsed",
      "start_h": 24.0,
      "strength": 0.4957682668321838,
      "target_axis": "NRF2",
      "variant_id": "REG-stress-responsive"
    },
    {
      "component_id": "TC-00121-1",
      "direction": "activate",
      "duration_h": 18.0,
      "modality": "protein",
      "period_h": 12.0,
      "phase_h": 3.0,
      "pulse_width_h": 9.0,
      "schedule_type": "pulsed",
      "start_h": 36.0,
      "strength": 0.8590413197192075,
      "target_axis": "IRE1A_XBP1",
      "variant_id": "PROT-domain"
    }
  ],
  "differentiated_function": 0.8675959770597474,
  "expansion": 0.7448686529600467,
  "inflammatory_liability": 0.3289429082791027,
  "liability_index": 0.2598395025127181,
  "lineage_fidelity": 0.769319734735526,
  "manufacturing_fitness": 0.7011901176506617,
  "metabolic_program_id": "CLOCK-GEN-00491",
  "off_target_liability": 0.19073609674633338,
  "parent_car_fc_id": "CARFC-GEN-00607",
  "pareto_equivalent_to": null,
  "pareto_optimal": true,
  "quality": {
    "aggregate_manufacturability": 0.67,
    "aggregate_property_score": 0.7956514843161456,
    "biological_molecular_prediction": false,
    "combination_complexity_score": 0.8400000000000001,
    "filter_passed": true,
    "filter_reasons": [],
    "max_component_liability": 0.18,
    "molecular_property_score": 0.7,
    "protein_interface_score": 0.8690813390426815,
    "protein_manufacturability_score": 0.67,
    "regulatory_manufacturability_score": 0.77,
    "regulatory_specificity_score": 0.8178731139057553,
    "schedule_feasibility_score": 0.871,
    "synthesizability_score": 1.0
  },
  "rank": 1,
  "resilience": 0.8210307520574686,
  "structure_score": 0.8690813390426815,
  "structure_source": "V0X_STRUCTURE_OR_PROPERTY_PROXY",
  "therapeutic_state_score": 0.7675986579856692,
  "therapy_id": "THER-GEN-00392",
  "whole_cell_reward": 0.7702186312368661
}
```

## Evidence boundary

GSE150344 is cross-sectional state-reference evidence. Whole-cell efficacy values in this RC session are inherited from synthetic v0.x software-validation catalogs unless explicitly replaced by future real prospective evidence. A candidate freeze is a computational handoff, not a wet-lab validation event.

## Provenance

```json
{
  "artifacts": {
    "experiment_freeze_ref": {
      "bytes": 781,
      "path": "workspace/frozen_candidates/DESIGN-49b809e32a_THER-GEN-00392.experiment_freeze.json",
      "sha256": "56393b4c8e68ae20d4ddcdc9e9da554fe5d583f153d2148536e94044d96b4249"
    },
    "frozen_candidate_ref": {
      "bytes": 8311,
      "path": "workspace/frozen_candidates/DESIGN-49b809e32a_THER-GEN-00392.therapeutic_candidate.json",
      "sha256": "755eb5c663418cf3c079ac7bfb6c243e295102dbe94adbad3118699bac053c87"
    }
  },
  "conditioning": {
    "car_fc_id": "CARFC-GEN-00607",
    "genai_model_id": null,
    "genai_run_id": null,
    "objective_weights": {
      "antigen_routing_score": 1.3,
      "differentiated_function": 1.3,
      "expansion": 1.0,
      "inflammatory_liability": 1.1,
      "lineage_fidelity": 1.0,
      "manufacturing_fitness": 0.8,
      "off_target_liability": 1.1,
      "resilience": 1.0,
      "structure_score": 0.45
    },
    "structure_source": "v0.6 deterministic proxy"
  },
  "created_at": "2026-08-12T21:21:26.257587+00:00",
  "evidence_ids": [
    "EV-RC-f032cda504dd",
    "EV-RC-a44a14df694e",
    "EV-RC-8c204afd21ec",
    "EV-RC-e3c18b2f5a07"
  ],
  "project_id": "gse150344-reference",
  "release": "1.1.0-rc",
  "session_id": "DESIGN-49b809e32a",
  "source_catalogs": {
    "car_fc": "reports/generated_car_fc_frozen.json",
    "gmp_reference": "GSE150344",
    "therapeutics": "reports/generated_therapeutics_frozen.json"
  },
  "stage": "CANDIDATE_FROZEN",
  "truthfulness": {
    "baker_neural_inference_required_for_session": false,
    "biological_validation": false,
    "longitudinal_model_used": false,
    "real_data_anchor": "GSE150344"
  },
  "updated_at": "2026-08-12T21:21:30.146353+00:00"
}
```

## Evidence records

4 records are linked to this session.
