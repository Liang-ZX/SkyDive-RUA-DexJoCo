#!/usr/bin/env bash
# Run in a shell with the server's network environment already enabled.
set -euo pipefail
cd "$(dirname "$0")"
ref=1f877edf4ff00e5ae6ab2afc1083e0e8db01ad6a
if [ ! -e DexJoCo ]; then
    git init -q DexJoCo
    git -C DexJoCo remote add origin https://github.com/brave-eai/dexjoco.git
    git -C DexJoCo fetch --depth=1 origin "$ref"
    git -C DexJoCo checkout --detach FETCH_HEAD
fi
if [ "$(git -C DexJoCo rev-parse HEAD)" != "$ref" ] || [ -n "$(git -C DexJoCo status --porcelain)" ]; then
    echo "Expected an unmodified DexJoCo checkout at $ref. Existing files were left intact." >&2
    exit 1
fi
if [ ! -x .venv312/bin/python ]; then
    uv venv --python 3.12 .venv312
fi
uv pip install --python .venv312/bin/python -r requirements.txt
