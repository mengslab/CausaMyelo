# Runtime note — CausaMyelo v1.1.0-rc

The default `sh run.sh` path starts the local React/FastAPI application. Frontend assets are bundled and do not require a JavaScript CDN.

## Core CausaMyelo environment
Core analysis dependencies:
- numpy
- pandas
- scipy
- h5py
- scikit-learn
- joblib
- pydantic

Application dependencies:
- fastapi
- uvicorn
- matplotlib
- pillow
- httpx

Development/release validation adds pytest.

## GSE150344
The default path does not download the ~283 MB processed 10x H5 automatically. Materialization occurs only from the explicit UI action or `--fetch-reference`.

## Baker/IPD models
NA-MPNN, PLACER, CA RFdiffusion, RFdiffusion All-Atom and RoseTTAFold All-Atom are **not installed into the CausaMyelo core Python environment**. Their source, checkpoints, conda/container runtime and large databases are managed independently through Baker GenAI Studio. This isolation is intentional to avoid dependency/CUDA conflicts and to preserve upstream provenance.

A model run is enabled only when its source + checkpoint + environment/resource readiness checks pass.
