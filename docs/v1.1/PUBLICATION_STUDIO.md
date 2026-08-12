# Publication Studio

Publication Studio converts a CausaMyelo view into an auditable figure bundle.

For the alpha release the first supported figure is `GSE150344_GMP_STATE_REFERENCE`.

## Real-data behavior
- GSE150344 metadata and sample roles are always represented from the registered real public source.
- If the processed H5/reference model is not local, the figure explicitly reports that the data are not materialized.
- No synthetic t-SNE/UMAP/latent embedding is inserted as a substitute.
- When the verified H5 and reference model are built, the figure automatically uses real model QC/transfer outputs where available.

## Publication preset
The default export creates:
- vector SVG;
- vector PDF;
- PNG at 600 dpi;
- source_data.csv;
- figure_spec.json;
- caption.txt;
- provenance.json;
- manifest.json with hashes.

## Visual system
The alpha uses one balanced semantic theme:
- blue: real/reference data;
- teal: supported/validated software component;
- violet: generative/query/design state;
- amber: pending/uncertain;
- red: failure/locked/not validated;
- gray: synthetic/unavailable/neutral.

These colors are semantic UI/figure grammar, not biological cell-type claims.
