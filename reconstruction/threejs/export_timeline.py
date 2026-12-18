#!/usr/bin/env python3
"""Kare başına dinamik durum zaman çizelgesi -> reconstruction/threejs/timeline.json

Hiçbir parametre burada YENİDEN TÜRETİLMEZ: reconstruction/scenes/render.py modülü içe aktarılır;
o da params.json (build_params.py) ve intelligence/mechanism_library.json formül kodlarını
(MEC-CAM-001, MEC-FXS-001, MEC-OSC-001/002, MEC-REA-001, MEC-TLP-001, MEC-CAP-001) kullanır.
Three.js sahnesi (scene.js) yalnız bu dosyayı + params.json'u okur.
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scenes"))
import render as R  # noqa: E402  (main() korumalı; içe aktarmak render başlatmaz)
import motion_timeline as MT  # noqa: E402  (iterasyon 4: MOT-*/CHR-* karakter hareketleri)
# iterasyon 5: ölçülen kamera yolu / karakter eğrileri / yağmur / şimşek (analysis/scripts/iter5/build_measured_motion.py)
_MMP = os.path.join(HERE, "measured_motion.json")
MM = json.load(open(_MMP)) if os.path.exists(_MMP) else None

P = R.P
NF, W, H, FPS = R.NF, R.W, R.H, R.FPS
FXSP, OSCP, REAP, OS2, TLPP = R.FXSP, R.OSCP, R.REAP, R.OS2, R.TLPP


def frame_state(si, s, f):
    src = s["source_shots"]
    s0 = src[0]
    st = R.hair_at(f)
    o = {"si": si, "hair": st["hair_hex"]}
    # kamera (MEC-CAM-001 dolly ölçeği; MEC-FXS-001 sarsıntı, iki eksen)
    t = (f - s["start_frame"]) / FPS
    S = R.CAM["dolly_scale"](t, rate_pct_per_s=s["camera"]["dolly_rate_pct_per_s"])
    if s["camera"]["max_scale"]:
        S = min(S, s["camera"]["max_scale"])
    o["S"] = S
    o["dx"] = R.FXS["shake_offset"](f, onset=FXSP["onset_frame"], amp=FXSP["amp_frame_width"], decay_frames=FXSP["decay_frames"], tau_frames=FXSP["tau_frames"])
    o["dy"] = R.FXS["shake_offset"](f, onset=FXSP["onset_frame"], amp=FXSP["amp_y_frame_height"], decay_frames=FXSP["decay_frames"], tau_frames=FXSP["tau_frames"])
    # top salınımı (MEC-OSC-001): ekran-genişliği kesri olarak yatay ofset
    amp = next((OSCP["amplitude_by_source_shot"][x] for x in src if x in OSCP["amplitude_by_source_shot"]), None)
    o["ball_dx"] = R.OSC["ball_x"](f, A=amp, T=OSCP["period_frames"], f_max=OSCP["f_max"]) if amp is not None else 0.0
    # sayaç (MOT-CNT-001 bezier)
    if "SHOT-013" in src and f in R.counter_vals:
        v = R.counter_vals[f]
        o["counter"] = [v, R.OSC["counter_color"](v, OSCP["counter"]["color_switch_value"])]
    # yıl çipleri / yürüyüş (MEC-TLP-001)
    if "SHOT-010" in src:
        o["chip_off_px"] = st["chip_offset_px"]
        o["walk"] = st["step_phase"]
    # denge tahtası + karşı eğilme (MEC-REA-001)
    if s0 in REAP["visible_in"]:
        o["board"] = R.REA["board_angle"](f, f0=REAP["f0"], f_peak=REAP["f_peak"], peak=REAP["peak_deg"], settle_frames=REAP["settle_frames"], end_val=REAP["end_val"])
        o["lean"] = R.REA["counter_lean"](f, lag=REAP["lag_frames"], gain=REAP["gain"], residual=REAP["residual_deg"], f_peak=REAP["f_peak"],
                                          settle_frames=REAP["settle_frames"], end_val=REAP["end_val"], f0=REAP["f0"], peak=REAP["peak_deg"])
    # esnek maket salınımı (MEC-OSC-002) / kırılma (MEC-FXS-001 fracture_frame)
    if s["sub_set"] and s["proxy_kind"] == "exterior_rooftop_site":
        if s0 == "SHOT-009":
            o["sway"] = R.OSC2["growing_sway"](f, f0=OS2["f0"], theta0=OS2["theta0_deg"], growth=OS2["growth_per_frame"], P=OS2["period_frames"])
        else:
            o["broken"] = f >= FXSP["fracture_frame"]
    if "SHOT-009" in src and f >= OS2["green_face_frame"]:
        o["patron_green"] = True
    if "SHOT-022" in src:
        o["tourist_green"] = True
    # ağaç devrilmesi (render.py ile aynı kural)
    if s["proxy_kind"] == "exterior_rain_street":
        tf = P["props"]["tree_fall_frame"]
        o["tree_ang"] = 0.0 if f < tf - 8 else min(80.0, (f - (tf - 8)) * 8.0)
    # ifade çizelgesi (params.expressions). İterasyon 4: her zaman yazılır; açma/kapama motion_config.json
    # groups.expr bayrağıyla chars.js'de yapılır (ablasyon için tek timeline). params.enabled yalnız Pillow hattını etkiler.
    ex = {}
    if True:
        for grp, roles in (("patron", ["patron"]), ("muhendis", ["muhendis"]), ("turist", [r for r in s["cast"] if r.startswith("turist")])):
            cur = None
            for a_, b_, ex_id, _src in R.EXPR["schedule"][grp]:
                if a_ <= f <= b_:
                    cur = ex_id
            if cur:
                for r in roles:
                    ex[r] = R.EXPR["features"][cur]
    o["expr"] = ex
    m = MT.motion_state(s, f)
    if m:
        o["mot"] = m
    if MM:
        if MM["camera"][f]:
            o["cam2"] = MM["camera"][f]
        if MM["chars"][f]:
            o["chm"] = MM["chars"][f]
        if MM.get("flash") and MM["flash"][f]:
            o["flash"] = MM["flash"][f]
    # altyazı (MEC-CAP-001)
    c = R.cap_at[f]
    if c:
        txt, k = c
        o["cap"] = [txt, R.CAP["caption_scale"](k, s0=R.CP["pop_s0"], pop_frames=R.CP["pop_frames"], p=R.CP["pop_power_p"])]
    return o


def main():
    shot_of = [None] * NF
    for i, s in enumerate(P["shots"]):
        for f in range(s["start_frame"], s["end_frame"] + 1):
            shot_of[f] = (i, s)
    assert all(shot_of)
    frames = [frame_state(*shot_of[f], f) for f in range(NF)]
    out = {"generator": "reconstruction/threejs/export_timeline.py",
           "inputs": ["dna/motion_dna.json", "dna/character_dna.json", "analysis/transcript.json", "reconstruction/scenes/params.json", "intelligence/mechanism_library.json", "reconstruction/scenes/render.py (durum fonksiyonları)"],
           "video": P["video"], "chip_total_px": R.hair_at(TLPP["f_end"])["chip_offset_px"],
           "rain": (MM or {}).get("rain"), "caption_font_px": R.CAP_SIZE, "caption_stroke_px": R.CAP_STROKE, "font_file": R.FONT_BOLD,
           "frames": frames}
    json.dump(out, open(os.path.join(HERE, "timeline.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    print("timeline.json", NF, "kare")


if __name__ == "__main__":
    main()
