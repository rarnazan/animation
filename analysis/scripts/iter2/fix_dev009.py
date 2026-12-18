"""DEV-009: PHY-SHAKE-001 yeniden ölçüm sonucunu DNA'ya, MEC-FXS-001'e yaz (bir kez çalıştırılır)."""
import json, sys
sys.path.insert(0, __import__("os").path.dirname(__file__))
from _dna import *
SP = "/tmp/claude-0/s/029102691507/scratchpad/it2/"
ref = json.load(open(SP + "shake_ref.json"))
ax, ay = ref["fit_dx"]["A_px180"], ref["fit_dy"]["A_px180"]
tx, ty = ref["fit_dx"]["tau"], ref["fit_dy"]["tau"]
tau = round((tx + ty) / 2, 2)          # 1.73
amp_x = round(ax / 180, 5)             # kare genişliği oranı (işaretli)
amp_y = round(ay / 320, 5)             # kare yüksekliği oranı (işaretli)
DECAY = 4
d = load("dna/physics_dna.json"); v = bump(d)
c = comp(d, "PHY-SHAKE-001")
P = c["parameters"]
old_sty = P["stylized_physics"]["value"]
P["stylized_physics"]["value"] = (f"Global kamera ofseti (k407 tabanına göre): başlangıç k408, ofset genliği dx {ax} px / dy {ay} px @180 gen. "
    f"(≈%{abs(amp_x)*100:.2f} kare gen.), işaret her kare değişiyor (≈15 Hz), zaman sabiti τ≈{tau} kare (≈{DECAY} karede <0.5 px). dx ve dy zıt işaretli, birlikte.")
P["peak_px_180"] = {"value": abs(ax), "confidence": "measured", "unit": "px@180",
                    "note": "iterasyon 2: eski 4.19 (kare-kare FARK tepesi) -> 1.80 (k407 tabanına göre ofset genliği)"}
P["decay_frames"] = {"value": DECAY, "confidence": "measured", "unit": "kare",
                     "note": "iterasyon 2: eski 11 (mutlak fark/hareket bulanıklığı eğrisi) -> 4 (ofset eğrisi <0.5 px)"}
P["amp_x_px180"] = {"value": ax, "confidence": "measured", "unit": "px@180", "note": "faz korelasyonu k407 tabanı, üstel fit; ilk ofset negatif (sola)"}
P["amp_y_px180"] = {"value": ay, "confidence": "measured", "unit": "px@180", "note": "dikey eksen (180x320 ölçekte aynı piksel birimi); dx ile zıt işaretli"}
P["tau_frames"] = {"value": tau, "confidence": "measured", "unit": "kare", "note": f"off_k=A*(-1)^k*exp(-k/tau) fit; dx tau={tx}, dy tau={ty}"}
P["axes"] = {"value": ["dx", "dy"], "confidence": "measured", "note": "iterasyon 2: eski yalnız yatay"}
c["evidence"].append({"source": "tool", "ref": "analysis/scripts/iter2/shake_fit.py",
    "note": (f"iterasyon 2: eski değer -> yeni değer: genlik 4.19 px (kare-kare fark) -> dx {ax} / dy {ay} px@180 (k407 tabanına göre ofset), "
             f"sönüm 11 kare -> tau {tau} kare (≈{DECAY} kare), tek eksen -> dx+dy. Neden: kare-kare fark ofsetin ≈2x'idir (işaret her karede değişir); "
             "11 kare mutlak fark/bulanıklık eğrisinden alınmıştı. Ham veri: ref k408..416 offsets (shake_fit.py çıktısı).")})
d["observations"].append({"id": "PHY-OBS-019",
    "statement": (f"Sarsıntı ofseti k407 tabanına göre faz korelasyonuyla yeniden ölçüldü: k408 dx {ref['offsets'][3]['dx']}/dy {ref['offsets'][3]['dy']}, "
                  f"k409 {ref['offsets'][4]['dx']}/{ref['offsets'][4]['dy']}, k410 {ref['offsets'][5]['dx']}/{ref['offsets'][5]['dy']}, k411 {ref['offsets'][6]['dx']}/{ref['offsets'][6]['dy']} px@180; "
                  f"üstel fit A_dx={ax}, A_dy={ay}, tau≈{tau} kare. PHY-OBS-011'deki 4.19 px ve 11 kare değerleri kare-kare fark/mutlak fark eğrisinden gelir (iterasyon 2 düzeltmesi)."),
    "evidence": [{"source": "tool", "ref": "analysis/scripts/iter2/shake_fit.py"}, {"source": "frame", "ref": "input/reference.mp4#f407-f416"}],
    "confidence": "measured"})
d["summary"]["observation_count"] = len(d["observations"]) if "observation_count" in d["summary"] else None
if d["summary"]["observation_count"] is None: del d["summary"]["observation_count"]
save("dna/physics_dna.json", d)
# mekanizma kütüphanesi
m = load("intelligence/mechanism_library.json")
mm = next(x for x in m["mechanisms"] if x["id"] == "MEC-FXS-001")
mm["operation"] = (f"Tetik kelimeden ≈0.15 s önce global kamera ofseti başlar; her kare işaret değiştirir (≈15 Hz); ofset genliği dx ≈%{abs(amp_x)*100:.2f} kare genişliği, "
                   f"dy ≈%{abs(amp_y)*100:.2f} kare yüksekliği (zıt işaret), τ≈{tau} kare ile üstel söner (≈{DECAY} kare). [iterasyon 2: eski tepe %2.3 / 11 kare / yalnız dx]")
mm["stop_condition"] = f"onset + {DECAY} kare."
mm["formula"]["expression"] = "off = amp * (-1) ** k * math.exp(-k / tau)   # dx: amp=amp_frame_width (işaretli), dy: amp=amp_y_frame_height"
mm["formula"]["js"] = f"(k, amp = {amp_x}, tau = {tau}) => amp * Math.pow(-1, k) * Math.exp(-k / tau)"
mm["formula"]["code"] = mm["formula"]["code"].replace("amp=0.0233, decay_frames=11", f"amp={amp_x}, decay_frames={DECAY}").replace("decay_frames / 3.0", "decay_frames / 3.0")
def setp(name, **kw):
    p = next((q for q in mm["parameters"] if q["name"] == name), None)
    if p is None: p = {"name": name}; mm["parameters"].append(p)
    p.update(kw)
setp("peak_px_at_180w", value=abs(ax), note="iterasyon 2: 4.19 (kare-kare fark) -> 1.80 (ofset genliği)")
setp("amp_frame_width", value=amp_x, unit="kare gen.", source_component=["PHY-SHAKE-001"], source_key="amp_x_px180", confidence="measured", note=f"iterasyon 2: 0.0233 -> {amp_x} (={ax}/180, işaretli: ilk ofset sola)")
setp("amp_y_frame_height", value=amp_y, unit="kare yük.", source_component=["PHY-SHAKE-001"], source_key="amp_y_px180", confidence="measured", note=f"{ay}/320; dx ile zıt işaret (yeni eksen)")
setp("decay_frames", value=DECAY, source_component="PHY-SHAKE-001", source_key="decay_frames", confidence="measured", note="iterasyon 2: 11 -> 4")
setp("tau_frames", value=tau, unit="kare", source_component=["PHY-SHAKE-001"], source_key="tau_frames", confidence="measured", note="iterasyon 2: hypothesis 3.67 (decay/3) -> ölçülmüş fit")
mm["unknowns"] = ["Sönüm zarfı biçimi iki eksende ayrı fit edilebilir (tau_x≈%s, tau_y≈%s); tek tau ortalaması kullanıldı; dy ölçümü gürültülü (faz korelasyonu tepe 0.28-0.55)." % (tx, ty)]
mm["evidence"].append({"source": "tool", "ref": "analysis/scripts/iter2/shake_fit.py", "note": "iterasyon 2: MEC-FXS-001 parametreleri PHY-SHAKE-001 yeniden ölçümünden türetildi"})
save("intelligence/mechanism_library.json", m)
print("ok", amp_x, amp_y, tau, DECAY, "physics v", v)
