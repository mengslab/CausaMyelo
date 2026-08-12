# v0.5.0 Validation Contract

## Primary claim

CausaMyelo can generate and freeze novel temporal UPR/redox/metabolic/cytokine programs and, in a leakage-controlled synthetic prospective benchmark, identify at least one program that jointly improves expansion, lineage fidelity, and downstream functional fitness.

## Required gates

- at least 3 frozen candidates;
- all four requested design domains represented;
- at least one time-structured cytokine sequence represented;
- at least one joint winner;
- prospective synthetic donor split clean;
- model/candidate freeze generated before hidden outcome evaluation.

## Joint-winner thresholds

- expansion gain ≥ 0.08;
- lineage-fidelity gain ≥ 0.010;
- functional-fitness gain ≥ 0.020;
- ≥ 60% of prospective donors improve all three directions simultaneously.

## Leakage controls

The evaluation report explicitly records:

- retrospective/prospective donor intersection;
- whether prospective outcomes were used for generation;
- whether the oracle was queried before the freeze;
- SHA-256 digest of the frozen candidate object.

## Non-gated diagnostics

Prospective predicted-versus-observed magnitude concordance is reported but is not a v0.5 release gate. This intentionally exposes the current limitation that optimization can move designs outside the surrogate's best-calibrated region.

## Interpretation

Passing this gate is synthetic software validation only. It is not prospective biological validation.
