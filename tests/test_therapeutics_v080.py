import json
from pathlib import Path
from causamyelo.therapeutics.spec import GenerativeTherapeuticDesign, TherapeuticComponent
from causamyelo.therapeutics.filters import TherapeuticManufacturabilityFilter
from causamyelo.therapeutics.adapters import EXTERNAL_ADAPTER_CONTRACTS

ROOT=Path(__file__).resolve().parents[1]

def test_v080_release_gate_passes():
    r=json.loads((ROOT/'reports'/'v0.8.0_exit_criterion.json').read_text())
    assert r['exit_criterion_passed'] is True
    assert r['gate_checks']['whole_cell_selection_beats_property_only_selection'] is True
    assert r['gate_checks']['property_only_portfolio_has_equal_or_higher_property_score'] is True

def test_all_modalities_present_in_frozen_portfolio():
    f=json.loads((ROOT/'reports'/'generated_therapeutics_frozen.json').read_text())
    mods={c['modality'] for x in f['selected_whole_cell_candidates'] for c in x['design']['components']}
    assert mods=={'small_molecule','protein','regulatory_element'}
    assert any(len(x['design']['components'])>=2 for x in f['selected_whole_cell_candidates'])
    assert any(c['schedule_type']!='continuous' for x in f['selected_whole_cell_candidates'] for c in x['design']['components'])

def test_external_genai_backends_are_truthfully_unbundled():
    assert all(v['bundled'] is False for v in EXTERNAL_ADAPTER_CONTRACTS.values())

def test_manufacturability_filter_can_reject_low_manufacturability_design():
    c=TherapeuticComponent('x','protein','PROT-multidomain','IRE1A_XBP1','activate',.9,0,48,'continuous')
    d=GenerativeTherapeuticDesign('t','p','c',(c,))
    q=TherapeuticManufacturabilityFilter().evaluate(d)
    assert q.filter_passed is False
    assert 'protein_manufacturability' in q.filter_reasons

def test_property_only_score_not_release_objective():
    r=json.loads((ROOT/'reports'/'v0.8.0_exit_criterion.json').read_text())
    assert r['leakage_audit']['property_scores_used_as_efficacy_release_gate'] is False
    assert r['portfolio_comparison']['property_only_mean_aggregate_property_score'] >= r['portfolio_comparison']['whole_cell_mean_aggregate_property_score']
    assert r['portfolio_comparison']['whole_cell_mean_therapeutic_state_gain'] > r['portfolio_comparison']['property_only_mean_therapeutic_state_gain']


def test_property_only_comparator_is_independent_of_cell_state_priors():
    r=json.loads((ROOT/'reports'/'v0.8.0_exit_criterion.json').read_text())
    f=json.loads((ROOT/'reports'/'generated_therapeutics_frozen.json').read_text())
    assert r['leakage_audit']['property_only_generator_used_whole_cell_surrogate_for_selection'] is False
    assert r['leakage_audit']['property_only_generator_used_beneficial_direction_prior'] is False
    assert all(x['design']['therapy_id'].startswith('THER-PROP-') for x in f['selected_property_only_candidates'])
    assert 'Independent property-only generator' in f['property_only_comparator_note']
