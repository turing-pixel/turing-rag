#!/usr/bin/env sh
set -e
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$(dirname "$0")/.."

read_env() {
  key="$1"
  default="$2"
  if [ -f "$ROOT/.env" ]; then
    val=$(grep -E "^${key}=" "$ROOT/.env" 2>/dev/null | tail -1 | cut -d= -f2- | tr -d '"' | tr -d "'")
    if [ -n "$val" ]; then
      echo "$val"
      return
    fi
  fi
  echo "$default"
}

FRONTEND_PORT="${FRONTEND_PORT:-$(read_env FRONTEND_PORT 3100)}"
export FRONTEND_PORT
exec ./node_modules/.bin/next dev --turbopack -p "$FRONTEND_PORT"
