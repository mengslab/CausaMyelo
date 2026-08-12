#!/bin/bash
#SBATCH --job-name=causamyelo-genai
#SBATCH --output=workspace/genai/logs/%x-%j.out
#SBATCH --error=workspace/genai/logs/%x-%j.err
#SBATCH --time=04:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --gres=gpu:1

set -euo pipefail
cd "${CAUSAMYELO_ROOT:-$PWD}"
# Activate the backend-specific environment before substituting the command.
# source /path/to/conda/bin/activate && conda activate causamyelo-na-mpnn
# <CAUSAMYELO_GENERATED_COMMAND>
