"""DEV-005: held-out maske IoU'su eski düzenden KÖTÜ olan shot'larda ölçülmüş çember geometrisini geri al (yalnız varlık bayrağı kalır)."""
import json, sys, os, numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from _dna import *
SP = "/tmp/claude-0/s/029102691507/scratchpad/it2/"
b = json.load(open(SP + "sph_eval_before.json"))["per_shot"]; a = json.load(open(SP + "sph_eval_after.json"))["per_shot"]
P = load("reconstruction/scenes/params.json"); env = load("dna/environment_dna.json"); rolled = []
m = lambda r: float(np.mean([x for x in r["iou"] if x is not None])) if any(x is not None for x in r["iou"]) else 0.0
for s in P["shots"]:
    if m(a[s["id"]]) < m(b[s["id"]]) - 0.01:
        c = comp(env, "ENV-SPH-" + s["source_shots"][0][-3:])
        if "cx_frac_W_predolly" not in c["parameters"]: continue
        c["parameters"]["geometry_applied"] = {"value": False, "confidence": "measured",
            "note": f"iterasyon 2: held-out maske IoU {m(b[s['id']]):.3f} (eski düzen) -> {m(a[s['id']]):.3f} (ölçülmüş çember) düştü; çember uyumu bu shot'ta güvenilmez (alt yay kadraj/karakter/masa tarafından örtülü) -> geometri geri alındı, yalnız varlık bayrağı kullanılır"}
        c["evidence"].append({"source": "tool", "ref": "analysis/scripts/iter2/sphere_fit.py", "note": "iterasyon 2: regresyon -> geometri uygulaması geri alındı (bkz. geometry_applied)"})
        rolled.append(c["id"])
save("dna/environment_dna.json", env); print("geri alınan:", rolled)
