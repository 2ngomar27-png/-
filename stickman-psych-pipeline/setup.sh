#!/usr/bin/env bash
set -euo pipefail

# Idempotent, lockfile-based bootstrap for a fresh/restarted sandbox.
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_BIN="${PYTHON_BIN:-python3}"

if ! command -v "${PYTHON_BIN}" >/dev/null 2>&1; then
  echo "Python 3.11 is required (set PYTHON_BIN to its executable)." >&2
  exit 2
fi
"${PYTHON_BIN}" - <<'PY'
import sys
if sys.version_info[:2] != (3, 11):
    raise SystemExit(f"This lock was validated on Python 3.11; found {sys.version.split()[0]}")
PY

if ! command -v node >/dev/null 2>&1 || ! command -v npm >/dev/null 2>&1; then
  echo "Node.js and npm are required for the checked-in Remotion project." >&2
  exit 2
fi

if [[ ! -x "${PROJECT_ROOT}/.venv/bin/python" ]]; then
  "${PYTHON_BIN}" -m venv "${PROJECT_ROOT}/.venv"
fi
PY="${PROJECT_ROOT}/.venv/bin/python"

# Exact transitive Python versions and npm ci are captured by the checked-in locks.
"${PY}" -m pip install --disable-pip-version-check -r "${PROJECT_ROOT}/requirements-lock.txt"
(
  cd "${PROJECT_ROOT}"
  npm ci --no-audit --no-fund
  npm run check:remotion
)

# Fonts and encoding remain local requirements; a browser is never a substitute.
for font in \
  "${PROJECT_ROOT}/assets/fonts/IBMPlexSansArabic-Regular.ttf" \
  "${PROJECT_ROOT}/assets/fonts/IBMPlexSansArabic-Bold.ttf"; do
  if [[ ! -s "${font}" ]]; then
    echo "Required bundled Arabic font is missing: ${font}" >&2
    exit 3
  fi
done

"${PY}" - <<'PY'
from imageio_ffmpeg import get_ffmpeg_exe
import subprocess
ffmpeg = get_ffmpeg_exe()
version = subprocess.run([ffmpeg, "-hide_banner", "-version"], text=True, capture_output=True, check=True).stdout.splitlines()[0]
encoders = subprocess.run([ffmpeg, "-hide_banner", "-encoders"], text=True, capture_output=True, check=True).stdout
for required in ("libx264", "aac"):
    if required not in encoders:
        raise SystemExit(f"Bundled FFmpeg is missing required encoder: {required}")
print(f"Local FFmpeg ready: {version}")
print("Local IBM Plex Sans Arabic regular/bold fonts verified.")
PY

ESPEAK="${PROJECT_ROOT}/.venv/bin/espeak-ng"
if [[ ! -x "${ESPEAK}" ]] || ! "${ESPEAK}" --voices=ar 2>/dev/null | grep -Eq '^[[:space:]]*[0-9]+[[:space:]]+ar[[:space:]]'; then
  echo "Building the local Arabic eSpeak NG fallback..."
  bash "${PROJECT_ROOT}/scripts/install_espeak_ng.sh"
fi
"${ESPEAK}" --version

# Chromium is optional for browser/UI verification only. It is not used for TTS,
# Arabic fonts, FFmpeg, or the Pillow render path, and failure never blocks setup.
if [[ "${SANDBOX_CHECK_REMOTION_CHROMIUM:-0}" == "1" ]]; then
  echo "Optional Chromium/Remotion check requested."
  if (cd "${PROJECT_ROOT}" && npm run remotion -- browser ensure --quiet); then
    if (cd "${PROJECT_ROOT}" && npm run remotion:compositions); then
      echo "Optional Remotion browser/composition check passed."
    else
      echo "WARNING: Chrome was ensured, but Remotion composition inspection failed; local FFmpeg/fonts remain ready." >&2
    fi
  else
    echo "WARNING: Optional Chrome download/check failed; local FFmpeg/fonts remain ready." >&2
  fi
else
  echo "Skipping optional Chromium download. Set SANDBOX_CHECK_REMOTION_CHROMIUM=1 for a best-effort Remotion/UI check."
fi

echo "Sandbox setup complete. No review render or full-episode render was started."
