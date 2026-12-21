#!/usr/bin/env bash
# Run the host-side test suite (no hardware, no network, no API key).
# Usage: bash tests/run_tests.sh
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m pytest tests/ -v
