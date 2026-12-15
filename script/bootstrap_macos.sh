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
"$PYTHON" -m venv venv

export PIP_DISABLE_PIP_VERSION_CHECK=1
# --require-hashes : every file must match a sha256 in requirements.lock
# --only-binary    : never run a setup.py / build backend from the internet
# --no-deps        : the lock already contains the complete tree
venv/bin/python -m pip install --require-hashes --only-binary=:all: --no-deps -r requirements.lock

venv/bin/python -m pip check
venv/bin/fontmake --version
venv/bin/python -m ttfautohint --version
