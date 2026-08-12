from __future__ import annotations
from pathlib import Path
from typing import Any
import hashlib, json
from causamyelo.real_world.contracts import EvidenceBundle, ModelValidationEvidence

TASKS = {
    'validated_gmp_state_model':'gmp_state',
    'validated_temporal_metabolic_model':'temporal_metabolic',
    'unseen_perturbation_generalization':'unseen_perturbation',
    'generative_metabolic_program_validation':'generative_metabolic',
    'car_gmp_prospective_validation':'car_gmp',
    'car_fc_prospective_validation':'car_fc',
}

REQUIRED_DOMAINS = {'gmp_longitudinal','car_gmp','car_fc','spatial_tumor'}


def _real_pass(e: ModelValidationEvidence) -> bool:
    return (not e.synthetic) and e.passed


def _validation_for(bundle: EvidenceBundle, task: str, root: Path | None = None) -> list[ModelValidationEvidence]:
    out=[e for e in bundle.model_validations if e.task == task and _real_pass(e)]
    if root is not None:
        out=[e for e in out if e.report_ref and _path_exists(root,e.report_ref) and e.model_freeze_sha256]
    return out


def _donor_holdout(e: ModelValidationEvidence) -> bool:
    return bool(e.test_donors) and not (set(e.train_donors) & set(e.test_donors))


def _context_holdout(e: ModelValidationEvidence) -> bool:
    return bool(e.test_contexts) and not (set(e.train_contexts) & set(e.test_contexts))


def _path_exists(root: Path, ref: str | None) -> bool:
    return bool(ref) and (root / ref).exists()


def _sha256(path: Path) -> str:
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1<<20), b''):
            h.update(chunk)
    return h.hexdigest()


def evaluate(bundle: EvidenceBundle, root: Path) -> dict[str, Any]:
    criteria: dict[str, dict[str, Any]] = {}
    for name,task in TASKS.items():
        ev=_validation_for(bundle,task,root)
        # CAR-GMP/CAR-Fc/generative metabolic must be prospective by definition of this gate.
        if task in {'generative_metabolic','car_gmp','car_fc'}:
            ev=[e for e in ev if e.prospective]
        criteria[name]={'passed':bool(ev),'evidence_ids':[e.evidence_id for e in ev]}

    donor_evidence=[e for e in bundle.model_validations if (not e.synthetic) and e.passed and _donor_holdout(e) and e.report_ref and _path_exists(root,e.report_ref) and e.model_freeze_sha256]
    criteria['donor_holdout']={'passed':bool(donor_evidence),'evidence_ids':[e.evidence_id for e in donor_evidence]}

    context_evidence=[e for e in bundle.model_validations if (not e.synthetic) and e.passed and _context_holdout(e) and e.report_ref and _path_exists(root,e.report_ref) and e.model_freeze_sha256]
    criteria['tumor_context_holdout']={'passed':bool(context_evidence),'evidence_ids':[e.evidence_id for e in context_evidence]}

    cal=[c for c in bundle.calibration if (not c.synthetic) and c.passed and c.lower_allowed <= c.observed_coverage <= c.upper_allowed and c.distribution_shift_evaluated and c.report_ref and _path_exists(root,c.report_ref)]
    criteria['calibrated_uncertainty']={'passed':bool(cal),'evidence_ids':[c.evidence_id for c in cal]}

    cycles=[c for c in bundle.closed_loop_cycles if (not c.synthetic) and c.status in {'completed','failed'} and c.model_freeze_sha256 and c.experiment_freeze_sha256 and c.results_ref and _path_exists(root,c.results_ref) and (c.preregistration_ref is None or _path_exists(root,c.preregistration_ref))]
    criteria['at_least_two_closed_loop_experimental_cycles']={'passed':len(cycles)>=2,'count':len(cycles),'cycle_ids':[c.cycle_id for c in cycles]}

    ext=[r for r in bundle.external_replications if (not r.synthetic) and r.external_lab_id != r.originating_lab_id and r.result=='replicated' and r.report_ref and _path_exists(root,r.report_ref)]
    criteria['external_cohort_or_laboratory_validation']={'passed':bool(ext),'replication_ids':[r.replication_id for r in ext]}

    neg=[n for n in bundle.negative_results if (not n.synthetic) and n.recorded and n.report_ref and _path_exists(root,n.report_ref)]
    cycle_neg=any((not c.synthetic) and c.negative_results_included for c in bundle.closed_loop_cycles)
    criteria['explicit_negative_result_reporting']={'passed':bool(neg) and cycle_neg,'negative_result_ids':[n.result_id for n in neg]}

    assets=[a for a in bundle.real_data_assets if not a.synthetic]
    def asset_connected(a):
        if a.status not in {'ingested','validated'} or not a.local_path or not a.sha256:
            return False
        p=root/a.local_path
        return p.exists() and _sha256(p)==a.sha256
    connected_domains={a.domain for a in assets if asset_connected(a)}
    criteria['real_data_connected']={'passed':REQUIRED_DOMAINS.issubset(connected_domains),'connected_domains':sorted(connected_domains),'required_domains':sorted(REQUIRED_DOMAINS)}

    ledger_ok=_path_exists(root,bundle.evidence_ledger_ref)
    ledger_lines=[]
    if ledger_ok:
        try:
            for line in (root/bundle.evidence_ledger_ref).read_text().splitlines():
                if line.strip(): ledger_lines.append(json.loads(line))
        except Exception:
            ledger_ok=False
    # A complete ledger for v1.0 has an entry for every strict criterion, even failed/not-yet-met criteria.
    ledger_criteria={x.get('criterion') for x in ledger_lines if isinstance(x,dict)}
    strict_names=set(TASKS)|{'donor_holdout','tumor_context_holdout','calibrated_uncertainty','at_least_two_closed_loop_experimental_cycles','external_cohort_or_laboratory_validation','explicit_negative_result_reporting','real_data_connected','complete_evidence_ledger','reproducible_deployment','complete_documentation'}
    # Don't recursively require complete_evidence_ledger's own ledger row until after construction.
    required_ledger_names=strict_names-{'complete_evidence_ledger'}
    criteria['complete_evidence_ledger']={'passed':ledger_ok and required_ledger_names.issubset(ledger_criteria),'entries':len(ledger_lines),'missing_criteria':sorted(required_ledger_names-ledger_criteria)}

    dep=bundle.deployment
    criteria['reproducible_deployment']={'passed':bool(dep.reproducible and dep.tests_total>0 and dep.tests_passed==dep.tests_total and dep.manifest_verified and _path_exists(root,dep.release_manifest_ref)),'tests_passed':dep.tests_passed,'tests_total':dep.tests_total}

    missing_docs=[p for p in bundle.required_docs if not _path_exists(root,p)]
    criteria['complete_documentation']={'passed':bool(bundle.required_docs) and not missing_docs,'missing_docs':missing_docs,'required_doc_count':len(bundle.required_docs)}

    overall=all(v['passed'] for v in criteria.values())
    return {
      'release':'1.0.0',
      'gate_name':'Prospectively Validated Generative GMP Therapeutics Platform',
      'strict_gate':True,
      'criteria':criteria,
      'exit_criterion_passed':overall,
      'platform_validation_status':'VALIDATED' if overall else 'NOT_VALIDATED',
      'label_allowed':'validated AI-guided therapeutic engineering platform' if overall else 'research platform / validation candidate only',
      'truthfulness_rule':'Synthetic/demo evidence and metadata-only public references cannot satisfy biological v1.0 criteria.',
    }
