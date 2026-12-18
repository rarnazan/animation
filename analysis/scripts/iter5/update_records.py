#!/usr/bin/env python3
"""İterasyon 5 kayıt güncelleyici (manifest v5, deviations it5, validation_report history). Yalnız ölçülen değerler (O-7). Idempotent değil:
önce yedeklerden (scratchpad man/dev/rep it4) geri yüklemek gerekir; 'iteration' zaten 5 ise çıkar."""
import json, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
J = lambda p: json.load(open(os.path.join(ROOT, p), encoding="utf-8"))
def W(p, d): json.dump(d, open(os.path.join(ROOT, p), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
met, met4 = J("validation/metrics.json"), J("validation/metrics_iter4.json")
ev4, ev5 = J("validation/iter5_eval_iter4.json")["summary"], J("validation/iter5_eval_final.json")["summary"]
mot5, base = J("validation/iter5_motion.json")["summary"], J("validation/iter5_baseline_motion.json")["summary"]
abl, eb, ms = J("validation/iter5_ablation.json"), J("validation/iter5_energy_budget.json"), J("validation/iter5_measured_motion_summary.json")
cf, chf = J("validation/iter5_camera_fidelity.json"), J("validation/iter5_char_fidelity.json")
M = lambda m: {k: m[k] for k in ("ssim_ffmpeg_all", "ssim_gray_mean", "psnr_ffmpeg_avg_db", "palette_distance_rgb", "motion_energy_correlation")}
applied = [k for k, v in ms["camera_shots"].items() if v["camera_applied"]]; scale_ok = [k for k, v in ms["camera_shots"].items() if v.get("scale_applied")]
rat = lambda s: {"bg": round(s["bg_ratio"], 3), "char": round(s["char_ratio"], 3), "moving_px": round(s["movpx_ratio"], 3), "temporal_r_full": round(s["temporal_r_full"], 3), "temporal_r_bg": round(s["temporal_r_bg"], 3), "temporal_r_char": round(s["temporal_r_char"], 3)}
IT5 = {"iteration": 5, "baseline_iter4": {"compare_py": M(met4), **rat(ev4)}, "final_iter5": {"compare_py": M(met), **rat(ev5)}, "motion_ratio_py": {"baseline": {k: round(base[k], 3) for k in ("bg_ratio", "char_ratio", "movpx_ratio")}, "final": {k: round(mot5[k], 3) for k in ("bg_ratio", "char_ratio", "movpx_ratio")}},
       "ablation": abl["group_contribution_vs_all_on"], "env_split": abl["env_split_shot011_012"], "energy_budget_percent": eb["overall_percent_of_raw"],
       "camera_fidelity_corr_tx_ty_a_b": cf["summary_mean_corr_over_applied_shots"], "char_fidelity_corr": chf["mean_corr_tx_ty_rot_over_roles_shots"]}
# manifest
m = J("reconstruction/reconstruction_manifest.json"); m["version"] = 5; m["iteration"] = 5
m["pipeline"] = [p for p in m["pipeline"] if "iter5" not in p] + [
    "analysis/scripts/iter5/{cam_path,energy_budget,char_stats,rain_meas,rain_acf,build_measured_motion}.py -> reconstruction/threejs/measured_motion.json (+ validation/iter5_rain_params.json)",
    "reconstruction/threejs/export_timeline.py: frames[].cam2/chm/flash + timeline.rain; scene.js makeCamera (ölçek/öteleme/roll), drawRain, flash kazancı; chars.js ölçülen rol eğrileri",
    "analysis/scripts/iter5/{eval_video,temporal_corr,motion_ratio,camera_fidelity,char_fidelity,env_ablate,update_dna,update_records}.py"]
m["motion_iter5"] = {"iteration": 5, "flags": J("reconstruction/threejs/motion_config.json")["groups"], "measured": IT5,
    "produced": [
     {"id": "CAM-PATH-001", "how": "ölçülen kamera yolu: ölçek (kapalı çevrim k), öteleme, roll", "shots_applied": applied, "shots_scale_applied": scale_ok, "flag": "cam/camS/camT/camR", "confidence": "measured (ölçek eşlemesi inferred_low)"},
     {"id": "MOT-CHRC-001", "how": "rol başına ölçülen rijit karakter eğrileri (>~1 Hz), iter4 eylem pencerelerinde kapalı", "flag": "chm", "confidence": "measured; common-mode değil rol başına"},
     {"id": "ENV-RAIN-001", "how": "ekran uzayı çizgi yağmuru: ölçülen yön 106.8°, uzunluk 54/64 px, kalınlık 2.2 px; sayı/alfa render ölçümüyle kalibre", "flag": "rain", "confidence": "measured + inferred_low (sayı/alfa)"},
     {"id": "ENV-FLSH-001", "how": "SHOT-011 şimşek: ölçülen kare parlaklığı eğrisi pozlama kazancı", "flag": "flash", "confidence": "measured"}],
    "hypotheses_added": ["cam ölçek eşlemesi: k derinlik oranı iter4 renderından (inferred_low)", "yağmur çizgi sayısı/alfa render kalibrasyonu (inferred_low)", "karakter eğrisi band sınırı 31 kare (inferred_low)"],
    "not_applied_measured": [
     {"item": "Karakter çizgi titremesi (MOT-BOIL-001)", "reason": "genlik ölçüldü, desen bilinmiyor; rastgele gürültü sahte enerji olurdu"},
     {"item": "Kamera yolu SHOT-001/003/010/011/012/013/014/015", "reason": "baskın hareketli nesne/yağmur: kestirim güvenilmez (inlier/geçerlilik eşiği)"},
     {"item": "Kamera SHOT-006/024/025 ölçek ve ölçeğe bağlı öteleme/dönme", "reason": "render proxy derinlik düzeni referanstan çok farklı (k>3 / Sc>1.4); SHOT-024'te yalnız öteleme+dönme denenince palet/SSIM bozuldu"},
     {"item": "Yükselen plakalar/kanca (SHOT-002/003), kement, yaprak/şemsiye, maket (ortam enerjisi ölçüldü)", "reason": "yörünge eğrisi ölçülmedi, proxy kadrajı referansla eşleşmiyor"}]}
m["self_check"] = {**m["self_check"], **{k: met[k] for k in ("ssim_ffmpeg_all", "psnr_ffmpeg_avg_db", "ssim_gray_mean", "motion_energy_correlation", "palette_distance_rgb")}}
m["render_log"] = {**m["render_log"], **{k: J("reconstruction/threejs/render_log.json")[k] for k in ("render_seconds", "sec_per_frame")}}
m["previous_iteration_output"] = "output/render_three_iter4.mp4 (+ _silent)"
W("reconstruction/reconstruction_manifest.json", m)
# deviations
d = J("validation/deviations.json"); d["iteration"] = 5; dv = {x["id"]: x for x in d["deviations"]}
dv["DEV-002"]["iteration5_note"] = (f"Ölçüm odaklı iterasyon: enerji bütçesi (kamera %{eb['overall_percent_of_raw']['cam']}, paralaks %{eb['overall_percent_of_raw']['par']}, karakter %{eb['overall_percent_of_raw']['char']}, yağmur %{eb['overall_percent_of_raw']['rain']}, listeli ortam %{eb['overall_percent_of_raw']['env']}, açıklanamayan %{eb['overall_percent_of_raw']['unx']}). "
    f"Oranlar (çıktı/ref): arka plan {base['bg_ratio']:.2f}->{mot5['bg_ratio']:.2f}, karakter bandı {base['char_ratio']:.2f}->{mot5['char_ratio']:.2f}, hareketli piksel {base['movpx_ratio']:.2f}->{mot5['movpx_ratio']:.2f}; sahne içi enerji eğrisi korelasyonu {ev4['temporal_r_full']:.2f}->{ev5['temporal_r_full']:.2f}. Hâlâ referansın yarısı: SHOT-003/010/013-015 (kamera ölçülemedi, plaka/küre), karakter titremesi (desen bilinmiyor). DEV-002 açık.")
dv["DEV-002"]["measurement"]["iteration_5"] = IT5
dv["DEV-003"]["iteration5_note"] = "iter5'te değiştirilmedi (ifade kapalı)."
new = json.loads(json.dumps(dv["DEV-002"]))
for k in list(new):
    if k.startswith("iteration") and k != "iteration": new.pop(k, None)
new["measurement"] = {"iteration_5": IT5}
new.update({"id": "DEV-018", "area": "yağmur çizgileri vs genel SSIM (iter5 değiş tokuşu)", "status": "open",
  "deviation": f"Ölçülen yoğun yağmur (011/012) ve şimşek hareket enerjisini/uyumu artırdı ama rastgele konumlu çizgiler yapısal benzerliği düşürüyor: ffmpeg SSIM {abl['group_contribution_vs_all_on']['env(rain+flash)']['ssim_ffmpeg']:+.4f}, gri SSIM {abl['group_contribution_vs_all_on']['env(rain+flash)']['ssim_gray']:+.4f} (tüm videoda); 011/012'de rain gri SSIM -0.006/-0.004, flash +0.0003. Bayrak AÇIK bırakıldı (düşüş <%1, hareket şikâyeti birincil); motion_config.json groups.rain=false ile kapatılabilir.",
  "root_cause": "yağmur kare-bağımsız rastgele (faz korelasyonu tabanda); konumlar taklit edilemez, yalnız istatistik uygulanır", "affected_module": "ENV-RAIN-001", "correction": "yok (konumlar ölçülemez); karar kullanıcıya"})
dv["DEV-018"] = new
d["deviations"] = list(dv.values()); d["note"] = d.get("note", "") + " | it5: DEV-002 yalnız ölçüme göre açık; DEV-018 eklendi."
W("validation/deviations.json", d)
# report
r = J("validation/validation_report.json"); r["version"] = 5; r["iteration"] = 5
r["history"].append({"iteration": 5, "ssim_ffmpeg_all": met["ssim_ffmpeg_all"], "ssim_gray_mean": met["ssim_gray_mean"], "psnr_db": met["psnr_ffmpeg_avg_db"], "palette_distance_rgb": met["palette_distance_rgb"], "motion_energy_corr": met["motion_energy_correlation"],
  "cuts_matched": "24/24", "renderer": "three.js 0.187.0", "motion_ratio_bg": round(mot5["bg_ratio"], 3), "motion_ratio_char": round(mot5["char_ratio"], 3), "motion_ratio_moving_px": round(mot5["movpx_ratio"], 3), "temporal_r_within_shot": round(ev5["temporal_r_full"], 3),
  "note": "iterasyon 5: ölçülen kamera yolu + rol eğrileri + yağmur/şimşek; kaynak: tools/compare.py + analysis/scripts/iter5/*"})
r["stop_recommended"] = False
r["stop_reason"] = f"iterasyon 5/5 (limit): gri SSIM {met4['ssim_gray_mean']}->{met['ssim_gray_mean']}, ffmpeg SSIM {met4['ssim_ffmpeg_all']}->{met['ssim_ffmpeg_all']} (<%1 değişim); hareket oranları ve zamansal uyum belirgin arttı (bkz. history)."
r["summary"] = r["summary"] if not isinstance(r["summary"], str) else r["summary"] + " | it5: hareket ölçümü ve uygulaması, bkz. validation/iter5_*.json"
W("validation/validation_report.json", r)
print("kayıtlar yazıldı")
