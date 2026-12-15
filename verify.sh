#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH="$PWD/DexJoCo/dexjoco1/src"
export PYTHONDONTWRITEBYTECODE=1 MUJOCO_GL="${MUJOCO_GL:-egl}" OPENBLAS_NUM_THREADS=1
python=${PYTHON:-.venv312/bin/python}
check_source() {
    test "$(git -C DexJoCo rev-parse HEAD)" = "1f877edf4ff00e5ae6ab2afc1083e0e8db01ad6a"
    test -z "$(git -C DexJoCo status --porcelain)"
}
check_source
"$python" -m pytest -q -p no:cacheprovider test_control.py \
    DexJoCo/dexjoco1/tests/test_{assembly,hanoi,microwave,photograph,ipad,mouse,glasses,hammer,bucket,tongs,water_plant,initial_hand_joint,actions,controllers}.py
check_source
