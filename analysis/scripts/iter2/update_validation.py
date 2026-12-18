"""İterasyon 2: deviations.json + validation_report.json + validation/iter2_measurements.json güncelle (yalnız ölçüm sonuçlarıyla)."""
import json, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _dna import *
SP = "/tmp/claude-0/s/029102691507/scratchpad/it2/"
J = lambda n: json.load(open(SP + n))
M1 = J("metrics_iter1.json"); M2 = load("validation/metrics.json")
head = J("head_eval.json"); ho = J("head_heldout.json"); cf = J("counter_fit.json"); fe = J("face_eval.json")
sa = J("abl_none.json"); sx = J("abl_expr_off.json"); ss = J("abl_sphere_off.json"); sh = J("abl_head_off.json")
sphb, spha = J("sph_eval_before.json")["summary"], J("sph_eval_after.json")["summary"]
shr, shb, sha = J("shake_ref.json"), J("shake_out_before.json"), J("shake_out_after.json")
cc_b = J("counter_compare_before.json")["summary"]; cc_a = json.load(open("/tmp/claude-0/s/029102691507/scratchpad/val/counter_compare.json"))["summary"]
obj_a = json.load(open("/tmp/claude-0/s/029102691507/scratchpad/val/obj_pos.json"))["summary"]
import numpy as np
def ser(d): return np.array([[x["dx"], x["dy"]] for x in d["offsets"] if 408 <= x["frame"] <= 412])
R, B, A = ser(shr), ser(shb), ser(sha)
shake = {"before": {"peak_dx_px180": float(np.abs(B[:, 0]).max()), "peak_dy_px180": float(np.abs(B[:, 1]).max()), "amp_ratio_out_over_ref": round(float(np.abs(B).max() / np.abs(R).max()), 2),
                    "corr_dx_k408_412": round(float(np.corrcoef(R[:, 0], B[:, 0])[0, 1]), 3), "corr_dy_k408_412": round(float(np.corrcoef(R[:, 1], B[:, 1])[0, 1]), 3),
                    "rmse_px180": round(float(np.sqrt(((R - B) ** 2).mean())), 3), "settled_frame_lt0.5px": shb["settled_frame_lt0.5px"]},
         "after": {"peak_dx_px180": float(np.abs(A[:, 0]).max()), "peak_dy_px180": float(np.abs(A[:, 1]).max()), "amp_ratio_out_over_ref": round(float(np.abs(A).max() / np.abs(R).max()), 2),
                   "corr_dx_k408_412": round(float(np.corrcoef(R[:, 0], A[:, 0])[0, 1]), 3), "corr_dy_k408_412": round(float(np.corrcoef(R[:, 1], A[:, 1])[0, 1]), 3),
                   "rmse_px180": round(float(np.sqrt(((R - A) ** 2).mean())), 3), "settled_frame_lt0.5px": sha["settled_frame_lt0.5px"]},
         "reference": {"peak_dx_px180": float(np.abs(R[:, 0]).max()), "peak_dy_px180": float(np.abs(R[:, 1]).max()), "settled_frame_lt0.5px": shr["settled_frame_lt0.5px"], "fit_tau": [shr["fit_dx"]["tau"], shr["fit_dy"]["tau"]]}}
sd = lambda m: {"ssim_gray_mean": m["ssim_gray_mean"], "ssim_ffmpeg_all": m["ssim_ffmpeg_all"], "psnr_db": m.get("psnr_ffmpeg_avg_db"), "palette_distance_rgb": m["palette_distance_rgb"], "motion_energy_corr": m["motion_energy_correlation"]}
per1 = {x["id"]: x["ssim_gray"] for x in M1["per_shot"]}; per2 = {x["id"]: x["ssim_gray"] for x in M2["per_shot"]}
worse = {k: [per1[k], per2[k]] for k in per1 if per2[k] < per1[k] - 0.005}
iter2 = {"iteration": 2, "metrics_before": sd(M1), "metrics_after": sd(M2), "improvement_ssim_pct": M2["improvement_ssim_pct"],
         "per_shot_median_before_after": [round(float(np.median(list(per1.values()))), 4), round(float(np.median(list(per2.values()))), 4)],
         "shots_ssim_below_0.10_before_after": [sum(v < .1 for v in per1.values()), sum(v < .1 for v in per2.values())],
         "per_shot_ssim_dropped_gt_0.005": worse,
         "ablation_ssim_gray_mean": {"final(all, DEV-003 reverted)": M2["ssim_gray_mean"], "with_expressions_on": sa["ssim_gray_mean"], "expr_off": sx["ssim_gray_mean"], "sphere_geometry_off": ss["ssim_gray_mean"], "head_scaling_off": sh["ssim_gray_mean"]},
         "DEV-009": shake, "DEV-004": {"in_sample_62frames": head, "held_out_84frames": ho},
         "DEV-005": {"held_out_gold_mask_iou_before": sphb, "after": spha, "obj_pos_after": obj_a}, "DEV-010": {"counter_compare_before": cc_b, "counter_compare_after": cc_a, "driver_fit": cf},
         "DEV-003": {"face_crop_eval": fe, "global_ssim_expr_on": sa["ssim_gray_mean"], "global_ssim_expr_off": sx["ssim_gray_mean"]}}
json.dump(iter2, open(os.path.join(ROOT, "validation/iter2_measurements.json"), "w"), indent=1, ensure_ascii=False)
dv = load("validation/deviations.json"); dv["iteration"] = 2
dv["note"] = dv["note"] + " | Iterasyon 2: DEV-009/004/010 fixed, DEV-005 open (kısmi iyileşme), DEV-003 regressed (geri alındı); ölçümler validation/iter2_measurements.json. Diğer sapmalara dokunulmadı."
D = {d["id"]: d for d in dv["deviations"]}
def upd(i, status, before, after, tool, fix_applied, extra_ev, components=None):
    d = D[i]; d["status"] = status
    d["measurement"]["iteration_2"] = {"before": before, "after": after, "tool": tool}
    d["iteration2_fix_applied"] = fix_applied
    d["evidence"] = d["evidence"] + extra_ev
upd("DEV-009", "fixed", shake["before"], shake["after"], "analysis/scripts/iter2/shake_fit.py (k407 tabanı, faz korelasyonu 180x320; ref vs render k408-412)",
    "PHY-SHAKE-001 yeniden ölçüldü (genlik 4.19 -> dx -1.80/dy +1.66 px@180, sönüm 11 kare -> tau 1.73, tek eksen -> dx+dy; physics_dna v2); MEC-FXS-001 parametreleri + formül varsayılanları güncellendi; render dy ekseni eklendi.",
    ["validation/iter2_measurements.json#DEV-009", "dna/physics_dna.json#PHY-SHAKE-001 (iterasyon 2 evidence), PHY-OBS-019"])
upd("DEV-004", "fixed", {"median_ratio_out_over_ref": ho["out_before"]["median"], "mean_abs_err_pct": ho["out_before"]["mean_abs_error_pct"] if "mean_abs_error_pct" in ho["out_before"] else ho["out_before"]["mean_abs_err_pct"], "within_10pct": ho["out_before"]["within10"], "n_frames": ho["out_before"]["n"], "set": "held-out"},
    {"median_ratio_out_over_ref": ho["out_after"]["median"], "mean_abs_err_pct": ho["out_after"]["mean_abs_err_pct"], "within_10pct": ho["out_after"]["within10"], "n_frames": ho["out_after"]["n"], "set": "held-out (HU'ya girdi olan 63 kareden bağımsız %10/40/60/90)",
     "in_sample": head["after"]["mean_abs_err_pct"], "in_sample_before": head["before"]["mean_abs_err_pct"]},
    "analysis/scripts/iter2/head_meas.py + head_eval.py (yüz-blob genişliği/kare yüksekliği, ref ve render aynı yöntem; 63 eğitim + 84 held-out kare)",
    "camera_dna (v2): CAM-SHOT-NNN (21 shot) head_w_frac_H, head_w_frac_H_predolly, head_cy_frac_H_predolly (ölçülmüş) eklendi; place_cast HU'yu kafa genişliğinden (blob ofseti 11.52 px kalibre), dikey konumu baş merkezinden türetir. Bilinen kalıntı: SHOT-024'te referans dolly max_scale'te kenetlenmiyor (kafa 0.091->0.117 H büyüyor), render sabit.",
    ["validation/iter2_measurements.json#DEV-004"])
upd("DEV-010", "fixed", {"mean_abs_diff_cm": cc_b["mean_abs_diff"], "max_abs_diff_cm": cc_b["max_abs_diff"], "exact_match": f"{cc_b['exact_match_frames']}/{cc_b['n']}", "first_gt34": cc_b["first_frame_gt34_out"], "ge91": cc_b["first_frame_ge_91_out"], "reach100": cc_b["first_frame_100_out"]},
    {"mean_abs_diff_cm": cc_a["mean_abs_diff"], "max_abs_diff_cm": cc_a["max_abs_diff"], "exact_match": f"{cc_a['exact_match_frames']}/{cc_a['n']}", "first_gt34": cc_a["first_frame_gt34_out"], "ge91": cc_a["first_frame_ge_91_out"], "reach100": cc_a["first_frame_100_out"],
     "reference": {"first_gt34": 717, "ge91": 746, "reach100": 754}}, "analysis/scripts/val/counter_compare.py (render pikselinden okunan değer vs referans) + analysis/scripts/iter2/counter_fit.py",
    "MEC-OSC-001: counter_bezier eklendi (MOT-CNT-001 cubic-bezier(0.5,0.3,0.5,0.7), hold k710-716, 38 kare); counter_from_x emekli (top-türevli sayaç ref'ten 3.5-4.3 cm sapıyordu); render sayacı bezier'den sürer. DNA (MOT-CNT-001) zaten doğruydu, değişmedi.",
    ["validation/iter2_measurements.json#DEV-010", "intelligence/mechanism_library.json#MEC-OSC-001 (unknowns/operation iterasyon 2)"])
upd("DEV-005", "open", {"held_out_gold_mask_iou": sphb["mean_iou_all"], "mean_abs_area_err": sphb["mean_abs_area_err"], "obj_pos_dy": 0.074, "obj_pos_dx": 0.035, "SHOT-022_sphere_area_out": 0.2992},
    {"held_out_gold_mask_iou": spha["mean_iou_all"], "mean_abs_area_err": spha["mean_abs_area_err"], "obj_pos_dy": obj_a["mean_abs_centroid_dy"], "obj_pos_dx": obj_a["mean_abs_centroid_dx"], "SHOT-022_sphere_area_out": 0.0008, "SHOT-022_sphere_area_ref": 0.0388},
    "analysis/scripts/iter2/sphere_fit.py eval (125 kare, %10-90) + analysis/scripts/val/obj_pos.py",
    "environment_dna (v2): 25 shot için ENV-SPH-NNN (varlık + RANSAC çember cx,cy,r, dolly öncesi) eklendi, dependency_graph'a kenarlar eklendi; render shot başına küre kullanır; SHOT-022'de küre çizilmez. 4 shotta (ENV-SPH-002/007/009/013) ölçülmüş geometri held-out IoU'yu düşürdüğü için geri alındı (yalnız varlık bayrağı). Durum 'open': IoU 0.43 (kısmi), SHOT-025/011/012/016 prop/mekân içeriği (kuyruk, pencere manzarası, kule/şehir, yağmur) bu iterasyonda kapsam dışı.",
    ["validation/iter2_measurements.json#DEV-005"])
upd("DEV-003", "regressed", {"face_crop_ssim": fe["expr_frames"]["ssim_expr_off"], "global_ssim_gray_mean": sx["ssim_gray_mean"], "state": "ifade kapalı (sabit nötr yüz)"},
    {"face_crop_ssim": fe["expr_frames"]["ssim_expr_on"], "global_ssim_gray_mean": sa["ssim_gray_mean"], "state": "ifade açık (DNA ifade seti, EVT-STATE çizelgesi)", "frames_face_improved": fe["expr_frames"]["frac_frames_improved_ssim"]},
    "analysis/scripts/iter2/face_eval.py (lead kafa kutusu 48x48 gri kırpma SSIM, 143 kare) + ablate.py (compare.py ile aynı global SSIM)",
    "Uygulandı: build_params.py CHR-EXPR-001..009 öğe sözlüğü + EVT-STATE/transkript/mimic çizelgesi, render.py draw_char ifade öğeleri (göz/kaş/ağız/ter). SONUÇ: yüz kırpma SSIM iyileşti (0.212->0.230) fakat genel ssim_gray_mean 0.2380 -> 0.2357 DÜŞTÜ (regresyon) => düzeltme GERİ ALINDI (params expressions.enabled=False; kod bayrak arkasında duruyor). Nedeni: ifade öğeleri (kaş, dişli ağız) referansla piksel hizalı değil, global SSIM'de ceza.",
    ["validation/iter2_measurements.json#DEV-003"])
save("validation/deviations.json", dv, indent=1)
# rapor
vr = load("validation/validation_report.json")
vr["iteration"] = 2; vr["version"] = vr.get("version", 1) + 1
prev = vr["history"][-1]
vr["history"].append({"iteration": 2, "ssim_ffmpeg_all": M2["ssim_ffmpeg_all"], "ssim_gray_mean": M2["ssim_gray_mean"], "psnr_db": M2["psnr_ffmpeg_avg_db"], "motion_energy_correlation": M2["motion_energy_correlation"],
                      "palette_distance_rgb": M2["palette_distance_rgb"], "cuts_matched": "24/24", "improvement_ssim_pct": M2["improvement_ssim_pct"],
                      "note": "iterasyon 2: DEV-009/004/010 fixed, DEV-005 kısmi (open), DEV-003 regressed (geri alındı); kaynak: tools/compare.py"})
vr["stop_recommended"] = False
vr["stop_reason"] = f"iyileşme %{M2['improvement_ssim_pct']} (>= %1); iki iterasyon üst üste <%1 koşulu sağlanmadı; iterasyon 2/5"
vr["summary"]["measured_scores"].update({"ssim_ffmpeg_all": M2["ssim_ffmpeg_all"], "ssim_gray_mean": M2["ssim_gray_mean"], "psnr_db": M2["psnr_ffmpeg_avg_db"], "palette_distance_rgb": M2["palette_distance_rgb"], "motion_energy_corr": M2["motion_energy_correlation"]})
st = {}
for d in dv["deviations"]: st[d["status"]] = st.get(d["status"], 0) + 1
vr["summary"]["by_status"] = {k: st.get(k, 0) for k in ("open", "wont_fix", "fixed", "regressed")}
vr["summary"]["iteration_2"] = {"fixed": ["DEV-009", "DEV-004", "DEV-010"], "open_partial": ["DEV-005"], "regressed_reverted": ["DEV-003"], "wont_fix": ["DEV-001"],
                                "untouched_open": ["DEV-002", "DEV-006", "DEV-007", "DEV-008", "DEV-011", "DEV-012", "DEV-013", "DEV-014"],
                                "metrics_before": sd(M1), "metrics_after": sd(M2), "improvement_ssim_pct": M2["improvement_ssim_pct"], "details": "validation/iter2_measurements.json",
                                "per_shot_ssim_dropped": worse, "note": "Genel ssim_gray_mean arttı; 6 shotta shot-SSIM düştü (aşağıda); DEV-003 ifade eklemesi tek başına -0.0023 (geri alındı), kalan düşüşler DEV-004 baş yeniden konumlandırma/piksel hizası kaynaklı olabilir (ablasyonda baş ölçekleme ifade açıkken +0.0035 katkı verdi)."}
save("validation/validation_report.json", vr, indent=1)
print(json.dumps(iter2["metrics_before"]), json.dumps(iter2["metrics_after"]), vr["summary"]["by_status"], worse)
