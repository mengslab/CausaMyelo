# GSE150344 GMP-State Reference Layer

## Purpose
GSE150344 is the canonical public real-data anchor for the CausaMyelo GMP-state layer. GEO describes six single-cell populations: HSC, GMP, MEP, CMP, CLP, and SCF/2i-expanded bone-marrow cells.

## Training/transfer separation
The model is trained on the five freshly sorted HSPC populations only. SCF/2i-expanded cells are excluded from all feature selection, latent-state fitting, and classifier fitting, then projected into the frozen fresh-HSPC reference.

This provides a transfer test of whether expanded cells map to a GMP-like state without using the expanded label to train the state classifier.

## Reference representation
1. 10x H5 parsing.
2. QC by detected features, total UMIs, and mitochondrial fraction.
3. library-size normalization to 10,000 counts/cell and log1p transform.
4. highly variable genes selected on fresh training cells only.
5. TruncatedSVD latent representation.
6. standardized latent coordinates.
7. class-balanced multinomial logistic reference classifier.
8. fresh-cell stratified holdout evaluation.
9. independent transfer of SCF/2i-expanded cells.

## Limitations
- One GEO sample per population; donor holdout is unavailable.
- The aggregate Cell Ranger H5 encodes library/gem-group suffixes; the bundled suffix-to-GSM map follows GEO series order and must be explicitly confirmed or replaced.
- Cell-level holdout measures technical transfer consistency, not independent-cohort validation.
- The dataset is not longitudinal.
