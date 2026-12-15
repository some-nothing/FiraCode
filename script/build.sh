#!/bin/bash
# Internal build: static TTF for macOS, nothing else.
# Run script/bootstrap_macos.sh once first.
set -o errexit -o nounset -o pipefail
cd "$(dirname "$0")/.."
[ -d venv ] && source venv/bin/activate

./script/build_ttf.sh "$@"
python script/verify_fonts.py distr/ttf
