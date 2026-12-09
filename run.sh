#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

# Prefer platform/.venv, then repo-root .venv, if present.
if [ -f platform/.venv/bin/activate ]; then
  # shellcheck disable=SC1091
  source platform/.venv/bin/activate
elif [ -f .venv/bin/activate ]; then
  # shellcheck disable=SC1091
  source .venv/bin/activate
fi

SOLVER="${1:-glpk}"
MODEL=$(awk -F '=' '$0 !~ /^[[:space:]]*[;#]/ && $1 ~ /^[[:space:]]*model[[:space:]]*$/ {gsub(/[[:space:]]/, "", $2); print $2; exit}' memote.ini)
if [ -z "$MODEL" ] || [ ! -f "$MODEL" ]; then
  echo "Error: model path '$MODEL' from memote.ini not found." >&2
  exit 1
fi

# Note: automatic rebuild from model/source/iyli21.xml will be wired in once the
# single-command declarative build recipe replaces the 40-flag CLI invocation.

mkdir -p results
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
OUTPUT="results/memote_snapshot_${TIMESTAMP}.html"

echo "=== Running memote snapshot ($MODEL, solver=$SOLVER) ==="
memote report snapshot \
  --solver "$SOLVER" \
  --skip test_inconsistent_min_stoichiometry \
  --filename "$OUTPUT" \
  "$MODEL"

python platform/ci/memote_summary.py "$OUTPUT" --label "$MODEL"
echo "=== Done: $OUTPUT ==="
