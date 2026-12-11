#!/usr/bin/env bash
# Full standards gate: backend lint+format+tests, frontend lint+types+build.
# Run before every commit: bash scripts/check.sh
set -euo pipefail
cd "$(dirname "$0")/.."

echo "== ruff (backend) =="
python3 -m ruff check backend/app backend/tests
python3 -m ruff format --check backend/app backend/tests

echo "== pytest (backend) =="
python3 -m pytest backend/tests -q

echo "== eslint + build (frontend) =="
npm run lint --prefix frontend
npm run build --prefix frontend

echo "ALL CHECKS PASSED"
