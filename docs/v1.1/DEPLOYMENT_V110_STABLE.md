# Deployment Profiles

## Native workstation
`sh run.sh` starts FastAPI and the local React UI.

## Docker
The root `Dockerfile` produces a CPU/core application image. `docker-compose.yml` persists workspace and real-data mounts. CUDA-heavy GenAI dependencies are isolated from the core image.

## Slurm
`slurm/ui_server.template.sbatch` runs the application on a cluster node. `slurm/genai_job.template.sbatch` provides a GPU job template for a backend-specific environment or container.

## External GenAI
The environment manager tracks source, checkpoint, container and database readiness separately. No upstream Baker/IPD source or checkpoint is bundled in the stable CausaMyelo archive.
