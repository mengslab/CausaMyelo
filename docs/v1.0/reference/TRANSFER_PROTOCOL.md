# Query Transfer Protocol

A query 10x H5 is aligned to the selected reference genes, normalized with the frozen reference transform, projected through the frozen SVD/scaler, then assigned HSC/GMP/MEP/CMP/CLP probabilities.

The transfer output includes per-cell probabilities and a dataset-level distribution summary. A minimum reference-gene overlap is enforced before transfer.

The output must not be interpreted as a temporal fate probability, CAR response prediction, or therapeutic efficacy estimate.
