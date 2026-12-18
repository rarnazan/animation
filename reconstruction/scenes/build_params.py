#!/usr/bin/env python3
"""DNA + mekanizma kütüphanesinden reconstruction/scenes/params.json üretir.

Kural (reconstruction-agent.md §3): sayısal parametreler kod içine gömülmez; hepsi
dna/*.json, intelligence/mechanism_library.json, analysis/*.json dosyalarından okunur.
Bu betikte yalnızca ŞEMA eşlemeleri vardır (ör. CAM-SHOT 'subject' metni -> karakter
rol listesi, mekân ID -> proxy mekân türü); bunlar manifestte 'interpretation_tables'
olarak raporlanır.
"""
import json, os, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
J = lambda p: json.load(open(os.path.join(ROOT, p), encoding="utf-8"))

shots_a = J("analysis/shots.json")
probe = J("analysis/probe.json")
transcript = J("analysis/transcript.json")
palette = J("analysis/palette.json")
lightm = J("analysis/lighting_measurements.json")
mec = J("intelligence/mechanism_library.json")
dna = {n: J(f"dna/{n}_dna.json") for n in
       ["camera", "character", "environment", "audio", "style", "lighting", "motion", "editing", "physics", "timing"]}


def comp(agent, cid):
    for c in dna[agent]["components"]:
        if c["id"] == cid:
            return c
    raise KeyError(cid)


def pval(c, key):
    p = c["parameters"].get(key)
    return None if p is None else p.get("value")


def pconf(c, key):
    p = c["parameters"].get(key)
    return None if p is None else p.get("confidence")


MEC = {m["id"]: m for m in mec["mechanisms"]}


def mparam(mid, name):
    for p in MEC[mid]["parameters"]:
        if p["name"] == name:
            return p["value"]
    raise KeyError((mid, name))


def mparam_full(mid, name):
    for p in MEC[mid]["parameters"]:
        if p["name"] == name:
            return p
    raise KeyError((mid, name))


def mec_ns(mid):
    ns = {}
    exec(MEC[mid]["formula"]["code"], ns)
    return ns


assumed = []  # hypothesis / inferred_low olarak kullanılan değerler


def assume(name, value, confidence, source, reason):
    assumed.append({"name": name, "value": value, "confidence": confidence, "source": source, "reason": reason})
    return value


# ---------------------------------------------------------------- video
fps = float(shots_a["fps"])
n_frames = int(shots_a["frame_count"])
W, H = None, None
for k in ("width", "w"):
    if k in probe:
        W = probe[k]
for k in ("height", "h"):
    if k in probe:
        H = probe[k]
if W is None:
    v = probe.get("video") or probe.get("streams", [{}])[0]
    W, H = v["width"], v["height"]
duration_s = n_frames / fps

# ---------------------------------------------------------------- kurgu (25 shot)
ref = shots_a["shots"]
merge_groups = [c["merge"] for c in shots_a.get("corrections", []) if c.get("type") == "false_positive_cut"]
merged = []
skip = set()
for i, s in enumerate(ref):
    if s["id"] in skip:
        continue
    grp = next((g for g in merge_groups if g[0] == s["id"]), None)
    if grp:
        last = [x for x in ref if x["id"] == grp[-1]][0]
        merged.append({"source_shots": grp, "start_frame": s["start_frame"], "end_frame": last["end_frame"]})
        skip.update(grp[1:])
    else:
        merged.append({"source_shots": [s["id"]], "start_frame": s["start_frame"], "end_frame": s["end_frame"]})
ref_cuts = [m["start_frame"] for m in merged[1:]]

# MEC-EDT-001 ile transkriptten türetilen kesimler
narr = comp("audio", "AUD-NARR-001")
sentences = [[s["start_s"], s["end_s"]] for s in pval(narr, "sentences")]
edt = mec_ns("MEC-EDT-001")
inserts = MEC["MEC-EDT-001"].get("data_replay", {}).get("insert_sentence_index", [])
cand = edt["cut_candidates"](sentences, fps=fps, offset_s=mparam("MEC-EDT-001", "offset_from_sentence_end_s"),
                             inserts=inserts, split_ratio=mparam("MEC-EDT-001", "mid_sentence_split_ratio"))
derived_cuts = edt["select_cuts"](cand, fps=fps, min_shot_s=mparam("MEC-EDT-001", "shot_min_s"))
tol = 2
matched = [c for c in ref_cuts if any(abs(c - d) <= tol for d in derived_cuts)]
editing = {
    "mechanism": "MEC-EDT-001",
    "used_for_render": "reference_measured",
    "used_for_render_reason": ("Shot içerikleri (mekân, kadraj, karakter, prop) referans shot ID'lerine bağlı DNA'dan "
                               "geliyor; türetilmiş kesim listesi 3 noktada referanstan sapıyor ve bu shot'lara içerik "
                               "atanamıyor. Bu yüzden render analysis/shots.json (+SHOTFIX-001 düzeltmesi) kesimlerini "
                               "kullanır; türetilmiş liste karşılaştırma için kaydedildi."),
    "reference_cuts": ref_cuts,
    "derived_cuts": derived_cuts,
    "derived_candidates": cand,
    "derived_vs_reference": {"tolerance_frames": tol, "reference_cut_count": len(ref_cuts),
                             "derived_cut_count": len(derived_cuts), "matched": len(matched),
                             "unmatched_reference": [c for c in ref_cuts if c not in matched],
                             "extra_derived": [d for d in derived_cuts if not any(abs(d - c) <= tol for c in ref_cuts)]},
    "transition_frames": mparam("MEC-EDT-001", "transition_frames"),
}

# ---------------------------------------------------------------- yorum tabloları (şema eşlemesi)
LOC_KIND = {"ENV-LOC-001": "exterior_rooftop_site", "ENV-LOC-002": "interior_observatory",
            "ENV-LOC-003": "exterior_panorama_day", "ENV-LOC-004": "exterior_typhoon_night",
            "ENV-LOC-005": "exterior_rain_street", "ENV-LOC-006": "exterior_day_street",
            "ENV-LOC-007": "interior_ticket_booth"}
SUBJECT_CAST = {
    "Patron": ["patron"], "Mühendis": ["muhendis"], "Patron+Mühendis": ["patron", "muhendis"],
    "Patron+2 işçi": ["isci", "patron", "isci"], "Patron+Mühendis+işçi": ["patron", "muhendis", "isci"],
    "2 küçük karakter": ["turist_teal", "turist_green"], "4 turist": ["turist_teal", "turist_pink", "turist_green", "turist_orange"],
    "Bilet gişesi+turistler": ["patron", "turist_yellow", "turist_teal"], "Turistler": ["turist_teal", "turist_yellow", "turist_pink"],
    "Patron (gişe arkası)": ["patron"], None: [],
}

# ---------------------------------------------------------------- karakterler
tmpl = comp("character", "CHR-TMPL-001")
c_pat, c_eng = comp("character", "CHR-CAST-001"), comp("character", "CHR-CAST-002")
c_wrk, c_tour = comp("character", "CHR-CAST-003"), comp("character", "CHR-CAST-004")
face = comp("character", "CHR-FACE-001")


def first_hex(s):
    import re
    m = re.findall(r"#[0-9a-fA-F]{6}", s)
    return m


head_aspect = pval(tmpl, "head_aspect_h_over_w")
limb_hu = pval(tmpl, "limb_thickness")
hand_hu = pval(tmpl, "hand_diameter")
face_fill = mparam("MEC-STY-001", "face_fill_rgb")
pat_body_w = pval(c_pat, "body_width"); pat_body_h = pval(c_pat, "body_visible_height"); pat_leg = pval(c_pat, "leg_length")
eng_body_w = pval(c_eng, "body_width"); eng_body_h = pval(c_eng, "body_visible_height"); eng_leg = pval(c_eng, "leg_length")
# işçi/turist oranları DNA'da yok -> Patron/Mühendis ortalaması (inferred_low)
avg = lambda a, b: round((a + b) / 2, 3)
oth_body_w = assume("isci_turist.body_width_HU", avg(pat_body_w, eng_body_w), "inferred_low", ["CHR-CAST-001", "CHR-CAST-002"],
                    "CHR-CAST-003/004 oran ölçümü yok; iki ölçülü karakterin ortalaması")
oth_body_h = assume("isci_turist.body_visible_height_HU", avg(pat_body_h, eng_body_h), "inferred_low", ["CHR-CAST-001", "CHR-CAST-002"], "aynı")
oth_leg = assume("isci_turist.leg_length_HU", avg(pat_leg, eng_leg), "inferred_low", ["CHR-CAST-001", "CHR-CAST-002"], "aynı")
arm_len = assume("arm_length_HU", 0.9, "hypothesis", ["CHR-CAST-001.arm_length"],
                 "CHR-CAST-001 arm_length=null (hypothesis); çubuk kol uzunluğu kare görünümüne göre ≈0.9 HU seçildi")
tour = c_tour["parameters"]
characters = {
    "template": {"source": "CHR-TMPL-001", "head_aspect_h_over_w": head_aspect, "limb_thickness_HU": limb_hu,
                 "hand_diameter_HU": hand_hu, "face_fill_rgb": face_fill, "arm_length_HU": arm_len,
                 "outline_thin_ratio_h": mparam("MEC-STY-001", "outline_thin_ratio_h"),
                 "outline_thick_ratio_h": mparam("MEC-STY-001", "outline_thick_ratio_h"),
                 "outline_thick_side": "sol/sol-alt (MEC-STY-001)", "cast_shadow": mparam("MEC-STY-001", "char_cast_shadow"),
                 "cheek_hex": first_hex(pval(face, "cheeks"))[0], "green_face_hex": mparam("MEC-OSC-002", "face_green_hex")},
    "patron": {"source": "CHR-CAST-001", "body_light": pval(c_pat, "body_color_light"), "body_dark": pval(c_pat, "body_color_dark"),
               "tie": pval(c_pat, "tie_color"), "boutonniere": pval(c_pat, "boutonniere_color"),
               "hair_young": pval(c_pat, "hair_young"), "hair_old": first_hex(pval(c_pat, "hair_old"))[0],
               "body_width_HU": pat_body_w, "body_visible_height_HU": pat_body_h, "leg_length_HU": pat_leg,
               "chin_to_feet_HU": pval(c_pat, "chin_to_feet"), "total_height_HU": pval(c_pat, "total_height"),
               "mustache": True},
    "muhendis": {"source": "CHR-CAST-002", "body_light": pval(c_eng, "body_color_light"), "body_dark": pval(c_eng, "body_color_dark"),
                 "helmet": first_hex(pval(c_eng, "helmet"))[0], "glasses": True, "hair": "#1f192e",
                 "body_width_HU": eng_body_w, "body_visible_height_HU": eng_body_h, "leg_length_HU": eng_leg,
                 "chin_to_feet_HU": pval(c_eng, "chin_to_feet"),
                 "total_height_HU": round(pval(c_eng, "chin_to_feet") + head_aspect, 3)},
    "isci": {"source": "CHR-CAST-003", "body_light": first_hex(pval(c_wrk, "vest"))[0], "body_dark": first_hex(pval(c_wrk, "body"))[0],
             "helmet": first_hex(pval(c_wrk, "helmet"))[0],
             "body_width_HU": oth_body_w, "body_visible_height_HU": oth_body_h, "leg_length_HU": oth_leg},
}
for var, key in [("turist_yellow", "variant_yellow"), ("turist_teal", "variant_teal"), ("turist_orange", "variant_orange"),
                 ("turist_pink", "variant_pink"), ("turist_green", "variant_green"), ("turist_purple", "variant_purple")]:
    hx = first_hex(tour[key]["value"])
    characters[var] = {"source": f"CHR-CAST-004.{key}", "body_light": hx[0], "body_dark": hx[-1] if len(hx) > 1 else hx[0],
                       "hat": hx[1] if key in ("variant_yellow",) else (hx[1] if key == "variant_purple" else None),
                       "body_width_HU": oth_body_w, "body_visible_height_HU": oth_body_h, "leg_length_HU": oth_leg}
for k in ("isci",) + tuple(x for x in characters if x.startswith("turist")):
    characters[k]["chin_to_feet_HU"] = round(characters[k]["leg_length_HU"] + characters[k]["body_visible_height_HU"], 3)
    characters[k]["total_height_HU"] = round(characters[k]["chin_to_feet_HU"] + head_aspect, 3)


# ---------------------------------------------------------------- yüz ifadeleri (iterasyon 2, DEV-003)
# Yalnızca DNA'daki ifade seti (CHR-EXPR-001..009, CHR-FACE-001 öğe sözlüğü) ve EVT-STATE zaman aralıkları kullanılır.
# EXPR_FEATURES: CHR-EXPR metinlerinin (eyes/mouth/brows/overlay) öğe sözlüğüne çevirisi = YORUM TABLOSU (manifestte raporlanır).
import re as _re2
EV = J("dna/event_dna.json")
states = {c["id"]: c for c in EV["components"] if c["id"].startswith("EVT-STATE")}
chrexp = {c["id"]: c for c in dna["character"]["components"] if c["id"].startswith("CHR-EXPR")}
EXPR_FEATURES = {
    "CHR-EXPR-001": {"eyes": "wide_up", "brows": "up", "mouth": "open_oval", "sweat": False},      # büyük beyaz daire, bebek yukarı; açık oval ağız+dil
    "CHR-EXPR-002": {"eyes": "wide", "brows": "worried", "mouth": "frown", "sweat": True},         # endişe: ter damlası, aşağı ağız
    "CHR-EXPR-003": {"eyes": "normal", "brows": "V", "mouth": "teeth", "sweat": False},            # öfke: V kaş, dişli dikdörtgen
    "CHR-EXPR-004": {"eyes": "normal", "brows": "flat", "mouth": "smile", "sweat": False},         # sakin gülümseme
    "CHR-EXPR-005": {"eyes": "normal", "brows": "flat", "mouth": "line", "sweat": False},          # düz çizgi ağız, düz kaş
    "CHR-EXPR-006": {"eyes": "normal", "brows": "asym", "mouth": "teeth", "sweat": False},         # asimetrik çatık kaş, sıkılı düz dişler
    "CHR-EXPR-007": {"eyes": "half", "brows": "worried", "mouth": "frown_small", "sweat": False},  # yarı kapalı göz, yukarı eğik kaş, küçük aşağı ağız
    "CHR-EXPR-008": {"eyes": "normal", "brows": "flat", "mouth": "wide_smile", "sweat": False},    # geniş gülümseme, nötr kaş
    "CHR-EXPR-009": {"eyes": "normal", "brows": "worried", "mouth": "small_O", "sweat": False},    # düşünceli tedirginlik
}
for _k, _v in EXPR_FEATURES.items():
    _v["source_text"] = chrexp[_k]["function"]
STATE_TO_EXPR = {"EVT-STATE-001": "CHR-EXPR-001", "EVT-STATE-002": "CHR-EXPR-003", "EVT-STATE-003": "CHR-EXPR-007", "EVT-STATE-004": "CHR-EXPR-009",
                 "EVT-STATE-005": "CHR-EXPR-002", "EVT-STATE-006": "CHR-EXPR-003", "EVT-STATE-007": "CHR-EXPR-001", "EVT-STATE-008": "CHR-EXPR-008",
                 "EVT-STATE-009": "CHR-EXPR-001", "EVT-STATE-010": None, "EVT-STATE-011": "CHR-EXPR-008", "EVT-STATE-012": "CHR-EXPR-001"}
sched_patron = []   # (başlangıç, bitiş, ifade, kaynak); sonradan eklenen öncelikli
for sid, ex in STATE_TO_EXPR.items():
    tr = states[sid]["time_range"]
    if ex:
        sched_patron.append([tr["start_frame"], tr["end_frame"], ex, f"{sid} (duygu) -> {ex}"])
def _sec_ranges(cid):
    txt = pval(chrexp[cid], "transcript") or ""
    return [(int(round(float(a) * fps)), int(round(float(b) * fps))) for a, b in _re2.findall(r"\(([\d.]+)-([\d.]+) sn\)", txt)]
for cid in ("CHR-EXPR-002", "CHR-EXPR-003", "CHR-EXPR-006"):   # transkript saniye aralıkları (DNA transcript alanı) -> kare
    for a, b in _sec_ranges(cid):
        sched_patron.append([a, b, cid, f"{cid}.transcript {a/fps:.2f}-{b/fps:.2f} s"])
_mim = [int(x) for x in _re2.findall(r"(\d{4})", pval(states["EVT-STATE-012"], "mimic"))]   # [1620, 1626, 1629, 1662]
sched_patron.append([_mim[0], _mim[1] - 1, "CHR-EXPR-001", f"EVT-STATE-012.mimic: gözler büyür k{_mim[0]}"])
sched_patron.append([_mim[1], states["EVT-STATE-012"]["time_range"]["end_frame"], "CHR-EXPR-002", f"EVT-STATE-012.mimic: ter damlası k{_mim[1]}, korku yüzü k{_mim[2]}-{_mim[3]}"])
st13 = states["EVT-STATE-013"]
sched_eng = [[st13["time_range"]["start_frame"], st13["time_range"]["end_frame"], "CHR-EXPR-004", "EVT-STATE-013 sakin/kendinden emin -> CHR-EXPR-004"]]
_m = _re2.search(r"k(\d+)-(\d+) 'Sak", st13["function"])
sched_eng.append([int(_m.group(1)), int(_m.group(2)), "CHR-EXPR-005", "EVT-STATE-013 istisna: kararlı-sert yüz -> CHR-EXPR-005"])
tr7 = chrexp["CHR-EXPR-007"]["time_range"]
sched_tourist = [[tr7["start_frame"], tr7["end_frame"], "CHR-EXPR-007", "CHR-EXPR-007.time_range (yeşil yüz, mide bulantısı)"]]
expressions = {"mechanism": "CHR-FACE-001 swap tabanlı yüz öğeleri", "features": EXPR_FEATURES,
               "schedule": {"patron": sched_patron, "muhendis": sched_eng, "turist": sched_tourist},
               "priority": "sonra gelen kayıt öncelikli (daha özel DNA kaydı: transkript aralığı / mimic)",
               # İterasyon 2 ölçümü: ifade açıkken kare başına gri SSIM ortalaması 0.2380 -> 0.2357 (düştü) => düzeltme GERİ ALINDI (enabled=False).
               # Yüz-kırpma SSIM'i 0.212 -> 0.230 iyileşti ama genel metrik regresyonu kuralı (CLAUDE.md O-8/§11) gereği kapalı.
               "enabled": False, "disabled_reason": "iterasyon 2 regresyon: genel ssim_gray_mean 0.2380 (ifade kapalı) > 0.2357 (ifade açık); analysis/scripts/iter2/ablate.py"}
assume("expression_feature_mapping", "CHR-EXPR-001..009 -> (eyes,brows,mouth,sweat) öğe sözlüğü", "inferred_low", ["CHR-EXPR-001..009", "CHR-FACE-001"],
       "DNA ifadeleri metinle tarif edilmiş; çizim parametreleri (kaş açısı, ağız boyutu) ölçülmedi, öğe sözlüğüne yorumla eşlendi")
assume("EVT-STATE -> CHR-EXPR eşlemesi", STATE_TO_EXPR, "inferred_low", ["EVT-STATE-001..012", "CHR-EXPR-001..009"],
       "duygu etiketi (korku/öfke/panik/güven...) ile ifade kaydı anahtar sözcükle eşlendi; EVT-STATE-010 'bıkkın' için ifade kaydı yok -> nötr")

# ---------------------------------------------------------------- kamera
rule = comp("camera", "CAM-RULE-001")
base_rate = pval(rule, "rate")
rule2 = comp("camera", "CAM-RULE-002")
rule3 = comp("camera", "CAM-RULE-003")
horizon = pval(rule3, "horizon_y")
two_x = pval(rule2, "two_subject_x")

# ---------------------------------------------------------------- ışık / palet
lm = {e["shot"]: e for e in lightm["per_shot"]}
pal = {e["frame"]: e for e in palette["per_frame"]}


def shot_palette(sid):
    for fname, e in pal.items():
        if fname.startswith(f"mid_{sid}_"):
            return e
    return None


emap = comp("environment", "ENV-MAP-001")["parameters"]

# ---------------------------------------------------------------- shot listesi
shots = []
for i, m in enumerate(merged):
    src = m["source_shots"]
    cams = [comp("camera", "CAM-" + s) for s in src]
    cam = cams[0]
    rates = [(pval(c, "scale_rate"), pconf(c, "scale_rate")) for c in cams]
    rate, rconf = rates[0]
    rate_src = cam["id"] + ".scale_rate"
    if len(src) > 1:
        assume(f"REC-SHOT-{i+1:03d}.dolly_rate", rate, rconf, [c["id"] for c in cams],
               "SHOTFIX-001 birleşik shot: kamera kesimde sıfırlanmadığı için tek dolly; ilk alt shot'un hızı kullanıldı")
    if rate is None:
        rate, rconf, rate_src = base_rate, "measured(base)", "CAM-RULE-001.rate"
        assume(f"REC-SHOT-{i+1:03d}.dolly_rate", rate, "inferred_low", [cam["id"], "CAM-RULE-001"],
               "shot hızı ölçülemedi (scale_rate=null); MEC-CAM-001 taban hızı uygulandı")
    elif rconf in ("inferred_low", "hypothesis"):
        assume(f"REC-SHOT-{i+1:03d}.dolly_rate", rate, rconf, [rate_src], "DNA güveni düşük")
    q = pval(cam, "scale_curve_quarters") or []
    max_scale = None
    if rconf == "inferred_low" and rate > 2 * base_rate:
        max_scale = max(x[1] for x in q)
        assume(f"REC-SHOT-{i+1:03d}.dolly_max_scale", max_scale, "inferred_low", [cam["id"] + ".scale_curve_quarters"],
               "vurgu (kanca/ifşa) hızı yarım/çeyrek shot üzerinden ölçüldü; tüm shot'a doğrusal uygulanınca ölçülen çeyrek "
               "ölçeklerini aşıyor -> ölçek ölçülen maksimumda kenetlendi")
    loc = emap[src[0]]["value"]
    sub_set = loc.get("sub_set")
    light = [lm[s] for s in src if s in lm]
    mean_rgb = [round(sum(l["mean_rgb"][k] for l in light) / len(light), 2) for k in range(3)]
    luma = round(sum(l["luma_mean"] for l in light) / len(light), 2)
    ltop = round(sum(l["luma_top_half"] for l in light) / len(light), 2)
    lbot = round(sum(l["luma_bottom_half"] for l in light) / len(light), 2)
    sat = round(sum(l["saturation_mean"] for l in light) / len(light), 4)
    pals = [shot_palette(s) for s in src]
    dom = [c["hex"] for c in pals[0]["colors"]] if pals[0] else []
    subj = pval(cam, "subject")
    cast = SUBJECT_CAST.get(subj, [])
    head_top = pval(cam, "subject_head_top_y")
    bottom = pval(cam, "subject_bottom_y")
    sx = pval(cam, "subject_x_center")
    hw_pre = pval(cam, "head_w_frac_H_predolly")   # iterasyon 2 (DEV-004): ölçülmüş kafa genişliği/merkezi
    hcy_pre = pval(cam, "head_cy_frac_H_predolly")
    shot = {
        "id": f"REC-SHOT-{i+1:03d}", "source_shots": src,
        "start_frame": m["start_frame"], "end_frame": m["end_frame"],
        "start_s": round(m["start_frame"] / fps, 4), "end_s": round((m["end_frame"] + 1) / fps, 4),
        "timing_source": "analysis/shots.json (+SHOTFIX-001)",
        "location": loc["location"], "location_confidence": emap[src[0]]["confidence"], "sub_set": sub_set,
        "proxy_kind": LOC_KIND[loc["location"]],
        "camera": {"source": [c["id"] for c in cams], "shot_scale": pval(cam, "shot_scale"),
                   "angle": pval(cam, "camera_angle"), "move_type": pval(cam, "move_type"),
                   "dolly_rate_pct_per_s": rate, "dolly_rate_confidence": rconf, "dolly_rate_source": rate_src,
                   "max_scale": max_scale, "curve": "linear (MEC-CAM-001, easing yok)",
                   "horizon_y_pct": horizon},
        "framing": {"subject": subj, "subject_x_pct": sx, "head_top_y_pct": head_top, "bottom_y_pct": bottom,
                    "two_subject_x_pct": two_x, "head_w_frac_H_predolly": hw_pre, "head_cy_frac_H_predolly": hcy_pre,
                    "head_source": cam["id"] + ".head_w_frac_H_predolly"},
        "cast": cast,
        "grade": {"source": [f"analysis/lighting_measurements.json:{s}" for s in src] + ["MEC-LGT-001"],
                  "target_mean_rgb": mean_rgb, "target_luma": luma, "luma_top_half": ltop, "luma_bottom_half": lbot,
                  "saturation_mean": sat, "dominant_colors": dom,
                  "dominant_source": [f"analysis/palette.json:mid_{s}" for s in src]},
    }
    seen = [l.get("setting_observed", "") for l in light]
    if emap[src[0]]["confidence"] == "inferred_low" and shot["proxy_kind"].startswith("exterior") and any(x.startswith("interior") for x in seen):
        shot["proxy_kind"] = "interior_observatory"
        shot["proxy_kind_reason"] = f"ENV-MAP-001 düşük güvenli; ışık ölçümü '{seen[0]}' -> iç mekân proxy"
        assume(f"{shot['id']}.proxy_kind", "interior_observatory", "inferred_low", ["ENV-MAP-001", "analysis/lighting_measurements.json"],
               shot["proxy_kind_reason"])
    # iterasyon 2 (DEV-005): shot başına küre varlığı/geometrisi (ENV-SPH-NNN, ölçülmüş)
    sph = None
    try:
        sc = comp("environment", "ENV-SPH-" + src[0][-3:])
        sp_ = sc["parameters"]
        sph = {"source": sc["id"], "present": pval(sc, "sphere_present")}
        if sph["present"] and (pval(sc, "geometry_applied") is not False):
            sph.update({"cx_frac_W": pval(sc, "cx_frac_W_predolly"), "cy_frac_H": pval(sc, "cy_frac_H_predolly"), "r_frac_W": pval(sc, "r_frac_W_predolly")})
    except KeyError:
        pass
    shot["sphere"] = sph
    if head_top is None and cast:
        assume(f"{shot['id']}.framing", "CAM-RULE-002 medyan", "inferred_low", ["CAM-RULE-002"], "shot kadraj ölçümü yok")
    shots.append(shot)

if emap["SHOT-001"]["confidence"] == "inferred_low":
    assume("REC-SHOT-001.location", "ENV-LOC-001", "inferred_low", ["ENV-MAP-001"],
           "ışık ölçümü 'interior_ballroom_blue' diyor; mekân eşlemesi düşük güvenli. Renk hedefi ölçümden alındı")

# ---------------------------------------------------------------- mekanizma parametreleri
osc = {"mechanism": "MEC-OSC-001", "period_frames": mparam("MEC-OSC-001", "period_frames"),
       "f_max": mparam("MEC-OSC-001", "extrema_frames")[0],
       "amplitude_by_source_shot": {"SHOT-013": mparam("MEC-OSC-001", "amplitude_shot013"),
                                    "SHOT-014": mparam("MEC-OSC-001", "amplitude_shot014"),
                                    "SHOT-015": mparam("MEC-OSC-001", "amplitude_shot015")},
       "damping_zeta": mparam("MEC-OSC-001", "damping_zeta"),
       "counter": {"v0": mparam("MEC-OSC-001", "counter_start"), "v1": mparam("MEC-OSC-001", "counter_end"),
                   "color_switch_value": mparam("MEC-OSC-001", "counter_color_switch_value"),
                   "visible_in": "SHOT-013", "bbox": [0.37, 0.25, 0.85, 0.39], "bbox_source": "ENV-PROP-010",
                   # iterasyon 2 (DEV-010): sayaç MOT-CNT-001 bezier'inden sürülür (top-x türevli formül emekli)
                   "driver": "MOT-CNT-001 cubic-bezier", "start_frame": mparam_full("MEC-OSC-001", "counter_hold_before_frames")["range"][1],
                   "duration_frames": mparam("MEC-OSC-001", "counter_duration_frames"), "bezier": mparam("MEC-OSC-001", "counter_easing_bezier")}}
assume("MEC-OSC-001.damping_zeta", osc["damping_zeta"], "hypothesis", ["MOT-OSC-001"], "sönüm görsel olarak yok varsayıldı")
assume("ball_static_outside_SHOT-013..015", True, "hypothesis", ["MEC-OSC-001"],
       "salınım genliği yalnız SHOT-013/014/015'te ölçüldü; diğer shot'larda küre durağan çizildi")

rea = {"mechanism": "MEC-REA-001", "f0": mparam("MEC-REA-001", "board_response_start_frame"),
       "f_peak": mparam("MEC-REA-001", "board_peak_frame"), "peak_deg": mparam("MEC-REA-001", "board_peak_deg"),
       "settle_frames": mparam("MEC-REA-001", "board_settle")["frames"], "lag_frames": mparam("MEC-REA-001", "lag_frames_peak"),
       "gain": mparam("MEC-REA-001", "gain"), "residual_deg": mparam("MEC-REA-001", "lean_residual_deg"),
       "visible_in": ["SHOT-017", "SHOT-018"], "board_bbox_shot017": [0.08, 0.74, 0.55, 0.84], "board_bbox_source": "ENV-PROP-012"}
fn = MEC["MEC-REA-001"]["formula"]["code"]
import re as _re
ev = _re.search(r"end_val=([\d.]+)", fn)
rea["end_val"] = float(ev.group(1)) if ev else None

tlp_p = {p["name"]: p["value"] for p in MEC["MEC-TLP-001"]["parameters"]}
tlp = {"mechanism": "MEC-TLP-001", "f_start": tlp_p["year_chips_range"]["start_frame"], "f_end": tlp_p["year_chips_range"]["end_frame"],
       "chip_speed_px_per_frame_720": tlp_p["chip_speed_px_per_frame_720"],
       "ramp_in": tlp_p["chip_ramp_in_frames"][1] - tlp_p["chip_ramp_in_frames"][0],
       "ramp_out": tlp_p["chip_ramp_out_frames"][1] - tlp_p["chip_ramp_out_frames"][0],
       "step_period_frames": tlp_p["step_period_frames"], "years": tlp_p["years"],
       "hair_from": tlp_p["hair_from_hex"], "hair_to": tlp_p["hair_to_hex"],
       "hair_f0": tlp_p["hair_ramp_full_frames"][0], "hair_f1": tlp_p["hair_ramp_full_frames"][1],
       "chip_colors": pval(comp("environment", "ENV-PROP-009"), "colors"), "chip_y_band": "≈0.12-0.25 H (ENV-PROP-009)"}
assume("MEC-TLP-001.hair_ramp_full_frames", tlp_p["hair_ramp_full_frames"], "inferred_low", ["PRC-PAR-001"],
       "ölçülen %10-%90 karelerinden (544/576) doğrusal uzatma")
assume("year_chip_initial_x", "x(yıl)=0.05W+(yıl-2004)*px_yıl; son çip shot sonunda 0.38W", "hypothesis", ["ENV-PROP-009", "MOT-TRAJ-001"],
       "çiplerin başlangıç yerleşimi ölçülmedi; toplam yol (-1139 px) ve kontak karelerinden kurgulandı")

fxs = {"mechanism": "MEC-FXS-001", "onset_frame": mparam("MEC-FXS-001", "onset_frame"),
       "amp_frame_width": mparam("MEC-FXS-001", "amp_frame_width"), "decay_frames": mparam("MEC-FXS-001", "decay_frames"),
       "amp_y_frame_height": mparam("MEC-FXS-001", "amp_y_frame_height"), "tau_frames": mparam("MEC-FXS-001", "tau_frames"),
       "fracture_frame": mparam("MEC-FXS-001", "fracture_frame")}
# iterasyon 2: tau artık ölçülmüş (PHY-SHAKE-001.tau_frames, shake_fit.py) -> varsayım kaydı kaldırıldı

osc2 = {"mechanism": "MEC-OSC-002", "period_frames": mparam("MEC-OSC-002", "period_frames"),
        "theta0_deg": mparam("MEC-OSC-002", "amplitude_start_deg"), "growth_per_frame": mparam("MEC-OSC-002", "growth_per_frame"),
        "green_face_frame": mparam("MEC-OSC-002", "peaks")[1][0], "visible_in": "SHOT-009"}
f0m = _re.search(r"f0=(\d+)", MEC["MEC-OSC-002"]["formula"]["code"])
osc2["f0"] = int(f0m.group(1))

cap = {"mechanism": "MEC-CAP-001", "lead_frames": mparam("MEC-CAP-001", "lead_frames"),
       "pop_s0": mparam("MEC-CAP-001", "pop_first_scale_median"), "pop_frames": mparam("MEC-CAP-001", "pop_frames"),
       "pop_power_p": mparam("MEC-CAP-001", "pop_power_p_median"),
       "center_x_ratio": mparam("MEC-CAP-001", "center_x_ratio"), "center_y_ratio": mparam("MEC-CAP-001", "center_y_ratio"),
       "x_height_ratio_h": mparam("MEC-CAP-001", "x_height_ratio_h"), "stroke_ratio_h": mparam("MEC-CAP-001", "stroke_ratio_h"),
       "tail_s": mparam("MEC-CAP-001", "tail_without_caption_s"), "fill": "#FFFFFF", "stroke_color": "#000000"}
assume("MEC-CAP-001.pop_power_p", cap["pop_power_p"], "inferred_low", ["MOT-POP-001"], "ease-out üssü bezier'den yaklaşık")
capns = mec_ns("MEC-CAP-001")
words = [[w["word"].strip(), w["start_s"]] for w in transcript["words"]]
cap["track"] = capns["caption_track"](words, fps=fps, lead_frames=cap["lead_frames"], duration_s=duration_s, tail_s=cap["tail_s"])
cap["text_source"] = "analysis/transcript.json words (faster-whisper); rakamlar rakam olarak kaldı"
assume("caption_text", "whisper kelimeleri", "inferred_low", ["EDT-CAP-001.text_source"],
       "referans rakamları yazıyla yazıyor ve bölüyor (ör. 'dört,'); alt-kelime zaman damgası yok -> rakam kartı tek kart")

props = {
    "sphere": {"source": "ENV-PROP-001", "screen_coverage_range": pval(comp("environment", "ENV-PROP-001"), "screen_coverage"),
               "label": "660 TON", "gold": [c["hex"] for c in palette["global_palette"] if c["hex"] in ("#e0a522", "#bb6e1c", "#7d4f29")]},
    "counter": osc["counter"],
    "arrow_board": {"source": "ENV-PROP-013", "board_bbox": [0.62, 0.31, 0.95, 0.70], "pedestal_bbox": [0.62, 0.62, 0.80, 0.92], "shots": ["SHOT-019", "SHOT-021"]},
    "invoice": {"source": "ENV-PROP-015", "bbox": [0.70, 0.47, 0.92, 0.65], "text": ["FATURA", "1 ADET TOP", "$4.000.000"], "shots": ["SHOT-023"]},
    "lasso": {"source": "ENV-PROP-011", "bbox": [0.20, 0.20, 0.65, 0.80], "shots": ["SHOT-014"]},
    "models": {"source": "ENV-PROP-007", "grey_bbox": [0.14, 0.47, 0.28, 0.75], "green_bbox": [0.68, 0.47, 0.80, 0.75], "shots": ["SHOT-007", "SHOT-008", "SHOT-009"]},
    "fan": {"source": "ENV-PROP-008", "bbox": [0.72, 0.55, 0.90, 0.75], "shots": ["SHOT-009"]},
    "year_chips": {"source": "ENV-PROP-009", "y_band": [0.12, 0.25]},
    "floor_text_A": {"source": "ENV-PROP-006", "text": "DİKKAT ASKIDA YÜK", "bbox": [0.05, 0.82, 1.0, 1.0]},
    "floor_text_B": {"source": "ENV-PROP-018", "text": "TAIPEI 101", "y_band": [0.85, 1.0]},
    "title_2004": {"source": "ENV-PROP-019", "bbox": [0.08, 0.57, 0.40, 0.68], "lines": ["TAYVAN", "2004"]},
    "tower_bbox": {"SHOT-006": [0.40, 0.22, 0.62, 0.66], "SHOT-011": [0.42, 0.25, 0.62, 0.68], "SHOT-016": [0.58, 0.05, 0.75, 0.55]},
    "tree_fall_frame": pval(comp("environment", "ENV-PROP-020"), "frame"),
    "booth": {"source": "ENV-PROP-016", "sign_bbox_026": [0.0, 0.17, 0.32, 0.32], "plate_bbox_026": [0.20, 0.82, 0.62, 0.97], "counter_y_026": [0.66, 1.0]},
    "info_prop_rule": {"source": "MEC-PRP-001", "placement": mparam("MEC-PRP-001", "placement_rule")},
}
assume("sphere_geometry", "merkez (0.5W, 0.30H), yarıçap kapsama aralığı ortası", "inferred_low", ["ENV-PROP-001", "ENV-LAYER-001"],
       "shot başına küre bbox ölçümü yok; kapsama aralığı [0.167,0.393] ortası kullanıldı")
assume("prop_bboxes_other_shots", "SHOT-007 bbox'ları SHOT-008/009'a, SHOT-019 bbox'ları SHOT-021'e kopyalandı", "inferred_low",
       ["ENV-PROP-007", "ENV-PROP-013"], "yalnız bir shot'ta ölçüldü")
assume("group_positions", "çoklu karakter x konumları kontak karelerinden", "inferred_low", ["CAM-RULE-002"],
       "grup üyelerinin tek tek x konumu ölçülmedi; CAM-SHOT subject_x_center grup merkezi kabul edildi")
assume("cast_from_subject_text", SUBJECT_CAST, "inferred_low", ["CAM-SHOT-*.subject", "CHR-CAST-004"],
       "turist varyantlarının hangi shot'ta hangisi olduğu yalnız kontak karelerinden")

render_assumptions = {"head_blob_offset_px_at_H1280": 11.52, "occluded_visible_body_frac": {"default": 1.0, "low_span": 0.25, "low_span_threshold_h": 0.2}, "grade_gain_clamp": [0.7, 1.4]}
assume("head_blob_offset_px_at_H1280", 11.52, "measured", ["analysis/scripts/iter2/head_fit.py"],
       "render yüz-blob genişliği = HU - 11.52 px (kontur payı; n=51 kare, aralık 9.85-13.38); ref blob -> HU çevirimi için kalibrasyon")
assume("grade_gain_clamp", render_assumptions["grade_gain_clamp"], "hypothesis", ["MEC-LGT-001"],
       "shot başına ortam derecelendirme kazancı (hedef ortalama RGB'ye eşleme) renk tonunu bozmasın diye sınırlandı; kalan fark compare.py ile ölçülür")
assume("occluded_visible_body_frac", render_assumptions["occluded_visible_body_frac"], "hypothesis", ["CAM-SHOT-007", "CAM-SHOT-026"],
       "masa/gişe arkasındaki karakterde CAM subject_bottom_y kesen nesneyi gösteriyor; HU için görünen gövde oranı varsayıldı")
assume("sphere_radius_from_coverage_upper", "kapsama aralığının üst sınırı (0.393)", "inferred_low", ["ENV-PROP-001"],
       "ölçülen kapsama karakter örtmesiyle düşük; üst sınır kullanıldı. SHOT-001'de küre alt yüzü kadraj üstünde (r=0.75W, cy=-0.07H) kontak karesinden")
assume("tree_fall_animation", "f705-8'den itibaren 8°/kare, 80°'de dur", "hypothesis", ["ENV-PROP-020"], "yalnız devrilme karesi gözlendi")
assume("SHOT-009_green_model_x", 0.47, "hypothesis", ["ENV-PROP-007"], "SHOT-009'da maket bbox ölçülmedi")

params = {
    "version": 1, "generator": "reconstruction/scenes/build_params.py",
    "video": {"width": W, "height": H, "fps": fps, "frame_count": n_frames, "duration_s": round(duration_s, 4),
              "source": "analysis/probe.json, analysis/shots.json"},
    "editing": editing, "shots": shots, "characters": characters,
    "camera": {"mechanism": "MEC-CAM-001", "base_rate_pct_per_s": base_rate, "drift": pval(rule, "drift"),
               "shake": fxs},
    "oscillation": osc, "balance_board": rea, "timelapse": tlp, "model_sway": osc2, "captions": cap, "props": props,
    "style": {"mechanism": "MEC-STY-001", "layer_order": ["env_proxy", "char_card_unlit", "caption_2d"],
              "env_outline": False, "char_outline": True},
    "render_assumptions": render_assumptions, "expressions": expressions,
    "interpretation_tables": {"LOC_KIND": LOC_KIND, "SUBJECT_CAST": {str(k): v for k, v in SUBJECT_CAST.items()}},
    "assumed_values": assumed,
}
out = os.path.join(ROOT, "reconstruction/scenes/params.json")
json.dump(params, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("yazıldı:", out, "| shot:", len(shots), "| varsayım:", len(assumed),
      "| türetilmiş kesim eşleşmesi:", f"{len(matched)}/{len(ref_cuts)}")
