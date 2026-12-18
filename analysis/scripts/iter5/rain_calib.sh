#!/bin/bash
# Yağmur kalibrasyonu: SHOT-011/012 pencerelerini render et, aynı ölçüm betiğiyle (rain_meas/rain_acf) referansla karşılaştır.
# Kullanım: bash rain_calib.sh TMPDIR   (build_measured_motion.py + export_timeline.py önce çalıştırılmış olmalı)
T=$1; R=$(cd "$(dirname "$0")/../../.." && pwd); mkdir -p $T/a $T/b; cd $R/reconstruction/threejs
node render.mjs --frames 600-650 --png $T/a >/dev/null 2>&1 &
node render.mjs --frames 650-700 --png $T/b >/dev/null 2>&1 &
wait
ffmpeg -v error -y -framerate 30 -start_number 600 -i $T/a/t_%06d.png -c:v libx264 -crf 18 -pix_fmt yuv420p $T/a.mp4
ffmpeg -v error -y -framerate 30 -start_number 650 -i $T/b/t_%06d.png -c:v libx264 -crf 18 -pix_fmt yuv420p $T/b.mp4
cd $R
# a.mp4 kare 0 = 600 ; b.mp4 kare 0 = 650 -> ölçüm betiği tek video bekler: ikisini birleştir (600-700)
ffmpeg -v error -y -i $T/a.mp4 -i $T/b.mp4 -filter_complex "[0:v]trim=end_frame=50[x];[x][1:v]concat=n=2:v=1:a=0" -c:v libx264 -crf 18 $T/ab.mp4
python3 analysis/scripts/iter5/rain_meas.py $T/ab.mp4 $T/rain_out.json 600 2>&1 | tail -2
python3 analysis/scripts/iter5/rain_acf.py $T/ab.mp4 - 600 2>&1 | tail -2
