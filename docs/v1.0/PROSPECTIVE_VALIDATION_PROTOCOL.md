# Prospective validation protocol

Every prospective claim follows: **dataset lock → train/validation split lock → model freeze → preregistered predictions → experiment freeze → assay execution → QC/failure recording → result ingestion → blinded comparison → posterior update**.

At least two real closed-loop cycles are mandatory. Each cycle requires model and experiment SHA-256 hashes, preregistration, LIMS/ELN references, result file and posterior-update reference. Failed assays remain in the evidence ledger and are not silently removed.

Donor and tumor-context holdouts must have disjoint train/test identifiers. For generative metabolic, CAR-GMP and CAR-Fc criteria, the evidence record must be prospective and non-synthetic.
