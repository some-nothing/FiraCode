#!/bin/bash
# Creates ./venv with the exact, hash-pinned toolchain from requirements.lock.
# Needs: Apple Silicon Mac, Python 3.12 (python.org, brew or company image) and
# a pip index reachable through the company proxy (PIP_INDEX_URL / pip.conf).
# Needs no brew formulae: ttfautohint ships inside the ttfautohint-py wheel.
set -o errexit -o nounset -o pipefail
cd "$(dirname "$0")/.."

if [ "$(uname -s)" != "Darwin" ] || [ "$(uname -m)" != "arm64" ]; then
  echo "error: this tree supports Apple Silicon macOS only (found $(uname -s)/$(uname -m))" >&2
  echo "       if Terminal runs under Rosetta, start a native arm64 shell" >&2
  exit 1
fi

PYTHON=${PYTHON:-python3.12}
if ! "$PYTHON" -c 'import sys; sys.exit(0 if sys.version_info[:2] == (3, 12) else 1)'; then
  echo "error: $PYTHON is not Python 3.12 (requirements.lock was resolved for cp312); set PYTHON=/path/to/python3.12" >&2
  exit 1
fi

rm -rf venv
# No pip inside the venv: pip (and its vendored libraries) never becomes part of the code we ship or scan.
# The host interpreter's pip installs into it (needs pip >= 22.3, true for any Python 3.12).
"$PYTHON" -m venv --without-pip venv

export PIP_DISABLE_PIP_VERSION_CHECK=1
pip_into_venv=( "$PYTHON" -m pip --python venv/bin/python )
# --require-hashes : every file must match a sha256 in requirements.lock
# --only-binary    : never run a setup.py / build backend from the internet
# --no-deps        : the lock already contains the complete tree
"${pip_into_venv[@]}" install --require-hashes --only-binary=:all: --no-deps -r requirements.lock

# delete/fix the few third-party files that semgrep flags at ERROR level (see security/SCAN_REPORT.md)
venv/bin/python script/harden_venv.py

"${pip_into_venv[@]}" check
venv/bin/fontmake --version
venv/bin/python -m ttfautohint --version
