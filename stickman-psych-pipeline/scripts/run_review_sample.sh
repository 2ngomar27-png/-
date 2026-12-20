#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY="${ROOT}/.venv/bin/python"
"${PY}" "${ROOT}/src/01_generate_script.py"
"${PY}" "${ROOT}/src/02_tts_engine.py"
"${PY}" "${ROOT}/src/03_captions.py"
"${PY}" "${ROOT}/src/qa_smoke.py"
"${PY}" "${ROOT}/src/04_render_sample.py"
