#!/bin/bash
# Usage: script/build_ttf.sh [Light Regular Retina Medium SemiBold Bold]
set -o errexit -o nounset -o pipefail
cd "$(dirname "$0")/.."
[ -d venv ] && source venv/bin/activate

# Fixed timestamp (commit time of upstream tag 6.2) so that head.created/modified
# are not "now" and two builds of the same inputs give identical files.
export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-1638823965}"

mkdir -p distr/ttf
rm -rf distr/ttf/*

args=( "$@" )
default_weights=( "Light" "Regular" "Retina" "Medium" "SemiBold" "Bold" )
weights=( "${args[@]:-"${default_weights[@]}"}" )

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp" master_ufo instance_ufo' EXIT

for weight in "${weights[@]}"; do
  file="distr/ttf/FiraCode-${weight}.ttf"

  echo "Making ${file}"
  fontmake -g FiraCode.glyphs -o ttf --output-path "${tmp}/FiraCode-${weight}.ttf" -i "Fira Code ${weight}"

  echo "TTFautohint ${file}"
  python -m ttfautohint --no-info --ignore-restrictions "${tmp}/FiraCode-${weight}.ttf" "${file}"
done
