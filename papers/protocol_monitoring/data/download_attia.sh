#!/bin/sh
# Attia et al. 2020 (Nature) validation batch "batch9" (2019-01-24), 45 cells, four-step CC policies (CC BY 4.0).
# File id from https://data.matr.io/1/api/v1/edp/projects/5d80e633f405260001c0b60a/batches (2026-11-16). Resumable.
set -e
cd "$(dirname "$0")/raw"
get() { curl -sSL -C - --retry 5 -o "$2" "https://data.matr.io/1/api/v1/file/$1/download"; }
get 5dcef152110002c7215b2c90 2019-01-24_batchdata_updated_struct_errorcorrect.mat
shasum -a 256 2019-01-24_batchdata_updated_struct_errorcorrect.mat >> SHA256SUMS_attia.txt
