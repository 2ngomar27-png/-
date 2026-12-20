#!/usr/bin/env bash
set -euo pipefail

# Rebuild the tested Arabic eSpeak NG fallback without relying on distro packages.
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY="${ROOT}/.venv/bin/python"
CMAKE="${ROOT}/.venv/bin/cmake"
if [[ ! -x "${PY}" || ! -x "${CMAKE}" ]]; then
  echo "Create the project's .venv and install requirements.txt (including cmake) first." >&2
  exit 2
fi
WORK="$(mktemp -d /tmp/espeak-ng-build.XXXXXX)"
trap 'rm -rf "${WORK}"' EXIT
"${PY}" - "${WORK}/source.tar.gz" <<'PY'
import sys, urllib.request
url = "https://codeload.github.com/espeak-ng/espeak-ng/tar.gz/refs/tags/1.52.0"
out = sys.argv[1]
with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "arabic-stickman-review-pipeline"}), timeout=120) as response, open(out, "wb") as target:
    while block := response.read(1024 * 1024):
        target.write(block)
print(f"Downloaded eSpeak NG 1.52.0 source to {out}")
PY
"${PY}" - "${WORK}/source.tar.gz" "${WORK}/src" <<'PY'
import pathlib, sys, tarfile
archive, target = sys.argv[1], pathlib.Path(sys.argv[2]).resolve()
target.mkdir(parents=True, exist_ok=True)
with tarfile.open(archive, "r:gz") as tar:
    for member in tar.getmembers():
        resolved = (target / member.name).resolve()
        if not str(resolved).startswith(str(target) + "/") and resolved != target:
            raise SystemExit(f"Unsafe archive path: {member.name}")
    tar.extractall(target)
print(f"Extracted source into {target}")
PY
SRC="$(find "${WORK}/src" -mindepth 1 -maxdepth 1 -type d | head -n1)"
"${CMAKE}" -S "${SRC}" -B "${WORK}/build" -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_INSTALL_PREFIX="${ROOT}/.venv" -DUSE_SPEECHPLAYER=OFF \
  -DUSE_LIBPCAUDIO=OFF -DUSE_MBROLA=OFF -DUSE_LIBSONIC=OFF
"${CMAKE}" --build "${WORK}/build" --parallel 2
"${CMAKE}" --install "${WORK}/build"
"${ROOT}/.venv/bin/espeak-ng" --version
"${ROOT}/.venv/bin/espeak-ng" --voices=ar
