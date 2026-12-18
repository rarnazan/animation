"""DEV-004: shot başına kafa genişliği (ref) -> dolly öncesi HU hedefi; render blob<->HU kalibrasyonu.
girdi: head_ref.json, head_out_before.json, frames_head.json, params.json, mechanism_library (MEC-CAM-001 dolly_scale)
çıktı: head_shots.json (shot başına ölçüm)"""
import json, sys, statistics as st, math, os
sys.path.insert(0, os.path.dirname(__file__))
from _dna import *
SP = "/tmp/claude-0/s/029102691507/scratchpad/it2/"
P = load("reconstruction/scenes/params.json"); H = P["video"]["height"]; W = P["video"]["width"]
M = {m["id"]: m for m in load("intelligence/mechanism_library.json")["mechanisms"]}
ns = {}; exec(M["MEC-CAM-001"]["formula"]["code"], ns)
ref = json.load(open(SP + "head_ref.json")); out = json.load(open(SP + "head_out_before.json"))
def S_of(s, f):
    S = ns["dolly_scale"]((f - s["start_frame"]) / 30.0, rate_pct_per_s=s["camera"]["dolly_rate_pct_per_s"])
    return min(S, s["camera"]["max_scale"]) if s["camera"]["max_scale"] else S
def lead(rows):
    c = [r for r in rows if 0.28 <= r["cy_frac_H"] <= 0.80]
    return max(c, key=lambda r: r["w_px"]) if c else None
res = {}
for s in P["shots"]:
    if not s["cast"]: continue
    a, b = s["start_frame"], s["end_frame"]; n = b - a
    fs = [a + int(q * n) for q in (0.25, 0.5, 0.75)]
    rows = []
    for f in fs:
        Sf = S_of(s, f); lr = lead(ref[str(f)]); lo = lead(out[str(f)])
        rows.append({"frame": f, "S": round(Sf, 4), "ref": lr, "out": lo})
    res[s["id"]] = {"source_shots": s["source_shots"], "frames": rows}
json.dump(res, open(SP + "head_shots.json", "w"), indent=1)
# render kalibrasyonu: eski HU
top_, = [0]
def old_HU(s):
    fr = s["framing"]; cast = s["cast"]
    top = (fr["head_top_y_pct"] or 36) / 100 * H; bot = (fr["bottom_y_pct"] or 85) / 100 * H
    lead_ = P["characters"][cast[0]]
    occluded = (s["sub_set"] is not None or s["proxy_kind"] == "interior_ticket_booth") and bot < 0.75 * H
    ov = P["render_assumptions"]["occluded_visible_body_frac"]
    vis = ov["low_span"] if (bot - top) < ov["low_span_threshold_h"] * H else ov["default"]
    tot = (lead_["body_visible_height_HU"] * vis + P["characters"]["template"]["head_aspect_h_over_w"]) if occluded else lead_["total_height_HU"]
    return (bot - top) / tot
ratios = []
for s in P["shots"]:
    if s["id"] not in res: continue
    hu = old_HU(s)
    for r in res[s["id"]]["frames"]:
        if r["out"] and s["cast"][0] not in ("isci",) and not s["cast"][0].startswith("turist"):
            ratios.append((hu, r["out"]["w_px"] / r["S"]))
d = [hu - w for hu, w in ratios]
print("render blob = HU - o ; o px: median", round(st.median(d), 2), "min", round(min(d), 2), "max", round(max(d), 2), "n", len(d))
print({k: [(r["frame"], r["S"], r["ref"] and r["ref"]["head_w_frac_H"], r["out"] and r["out"]["head_w_frac_H"]) for r in v["frames"]] for k, v in res.items()})
