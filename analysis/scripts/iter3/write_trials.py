#!/usr/bin/env python3
"""İterasyon 3 deneme kaydı -> validation/iter3_trials.json (O-7: yalnız ölçülmüş değerler; ölçülmeyen 'not_recorded').
Tam render değerleri analysis/scripts/iter3/per_shot_compare.py ve tools/compare.py çıktılarından,
örnek-kare değerleri analysis/scripts/iter3/sample_eval.py çıktılarından (konsoldan) aktarıldı."""
import json, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
trials = {
    "generator": "analysis/scripts/iter3/write_trials.py", "confidence": "measured",
    "baseline_iter2": {"ssim_ffmpeg_all": 0.454637, "psnr_db": 14.266299, "ssim_gray_mean": 0.238, "motion_energy_correlation": 0.7797, "palette_distance_rgb": 25.43,
                       "source": "validation/metrics_iter2.json"},
    "full_renders": [
        {"id": "R1", "change": "ilk Three.js sahnesi: anahtar ışık LGT-KEY-001 metnine göre arka-sağ-üst [0.55,1,-0.9], key 1.6 / hemi 1.1, pozlama döngüsü kazancı ~1'e çekiyor",
         "tool": "per_shot_compare.py", "ssim_gray_mean": "not_recorded", "psnr_mean": 13.045, "within_shot_motion_energy_ratio": 0.261,
         "within_shot_motion_corr_excl_cuts": 0.2779, "shots_improved_ssim_gray": 6, "shots_worse_ssim_gray": 19,
         "finding": "küre ön yüzü karanlık, zemin aşırı parlak (bölgesel gri ortalama ölçümü f1194: alt satır 94-137 vs ref 49-61)"},
        {"id": "R2", "change": "anahtar ışık sol-üst-ön [-0.8,0.9,0.7] (örnek kare taraması), key 3.5 / hemi 1.2, koyu zemin, kazanç yalnız sınır dışındaysa pozlama, gece emisif pencereler",
         "tool": "per_shot_compare.py", "ssim_gray_mean": 0.2386, "ssim_ffmpeg_mean": 0.4357, "psnr_mean": 13.407, "within_shot_motion_energy_ratio": 0.297,
         "within_shot_motion_corr_excl_cuts": 0.4732},
        {"id": "R3", "change": "+ '660 TON' etiketi küre yüzeyi kabuğu (penetrasyon düzeltmesi), iç mekân mavi duvar/ortam (LGT-AMB-001), oluk derinliği 0.985",
         "tool": "tools/compare.py", "ssim_ffmpeg_all": 0.450632, "psnr_db": 13.349434, "ssim_gray_mean": 0.2635, "motion_energy_correlation": 0.8069, "palette_distance_rgb": 35.27},
        {"id": "R4", "change": "+ dış mekân gök ışığı rengi baskın maviden, iç mekân ortam x1.5, key 3.5 -> 2.5 (örnek varyant F)", "tool": "tools/compare.py + per_shot_compare.py",
         "ssim_ffmpeg_all": 0.452526, "psnr_db": 13.401388, "ssim_gray_mean": 0.2719, "motion_energy_correlation": 0.8074, "palette_distance_rgb": 28.52,
         "shots_improved_ssim_gray": 17, "shots_worse_ssim_gray": 8, "within_shot_motion_energy_ratio": 0.271, "within_shot_motion_corr_excl_cuts": 0.5066,
         "median_per_shot_motion_corr": 0.159,
         "finding": "HATA: FG örtme çalışmıyordu (R1-R4): derinlik, depthTest kapalı tam-ekran geçişte gl_FragDepth ile yazılmak isteniyordu; GL'de derinlik testi kapalıyken "
                    "derinlik tamponu güncellenmez -> karakter bacakları masa/gişe tezgâhının önüne çiziliyordu (f415, f1515, f1610 görsel; iter2'de doğru katman sırası vardı)"},
        {"id": "R5", "change": "FG örtme düzeltmesi (ENV-LAYER-001/002 FG örtücüler katman 1 yalnız-derinlik geçişi; SHOT-024 turistleri ön kartta, EVT-EVENT-020) + "
                               "iç mekân ana ışık yönü [-0.5,0.35,1.0] (dış mekân [-0.8,0.9,0.7] korundu)", "tool": "tools/compare.py + per_shot_compare.py",
         "result_file": "validation/metrics.json, validation/iter3_measurements.json", "final": True},
    ],
    "sample_trials": {
        "method": "analysis/scripts/iter3/sample_eval.py: her 20. kare (83 kare; s2 için her 10. kare, 166 kare) PNG; gri SSIM (compare.py formülü), --ff: ffmpeg vf_ssim sabitleriyle 8x8/4 yerel SSIM (All=(4Y+U+V)/6), örnek palet (compare.py k-means)",
        "iter2_same_frames": {"ssim_gray": 0.2339, "local_ssim_all": 0.4509, "palette": 30.66},
        "rows": [
            {"id": "key_dir_x=+0.5 (sağ-üst-ön)", "ssim_gray": 0.1929, "n": 166},
            {"id": "key_dir_x=0.0", "ssim_gray": 0.2024, "n": 83},
            {"id": "key_dir_x=-0.4", "ssim_gray": 0.2196, "n": 83},
            {"id": "key_dir_x=-0.8 (seçildi)", "ssim_gray": 0.2328, "n": 83},
            {"id": "+gece emisif pencere, dar sokak", "ssim_gray": 0.2434, "n": 83},
            {"id": "+etiket kabuğu, mavi iç mekân", "ssim_gray": 0.2532, "local_ssim_all": 0.4295, "palette": 39.54, "n": 83},
            {"id": "çatı/sokak/gişe alt kümesi: taban", "local_ssim_all": 0.370, "iter2": 0.435, "n": 50},
            {"id": "alt küme: düz beton (lekesiz)", "local_ssim_all": 0.3708, "n": 50},
            {"id": "alt küme: oluk 0.95 -> 0.985", "local_ssim_all": 0.3892, "n": 50},
            {"id": "R3 durumu", "ssim_gray": 0.2683, "local_ssim_all": 0.4441, "palette": 32.09, "n": 83},
            {"id": "E: gök-mavi hemi + iç hemi x1.5", "ssim_gray": 0.2705, "local_ssim_all": 0.4445, "palette": 31.28, "n": 83},
            {"id": "F: E + key 2.5 (seçildi)", "ssim_gray": 0.277, "local_ssim_all": 0.446, "palette": 30.94, "n": 83},
            {"id": "G: E + key 1.8", "ssim_gray": 0.2816, "local_ssim_all": 0.4478, "palette": 34.51, "n": 83, "note": "palet kötüleşti -> seçilmedi"},
            {"id": "FG örtme A/B (masa/gişe shotları, 18 kare): A = R4 durumu", "ssim_gray": 0.1192, "local_ssim_all": 0.391, "palette": 43.9, "n": 18,
             "per_shot_ssim_gray": {"SHOT-007": 0.09, "SHOT-009": 0.138, "SHOT-024": 0.115, "SHOT-025": 0.084, "SHOT-026": 0.15}},
            {"id": "FG örtme B: tüm roller örtülür", "ssim_gray": 0.1133, "local_ssim_all": 0.3979, "palette": 42.64, "n": 18,
             "per_shot_ssim_gray": {"SHOT-007": 0.078, "SHOT-009": 0.125, "SHOT-024": 0.052, "SHOT-025": 0.104, "SHOT-026": 0.182},
             "note": "SHOT-024'te turistler de tezgâh arkasında kaldı; DNA (EVT-EVENT-020, ENV-OBS-010) turistleri önde, patronu arkada tanımlıyor"},
            {"id": "FG örtme C: SHOT-024 turistleri ön kartta (seçildi)", "ssim_gray": 0.1171, "local_ssim_all": 0.3966, "palette": 42.7, "n": 18,
             "per_shot_ssim_gray": {"SHOT-007": 0.078, "SHOT-009": 0.125, "SHOT-024": 0.069, "SHOT-025": 0.104, "SHOT-026": 0.182},
             "note": "DNA katman sırasına uygunluk için seçildi; gri SSIM -0.002 (karışık), yerel SSIM 5/5 shotta arttı"},
            {"id": "L0: FG örtme + R4 ışığı", "ssim_gray": 0.2758, "local_ssim_all": 0.4472, "palette": 31.58, "n": 83},
            {"id": "L1: her yerde ana ışık [-0.5,0.35,1.0]", "ssim_gray": 0.2844, "local_ssim_all": 0.448, "palette": 32.37, "n": 83,
             "note": "iç mekân shotlarında gri SSIM ort. ~+0.03, çatı shotlarında -0.04..-0.13 -> yalnız iç mekâna uygulandı"},
            {"id": "L2: yalnız iç mekân [-0.5,0.35,1.0] (seçildi, R5)", "ssim_gray": 0.2976, "local_ssim_all": 0.446, "palette": 30.35, "n": 83},
        ],
    },
    "light_direction_measurement": {"tool": "analysis/scripts/iter3/light_dir.py", "file": "validation/iter3_light_direction.json",
                                    "finding": "referans altın maske içi parlaklık sol taraf parlak (corr(x,luma) çatı -0.128, iç -0.147) ve dikey eğim ~0; R5 render sol parlak (doğru işaret) ama eğim daha güçlü ve üstten (corr_y ~-0.27)",
                                    "sample_png_check": {"L0": {"rooftop_xy": [-0.439, -0.278], "interior_xy": [-0.469, -0.409]}, "L1": {"rooftop_xy": [-0.374, -0.251], "interior_xy": [-0.488, -0.301]},
                                                         "reference": {"rooftop_xy": [-0.12, 0.021], "interior_xy": [-0.209, -0.038]}, "note": "83 örnek kare, scratchpad ldpng (light_dir.py ile aynı ölçü)"}},
    "determinism": {"method": "aynı 4 kare (120, 765, 1420, 1610) iki ayrı render.mjs çalıştırmasında PNG olarak üretildi", "result": "md5 4/4 aynı",
                    "video_vs_png_mean_abs_diff_k765": 1.76, "note": "fark H.264 crf18 + yuv420p sıkıştırmasından"},
    "sphere_ab_SHOT_013": {"tool": "analysis/scripts/iter3/sphere_ab.py", "frames": "711..776 her 3. (22 kare)",
                           "fallback_params": {"gold_iou": 0.18, "ssim_gray": 0.1027}, "measured_ENV_SPH_013": {"gold_iou": 0.1575, "ssim_gray": 0.1259},
                           "decision": "ölçüm karışık (IoU düşüyor, gri SSIM artıyor); iter2 kararı (geometry_applied=false, IoU'ya dayalı) korundu"},
}
json.dump(trials, open(os.path.join(ROOT, "validation/iter3_trials.json"), "w"), ensure_ascii=False, indent=1)
print("validation/iter3_trials.json")
