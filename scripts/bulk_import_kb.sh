#!/usr/bin/env sh
# Batch-upload documents into system (global) knowledge bases.
# See scripts/BULK_IMPORT_KNOWLEDGE.md for layout and options.
#
# Examples:
#   sh scripts/bulk_import_kb.sh --dry-run --root ./data/kb-import
#   sh scripts/bulk_import_kb.sh --root ./data/kb-import --username turing --password '***'
#   sh scripts/bulk_import_kb.sh --flat --kb-name 产品手册 --root ./docs/product --append
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
API_DIR="$ROOT/apps/api"
SCRIPT="$ROOT/scripts/bulk_import_knowledge.py"

run_python() {
  PY="$1"
  shift
  exec "$PY" "$SCRIPT" "$@"
}

cd "$API_DIR"

if [ -x ".venv/bin/python" ]; then
  run_python ".venv/bin/python" "$@"
fi

for cmd in python3.12 python3.11 python3.13 python3; do
  if command -v "$cmd" >/dev/null 2>&1; then
    run_python "$cmd" "$@"
  fi
done

echo "apps/api: need Python 3.11+ with httpx installed." >&2
echo "  cd apps/api && python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt" >&2
exit 1
