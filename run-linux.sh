#!/usr/bin/env bash
# Jalankan Klipku Linux dari source (tanpa install).
# 1) ./scripts/fetch-engine.sh   (sekali, siapkan engine/)
# 2) npm ci                       (sekali, siapkan Electron)
# 3) ./run-linux.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"
if [ ! -x "$ROOT/engine/venv/bin/python" ]; then
  echo "engine belum siap. Jalankan dulu: ./scripts/fetch-engine.sh"
  exit 1
fi
if [ ! -d "$ROOT/node_modules/electron" ]; then
  echo "node_modules belum ada. Jalankan dulu: npm ci"
  exit 1
fi
export KLIPKU_ENGINE="$ROOT/engine"
exec npx electron .
