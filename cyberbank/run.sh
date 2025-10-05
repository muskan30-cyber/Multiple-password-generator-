#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR=$(cd "$(dirname "$0")" && pwd)
export PYTHONPATH="$ROOT_DIR"
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
