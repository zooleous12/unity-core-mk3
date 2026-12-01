#!/usr/bin/env bash
set -euo pipefail

CONFIG_PATH="${1:-config/mesh.yaml}"

echo "[unity-core-mk3] Verifying runtime environment..."
python3 --version

echo "[unity-core-mk3] Running unit tests..."
PYTHONPATH=src python3 -m unittest discover -s tests -v

echo "[unity-core-mk3] Printing resolved node status..."
PYTHONPATH=src python3 -m unity_core.cli status --config "${CONFIG_PATH}"
