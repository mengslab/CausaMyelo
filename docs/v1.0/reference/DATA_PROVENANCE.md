# Data Provenance

Reference accession: GSE150344 (NCBI GEO)
Organism: Mus musculus
Processed resource: GSE150344_filtered_gene_bc_matrices_h5.h5
BioProject: PRJNA631793
SRA: SRP261173

The release does not redistribute the ~283 MB GEO H5. `scripts/fetch_gse150344.py` downloads it directly from NCBI GEO and records the resulting local SHA-256 in `data/real/gmp_reference/source_freeze.json`.

The bundled sample map follows the six-sample GEO listing order as the Cell Ranger aggr gem-group order. Because that relationship is not carried as a separate explicit mapping in the public GEO metadata, the builder requires explicit user confirmation or a custom sample map.
