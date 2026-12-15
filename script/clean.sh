#!/bin/bash
set -o errexit -o nounset -o pipefail
cd "$(dirname "$0")/.."

rm -rf distr/ttf master_ufo instance_ufo
rm -f Fira_Code_v*.zip SHA256SUMS
