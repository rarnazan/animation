"""DEV-005: shot başına küre varlığı + çember (cx,cy,r) -> environment_dna ENV-SPH-NNN bileşenleri (bir kez çalıştır)."""
import json, statistics as st, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _dna import *
SP = "/tmp/claude-0/s/029102691507/scratchpad/it2/"
fit = json.load(open(SP + "sph_fit.json")); P = load("reconstruction/scenes/params.json")
M = {m["id"]: m for m in load("intelligence/mechanism_library.json")["mechanisms"]}
cam = {}; exec(M["MEC-CAM-001"]["formula"]["code"], cam); osc = {}; exec(M["MEC-OSC-001"]["formula"]["code"], osc)
O = P["oscillation"]
def S_of(s, f):
    S = cam["dolly_scale"]((f - s["start_frame"]) / 30.0, rate_pct_per_s=s["camera"]["dolly_rate_pct_per_s"])
    return min(S, s["camera"]["max_scale"]) if s["camera"]["max_scale"] else S
env = load("dna/environment_dna.json"); v = bump(env)
graph = load("intelligence/dependency_graph.json")
written = []
for s in P["shots"]:
    rows = fit[s["id"]]; src = s["source_shots"][0]; num = src[-3:]
    amp = next((O["amplitude_by_source_shot"][x] for x in s["source_shots"] if x in O["amplitude_by_source_shot"]), None)
    valid = []
    for r in rows:
        f = r["fit"]
        if not f: continue
        if 0.30 <= f["r"] <= 0.95 and -0.2 <= f["cy"] <= 0.6 and f["inliers"] >= 100:
            Sf = S_of(s, r["frame"])
            bx = osc["ball_x"](r["frame"], A=amp, T=O["period_frames"], f_max=O["f_max"]) if amp is not None else 0.0
            valid.append({"frame": r["frame"], "S": Sf, "cx_pre": 0.5 + (f["cx"] - 0.5) / Sf - bx, "cy_pre": 0.5 + (f["cy"] - 0.5) / Sf, "r_pre": f["r"] / Sf,
                          "cx": f["cx"], "cy": f["cy"], "r": f["r"]})
    area = st.median([r["area_frac"] for r in rows])
    present = len(valid) >= 3 and area >= 0.02 and s["source_shots"][0] != "SHOT-003"
    cid = f"ENV-SPH-{num}"
    prm = {"sphere_present": {"value": bool(present), "confidence": "measured",
                              "note": f"altın maske en büyük bileşen alanı medyanı {area:.4f} kare alanı; geçerli çember uyumu {len(valid)}/5 kare (esik: alan>=0.02 ve >=3 geçerli uyum)"},
           "gold_area_frac_median": {"value": round(area, 4), "confidence": "measured", "unit": "kare alanı oranı"}}
    if s["source_shots"][0] == "SHOT-003":
        prm["sphere_present"]["note"] += "; SHOT-003'te altın alan var ama çember uyumu tutarsız (cx/cy/r kare başına değişiyor) -> küre değil/disk yığını gözlemi (ENV-PROP-001.geometry); küre çizilmez"
    if present:
        med = lambda k: round(st.median([x[k] for x in valid]), 4)
        prm["cx_frac_W_predolly"] = {"value": med("cx_pre"), "confidence": "measured", "unit": "kare genişliği oranı",
                                     "note": "dolly öncesi; salınımlı shotlarda MEC-OSC-001 top x(t) çıkarılmış taban merkezi"}
        prm["cy_frac_H_predolly"] = {"value": med("cy_pre"), "confidence": "measured", "unit": "kare yüksekliği oranı"}
        prm["r_frac_W_predolly"] = {"value": med("r_pre"), "confidence": "measured", "unit": "kare genişliği oranı"}
        prm["fit_frames"] = {"value": [x["frame"] for x in valid], "confidence": "measured"}
        prm["fit_spread"] = {"value": {"cx_pre_range": [round(min(x["cx_pre"] for x in valid), 3), round(max(x["cx_pre"] for x in valid), 3)],
                                       "cy_pre_range": [round(min(x["cy_pre"] for x in valid), 3), round(max(x["cy_pre"] for x in valid), 3)],
                                       "r_pre_range": [round(min(x["r_pre"] for x in valid), 3), round(max(x["r_pre"] for x in valid), 3)]}, "confidence": "measured"}
    old_desc = "render sabit düzen: merkez (0.5W,0.30H), r=0.47W (ENV-PROP-001 kapsama üst sınırı)" if present or s["proxy_kind"] in ("interior_observatory", "interior_ticket_booth", "exterior_rooftop_site") else "render küre çizmiyordu"
    comp_ = {"id": cid, "type": "shot_sphere_geometry", "function": f"{src} için altın kürenin varlığı ve çember geometrisi (ENV-PROP-001 shot başına örneği)",
             "initial_state": None, "final_state": None, "parameters": prm, "trigger": None,
             "dependencies": ["ENV-PROP-001", "CAM-" + src], "constraints": ["ölçüm dolly öncesine çevrilmiştir (MEC-CAM-001 dolly_scale, S(t))", "kare başına RANSAC uyumu gürültülüdür; medyan kullanılır"],
             "time_range": {"start_frame": s["start_frame"], "end_frame": s["end_frame"]},
             "evidence": [{"source": "tool", "ref": "analysis/scripts/iter2/sphere_meas.py"}, {"source": "tool", "ref": "analysis/scripts/iter2/sphere_fit.py"},
                          {"source": "tool", "ref": "dna/environment_dna.json#" + cid,
                           "note": ("iterasyon 2: eski -> yeni: " + old_desc + " -> " + (f"ölçülen merkez ({prm['cx_frac_W_predolly']['value']}W,{prm['cy_frac_H_predolly']['value']}H), r={prm['r_frac_W_predolly']['value']}W" if present else "küre yok (render çizmez)"))}],
             "confidence": "measured"}
    env["components"].append(comp_); written.append((cid, present))
    graph["nodes"].append(cid) if cid not in graph["nodes"] else None
    graph["edges"].append({"source": "ENV-PROP-001", "target": cid, "type": "spatial", "relation": f"{cid}, ENV-PROP-001'in shot başına örneğidir (iterasyon 2)",
                           "validity_condition": "küre geometrisi shot başına ölçüldüğü sürece", "evidence": [{"source": "component", "ref": "dna/environment_dna.json#" + cid}], "confidence": "measured"})
    graph["edges"].append({"source": "CAM-" + src, "target": cid, "type": "spatial", "relation": f"{cid} dolly öncesi geometri, CAM-{src} dolly hızına bağlıdır",
                           "validity_condition": "dolly_rate_pct_per_s değişirse ölçüm dolly öncesine yeniden çevrilir", "evidence": [{"source": "component", "ref": "dna/environment_dna.json#" + cid}], "confidence": "measured"})
env["summary"]["component_count"] = len(env["components"])
env["observations"].append({"id": "ENV-OBS-ITER2-SPH", "statement": "Küre varlığı ve çemberi 25 shot x 5 referans karesinde altın maske + RANSAC çember uyumuyla ölçüldü; küre yok (alan<%2 veya geçersiz uyum): " +
        ", ".join(c for c, p in written if not p) + f". Küre var: {sum(1 for c, p in written if p)} shot.",
        "evidence": [{"source": "tool", "ref": "analysis/scripts/iter2/sphere_fit.py"}], "confidence": "measured"})
save("dna/environment_dna.json", env); save("intelligence/dependency_graph.json", graph, indent=1)
print(v, written)
