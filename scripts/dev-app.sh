#!/usr/bin/env sh
# Start API (Python/uvicorn) and web (Next.js) without routing API through pnpm.
# apps/api has no JS dependencies; `pnpm run dev` there triggers a misleading
# "node_modules missing" warning on failure.
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

sh apps/api/scripts/dev.sh &
API_PID=$!

cleanup() {
  kill "$API_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

exec turbo dev --filter=@rag-web-ui/web
