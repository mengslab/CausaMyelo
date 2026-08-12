# GenAI execution backends

CausaMyelo separates model adapters from compute execution.

## Local current Python
Useful only when all upstream model dependencies are already installed in the current environment.

## Conda/Mamba
Preferred for NA-MPNN and PLACER. The environment manager detects expected named environments and checks key imports before enabling execution.

## Apptainer/Singularity
Designed for RFdiffusion All-Atom and other containerized GPU inference. CausaMyelo does not silently download images; the user registers an existing image path.

## Docker
Available for containerized GPU workflows such as RFAA where the user has configured a compatible image and resource mounts.

## Slurm
The execution engine can generate and submit an sbatch script. Model, command, project and run evidence remain represented in the same CausaMyelo job/evidence system.

## Failure behavior
Environment insufficiency is represented as `BLOCKED_ENVIRONMENT`, distinct from a model process that starts and returns `FAILED`. Logs are retained in either case.
