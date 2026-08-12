# CausaMyelo v0.8.0 Validation Contract

## Primary exit criterion

Generated candidates must improve **cell-state objectives**, rather than merely docking/interface/molecular-property scores.

## Split

The deterministic synthetic benchmark uses:

- 26 total synthetic donors
- 20 retrospective donors
- 6 completely held-out prospective donors
- 144 retrospective therapeutic programs
- 8 whole-cell-selected frozen candidates
- 8 property-only frozen candidates

Retrospective and prospective donor sets must not overlap.

## Freeze ordering

The required ordering is:

1. generate retrospective synthetic training library
2. fit surrogate
3. run generative search using predicted outcomes only
4. apply feasibility filters
5. freeze whole-cell portfolio
6. independently generate the property-only comparator without whole-cell-surrogate selection or beneficial-direction priors
7. rank/freeze that comparator by property score only after identical feasibility filters
8. compute SHA-256 freeze manifest
9. evaluate hidden prospective synthetic outcomes

The prospective oracle must not be called before step 7.

## Per-candidate whole-cell gate

Relative to the same parent CAR-Fc + metabolic-clock baseline:

- expansion gain >= 0.014
- lineage-fidelity gain >= 0.007
- differentiated-function gain >= 0.018
- antigen-routing gain >= 0.004
- resilience gain >= 0.014
- therapeutic-state gain >= 0.020
- safe donor fraction >= 0.80

Safety ceilings:

- inflammatory liability <= 0.36
- off-target liability <= 0.27

## Portfolio-level gates

- >=5 frozen whole-cell candidates
- all three requested modalities represented
- >=1 combination design
- >=1 structured schedule
- every whole-cell candidate passes feasibility filters
- >=1 candidate passes the complete cell-state gate
- top-3 mean therapeutic-state gain >= 0.022
- whole-cell portfolio mean state gain exceeds property-only portfolio by >=0.012
- property-only portfolio must have equal or higher mean molecular/property score
- prospective split/leakage audit passes

## Why compare against property-only selection?

A molecularly attractive candidate can still be poor for the desired progenitor state, differentiation trajectory, host routing or safety context. v0.8 therefore generates a second comparator pool independently of the whole-cell search. Its target directions are sampled agnostically rather than from the beneficial-direction map; the whole-cell surrogate is not used for comparator selection; and candidates are frozen using molecular/property score alone after identical feasibility filtering. The prospective comparison therefore tests whole-cell optimization against a genuinely property-only design process.

## Bundled result

The bundled deterministic benchmark passes all gates. Two whole-cell-selected candidates pass the complete simultaneous state-improvement criteria.

The corrected bundled benchmark gives the property-only portfolio a mean molecular/property score of ~0.863 versus ~0.728 for whole-cell selection, while its prospective synthetic therapeutic-state gain is ~-0.0071 versus ~+0.0163. The resulting whole-cell advantage is ~+0.0234, above the unchanged +0.012 release threshold.

## Calibration caveat

Retrospective fit is strong, but prospective effect-size R² degrades under optimization shift. This metric is reported and is not part of the success claim. The valid release claim is prioritization of state-improving candidates in the bundled synthetic benchmark, not calibrated biological effect-size prediction.
