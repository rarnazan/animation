#!/bin/bash
# Iterasyon 4 ablasyon: hareket karelerini (timeline mot != null) her bayrak konfigürasyonuyla PNG olarak render eder.
# Kullanım: bash analysis/scripts/iter4/run_ablation.sh OUTDIR FRAMES_FILE
OUT=$1; FR=$(cat $2); cd "$(dirname "$0")/../../../reconstruction/threejs"
ALL='"lip":true,"idle":true,"cyc":true,"chin":true,"step":true,"push":true,"lean":true,"bal":true,"expr":false'
run(){ name=$1; ov=$2; node render.mjs --frames "$FR" --png "$OUT/$name" --override "{\"groups\":{$ov}}" >"$OUT/$name.log" 2>&1; }
mkdir -p "$OUT"
run none '"lip":false,"idle":false,"cyc":false,"chin":false,"step":false,"push":false,"lean":false,"bal":false,"expr":false' &
run all "$ALL" &
run no_lip "$ALL,\"lip\":false" &
wait
run no_idle "$ALL,\"idle\":false" &
run no_cyc "$ALL,\"cyc\":false,\"chin\":false" &
run no_step "$ALL,\"step\":false" &
wait
run no_push "$ALL,\"push\":false" &
run no_lean "$ALL,\"lean\":false" &
run no_bal "$ALL,\"bal\":false" &
wait
echo done > "$OUT/DONE"
