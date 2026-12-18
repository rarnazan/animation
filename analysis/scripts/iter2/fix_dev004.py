"""DEV-004: shot başına ölçülmüş kafa genişliği/merkezi -> camera_dna CAM-SHOT-NNN parametreleri (bir kez çalıştır)."""
import json, statistics as st, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _dna import *
SP = "/tmp/claude-0/s/029102691507/scratchpad/it2/"
res = json.load(open(SP + "head_shots.json"))
d = load("camera_dna.json".join(["dna/", ""])); v = bump(d)
OFF_PX = 11.52  # render kalibrasyonu: blob = HU - o (head_fit.py, n=51, aralık 9.85-13.38 px @H=1280)
out = {}
for rid, r in res.items():
    cam = "CAM-" + r["source_shots"][0]
    c = comp(d, cam)
    fr = [x for x in r["frames"] if x["ref"]]
    if not fr: continue
    w_post = [x["ref"]["head_w_frac_H"] for x in fr]; S = [x["S"] for x in fr]
    w_pre = st.median([a / s for a, s in zip(w_post, S)])
    cy_pre = st.median([0.5 + (x["ref"]["cy_frac_H"] - 0.5) / x["S"] for x in fr])
    old = [x["out"]["head_w_frac_H"] for x in r["frames"] if x["out"]]
    old_med = round(st.median(old), 4) if old else None
    P = c["parameters"]
    P["head_w_frac_H"] = {"value": round(st.median(w_post), 4), "confidence": "measured", "unit": "kare yüksekliği oranı",
        "note": f"yüz-dolgu blob genişliği/1280, kareler {[x['frame'] for x in fr]} medyanı (dolly dahil); head_meas.py"}
    P["head_w_frac_H_predolly"] = {"value": round(w_pre, 4), "confidence": "measured", "unit": "kare yüksekliği oranı",
        "note": "w/S(t): MEC-CAM-001 dolly ölçeğine bölünmüş (render girdisi)"}
    P["head_cy_frac_H_predolly"] = {"value": round(cy_pre, 4), "confidence": "measured", "unit": "kare yüksekliği oranı",
        "note": "baş merkezi y (blob bbox merkezi), dolly öncesine geri çevrilmiş"}
    P["head_measure_frames"] = {"value": [x["frame"] for x in fr], "confidence": "measured"}
    c["evidence"].append({"source": "tool", "ref": "analysis/scripts/iter2/head_meas.py",
        "note": (f"iterasyon 2: kafa genişliği render'da {old_med} H (head_top/bottom_y_pct'ten türetilen HU) -> referansta ölçülen {round(st.median(w_post),4)} H "
                 f"(dolly öncesi {round(w_pre,4)} H). Neden: subject_bottom_y ayak ucunu temsil etmiyor/kırpma; HU artık kafa genişliğinden türetilir, dikey konum baş merkezinden.")})
    out[cam] = {"old_out_head_w_frac_H": old_med, "ref_head_w_frac_H": round(st.median(w_post), 4), "pre": round(w_pre, 4), "cy_pre": round(cy_pre, 4)}
d["observations"].append({"id": "CAM-OBS-ITER2-HEAD",
    "statement": (f"Kafa genişliği (yüz blob/kare yüksekliği) 22 karakterli shot x 3 kare = {sum(len(r['frames']) for r in res.values())} referans karesinde ölçüldü; "
                  f"eski render ≈%{round(100*(st.median([o['old_out_head_w_frac_H'] for o in out.values() if o['old_out_head_w_frac_H']])/st.median([o['ref_head_w_frac_H'] for o in out.values()])-1))} geniş (medyan). "
                  f"Render blob = HU - {OFF_PX} px kalibrasyonu (contour payı)."),
    "evidence": [{"source": "tool", "ref": "analysis/scripts/iter2/head_meas.py"}, {"source": "tool", "ref": "analysis/scripts/iter2/head_fit.py"}], "confidence": "measured"})
save("dna/camera_dna.json", d)
json.dump({"head_blob_offset_px_at_H1280": OFF_PX, "per_cam": out}, open(SP + "head_dna_written.json", "w"), indent=1)
print(v, len(out)); print(json.dumps(out)[:600])
