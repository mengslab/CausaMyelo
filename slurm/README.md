# Slurm profiles

CausaMyelo keeps UI/core execution separate from backend-specific GPU environments. The GenAI Studio can generate Slurm command plans; the included `.sbatch` files are portable starting templates.

- `ui_server.template.sbatch` launches the stable React/FastAPI application.
- `genai_job.template.sbatch` reserves one GPU for an externally provisioned Baker/IPD backend.

Cluster module/conda/container paths remain site-specific and are intentionally not hard-coded.
