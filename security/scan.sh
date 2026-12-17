#!/bin/bash
# Scans this repository (and, if present, the dependency sources fetched by
# security/fetch_dep_sources.py) with semgrep and flawfinder, offline.
#
# Prerequisites (company-approved versions of): pip install semgrep flawfinder
# Last run with semgrep 1.189.0 and flawfinder 2.0.20.
# Exit status is non-zero if semgrep reports an ERROR-severity finding or
# flawfinder reports a level >= 4 hit (set FLAWFINDER_MIN_LEVEL to change).
#
# Usage: security/scan.sh [outdir]
set -o nounset -o pipefail
cd "$(dirname "$0")/.."

out="${1:-security/reports}"
mkdir -p "$out"
status=0

# "." includes ./venv, i.e. the third-party code that bootstrap_macos.sh installed (after script/harden_venv.py)
targets=( . )
[ -d venv ] && echo "including venv (installed third-party code)"
[ -d security/dep-sources ] && echo "including security/dep-sources (sdists: contains tests/CI/docs that are never installed)"

rules_dir="${SEMGREP_RULES_DIR:-security/semgrep-rules}"
for r in p_default p_security-audit p_python; do
  [ -f "$rules_dir/$r.yml" ] || { echo "missing $rules_dir/$r.yml (see security/semgrep-rules/README.md)" >&2; exit 2; }
done
rules=( --config "$rules_dir/p_default.yml"
        --config "$rules_dir/p_security-audit.yml"
        --config "$rules_dir/p_python.yml" )
# the rule files quote the code they detect; the lock/manifest files are hashes
excludes=( --exclude "$rules_dir" --exclude security/reports --exclude distr )

echo "== semgrep"
semgrep scan --metrics=off --disable-version-check --no-git-ignore "${rules[@]}" "${excludes[@]}" \
  --timeout 20 --max-target-bytes 3000000 --severity ERROR \
  --json --output "$out/semgrep.json" --error "${targets[@]}" || status=1
semgrep scan --metrics=off --disable-version-check --no-git-ignore "${rules[@]}" "${excludes[@]}" \
  --timeout 20 --max-target-bytes 3000000 \
  --text --output "$out/semgrep.txt" "${targets[@]}" || true

echo "== flawfinder (C/C++ only; level >= ${FLAWFINDER_MIN_LEVEL:-4})"
# the wrapper decodes as ISO-8859-1 so that no source file is skipped for "encoding errors"
paths=( script )
[ -d security/dep-sources ] && paths+=( security/dep-sources )
python3 security/flawfinder_any_encoding.py --minlevel="${FLAWFINDER_MIN_LEVEL:-4}" --csv --dataonly --quiet \
  "${paths[@]}" > "$out/flawfinder.csv" 2> "$out/flawfinder.err"
if grep -q -i 'encoding error' "$out/flawfinder.csv" "$out/flawfinder.err"; then
  echo "flawfinder skipped files (encoding error), see $out/flawfinder.err" >&2; status=1
fi
hits=$(grep -c -E '^[^,]+,[0-9]+,[0-9]+,' "$out/flawfinder.csv")
echo "flawfinder hits: $hits  ($out/flawfinder.csv)"
[ "$hits" -gt 0 ] && status=1

exit $status
