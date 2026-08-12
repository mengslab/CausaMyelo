# GMP-State Reference Model Card

**Intended use:** transfer mouse single-cell RNA-seq query cells onto a GSE150344-derived HSPC state reference.

**Reference classes:** HSC, GMP, MEP, CMP, CLP.

**Held-out transfer population:** SCF/2i-expanded bone-marrow cells.

**Model family:** sparse normalization -> training-only HVG selection -> TruncatedSVD -> StandardScaler -> class-balanced logistic regression.

**Out of scope:** human GMP transfer without an explicitly validated cross-species mapping; temporal prediction; dose-response prediction; therapeutic efficacy; clinical decision-making.
