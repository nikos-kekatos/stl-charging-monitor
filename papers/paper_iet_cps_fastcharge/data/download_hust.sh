#!/bin/sh
# HUST (Ma et al. 2022, Energy Environ. Sci., doi:10.1039/D2EE01676A), data doi:10.17632/nsc7hnsg4s, CC BY 4.0.
# our_data.zip, 1,188,136,932 bytes, 77 pandas pickles. Load only with experiments/hust_npz.py (restricted unpickler).
set -e
cd "$(dirname "$0")/raw/hust"
curl -L -C - -A "research-client" -o our_data.zip \
  'https://data.mendeley.com/public-files/datasets/nsc7hnsg4s/files/484195b9-8559-4ec2-bac2-8491d4ac01d8/file_downloaded'
test "$(stat -f %z our_data.zip 2>/dev/null || stat -c %s our_data.zip)" = 1188136932 && echo "size ok"
