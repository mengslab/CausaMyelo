ONTOLOGY = {
    "entities": ["Donor", "Experiment", "Sample", "Cell", "ModalityAsset", "TherapeuticCandidate", "EvidenceRecord", "ModelArtifact"],
    "relations": {
        "Donor_has_Sample": ["donor_id", "sample_id"],
        "Experiment_has_Sample": ["experiment_id", "sample_id"],
        "Sample_has_ModalityAsset": ["sample_id", "asset_id"],
        "TherapeuticCandidate_has_Evidence": ["candidate_id", "evidence_id"],
    },
    "controlled_terms": {
        "source_type": ["cord_blood", "bone_marrow", "mobilized_peripheral_blood", "other"],
        "core_modalities": ["rna", "atac", "protein", "metabolomics", "lipidomics", "functional"],
        "development_status": ["concept", "generated", "simulated", "in_vitro", "in_vivo", "prospective", "replicated"],
    },
}
