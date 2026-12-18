#!/bin/bash
# SHOT-011/012 (k605-709) için ortam grupları ablasyonu: rain/flash kombinasyonları PNG render + ölçüm (env_ablate.py).
# Kullanım: bash env_ablate.sh TMPDIR
T=$1; R=$(cd "$(dirname "$0")/../../.." && pwd); mkdir -p $T; cd $R/reconstruction/threejs
run(){ node render.mjs --frames 603-709 --png $T/$1 --override "{\"groups\":{$2}}" >/dev/null 2>&1; }
run none '"rain":false,"flash":false' &
run rain '"rain":true,"flash":false' &
run flash '"rain":false,"flash":true' &
run both '"rain":true,"flash":true' &
wait
cd $R; python3 analysis/scripts/iter5/env_ablate.py $T
