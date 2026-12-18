"""DEV-010: ref sayaç değerleri (counter_values.json) vs aday sürücüler: bezier(0.5,0.3,0.5,0.7) hold716/38 kare ve top-x türevli counter_from_x."""
import json, numpy as np, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _dna import *
ref = {x["frame"]: x["value"] for x in json.load(open(os.path.join(ROOT, "analysis/scripts/mot/data/counter_values.json")))}
M = {x["id"]: x for x in load("intelligence/mechanism_library.json")["mechanisms"]}
ns = {}; exec(M["MEC-OSC-001"]["formula"]["code"], ns)
fr = sorted(ref); out = {}
xs = [ns["ball_x"](f, A=0.1503) for f in range(710, 777)]
cand = {"counter_from_x(x_start=xs[0]) [eski]": [ns["counter_from_x"](xs)[f - 710] for f in fr],
        "counter_from_x(x_start=tepe)": [ns["counter_from_x"](xs, x_start=max(xs))[f - 710] for f in fr]}
if "counter_bezier" in ns: cand["counter_bezier (MOT-CNT-001)"] = [ns["counter_bezier"](f) for f in fr]
for k, v in cand.items():
    e = [abs(a - ref[f]) for a, f in zip(v, fr)]
    out[k] = {"mean_abs": round(float(np.mean(e)), 3), "max_abs": int(max(e)), "exact": int(sum(1 for x in e if x == 0)), "n": len(e),
              "first_gt34": next((f for a, f in zip(v, fr) if a > 34), None), "ge91": next((f for a, f in zip(v, fr) if a >= 91), None), "reach100": next((f for a, f in zip(v, fr) if a >= 100), None)}
out["ref"] = {"first_gt34": next(f for f in fr if ref[f] > 34), "ge91": next(f for f in fr if ref[f] >= 91), "reach100": next(f for f in fr if ref[f] >= 100)}
print(json.dumps(out, ensure_ascii=False, indent=1)); json.dump(out, open("/tmp/claude-0/s/029102691507/scratchpad/it2/counter_fit.json", "w"), indent=1)
