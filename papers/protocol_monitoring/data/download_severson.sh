#!/bin/sh
# Severson et al. 2019 (Nature Energy) batch files from data.matr.io (CC BY 4.0).
# File ids resolve via /1/api/v1/file/<id>/download -> assetstore. Resumable (-C -).
set -e
cd "$(dirname "$0")/raw"
get() { curl -sSL -C - --retry 5 -o "$2" "https://data.matr.io/1/api/v1/file/$1/download"; }
get 5c86c0b5fa2ede00015ddf66 2017-05-12_batchdata_updated_struct_errorcorrect.mat
get 5c86bf13fa2ede00015ddd82 2017-06-30_batchdata_updated_struct_errorcorrect.mat
get 5c86bd64fa2ede00015ddbb2 2018-04-12_batchdata_updated_struct_errorcorrect.mat
shasum -a 256 *.mat > SHA256SUMS.txt
