#!/usr/bin/env bash
# Rebuild the Gate 1 reports from their data, then test them. Takes under a second.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
python3 requirements/build_requirements.py
python3 requirements/airflow_model.py > /dev/null
python3 -m unittest -q requirements/tests/test_gate1.py
