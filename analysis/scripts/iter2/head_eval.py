"""DEV-004 değerlendirme: lead kafa blob genişliği out/ref oranı (aynı kareler, head_meas.py), önce vs sonra."""
import json, statistics as st, sys
SP = "/tmp/claude-0/s/029102691507/scratchpad/it2/"
ref = json.load(open(SP + "head_ref.json")); P = json.load(open(SP + "head_shots.json"))
def lead(rows):
    c = [r for r in rows if 0.28 <= r["cy_frac_H"] <= 0.80]; return max(c, key=lambda r: r["w_px"]) if c else None
def ratios(path):
    o = json.load(open(path)); rs = {}
    for sid, v in P.items():
        for x in v["frames"]:
            a, b = lead(ref[str(x["frame"])]), lead(o[str(x["frame"])])
            if a and b: rs.setdefault(sid, []).append(b["w_px"] / a["w_px"])
    return rs
res = {}
for tag in ("before", "after"):
    rs = ratios(SP + f"head_out_{tag}.json"); allr = [y for v in rs.values() for y in v]
    res[tag] = {"n_frames": len(allr), "median_ratio": round(st.median(allr), 3), "mean_abs_err_pct": round(100 * st.mean(abs(y - 1) for y in allr), 1),
                "max_ratio": round(max(allr), 3), "min_ratio": round(min(allr), 3), "frac_within_10pct": round(sum(abs(y - 1) <= 0.1 for y in allr) / len(allr), 3),
                "per_shot_median": {k: round(st.median(v), 3) for k, v in rs.items()}}
print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != "per_shot_median"} for k, v in res.items()}))
print(res["after"]["per_shot_median"])
json.dump(res, open(SP + "head_eval.json", "w"), indent=1)
