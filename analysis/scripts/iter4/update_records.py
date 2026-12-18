#!/usr/bin/env python3
"""Iterasyon 4 kayıt güncelleyici. Girdi: validation/metrics_iter4.json (tools/compare.py), iter4_video_render_three*.json (measure.py video),
iter4_ablation.json, iter4_face_ssim.json, reconstruction/threejs/{render_log.json,motion_timeline.py}. Yalnız ölçülen değerleri yazar (O-7)."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "..", "reconstruction", "threejs"))
import motion_timeline as MT
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
J = lambda p: json.load(open(os.path.join(ROOT, p), encoding="utf-8"))
def W(p, d): json.dump(d, open(os.path.join(ROOT, p), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
met, met3 = J("validation/metrics_iter4.json"), J("validation/metrics_iter3.json")
v4, v3 = J("validation/iter4_video_render_three.json"), J("validation/iter4_video_render_three_iter3.json")
vON, vOFF = J("validation/iter4_video_render_three_exprON.json"), J("validation/iter4_video_render_three_exprOFF.json")
mON, mOFF = J("validation/metrics_iter4_exprON.json"), J("validation/metrics_iter4_exprOFF.json")
abl, face = J("validation/iter4_ablation.json")["configs"], J("validation/iter4_face_ssim.json")["results"]
rlog = J("reconstruction/threejs/render_log.json")
G = J("reconstruction/threejs/motion_config.json")["groups"]
M = lambda m: {"ssim_ffmpeg_all": m["ssim_ffmpeg_all"], "ssim_gray_mean": m["ssim_gray_mean"], "psnr_db": m["psnr_ffmpeg_avg_db"], "palette_distance_rgb": m["palette_distance_rgb"], "motion_energy_corr": m["motion_energy_correlation"]}
vs = lambda v: {"within_shot_motion_energy_ratio": v["motion_ratio"], "within_shot_motion_corr_excl_cuts": v["motion_corr"], "ssim_gray_160": v["ssim_gray"], "windows": v["windows"]}
abl_s = {k: {"ssim_gray": v["ssim_gray"], "motion_ratio": v["motion_ratio"], "motion_corr": v["motion_corr"]} for k, v in abl.items()}
ABL_NOTE = ("yalnız hareketli kareler (timeline mot!=null + önceki kare, 526 kare), ifade kapalı, leave-one-out; none = tüm hareket grupları kapalı. "
            "idle bu ablasyonda AÇIK idi (sonra kapatıldı).")

# ---- manifest
m = J("reconstruction/reconstruction_manifest.json"); m["version"] = 4; m["iteration"] = 4
m["pipeline"] = [p for p in m["pipeline"] if "update_records" not in p] + [
    "reconstruction/threejs/motion_timeline.py (export_timeline.py içe aktarır) -> timeline.json frames[].mot (MOT-*/CHR-* DNA parametreleri)",
    "reconstruction/threejs/motion_config.json (grup bayrakları) + chars.js (rig/hareket çizimi) + scene.js (tahta açısı MOT-BAL/PUSH)",
    "analysis/scripts/iter4/{run_ablation.sh,measure.py,face_ssim.py,update_records.py}"]
m["motion"] = {
    "iteration": 4, "generator": "reconstruction/threejs/motion_timeline.py", "flags": "reconstruction/threejs/motion_config.json (R.overrides.groups ile ezilir)",
    "flags_final": G,
    "produced": [
        {"id": "MOT-LIP-001", "how": "konuşan karakterde kelime damgalarına göre açık/kapalı ağız, 10.4 değişim/s (2-3 kare tutuş)", "flag": "lip", "on": G["lip"]},
        {"id": "MOT-IDLE-001", "how": "kafa/gövde gürültü salınımı std 0.005 kafa genişliği", "flag": "idle", "on": G["idle"],
         "why_off": "DNA'ya göre 'ölçülebilir idle yok' (ölçüm gürültü tabanı); alt-piksel kaymalar kenar kırpışması üretip enerjiyi yapay şişiriyor ve hareket korelasyonunu düşürüyor (ablasyon)"},
        {"id": "MOT-CYC-001", "how": "SHOT-010 parmak ucu yürüyüş: dip karelerinde baş çökmesi, bacak salınımı, ekran kayması", "flag": "cyc", "on": G["cyc"]},
        {"id": "CHR-EXPR-009", "how": "SHOT-010 patron elini çenede (ekranda sol kol)", "flag": "chin", "on": G["chin"]},
        {"id": "MOT-STEP-001", "how": "k975-995 ölçülen kafa x/y yörüngesi + ayak kaldırma", "flag": "step", "on": G["step"]},
        {"id": "MOT-PUSH-001", "how": "mühendis kolu (bükük/uzanma/temas/çekilme k1030-1046), mühendis takibi, patron kayması -0.032 W", "flag": "push", "on": G["push"]},
        {"id": "MOT-LEAN-001", "how": "ölçülen eğilme eğrisi (zıt yön, kollar açık)", "flag": "lean", "on": G["lean"]},
        {"id": "MOT-BAL-001", "how": "ölçülen tahta açısı (SHOT-018) + MOT-PUSH-001 tahta açısı (SHOT-017)", "flag": "bal", "on": G["bal"]},
        {"id": "MOT-RULE-001", "how": "on ones: her karede yeni poz; ağız tutuşu 2-3 kare", "on": True},
        {"id": "MOT-TRANS-001", "how": "tahta açısı kesim sürekliliği ölçülen örneklerle (k1046 10.7 -> k1047 13.5)", "on": True},
        {"id": "CHR-RIG-001/CHR-CONS-001", "how": "canvas 2D kart içinde bacak/kol/kafa hiyerarşisi (gövde sert, yüz hep önden, kafa gövdeye kilitli); gerçek kemik/IK yok", "on": True},
        {"id": "CHR-EXPR-001..009", "how": "ifade çizelgesi", "flag": "expr", "on": G["expr"], "why_off": "açık/kapalı ölçümü: gri SSIM -0.002, yüz SSIM (yaklaşık) 0.0673 -> 0.0557, ffmpeg SSIM/PSNR hafif düşüş; palet +0.29 iyileşme. DEV-003 açık."}],
    "hypotheses": MT.HYP,
    "measured": {"iter3": {"compare_py": M(met3), "video": vs(v3)}, "iter4_final": {"compare_py": M(met), "video": vs(v4)},
                 "expr_on_idle_on": {"compare_py": M(mON), "video": vs(vON)}, "expr_off_idle_on": {"compare_py": M(mOFF), "video": vs(vOFF)},
                 "ablation_motion_frames": abl_s, "ablation_note": ABL_NOTE, "face_ssim_approx": face},
    "files": ["reconstruction/threejs/motion_timeline.py", "reconstruction/threejs/motion_config.json", "reconstruction/threejs/chars.js", "reconstruction/threejs/scene.js",
              "reconstruction/threejs/chars_iter3.js.bak (iter3 yedeği)", "validation/iter4_ablation.json", "validation/iter4_face_ssim.json", "validation/side_by_side/iter4_m1.jpg"]}
m["not_reproduced"] = [x for x in m["not_reproduced"] if not x["item"].startswith("Karakter rig") and not x["item"].startswith("Dudak")] + [
    {"item": "Gerçek rig/IK, maket bükülmesi (MOT-BEND-001), jest hareketleri, göz kırpma (DNA'da yok)", "reason": "yalnız asgari 2D kart rig'i; DNA'da ölçülmeyen hareket eklenmedi"},
    {"item": "Dudak fonem senkronu", "reason": "MOT-LIP-001 phoneme_sync=false; flap kelime aralığında, ses RMS korelasyonu 0.33-0.37 ölçülen düzeyde"}]
m["output"] = {**m["output"], "ffprobe_render": m["output"]["ffprobe_render"]}
m["render_log"] = {**m["render_log"], "render_seconds": rlog["render_seconds"], "sec_per_frame": rlog["sec_per_frame"]}
m["self_check"] = {**m["self_check"], "ssim_ffmpeg_all": met["ssim_ffmpeg_all"], "psnr_ffmpeg_avg_db": met["psnr_ffmpeg_avg_db"], "ssim_gray_mean": met["ssim_gray_mean"],
                   "motion_energy_correlation": met["motion_energy_correlation"], "palette_distance_rgb": met["palette_distance_rgb"]}
W("reconstruction/reconstruction_manifest.json", m)

# ---- deviations
d = J("validation/deviations.json"); d["iteration"] = 4
dv = {x["id"]: x for x in d["deviations"]}
it4 = {"tool": "analysis/scripts/iter4/measure.py video (iter3 ile aynı formül) + tools/compare.py", "iter3": vs(v3), "iter4": vs(v4), "compare_py_corr": [met3["motion_energy_correlation"], met["motion_energy_correlation"]]}
dv["DEV-002"]["iteration4_note"] = ("Karakter hareketleri DNA'dan uygulandı (lip, cyc+chin, step, push, lean, bal; idle ve expr bayrakla KAPALI). Sahne içi hareket enerjisi oranı "
    f"{v3['motion_ratio']} -> {v4['motion_ratio']} (kesim hariç korelasyon {v3['motion_corr']} -> {v4['motion_corr']}); hedefe uzak. Hareketli karelerde (526) oran {abl['none']['motion_ratio']} -> {abl['no_idle']['motion_ratio']} (none vs all-idle'sız yaklaşık). "
    "Zamanlama pencereleri: STEP korelasyon 0.402->0.906, PUSH 0.256->0.927, CYC 0.207->0.535 (ablasyon), LEAN/BAL 0.539->0.671; LIP penceresi korelasyonu iyileşmedi.")
dv["DEV-002"]["measurement"]["iteration_4"] = it4
dv["DEV-002"]["status"] = "open"
dv["DEV-012"]["iteration4_note"] = "MOT-STEP/PUSH/LEAN/BAL uygulandı; tahta açısı ölçülen örneklerle. Pencere hareket enerjisi korelasyonları: STEP 0.402->0.906, PUSH 0.256->0.927, LEAN/BAL 0.539->0.671. Gövde-PCA eğim korelasyonu (rea_compare.py) bu iterasyonda yeniden ÖLÇÜLMEDİ; MOT-BEND-001 (maket bükülmesi) ve gerçek rig yok."
dv["DEV-012"]["measurement"]["iteration_4"] = {"windows_iter3": v3["windows"], "windows_iter4": v4["windows"], "tool": "analysis/scripts/iter4/measure.py video"}
dv["DEV-003"]["iteration4_note"] = "İfadeler Three.js'de yeniden denendi (tam render açık/kapalı): kapalı bırakıldı."
dv["DEV-003"]["measurement"]["iteration_4"] = {"expr_on": {"compare_py": M(mON), "face_ssim_approx": face["exprON_idleON"]}, "expr_off": {"compare_py": M(mOFF), "face_ssim_approx": face["exprOFF_idleON"]},
    "note": "yüz kutusu yaklaşık (dolly merkezden, paralaks/sarsıntı yok); karar: gri SSIM -0.002 ve yüz SSIM düşüşü > palet kazancı 0.29"}
new = json.loads(json.dumps(dv["DEV-002"]))
for k in ("iteration3_note", "iteration4_note"): new.pop(k, None)
new.update({"id": "DEV-017", "area": "dudak hareketi zamanlaması (MOT-LIP-001)",
    "deviation": f"Dudak flap'i uygulandı ama k1170-1382 penceresinde hareket enerjisi korelasyonu iyileşmedi ({v3['windows']['MOT-LIP-001']['corr']} -> {v4['windows']['MOT-LIP-001']['corr']}); referans enerji tepesi k{v4['windows']['MOT-LIP-001']['ref_peak_frame']}, çıktıda k{v4['windows']['MOT-LIP-001']['out_peak_frame']}. Yüz bölgesi SSIM (yaklaşık) lip penceresinde {face['iter3']['face_ssim_lip_window_1170_1382']} -> {face['iter4_final']['face_ssim_lip_window_1170_1382']}.",
    "measurement": {"iter3": v3["windows"]["MOT-LIP-001"], "iter4": v4["windows"]["MOT-LIP-001"], "face_ssim_approx": face, "tool": "analysis/scripts/iter4/measure.py + face_ssim.py"},
    "root_cause": "DNA phoneme_sync=false, lag [-3,5] tutarsız: flap fazı ölçülmedi (HYP.lip_hold_pattern hypothesis); referans enerji tepesi (k1278) muhtemelen ağız dışı hareketten (gövde/kafa) geliyor, DNA'da ölçülmedi.",
    "affected_module": "dna/motion_dna.json", "affected_components": ["MOT-LIP-001", "MOT-IDLE-001", "MOT-RULE-001"],
    "fix": "motion agent: lip penceresinde ağız dışı hareketi (kafa/gövde) ve ağız açıklığı eğrisini referans karelerden ölç.", "status": "open", "severity_rank": 17,
    "fixability": "partially_fixable", "dna_root_cause": "yes", "graph_check_seeds": ["MOT-LIP-001"], "evidence": [{"source": "tool", "ref": "validation/iter4_video_render_three.json", "note": "pencere ölçümü"}]})
d["deviations"].append(new)
d["note"] = d["note"] + " | Iterasyon 4: karakter hareketleri (DEV-002/012 kısmi), DEV-003 ifade yeniden denendi (kapalı), yeni DEV-017."
W("validation/deviations.json", d)

# ---- report
r = J("validation/validation_report.json"); r["version"] = 4; r["iteration"] = 4
r["metrics_file"] = "validation/metrics.json"
r["history"].append({"iteration": 4, **M(met), "improvement_ssim_pct": round((met["ssim_gray_mean"] / met3["ssim_gray_mean"] - 1) * 100, 3), "cuts_matched": "24/24", "renderer": "three.js 0.187.0",
    "within_shot_motion_energy_ratio": v4["motion_ratio"], "within_shot_motion_corr_excl_cuts": v4["motion_corr"],
    "note": "iterasyon 4: karakter hareketleri; genel metrikler pratikte değişmedi, sahne içi hareket oranı 0.27->0.28, pencere korelasyonları STEP/PUSH/CYC/LEAN belirgin arttı, kesim hariç korelasyon 0.511->0.499 (hafif düştü); kaynak: tools/compare.py + analysis/scripts/iter4/measure.py"})
r["summary"]["measured_scores"].update({"ssim_ffmpeg_all": met["ssim_ffmpeg_all"], "ssim_gray_mean": met["ssim_gray_mean"], "psnr_db": met["psnr_ffmpeg_avg_db"], "palette_distance_rgb": met["palette_distance_rgb"],
    "motion_energy_corr": met["motion_energy_correlation"], "motion_energy_corr_excluding_cuts": v4["motion_corr"], "within_shot_motion_energy_ratio": v4["motion_ratio"]})
r["summary"]["deviation_count"] = len(d["deviations"])
r["summary"]["iteration_4"] = {"ablation": abl_s, "ablation_note": ABL_NOTE, "windows": v4["windows"], "face_ssim_approx": face}
r["stop_reason"] = "iterasyon 4/5: gri SSIM değişimi %.3f%% (< %%1); iter3 artışı %%23. İki ardışık <%%1 koşulu henüz sağlanmadı. Hareket pencere ölçümleri iyileşti, sahne içi hareket oranı 0.27 -> %s." % ((met["ssim_gray_mean"] / met3["ssim_gray_mean"] - 1) * 100, v4["motion_ratio"])
r["artifacts"] = r.get("artifacts", []) + ["validation/iter4_ablation.json", "validation/iter4_face_ssim.json", "validation/iter4_video_render_three.json", "validation/side_by_side/iter4_m1.jpg"] if isinstance(r.get("artifacts"), list) else r.get("artifacts")
W("validation/validation_report.json", r)
print("ok")
