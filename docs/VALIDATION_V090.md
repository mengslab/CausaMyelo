# v0.9.0 Validation Contract

## Release criterion
Spatial context must provide measurable prospective predictive benefit over the cell-intrinsic/bulk-context comparator.

## Cohort isolation
- retrospective: 18 tumor contexts;
- prospective validation: 6 tumor contexts;
- closed-loop pool: 4 tumor contexts.

The three sets are disjoint.

## Freeze ordering
1. build retrospective synthetic data;
2. fit intrinsic and spatial models;
3. serialize model artifacts;
4. hash model artifacts and freeze metadata;
5. reveal prospective-validation outcomes;
6. evaluate spatial benefit;
7. score the separate closed-loop pool;
8. freeze active-learning experiment IDs;
9. reveal only selected closed-loop outcomes;
10. ingest selected results and update the posterior model.

## Thresholds
- spatial mean R² ≥ 0.70;
- mean R² gain over intrinsic ≥ +0.12;
- spatial R² gain positive for at least 3/4 outcomes;
- mean spatial MAE lower than intrinsic MAE;
- ≥8 selected active-learning experiments;
- LIMS/ELN contract and posterior update operational;
- no split or future-outcome leakage.

## Non-claims
No output establishes real tumor biology, trafficking, antigen presentation, efficacy, safety, LIMS connectivity or clinical validity.
