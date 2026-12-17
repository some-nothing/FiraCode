#!/bin/bash
# Zips distr/ into Fira_Code_v<VERSION>.zip and writes SHA256SUMS.
# The version is read from the VERSION file, not from git.
set -o errexit -o nounset -o pipefail
cd "$(dirname "$0")/.."

VERSION="$(tr -d '[:space:]' < VERSION)"
FILE="Fira_Code_v${VERSION}.zip"
rm -f "$FILE" SHA256SUMS

(cd distr && zip -r -X "../${FILE}" ttf README.txt)
shasum -a 256 "$FILE" distr/ttf/*.ttf | tee SHA256SUMS
