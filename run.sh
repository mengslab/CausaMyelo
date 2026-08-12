#!/bin/sh
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd); cd "$ROOT"
HEADLESS=0; RUN_TESTS=1; VALIDATE_RC=0; VALIDATE_STABLE=0; BACKEND_SMOKE=0; NO_BROWSER=0; HOST=127.0.0.1; PORT=8765; GENAI_STATUS=0
FETCH=0; BUILD=0; CONFIRM_MAP=0; REQUIRE_REFERENCE=0; REQUIRE_VALIDATED=0; QUERY_H5=""
REFERENCE_H5="data/real/gmp_reference/GSE150344_filtered_gene_bc_matrices_h5.h5"
while [ "$#" -gt 0 ]; do
 case "$1" in
  --headless) HEADLESS=1;shift;;
  --validate-stable) HEADLESS=1;VALIDATE_STABLE=1;shift;;
  --validate-rc|--validate-beta|--validate-alpha) HEADLESS=1;VALIDATE_RC=1;shift;;
  --backend-smoke) HEADLESS=1;BACKEND_SMOKE=1;shift;;
  --genai-status) HEADLESS=1;GENAI_STATUS=1;shift;;
  --no-browser) NO_BROWSER=1;shift;;
  --no-tests) RUN_TESTS=0;shift;;
  --host) [ "$#" -ge 2 ] || { echo "--host requires a value" >&2;exit 2;};HOST="$2";shift 2;;
  --port) [ "$#" -ge 2 ] || { echo "--port requires a value" >&2;exit 2;};PORT="$2";shift 2;;
  --fetch-reference|--fetch-gse150344) FETCH=1;shift;;
  --build-reference|--build-gmp-reference) BUILD=1;shift;;
  --confirm-series-order-map) CONFIRM_MAP=1;shift;;
  --reference-h5) [ "$#" -ge 2 ] || { echo "--reference-h5 requires a file" >&2;exit 2;};REFERENCE_H5="$2";shift 2;;
  --query-h5) [ "$#" -ge 2 ] || { echo "--query-h5 requires a file" >&2;exit 2;};QUERY_H5="$2";shift 2;;
  --require-reference-built) REQUIRE_REFERENCE=1;shift;;
  --require-validated) REQUIRE_VALIDATED=1;shift;;
  --dashboard) echo "[CausaMyelo] --dashboard is an alias; v1.1 launches the React/FastAPI UI by default.";shift;;
  *) echo "Unknown option: $1" >&2;echo "Usage: sh run.sh [--headless|--validate-stable|--validate-rc|--backend-smoke|--genai-status] [--no-browser] [--host HOST] [--port PORT] [--fetch-reference] [--build-reference --confirm-series-order-map] [--query-h5 FILE] [--no-tests]" >&2;exit 2;;
 esac
done
PYTHON_BIN=${PYTHON_BIN:-python3};PY="$PYTHON_BIN"
has_core_deps(){ "$1" - <<'PY' >/dev/null 2>&1
import numpy,pandas,pydantic,sklearn,joblib,scipy,h5py
PY
}
has_app_deps(){ "$1" - <<'PY' >/dev/null 2>&1
import fastapi,uvicorn,matplotlib,PIL,httpx
PY
}
if ! has_core_deps "$PY" || ! has_app_deps "$PY"; then
 VENV="$ROOT/.venv";[ -x "$VENV/bin/python" ] || "$PYTHON_BIN" -m venv "$VENV";PY="$VENV/bin/python"
 if ! has_core_deps "$PY" || ! has_app_deps "$PY"; then echo "[CausaMyelo] Installing core v1.1 application dependencies into .venv...";"$PY" -m pip install -e ".[app,dev]";fi
fi
export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"
mkdir -p reports/v1.0/reference reports/v1.1/beta reports/v1.1/rc reports/v1.1/stable models/gmp_reference schemas evidence examples workspace/projects workspace/exports workspace/jobs workspace/genai/sources workspace/genai/runs workspace/genai/checkpoints workspace/genai/logs
printf '%s\n' "[CausaMyelo] Python: $($PY -c 'import sys;print(sys.executable)')"
printf '%s\n' "[CausaMyelo] v1.1.0 Stable GitHub Research Platform | biological platform remains NOT_VALIDATED"
printf '%s\n' "[CausaMyelo] Exporting TherapeuticCandidate schema...";"$PY" scripts/export_schema.py >/dev/null
if [ "$FETCH" -eq 1 ];then printf '%s\n' "[CausaMyelo] Fetching real GSE150344 reference matrix...";"$PY" scripts/fetch_gse150344.py --output "$REFERENCE_H5";fi
if [ "$BUILD" -eq 1 ];then [ -f "$REFERENCE_H5" ] || { echo "Reference H5 not found: $REFERENCE_H5" >&2;exit 5;};if [ "$CONFIRM_MAP" -eq 1 ];then "$PY" scripts/build_gse150344_reference.py --h5 "$REFERENCE_H5" --confirm-series-order-map;else "$PY" scripts/build_gse150344_reference.py --h5 "$REFERENCE_H5";fi;fi
"$PY" scripts/run_reference_stable.py >/dev/null
if [ -n "$QUERY_H5" ];then [ -f models/gmp_reference/gse150344_gmp_state_reference.joblib ] || { echo "Frozen reference model not built" >&2;exit 6;};"$PY" scripts/transfer_gmp_state.py --query-h5 "$QUERY_H5";fi
if [ "$GENAI_STATUS" -eq 1 ];then "$PY" -m causamyelo.genai.cli status;fi
if [ "$BACKEND_SMOKE" -eq 1 ];then printf '%s\n' "[CausaMyelo] Running real upstream backend smoke harness...";"$PY" scripts/run_backend_smoke_tests.py;fi
if [ "$VALIDATE_RC" -eq 1 ];then printf '%s\n' "[CausaMyelo] Running v1.1.0-rc release gate...";"$PY" scripts/evaluate_v110_rc.py;fi
if [ "$HEADLESS" -eq 1 ];then
 printf '%s\n' "[CausaMyelo] Verifying immutable release manifest...";"$PY" scripts/verify_release_manifest.py >/dev/null
 printf '%s\n' "[CausaMyelo] Inventorying broader v1 evidence assets...";"$PY" scripts/prepare_v100.py >/dev/null
 TEST_TOTAL=0
 if [ "$RUN_TESTS" -eq 1 ];then
  printf '%s\n' "[CausaMyelo] Running regression + v1.1 stable tests...";COLLECT=$($PY -m pytest --collect-only -q);TEST_TOTAL=$(printf '%s\n' "$COLLECT"|tail -n 1|sed -E 's/^([0-9]+) tests? collected.*$/\1/');case "$TEST_TOTAL" in ''|*[!0-9]*) TEST_TOTAL=$(printf '%s\n' "$COLLECT"|grep -c '::' || true);;esac;"$PY" -m pytest -q
 fi
 if [ "$VALIDATE_STABLE" -eq 1 ];then printf '%s\n' "[CausaMyelo] Running v1.1.0 stable release gate...";"$PY" scripts/evaluate_v110_stable.py --tests-passed "$TEST_TOTAL" --tests-total "$TEST_TOTAL";fi
 "$PY" scripts/evaluate_v100.py --evidence configs/evidence_bundle_v1.0.0.json --tests-passed "$TEST_TOTAL" --tests-total "$TEST_TOTAL" --manifest-verified >/dev/null
 STATUS=$($PY - <<'PY'
import json;print(json.load(open('reports/v1.0/v1.0.0_release_gate.json'))['platform_validation_status'])
PY
)
 REFSTATE=$($PY - <<'PY'
import json;print(json.load(open('reports/v1.0/reference/reference_status.json'))['state'])
PY
)
 printf '%s\n' "[CausaMyelo] headless run complete. GMP reference: $REFSTATE | Platform validation: $STATUS"
 [ "$REQUIRE_REFERENCE" -eq 0 ] || [ "$REFSTATE" = "REAL_GMP_REFERENCE_BUILT" ] || exit 5
 [ "$REQUIRE_VALIDATED" -eq 0 ] || [ "$STATUS" = "VALIDATED" ] || exit 3
 exit 0
fi
printf '%s\n' "[CausaMyelo] Starting Stable GitHub Research Platform user interface..."
ARGS="--host $HOST --port $PORT";[ "$NO_BROWSER" -eq 0 ] || ARGS="$ARGS --no-browser"
# shellcheck disable=SC2086
exec "$PY" scripts/run_app.py $ARGS
