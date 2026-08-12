#!/bin/bash
#SBATCH --job-name=causamyelo-ui
#SBATCH --output=workspace/logs/ui-%j.out
#SBATCH --time=08:00:00
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G

set -euo pipefail
cd "${CAUSAMYELO_ROOT:-$PWD}"
sh run.sh --no-browser --host 0.0.0.0 --port "${PORT:-8765}"
