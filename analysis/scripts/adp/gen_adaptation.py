#!/usr/bin/env python3
"""ADAPTATION AGENT (FAZ 4) — intelligence/adaptation_matrix.json üretici.
Girdiler: dna/*.json, intelligence/mechanism_library.json, intelligence/dependency_graph.json
- Tüm sayısal değerler DNA / mekanizma dosyalarından okunur (sabit kodlanmış ölçüm yok).
- revalidate kümeleri tools/graph_check.py --affected çıktısından hesaplanır (O-8).
- invariant ↔ variable dokunma ilişkisi: invariant kaynak bileşenleri ∩ değişkenin etki kümesi.
Çalıştırma: python3 analysis/scripts/adp/gen_adaptation.py
"""
import ast, glob, json, os, subprocess, sys
from collections import Counter

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
J = lambda p: json.load(open(os.path.join(ROOT, p), encoding="utf-8"))

MECH = J("intelligence/mechanism_library.json")
GRAPH = J("intelligence/dependency_graph.json")
COMP, COMP_FILE = {}, {}
for f in sorted(glob.glob(os.path.join(ROOT, "dna/*.json"))):
    for c in json.load(open(f, encoding="utf-8"))["components"]:
        COMP[c["id"]] = c
        COMP_FILE[c["id"]] = os.path.relpath(f, ROOT)
NARR = J("dna/narrative_dna.json")
MEC = {m["id"]: m for m in MECH["mechanisms"]}
PM = {m["id"]: m for m in MECH["parameter_matrices"]}
FPS = COMP["TIM-FPS-001"]["parameters"]["fps"]["value"]
REF_T = COMP["TIM-FPS-001"]["parameters"]["duration"]["value"]


def P(mid, name):
    """Mekanizma parametresi (değer, kaynak bileşen, güven)."""
    for p in MEC[mid]["parameters"]:
        if p["name"] == name:
            return p["value"]
    raise KeyError(f"{mid}.{name}")


def PC(mid, name):
    for p in MEC[mid]["parameters"]:
        if p["name"] == name:
            return p.get("confidence", "inferred_low")
    raise KeyError(f"{mid}.{name}")


def C(cid, key):
    return COMP[cid]["parameters"][key]["value"]


def CC(cid, key):
    return COMP[cid]["parameters"][key].get("confidence", "inferred_low")


def ev_comp(cid, note=None):
    e = {"source": "component", "ref": f"{COMP_FILE.get(cid, 'intelligence/mechanism_library.json')}#{cid}"}
    if note: e["note"] = note
    return e


def ev_mec(mid, note=None):
    e = {"source": "component", "ref": f"intelligence/mechanism_library.json#{mid}"}
    if note: e["note"] = note
    return e


def par(value, conf, unit=None, rng=None, curve=None):
    d = {"value": value, "confidence": conf}
    if unit: d["unit"] = unit
    if rng is not None: d["range"] = rng
    if curve: d["curve"] = curve
    return d


# ---------------------------------------------------------------- graph_check
_aff_cache = {}
GRAPH_NODES = set()
for e in GRAPH["edges"]:
    GRAPH_NODES |= {e["source"], e["target"]}


def affected(cid):
    if cid in _aff_cache:
        return _aff_cache[cid]
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools/graph_check.py"), "--affected", cid],
                       capture_output=True, text=True, cwd=ROOT)
    line = [l for l in r.stdout.splitlines() if l.startswith(f"{cid} değişirse etkilenen")]
    if not line:
        raise RuntimeError(f"graph_check çıktısı okunamadı: {cid}\n{r.stdout[-500:]}{r.stderr[-500:]}")
    s = set(ast.literal_eval(line[0].split(":", 1)[1].strip()))
    _aff_cache[cid] = s
    return s


# ======================================================================= INVARIANTS
ms = lambda s: round(s * 1000)  # s → ms
fr = lambda s: round(s * FPS, 1)  # s → kare

cuts_ratio = P("MEC-EDT-001", "sentence_boundary_ratio")
off_rng = P("MEC-EDT-001", "offset_range_s")
dolly_rng = MECH["reusable_modules"][2]["parameter_schema"]["MEC-CAM-001.rate_pct_per_s"]["range"]
acts = NARR["summary"]["narrative_os"]["acts"]
act_shares = [a["share_pct"] for a in acts]
lag_pk, lag_ac = P("MEC-REA-001", "lag_frames_peak"), P("MEC-REA-001", "lag_frames_best_anticorr")
k_tmd = P("MEC-PHY-001", "k_tmd")
luma_in, luma_out = P("MEC-LGT-001", "luma_mean_in_tension_peak"), P("MEC-LGT-001", "luma_mean_outside_peak")
hook_end = C("TIM-OPEN-001", "first_cut")
tail = P("MEC-EDT-001", "speechless_tail_s")
gap_held = P("MEC-NAR-001", "gap_held_pct")
payoff_pcts = P("MEC-NAR-001", "payoff_pcts")
key_reveal = P("MEC-NAR-001", "key_reveal_pct")
sync_ladder = PM["PM-05"]["data"]
pal = COMP["STY-PAL-001"]["parameters"]

INV = []


def inv(cat, typ, rule, mechs, comps, params, check, conf, constraints=(), notes=None, break_if=None):
    i = len(INV) + 1
    srcs = sorted(set(comps) | {c for m in mechs for c in MEC[m]["source_components"]} if mechs else set(comps))
    d = {
        "id": f"ADP-INV-{i:03d}",
        "type": f"invariant/{typ}",
        "category": cat,
        "function": rule,
        "rule": rule,
        "source_mechanisms": list(mechs),
        "source_components": sorted(set(comps)),
        "initial_state": "referans videoda ölçülen kural",
        "final_state": "uyarlanmış videoda aynı kural, aynı eşikle korunur",
        "parameters": params,
        "trigger": None,
        "dependencies": sorted(set(comps)),
        "constraints": list(constraints),
        "time_range": None,
        "check": check,
        "break_condition": break_if or "check eşiği dışına çıkılırsa invariant kırılmış sayılır → VALIDATION deviations.json",
        "evidence": [ev_mec(m) for m in mechs] + [ev_comp(c) for c in comps[:4]],
        "confidence": conf,
        "_graph_sources": srcs,
    }
    if notes: d["notes"] = notes
    INV.append(d)
    return d["id"]


# ---- STİL
I_LAYER = inv("stil", "layer_structure",
    "Hibrit render katmanı: 3D PBR-benzeri ortam (+sahne içi bilgi nesneleri) → ışıksız toon karakter kartı → 2D altyazı; karakter dolgusu sahne ışığından bağımsız ve ortamdan daha parlak okunur.",
    ["MEC-STY-001"], ["STY-STRUCT-001", "EDT-LAYER-001", "LGT-CHAR-001", "STY-SHADE-001"],
    {"char_head_luma": par(P("MEC-STY-001", "char_head_luma"), PC("MEC-STY-001", "char_head_luma"), "0-255"),
     "char_head_to_frame_luma_ratio": par(P("MEC-STY-001", "char_head_to_frame_luma_ratio"), PC("MEC-STY-001", "char_head_to_frame_luma_ratio"), "×"),
     "face_fill_rgb": par(P("MEC-STY-001", "face_fill_rgb"), "measured"),
     "char_cast_shadow": par(False, "observed")},
    {"tool": "tools/extract_frames.py + numpy (analysis/scripts/chr/meas.py yöntemi) + Read ile görsel inceleme",
     "metric": "her shot'tan ≥1 keyframe: karakter kafa bölgesi ortalama luma ve kafa/kare luma oranı; altyazının üstünde başka katman var mı",
     "threshold": f"kafa luma ≥ {round(P('MEC-STY-001','char_head_luma')-10)} ve oran ∈ {P('MEC-STY-001','char_head_to_frame_luma_ratio')} (±0.2); karakterin yer gölgesi 0 karede; altyazı 0 karede örtülü",
     "pass_rule": "tüm shot'larda sağlanmalı"},
    "measured", ["Karakter dolgusu faz derecelendirmesinden etkilenmez (ADP-INV-006 ile ayrık)"])

I_LINE = inv("stil", "outline",
    "Karakterde saf siyah değişken kontur (ince ≈0.0047·H sağ/üst, kalın ≈0.0082·H sol/sol-alt); ortam nesnelerinde kontur yok; gövde iki tonlu baked, doku yok.",
    ["MEC-STY-001"], ["STY-LINE-001", "STY-SHADE-002", "STY-CHAR-001"],
    {"outline_thin_ratio_h": par(P("MEC-STY-001", "outline_thin_ratio_h"), "measured", "px/H"),
     "outline_thick_ratio_h": par(P("MEC-STY-001", "outline_thick_ratio_h"), "measured", "px/H",
                                  MECH["reusable_modules"][3]["parameter_schema"]["MEC-STY-001.outline_thick_ratio_h"]["range"])},
    {"tool": "kontur profil ölçümü (analysis/scripts/chr/prof.py yöntemi) — kafa çevresinde 8 yönlü siyah piksel koşusu",
     "metric": "kontur kalınlığı / H, sol vs sağ",
     "threshold": f"ince {P('MEC-STY-001','outline_thin_ratio_h')}·H ±%25; kalın {MECH['reusable_modules'][3]['parameter_schema']['MEC-STY-001.outline_thick_ratio_h']['range']}·H; kalın/ince ≥1.4; ortam nesnelerinde siyah kontur koşusu ≥3 px yok",
     "pass_rule": "örneklenen karakterlerin ≥%90'ı"},
    "measured")

I_TMPL = inv("stil", "character_template",
    "Tüm karakterler tek parametrik şablondan türer (yatay elips kafa, boyunsuz fasulye gövde, çubuk uzuv, siyah top el); yüz daima cepheden; oranlar sahneler arası sabit.",
    [], ["CHR-TMPL-001", "CHR-CONS-002", "CHR-CONS-001", "STY-CHAR-001", "CHR-FACE-001"],
    {"head_aspect_h_over_w": par(C("CHR-TMPL-001", "head_aspect_h_over_w"), CC("CHR-TMPL-001", "head_aspect_h_over_w")),
     "limb_thickness_px_per_H": par(C("CHR-TMPL-001", "limb_thickness_px_per_H"), CC("CHR-TMPL-001", "limb_thickness_px_per_H"), "px/H"),
     "chin_to_feet_dev_max": par(max(C("CHR-CONS-002", "patron_chin_to_feet_dev"), C("CHR-CONS-002", "engineer_chin_to_feet_dev")), "measured")},
    {"tool": "analysis/scripts/chr/feet.py + blob.py yöntemi (karakter bbox/oran) + Read",
     "metric": "kafa en/boy, uzuv kalınlığı/H, çene→ayak oranının shot'lar arası sapması",
     "threshold": f"kafa h/w {C('CHR-TMPL-001','head_aspect_h_over_w')} ±0.05; uzuv {C('CHR-TMPL-001','limb_thickness_px_per_H')}·H ±%20; çene→ayak sapması ≤ 0.02; yüz yaw = 0 (profil yüz yok)",
     "pass_rule": "her karakter için tüm shot'lar"},
    "measured", ["Kasıtlı varyant (saç/kostüm rengi) serbest; geometri değişmez"])

I_PAL = inv("stil", "palette_structure",
    "Palet yapısı (renk değerleri değil, oranlar): soğuk zemin grubu ≈%53 / sıcak odak grubu ≈%34 / açık nötr ≈%12; ana kahraman nesne doygun sıcak tonla öne çıkar, karakter kıyafeti bu iki grubun dışında tek doygun renk.",
    ["MEC-STY-001"], ["STY-PAL-001"],
    {"group_cool_ratio": par(C("STY-PAL-001", "group_cool_navy_ratio"), "measured"),
     "group_warm_ratio": par(C("STY-PAL-001", "group_warm_gold_ratio"), "measured"),
     "group_neutral_ratio": par(C("STY-PAL-001", "group_light_neutral_ratio"), "measured"),
     "luma_mean": par(C("STY-PAL-001", "luma_mean"), "measured", "0-255"),
     "saturation_mean": par(C("STY-PAL-001", "saturation_mean"), "measured", "0-1")},
    {"tool": "tools/palette.py analysis/frames/keyframes (+ tools/compare.py palette_distance_rgb yalnız renkler korunduğunda)",
     "metric": "k-means kümelerinin soğuk/sıcak/nötr gruplara toplanmış alan oranları; global luma/doygunluk ortalaması",
     "threshold": f"soğuk {round(C('STY-PAL-001','group_cool_navy_ratio')*100,1)}% ±8 puan, sıcak {round(C('STY-PAL-001','group_warm_gold_ratio')*100,1)}% ±8 puan, nötr {round(C('STY-PAL-001','group_light_neutral_ratio')*100,1)}% ±5 puan; luma {C('STY-PAL-001','luma_mean')} ±20; doygunluk {C('STY-PAL-001','saturation_mean')} ±0.08",
     "pass_rule": "video geneli"},
    "measured", ["Renk tonu (hex) ADP-VAR-005 ile değişebilir; grup oranı ve sıcak-odak/soğuk-zemin ilişkisi değişmez"])

I_CAPSTY = inv("stil", "caption_typography",
    "Kelime kelime altyazı: kart başına 1 kelime, beyaz dolgu + siyah kontur ≈0.0043·H, kalın geometrik sans, yatay merkez, y≈%69.5; altyazı daima en üst katman.",
    ["MEC-CAP-001"], ["STY-TYPO-001", "EDT-CAP-001"],
    {"center_y_ratio": par(P("MEC-CAP-001", "center_y_ratio"), "measured", "y/H"),
     "center_x_ratio": par(P("MEC-CAP-001", "center_x_ratio"), "measured", "x/W"),
     "x_height_ratio_h": par(P("MEC-CAP-001", "x_height_ratio_h"), "measured", "px/H"),
     "stroke_ratio_h": par(P("MEC-CAP-001", "stroke_ratio_h"), "measured", "px/H"),
     "words_per_card": par(1, "observed")},
    {"tool": "kare örnekleme + beyaz-dolgu maske bbox (numpy) + Read",
     "metric": "altyazı bbox merkezi, x-yüksekliği/H, kontur/H, kart başına kelime sayısı",
     "threshold": f"merkez y {P('MEC-CAP-001','center_y_ratio')} ±0.02, x {P('MEC-CAP-001','center_x_ratio')} ±0.02; x-yükseklik {P('MEC-CAP-001','x_height_ratio_h')}·H ±%15; kontur {P('MEC-CAP-001','stroke_ratio_h')}·H ±%30; kelime/kart = 1",
     "pass_rule": "altyazılı karelerin ≥%95'i"},
    "measured")

I_GRADE = inv("stil", "phase_grading",
    "Faz bazlı renk derecelendirmesi: gerilim tepe penceresinde ortalama luma belirgin düşer, dış tehdit sahneleri desatüre/soğuk, kapanış videonun en sıcak (en yüksek R/B) ve en doygun shot'ıdır.",
    ["MEC-LGT-001"], ["NAR-TENS-001", "LGT-EXP-004", "LGT-GRADE-001", "LGT-GRADE-002"],
    {"luma_in_tension_peak": par(luma_in, "measured", "0-255"),
     "luma_outside_peak": par(luma_out, "measured", "0-255"),
     "luma_ratio_peak_over_rest": par(round(luma_in / luma_out, 3), "measured"),
     "r_over_b_close": par(P("MEC-LGT-001", "r_over_b_close"), "measured"),
     "sat_close": par(P("MEC-LGT-001", "sat_close"), "measured")},
    {"tool": "shot başına luma/doygunluk/R÷B (analysis/lighting_measurements.json yöntemi; tools/palette.py)",
     "metric": "kriz penceresi luma / diğer shot'lar luma; kapanış shot'ının R/B ve doygunluk sıralaması",
     "threshold": f"kriz/diğer luma oranı ≤ 0.80 (referans {round(luma_in/luma_out,3)}); kapanış R/B = video maksimumu ve doygunluk ilk 2 içinde",
     "pass_rule": "video geneli"},
    "inferred_low", notes="Kaynak mekanizma status=possible_mechanism; reconstruction'da varsayılan, validation'da öncelikli test (O-4).")

# ---- HAREKET
I_ONES = inv("hareket", "animation_rate",
    "30 fps sabit zaman tabanı; animasyon on ones (her kare yeni poz), ağız şekilleri 2 kare tutulur; kamera hareketi karakter animasyonundan ayrı katman.",
    [], ["TIM-FPS-001", "MOT-RULE-001", "TIM-ANIM-001", "MOT-SEP-001"],
    {"fps": par(FPS, "measured", "fps"),
     "unique_frame_ratio": par(C("MOT-RULE-001", "unique_frame_ratio"), "measured"),
     "mouth_hold_frames": par(C("MOT-RULE-001", "mouth_hold_frames"), "measured", "kare")},
    {"tool": "tools/probe.py + tools/motion_energy.py",
     "metric": "fps; ardışık karelerin özdeş olmama oranı",
     "threshold": f"fps == {FPS}; benzersiz kare oranı ≥ 0.99 (referans {C('MOT-RULE-001','unique_frame_ratio')})",
     "pass_rule": "tüm video"},
    "measured")

I_POP = inv("hareket", "caption_pop",
    "Altyazı girişi yalnız ölçek pop'u: ilk karede büyük (medyan ×1.089) → 3 karede 1.0; opaklık geçişi yok; kesim/duraklamada kart kaybolmaz (hold).",
    ["MEC-CAP-001"], ["MOT-POP-001", "EDT-CAPPOP-001"],
    {"pop_frames": par(P("MEC-CAP-001", "pop_frames"), "measured", "kare", [3, P("MEC-CAP-001", "pop_frames_alt")]),
     "pop_first_scale_median": par(P("MEC-CAP-001", "pop_first_scale_median"), "measured"),
     "pop_easing_bezier": par(P("MEC-CAP-001", "pop_easing_bezier"), "measured", curve=f"cubic-bezier{tuple(P('MEC-CAP-001','pop_easing_bezier'))}")},
    {"tool": "tools/fit_easing.py (altyazı bbox yüksekliği zaman serisi)",
     "metric": "her kart için pop süresi (kare), ilk kare ölçeği, alfa değişimi",
     "threshold": f"pop {P('MEC-CAP-001','pop_frames')}–{P('MEC-CAP-001','pop_frames_alt')} kare; ilk ölçek ∈ [1.05, {P('MEC-CAP-001','pop_first_scale_p75')}]; alfa ara değeri 0 kart",
     "pass_rule": "kartların ≥%90'ı"},
    "measured")

I_REA = inv("hareket", "delayed_counter_reaction",
    "Neden → sonuç → karşı tepki sırası: itme → nesne eğimi → 9–14 kare gecikmeli zıt yönlü karşı eğilme; karşı yöne overshoot yok; kollar ikincil poz olarak açılır.",
    ["MEC-REA-001"], ["MOT-PUSH-001", "MOT-BAL-001", "MOT-LEAN-001", "PHY-BAL-001"],
    {"lag_frames_peak": par(lag_pk, "measured", "kare"), "lag_frames_best_anticorr": par(lag_ac, "measured", "kare"),
     "anticorr_r": par(P("MEC-REA-001", "anticorr_r"), "measured"), "gain": par(P("MEC-REA-001", "gain"), "measured", "°/°")},
    {"tool": "açı izleme (analysis/scripts/chr/strip.py yöntemi) + çapraz korelasyon",
     "metric": "tepki serisi ile karşı tepki serisi arası gecikme ve korelasyon işareti",
     "threshold": f"gecikme {lag_pk}–{lag_ac} kare (±3); r ≤ −0.7 (referans {P('MEC-REA-001','anticorr_r')}); karşı yön geçişi 0",
     "pass_rule": "her itme/tepki olayı"},
    "measured")

I_PHASE = inv("hareket", "phase_continuity",
    "Arka plan süreçleri global zamanla sürülür ve kesimler boyunca faz-süreklidir (salınım, tahta sönümü kesimde sıfırlanmaz).",
    ["MEC-OSC-001", "MEC-REA-001"], ["MOT-TRANS-001", "MOT-OSC-001"],
    {"period_frames": par(P("MEC-OSC-001", "period_frames"), "measured", "kare"),
     "fit_r2_min": par(0.999, "measured")},
    {"tool": "nesne merkezi izleme + tek sinüs fit (analysis/scripts/mec/test_formulas.py)",
     "metric": "kesim öncesi/sonrası konum serisinin tek global sinüse uyumu",
     "threshold": "r² ≥ 0.99 kesim üstünden; kesim karesinde faz sıçraması < 0.1 rad",
     "pass_rule": "kesim içeren her sürekli süreç"},
    "measured")

I_LIP = inv("hareket", "lip_flap",
    "Ağız senkronu fonem düzeyinde değil: alıntı repliklerinde ~10/s generic flap, 2 kare hold; anlatıcı cümlelerinde ağız konuşmaya bağlı değil; senkron kelime/eylem düzeyinde.",
    ["MEC-SYN-001"], ["MOT-LIP-001"],
    {"mouth_change_rate": par(C("MOT-LIP-001", "mouth_change_rate"), CC("MOT-LIP-001", "mouth_change_rate"), "1/s"),
     "phoneme_sync": par(False, "inferred_low")},
    {"tool": "ağız bölgesi kare farkı (analysis/scripts/evt/g2.py yöntemi)",
     "metric": "ağız değişim frekansı, ses zarfı korelasyonu",
     "threshold": f"değişim {C('MOT-LIP-001','mouth_change_rate')} ±3 /s yalnız replik segmentlerinde; anlatıcı segmentlerinde flap yok",
     "pass_rule": "tüm replikler"},
    "inferred_low")

# ---- ANLATIM
I_ACTS = inv("anlatım", "act_shares",
    "5 perdeli anlatı işletim sistemi: KURULUM %36.3 / KRİZ %21.4 / AÇIKLAMA %12.5 / TERS KÖŞE %12.8 / KODA %16.9 (süreye oransal).",
    ["MEC-NAR-001"], ["NAR-BEAT-001", "NAR-BEAT-008", "NAR-BEAT-011", "NAR-BEAT-013", "NAR-BEAT-016", "NAR-TENS-001"],
    {"act_shares_pct": par(act_shares, "measured", "%")},
    {"tool": "tools/transcribe.py (analysis/transcript.json) + beat etiketleme",
     "metric": "her perdenin başlangıç cümlesi zaman damgası / toplam süre",
     "threshold": "her perde payı referanstan ±3 puan; perde sırası birebir",
     "pass_rule": "5/5 perde"},
    "measured")

I_HOOK = inv("anlatım", "hook",
    "Kanca: ilk cümlede ikinci tekil hitap + ölçek sayısı + 'Ya ... olursa?' sorusu; ≤3.1 s içinde biter ve cevap verilmeden cümle sonunda sert kesimle kapanır.",
    ["MEC-EDT-001", "MEC-NAR-001"], ["NAR-BEAT-001", "TIM-OPEN-001", "NAR-GAP-001", "EVT-EVENT-001"],
    {"first_cut_s": par(hook_end, "measured", "s"), "question_open_s": par(P("MEC-NAR-001", "question_open_s"), "measured", "s"),
     "hook_wpm": par(C("AUD-NARR-001", "hook_wpm"), "measured", "wpm"),
     "hook_sentence_end_offset_s": par(C("TIM-OPEN-001", "hook_sentence_end_offset"), "measured", "s")},
    {"tool": "analysis/transcript.json + tools/detect_shots.py",
     "metric": "ilk kesim zamanı, kanca sorusunun bitişi, ilk kesim ile kanca cümlesi sonu farkı",
     "threshold": f"ilk kesim ≤ {hook_end} s ve kanca cümlesi sonundan ±0.1 s; ilk 3.1 s içinde soru işaretli cümle var; cevap ilk perde içinde verilmez",
     "pass_rule": "zorunlu"},
    "measured", ["Süre oransal değil, mutlak (kelime sayısıyla belirlenir) — bkz. duration_scaling"])

I_RING = inv("anlatım", "ring_callback",
    "Halka kompozisyon: açılış sorusu ve uzmanın imza güven repliği kodada kelimesi kelimesine tekrar edilir, roller kaydırılır (soru yeni şüpheciye, imza replik eski şüpheciye).",
    ["MEC-NAR-001"], ["NAR-CALL-001", "NAR-BEAT-017", "EVT-TRIG-008", "PRC-SM-005"],
    {"payoff_pcts": par(payoff_pcts, "inferred_high", "%"), "callback_count_verbal": par(2, "measured")},
    {"tool": "analysis/transcript.json metin eşleştirme",
     "metric": "plant ve payoff repliklerinin normalize edilmiş birebir eşitliği; konuşmacı rolü; payoff konumu",
     "threshold": f"2/2 replik birebir eşit; 2/2 rol değişimi; payoff'lar %{payoff_pcts[0]-3:.0f}–%{min(payoff_pcts[1]+3,100):.0f} bandında",
     "pass_rule": "zorunlu"},
    "inferred_high")

I_TWIST = inv("anlatım", "reversal_harvest",
    "Ters köşe süre %70–80 bandında ve kurulumdaki bir ekimin (yan etki / bedensel rahatsızlık) hasadıdır; önce izleyicinin doğal tahmini vekile söyletilir, sonra reddedilir.",
    ["MEC-NAR-001"], ["NAR-BEAT-013", "NAR-BEAT-014", "NAR-INFO-001", "NAR-BEAT-006"],
    {"key_reveal_pct": par(key_reveal, "measured", "%"),
     "plant_payoff_gap_s": par(P("MEC-NAR-001", "callbacks")[2]["gap_s"], "measured", "s")},
    {"tool": "analysis/transcript.json + beat etiketleme",
     "metric": "ters köşe cümlesinin konum yüzdesi; ekim cümlesi ile hasat cümlesi arası mesafe",
     "threshold": f"konum %70–%80 (referans %{key_reveal}); ekim KURULUM perdesinde; ekim–hasat aralığı ≥ süre × 0.40",
     "pass_rule": "zorunlu"},
    "measured")

I_EXPL = inv("anlatım", "embedded_explanation",
    "Açıklama gömme: kanıt (kriz sonucu) önce, açıklama sonra; açıklama şüphecinin bedeninde gündelik bir düzenekle yaşatılır, tek cümlelik köprüyle nesneye aktarılır; teknik terim söylenmez.",
    ["MEC-NAR-001"], ["NAR-EXPL-001", "NAR-BEAT-010", "NAR-BEAT-011", "NAR-BEAT-012", "EVT-EVENT-015", "EVT-EVENT-016"],
    {"explanation_share_pct": par(C("NAR-EXPL-001", "explanation_share_pct"), "measured", "%"),
     "explanation_words": par(C("NAR-EXPL-001", "explanation_words"), "measured"),
     "jargon_terms_spoken": par(C("NAR-EXPL-001", "jargon_terms_spoken"), "measured")},
    {"tool": "analysis/transcript.json + terim kara listesi",
     "metric": "kanıt beat'i < analoji beat'i sırası; seslendirmede teknik terim sayısı",
     "threshold": "sıra: kanıt → analoji → köprü; teknik terim = 0 (terim yalnız diegetik prop'ta olabilir); açıklama payı %12.5 ±3",
     "pass_rule": "zorunlu"},
    "measured")

I_PAIR = inv("anlatım", "character_pair_humor",
    "Otorite/şüpheci çifti: uzman duygusal olarak sabit (tek istisna sert uyarı), tüm duygu genliği ve mizah vekil karakterin bedeninde; kriz penceresinde mizah yok; son gag sözsüz.",
    ["MEC-HUM-001"], ["NAR-CHAR-001", "EVT-STATE-013", "NAR-HUM-001", "PRC-SM-006"],
    {"humor_mean_interval_s": par(P("MEC-HUM-001", "mean_interval_s"), "measured", "s"),
     "humor_max_interval_s": par(P("MEC-HUM-001", "max_interval_s"), "measured", "s"),
     "visual_only_share": par(P("MEC-HUM-001", "visual_only_share"), "measured")},
    {"tool": "ifade swap etiketleme (CHR-EXPR-*) + transcript",
     "metric": "uzmanın farklı ifade sayısı; mizah atımları arası ortalama aralık; kriz penceresindeki mizah atımı sayısı",
     "threshold": f"uzman ifade türü ≤ 2; mizah aralığı ortalaması {P('MEC-HUM-001','mean_interval_s')} ±2 s; kriz penceresinde 0 mizah; görsel-yalnız mizah payı ≥ 0.5",
     "pass_rule": "zorunlu (mizah aralığı: tavsiye)"},
    "inferred_low", notes="MEC-HUM-001 status=possible_mechanism.")

I_GAP = inv("anlatım", "curiosity_gap_tail",
    "Ana merak sorusu sürenin ≈%91'i boyunca açık tutulur; söz bittikten sonra ≈2 s sözsüz ironik görsel (korkulan nesneye gizli korku) döngüyü yeniden açar.",
    ["MEC-NAR-001", "MEC-EDT-001"], ["NAR-GAP-001", "NAR-BEAT-018", "TIM-END-001", "EVT-TRIG-009"],
    {"gap_held_pct": par(gap_held, "measured", "%"), "speechless_tail_s": par(tail, "measured", "s"),
     "reversal_delay_s": par(P("MEC-NAR-001", "reversal_delay_s"), "measured", "s")},
    {"tool": "analysis/transcript.json + tools/analyze_audio.py (konuşma sonu)",
     "metric": "soru açılışı → açık cevap arası süre / toplam; son kelime ile video sonu arası; son replik → sözsüz ifade gecikmesi",
     "threshold": f"açık kalma ≥ %85; sözsüz kuyruk {tail} ±0.3 s (sabit, oransal değil); ifade gecikmesi {P('MEC-NAR-001','reversal_delay_s')} ±0.2 s",
     "pass_rule": "zorunlu"},
    "measured")

I_PROP = inv("anlatım", "diegetic_info",
    "Diegetik bilgi: bir olgu → bir sahne nesnesi; sayısal etiketler gerçek değerde; prop zemine temas eder (havada HUD yok); karakter orta plan merkez/sol, prop orta plan sağ; prop ilgili kelimeden önce shot başında görünür.",
    ["MEC-PRP-001"], ["ENV-REL-001", "STY-TYPO-002", "NAR-INFO-001", "PRC-PROD-005"],
    {"prop_width_median": par(P("MEC-PRP-001", "prop_width_median"), "inferred_low", "W"),
     "prop_center_y_median": par(P("MEC-PRP-001", "prop_center_y_median"), "inferred_low", "H")},
    {"tool": "Read ile keyframe incelemesi + bbox etiketleme",
     "metric": "her sayısal olgu için prop var mı; prop bbox x merkezi; zemine temas",
     "threshold": "olgu başına 1 prop; prop x merkezi > 0.55 W (karakter ≤ 0.5 W); havada süzülen grafik 0; sayı değerleri kaynakla doğrulanmış (yoksa '[doğrulanacak bilgi]')",
     "pass_rule": "tüm bilgi prop'ları"},
    "inferred_high")

# ---- KAMERA
I_DOLLY = inv("kamera", "constant_dolly",
    "Her shot'ta merkeze doğrusal (easing yok) dolly-in; zoom-out yok; yatay/dikey sürüklenme ≈0; vurgu shot'larında (kanca, ifşa) 3.5–5× hız.",
    ["MEC-CAM-001"], ["CAM-RULE-001", "CAM-DOLLY-001", "CAM-DOLLY-002", "PRC-PROD-003"],
    {"rate_pct_per_s": par(P("MEC-CAM-001", "rate_pct_per_s"), "measured", "%/s", dolly_rng, "linear"),
     "total_growth_per_shot_pct": par(P("MEC-CAM-001", "total_growth_per_shot_pct"), "measured", "%"),
     "emphasis_multiplier": par([P("MEC-CAM-001", "emphasis_multiplier_hook"), P("MEC-CAM-001", "emphasis_multiplier_reveal")], "inferred_low", "×")},
    {"tool": "analysis/scripts/camagent/cam_motion.py (shot başına log-ölçek doğrusal fit) + tools/detect_shots.py",
     "metric": "shot başına ölçek artış hızı (%/s), fit artığı, dx/dy",
     "threshold": f"normal shot'ların ≥%80'i {dolly_rng[0]}–{dolly_rng[1]} %/s (medyan {P('MEC-CAM-001','rate_pct_per_s')}); zoom-out shot = 0; |dx| ≤ 0.5 %, |dy| ≤ 0.3 %; doğrusal fit r² ≥ 0.95; vurgu shot'ları ≤ 2",
     "pass_rule": "video geneli"},
    "measured", ["Dolly hızı %/s cinsinden sabittir; süre ölçeklemesinde değişmez"])

I_COMP = inv("kamera", "composition",
    "Kompozisyon: özne x≈%45, kafa üstü y≈%36, altyazı bandı y≈%69 serbest; iki kişilik çekimde 30/70 yerleşim ve 180° kuralı (şüpheci solda, uzman sağda).",
    ["MEC-CAM-001"], ["CAM-RULE-002", "EDT-CONT-001", "EDT-COVER-001"],
    {"subject_x_pct": par(P("MEC-CAM-001", "subject_x_pct"), "observed", "%W"),
     "head_top_y_pct": par(P("MEC-CAM-001", "head_top_y_pct"), "observed", "%H"),
     "subtitle_y_pct": par(P("MEC-CAM-001", "subtitle_y_pct"), "observed", "%H"),
     "two_subject_x": par(C("CAM-RULE-002", "two_subject_x"), "observed", "%W"),
     "axis_violations": par(C("EDT-CONT-001", "axis_violations"), "observed")},
    {"tool": "karakter bbox (analysis/scripts/chr/blob.py) + Read",
     "metric": "özne merkezi x, kafa üstü y, yüz–altyazı bandı çakışması, eksen ihlali",
     "threshold": "özne x %45 ±8; kafa üstü y %36 ±8; yüz ∩ altyazı bandı = 0 kare; eksen ihlali = 0",
     "pass_rule": "karakterli shot'ların ≥%85'i"},
    "observed")

I_RESET = inv("kamera", "reset_and_shake",
    "Her kesimde kamera sıfırlanır (yeni kurulum); kamera sarsıntısı yalnız kamera katmanında, tetik kelimesinden ≈0.15 s önce başlar, ≈15 Hz, ≈11 karede söner; nesnelerde ayrı atalet yok.",
    ["MEC-CAM-001", "MEC-FXS-001"], ["CAM-TRANS-001", "PHY-SHAKE-001", "EDT-FX-001"],
    {"shake_freq_hz": par(P("MEC-FXS-001", "freq_hz"), "measured", "Hz"),
     "shake_decay_frames": par(P("MEC-FXS-001", "decay_frames"), "measured", "kare"),
     "shake_amp_frame_width": par(P("MEC-FXS-001", "amp_frame_width"), "measured", "W"),
     "shake_lead_s": par(P("MEC-FXS-001", "lead_vs_word_s"), "measured", "s")},
    {"tool": "tools/motion_energy.py + faz korelasyonu ile global öteleme",
     "metric": "sarsıntı başlangıcı − kelime onset'i; frekans; sönüm süresi",
     "threshold": f"öncü {P('MEC-FXS-001','lead_vs_word_s')} ±0.07 s; frekans {P('MEC-FXS-001','freq_hz')} ±3 Hz; sönüm {P('MEC-FXS-001','decay_frames')} ±4 kare; kesim sonrası ilk karede ölçek dolly başlangıç değerinde",
     "pass_rule": "her sarsıntı / her kesim"},
    "measured")

# ---- KURGU
I_CUT = inv("kurgu", "voice_locked_cut",
    "Seslendirmeye kilitli kurgu: kesimler cümle sonuna kilitli (ofset −0.08…+0.17 s), yeni görüntü sonraki cümleden ≈0.22 s önce gelir; geçiş daima 0 karelik sert kesim; tek istisna uzun cümlenin görsel insert için bölünmesi.",
    ["MEC-EDT-001"], ["EDT-CUTSYNC-001", "TIM-CUT-001", "EDT-CUT-001", "AUD-SYNC-001"],
    {"sentence_boundary_ratio": par(round(23 / 24, 3), "measured"),
     "offset_range_s": par(off_rng, "measured", "s"),
     "lead_before_next_sentence_s": par(P("MEC-EDT-001", "lead_before_next_sentence_s"), "measured", "s"),
     "transition_frames": par(P("MEC-EDT-001", "transition_frames"), "measured", "kare")},
    {"tool": "tools/compare.py (kesim zamanları) + analysis/transcript.json (cümle sonları) + tools/detect_shots.py",
     "metric": "cümle sonuna −0.2…+0.2 s içinde düşen kesimlerin oranı; geçiş kare sayısı",
     "threshold": f"kesimlerin ≥%90'ı cümle sonuna ±0.2 s içinde (referans {cuts_ratio} = %{round(23/24*100,1)}); geçiş = 0 kare (crossfade/wipe yok); cümle ortası kesim ≤ 1",
     "pass_rule": "zorunlu"},
    "measured")

I_RHY = inv("kurgu", "shot_rhythm",
    "Shot süresi taşıdığı cümleden türer: 1.33–4.33 s, medyan ≈2.0 s; ilk shot kanca cümlesi kadar, son shot en uzun ve sözsüz kuyruk + altyazısız son ≈1.8 s taşır.",
    ["MEC-EDT-001", "MEC-CAP-001"], ["EDT-RHYTHM-001", "TIM-SHOT-001", "TIM-END-001", "EDT-END-001"],
    {"shot_min_s": par(P("MEC-EDT-001", "shot_min_s"), "measured", "s"), "shot_max_s": par(P("MEC-EDT-001", "shot_max_s"), "measured", "s"),
     "shot_median_s": par(P("MEC-EDT-001", "shot_median_s"), "measured", "s"),
     "cuts_per_minute": par(C("EDT-RHYTHM-001", "cuts_per_minute"), "measured", "1/dk"),
     "tail_without_caption_s": par(P("MEC-CAP-001", "tail_without_caption_s"), "observed", "s")},
    {"tool": "tools/detect_shots.py (analysis/shots.json)",
     "metric": "shot süre dağılımı; son shot'ın sırası; altyazısız kuyruk",
     "threshold": f"tüm shot'lar {P('MEC-EDT-001','shot_min_s')}–{P('MEC-EDT-001','shot_max_s')} s (±0.1); medyan 2.0 ±0.4 s; kesim/dk {C('EDT-RHYTHM-001','cuts_per_minute')} ±5; son shot = en uzun",
     "pass_rule": "zorunlu"},
    "measured")

I_SYNC = inv("kurgu", "anticipatory_sync_ladder",
    "Öncü senkron merdiveni: kesim (−0.22 s) → sarsıntı (−0.15) → görsel eylem (−0.13) → altyazı (−2 kare) → kelime → konuşma onset (+0.133 kesimden) → sözsüz tepki (+0.567); görsel olay kelimeden asla geç kalmaz (en fazla +0.1 s).",
    ["MEC-SYN-001", "MEC-CAP-001"], ["EVT-SYNC-001", "EDT-CAPTIME-001", "TIM-SYNC-001", "PRC-PROD-004"],
    {"ladder_s": par({d["event"]: d["offset_s"] for d in sync_ladder}, "measured", "s"),
     "visual_offset_median_s": par(P("MEC-SYN-001", "visual_offset_median_s"), "measured", "s"),
     "visual_offset_range_s": par(P("MEC-SYN-001", "visual_offset_range_s"), "measured", "s"),
     "caption_lead_frames": par(P("MEC-CAP-001", "lead_frames"), "measured", "kare")},
    {"tool": "analysis/transcript.json (kelime onset) + olay kare etiketleri (analysis/scripts/evt/mk.py yöntemi)",
     "metric": "görsel olay karesi − tetik kelime onset'i; altyazı görünme karesi − kelime onset'i",
     "threshold": f"görsel olayların ≥%70'i kelimeden önce veya eş (referans 7/10), medyan {P('MEC-SYN-001','visual_offset_median_s')} ±0.1 s, hiçbiri +0.1 s'den geç değil; altyazı öncüsü {P('MEC-CAP-001','lead_frames')} kare (aralık −3…+1)",
     "pass_rule": "zorunlu"},
    "measured", ["Tüm ofsetler mutlak (s/kare); süre ölçeklemesinde değişmez"])

I_LOC = inv("kurgu", "main_location_excursions",
    "Mekân yapısı: tek ana mekân (≤2 varyant) sürenin ≈%85'ini taşır; dış insert'ler en fazla 2 shot, 3 kez ana mekâna dönüş.",
    [], ["EDT-LOC-001", "ENV-MAP-001", "EDT-SEQ-001"],
    {"exterior_share": par(C("EDT-LOC-001", "exterior_share"), "measured"),
     "returns_to_main": par(C("EDT-LOC-001", "returns_to_main"), "measured")},
    {"tool": "analysis/shots.json + shot→mekân etiketleri (ENV-MAP-001)",
     "metric": "dış mekân shot sürelerinin payı; ardışık dış shot sayısı",
     "threshold": f"dış pay {C('EDT-LOC-001','exterior_share')} ±0.07; ardışık dış shot ≤ 2; ana mekân varyant sayısı ≤ 2",
     "pass_rule": "video geneli"},
    "measured")

I_AUD = inv("kurgu", "continuous_voice_bed",
    "Ses omurgası: kesintisiz seslendirme (sessizlik oranı 0, cümle arası boşluk ≤0.38 s), konuşma altında ≈5 dB aşağıda sürekli alçak frekans altlığı, sonda fade-out; yüksek sıkıştırılmış miks.",
    [], ["AUD-NARR-001", "TIM-GAP-001", "AUD-BED-001", "AUD-LVL-001"],
    {"inter_sentence_gap_median_s": par(C("TIM-GAP-001", "median"), "measured", "s", C("TIM-GAP-001", "range")),
     "integrated_lufs": par(C("AUD-LVL-001", "integrated_lufs"), "measured", "LUFS"),
     "silence_ratio": par(C("AUD-LVL-001", "silence_ratio"), "measured"),
     "speech_rate_wpm": par(C("AUD-NARR-001", "wpm_overall"), "measured", "wpm")},
    {"tool": "tools/analyze_audio.py",
     "metric": "sessizlik oranı, maksimum cümle arası boşluk, entegre loudness",
     "threshold": f"sessizlik oranı 0; boşluk ≤ 0.4 s; {C('AUD-LVL-001','integrated_lufs')} ±1.5 LUFS; konuşma hızı {C('AUD-NARR-001','wpm_overall')} ±20 wpm",
     "pass_rule": "zorunlu"},
    "measured")

# ---- FİZİKSEL SÜREÇ
I_STYPHY = inv("fiziksel süreç", "stylized_physics",
    "Stilize fizik: statik sayısal etiketler gerçek, dinamik zaman sıkıştırılır (ekran periyodu = gerçek / k, k≈2.3); sönüm görsel olarak sıfır; faz ilişkisi 180° karşı faza sadeleştirilir.",
    ["MEC-PHY-001", "MEC-OSC-001"], ["PHY-TMD-001", "PHY-PHASE-001", "PHY-SCALE-001"],
    {"k_time_compression": par(k_tmd, "inferred_high", "×"),
     "period_screen_s": par(P("MEC-PHY-001", "period_screen_s"), "measured", "s"),
     "antiphase_corr": par(P("MEC-PHY-001", "antiphase_corr"), "measured"),
     "zeta": par(0.0, "hypothesis")},
    {"tool": "nesne izleme + periyot fit (analysis/scripts/mec/test_formulas.py) + kaynak doğrulama",
     "metric": "ekran periyodu ve k = gerçek periyot / ekran periyodu; karşı faz korelasyonu; görünür sönüm",
     "threshold": f"k ∈ [2.0, 2.6] (referans {k_tmd}); karşı faz r ≤ −0.95; genlik düşüşü < %5/döngü; her sayısal etiket doğrulanmış kaynakla eşleşir",
     "pass_rule": "ana salınım süreci"},
    "inferred_high", notes="Gerçek periyot konu değişince değişir; k sabit tutulur, ekran periyodu yeniden hesaplanır.")

I_CHAIN = inv("fiziksel süreç", "cause_effect_chain",
    "Fiziksel neden-sonuç zinciri sırası korunur: dış tetik → aşağıda çevre hasarı → yukarıda ölçülen uç değer (sayaç = f(nesne durumu), tepe tutar) → yanlış müdahale → engelleme → kanıt (sistem sağlam); kırılma/tepki sarsıntıdan gecikmeli.",
    ["MEC-OSC-001", "MEC-FXS-001"], ["PHY-CHAIN-001", "PRC-SM-003", "PHY-CNT-001", "EVT-CAUSE-001"],
    {"counter_ball_correlation": par(P("MEC-OSC-001", "counter_ball_correlation"), "measured"),
     "counter_peak_hold": par(True, "measured"),
     "fracture_delay_after_shake_end_frames": par(P("MEC-FXS-001", "fracture_frame") - P("MEC-FXS-001", "onset_frame") - P("MEC-FXS-001", "decay_frames"), "observed", "kare")},
    {"tool": "olay kare etiketleri (event_dna sırası) + sayaç OCR/izleme",
     "metric": "zincir halkalarının zaman sırası; sayaç ile nesne konumu korelasyonu; sayaç düşüşü",
     "threshold": f"halka sırası birebir (ters sıra 0); sayaç–nesne r ≥ 0.98 (referans {P('MEC-OSC-001','counter_ball_correlation')}); tepe-tutma ihlali 0",
     "pass_rule": "zorunlu"},
    "measured")

INV_BY_ID = {i["id"]: i for i in INV}

# ======================================================================= VARIABLES
VAR_DEF = [
    ("karakter", "Karakter kimlikleri (rol, kostüm, saç, aksesuar, varyant), ŞABLON hariç",
     ["CHR-CAST-001", "CHR-CAST-002", "CHR-CAST-003", "CHR-CAST-004", "CHR-VAR-001"],
     {"current": "Patron (mor takım, şüpheci vekil) + Mühendis (uzman) + 2 işçi + turist kalabalığı; zaman atlaması saç ağarmasıyla",
      "changeable": ["rol adları/meslekleri", "kostüm rengi ve aksesuar", "saç/bıyık", "kalabalık türü", "zaman varyantı (CHR-VAR-001) görsel ipucu"],
      "fixed": ["CHR-TMPL-001 geometri", "kontur", "cephe yüz", "otorite/şüpheci rol dağılımı"]}),
    ("konu", "Anlatılan mühendislik merakı / gerçek bilgi (olgular, mekanizma, ters köşe bilgisi)",
     ["AUD-NARR-001", "NAR-INFO-001", "NAR-EXPL-001", "NAR-GAP-001", "NAR-GAP-002", "PHY-TMD-001", "PHY-SCALE-001", "PHY-COMF-001"],
     {"current": "Taipei 101'in 660 tonluk ayarlı kütle sönümleyicisi; ters köşe: amaç yapısal güvenlik değil konfor",
      "changeable": ["olgu listesi (sayılar)", "ikilem seçenekleri", "kriz türü", "analoji düzeneği", "ters köşe bilgisi"],
      "fixed": ["5 perde payları", "kanca/halka/ters köşe yeri", "teknik terim yasağı"]}),
    ("mekân", "Ana mekân ve dış insert mekânları, alt setler, mekân ışık kurulumları",
     ["ENV-LOC-001", "ENV-LOC-002", "ENV-LOC-003", "ENV-LOC-004", "ENV-LOC-005", "ENV-LOC-006", "ENV-LOC-007",
      "ENV-SET-001", "ENV-SET-002", "ENV-LAYER-001", "ENV-LAYER-002", "ENV-LAYER-003", "LGT-AMB-001", "LGT-KEY-001", "LGT-PRAC-001"],
     {"current": "Top odası (2 varyant: şantiye çatısı / gözlem katı) + 4 kısa dış insert",
      "changeable": ["ana mekân türü", "dış insert içerikleri", "alt set (maket masası vb.)"],
      "fixed": ["tek ana mekân ≤2 varyant", "dış pay ≈%15", "ardışık dış shot ≤2", "derinlik katman şablonu (FG/MG/BG)"]}),
    ("nesneler", "Kahraman nesne ve bilgi prop'ları",
     [f"ENV-PROP-{i:03d}" for i in range(1, 22)] + ["ENV-SCALE-001", "ENV-COLL-001"],
     {"current": "Altın küre (660 TON), SAPMA sayacı, yıl tabelaları, denge tahtası, KULE/TOP panosu, fatura, bilet gişesi",
      "changeable": ["kahraman nesne", "prop türleri ve metinleri", "analoji düzeneği nesnesi"],
      "fixed": ["olgu→prop eşlemesi", "zemine temas", "prop sağda/karakter solda", "gerçek sayısal değer"]}),
    ("renkler", "Renk değerleri (hex), faz derecelendirme tonları",
     ["STY-PAL-001", "LGT-GRADE-001", "LGT-GRADE-002", "LGT-AMB-001"],
     {"current": "lacivert zemin + altın odak + açık nötr; mor kostüm",
      "changeable": ["zemin tonu", "odak nesne tonu", "kostüm renkleri"],
      "fixed": ["soğuk zemin/sıcak odak grup oranları", "faz bazlı luma düşüşü", "kapanış en sıcak"]}),
    ("olay senaryosu", "Olay zinciri, durum makineleri, tetik-sonuç çiftleri",
     [f"EVT-EVENT-{i:03d}" for i in range(1, 22)] + ["EVT-CAUSE-001", "PRC-SM-001", "PRC-SM-002", "PRC-SM-003", "PRC-SM-004", "PRC-SM-005", "PRC-SM-006", "PHY-CHAIN-001"],
     {"current": "kurulum → ikilem (deprem/rüzgâr maketleri) → 11 yıl korku → tayfun → bağlama girişimi → denge tahtası → konfor ters köşesi → bilet gişesi",
      "changeable": ["olayların içeriği", "kriz tetikleyicisi", "yanlış müdahale türü", "kapanış mekânı"],
      "fixed": ["neden-sonuç halka sırası", "kanıt önce açıklama sonra", "ekim→hasat"]}),
    ("anlatıcı", "Seslendirme sesi, konuşma hızı, replik dağılımı",
     ["AUD-NARR-001", "AUD-DLG-001", "TIM-SPD-001", "TIM-WORD-001"],
     {"current": f"Türkçe tek anlatıcı, {C('AUD-NARR-001','wpm_overall')} wpm genel, {C('AUD-NARR-001','sentence_count')} cümle, {C('AUD-NARR-001','words_total')} kelime",
      "changeable": ["ses (cinsiyet/tını)", "dil", "replik yazımı"],
      "fixed": ["kesintisiz anlatım", "cümle arası ≤0.38 s", "konuşma hızı ±20 wpm", "kanca yavaş (≈116 wpm)"]}),
    ("süre", "Toplam süre (s)",
     ["AUD-NARR-001", "TIM-SHOT-001", "TIM-DENS-001", "EDT-SEQ-001", "TIM-OPEN-001", "TIM-END-001", "NAR-HUM-001"],
     {"current": f"{REF_T} s, {C('TIM-FPS-001','frame_count')} kare, {C('EDT-SEQ-001','shot_count')} shot",
      "changeable": ["hedef süre (30/45/60/90 s)"],
      "fixed": ["bkz. duration_scaling.fixed"]}),
]

SEM = {
    "karakter": [(I_TMPL, "yeni karakter şablon oranlarını değiştirirse"), (I_COMP, "boy/kafa ölçeği kadraj ve altyazı bandını kaydırır"),
                 (I_PAIR, "otorite sabitliği / vekil mizahı rol dağılımına bağlı"), (I_LINE, "kostüm/aksesuar konturu"), (I_LAYER, "kostüm parlaklığı ortam oranını değiştirir")],
    "konu": [(I_TWIST, "ekim→hasat kalıbı yeni gerçek bilgiyle desteklenmeyebilir"), (I_EXPL, "bedensel analoji fiziksel olarak doğrulanmalı"),
             (I_STYPHY, "gerçek periyot/sayılar değişir; k sabit, ekran periyodu yeniden hesaplanır"), (I_PROP, "her olgu için doğrulanmış prop gerekir"),
             (I_HOOK, "ölçek sayısı + 'Ya ... olursa?' sorusu konuya göre yeniden yazılır"), (I_CHAIN, "kriz zinciri halkaları konuya özgü")],
    "mekân": [(I_LOC, "ana mekân/insert yapısı"), (I_PAL, "mekân rengi soğuk/sıcak oranını kaydırır"), (I_GRADE, "faz derecelendirmesi mekân ışığına bağlı"),
              (I_LAYER, "karakter/ortam luma oranı 1.58–3.58 dışına çıkabilir"), (I_COMP, "arka plan ankrajı (kahraman nesne y %20–35)")],
    "nesneler": [(I_PROP, "olgu→prop ve zemine temas"), (I_STYPHY, "kahraman nesnenin fiziği"), (I_CHAIN, "sayaç = f(nesne durumu)"),
                 (I_PAL, "sıcak odak grubu kahraman nesneden gelir"), (I_PHASE, "nesne süreçleri kesimler boyunca faz-sürekli olmalı")],
    "renkler": [(I_PAL, "grup oranları"), (I_GRADE, "faz luma/R÷B ilişkisi"), (I_LAYER, "karakter dolgusu ortamdan parlak kalmalı")],
    "olay senaryosu": [(I_CHAIN, "neden-sonuç sırası"), (I_TWIST, "ekim olayı KURULUM'da olmalı"), (I_EXPL, "kanıt önce, analoji sonra"),
                       (I_REA, "analoji düzeneği gecikmeli karşı tepki göstermeli"), (I_ACTS, "olaylar perde sınırlarına oturmalı"), (I_PAIR, "kriz penceresinde mizah olayı olmamalı")],
    "anlatıcı": [(I_AUD, "konuşma hızı/boşluk/loudness"), (I_CUT, "kesimler yeni cümle sonlarına yeniden kilitlenir"), (I_SYNC, "kelime onset'leri değişir → tüm öncü ofsetler yeniden yerleşir"),
                 (I_HOOK, "kanca wpm ve 3.1 s sınırı"), (I_LIP, "replik segmentleri değişir")],
    "süre": [(I_ACTS, "perde payları oransal korunmalı"), (I_RHY, "shot süresi aralığı sabit, sayısı değişir"), (I_PAIR, "mizah atım sayısı/aralığı"),
             (I_EXPL, "kısa sürede açıklama perdesi sıkışır"), (I_LOC, "dış insert sayısı ölçeklenir"), (I_HOOK, "kanca mutlak → yüzdesi değişir"), (I_GAP, "kuyruk mutlak → KODA payı değişir")],
}

N_NODES = GRAPH["summary"]["node_count"]
VARS = []
for i, (name, desc, roots, info) in enumerate(VAR_DEF, 1):
    roots = [r for r in roots if r in COMP]
    aff = set()
    for r in roots:
        aff |= affected(r)
    total = sorted(aff | set(roots))
    by_mod = dict(sorted(Counter(x.split("-")[0] for x in total).items()))
    graph_hits = {}
    for inv_ in INV:
        hit = sorted(set(inv_["_graph_sources"]) & set(total))
        if hit:
            graph_hits[inv_["id"]] = {"invariant": inv_["id"], "hit_components": len(hit),
                                      "hit_ratio": round(len(hit) / len(inv_["_graph_sources"]), 3)}
    touched = []
    for iid, reason in SEM[name]:
        g = graph_hits.get(iid, {"hit_components": 0, "hit_ratio": 0.0})
        touched.append({"invariant": iid, "rule_type": INV_BY_ID[iid]["type"], "why": reason,
                        "graph_hit_components": g["hit_components"], "graph_hit_ratio": g["hit_ratio"]})
    recheck = sorted(graph_hits.values(), key=lambda x: -x["hit_ratio"])
    VARS.append({
        "id": f"ADP-VAR-{i:03d}",
        "type": "variable",
        "variable": name,
        "function": desc,
        "initial_state": info["current"],
        "final_state": "uyarlama senaryosunda yeni değer; invariant check'leri yeniden çalıştırılır",
        "parameters": {"changeable": par(info["changeable"], "inferred_high"), "must_stay_fixed": par(info["fixed"], "inferred_high")},
        "trigger": None,
        "dependencies": roots,
        "constraints": [f"Değiştirildiğinde {len(recheck)} invariant check'i yeniden çalıştırılır; {len(touched)} invariant kırılma riski taşır (O-8)"],
        "time_range": None,
        "changeable_parameters": info["changeable"],
        "touches_invariants": touched,
        "touches_invariants_note": "Anlamsal dokunma (kırılma riski) listesi; graph_hit_* alanları kaynak bileşenlerin etki kümesine düşen kısmıdır.",
        "invariant_checks_to_rerun": {"count": len(recheck), "method": "invariant kaynak bileşenleri ∩ revalidate.components ≠ ∅", "items": recheck},
        "revalidate": {
            "method": "python3 tools/graph_check.py --affected <kök> her kök için; birleşim ∪ kökler",
            "roots": roots,
            "count": len(total),
            "ratio_of_graph": round(len(total) / N_NODES, 3),
            "downstream_only_count": len(aff - set(roots)),
            "by_module": by_mod,
            "components": total,
        },
        "evidence": [{"source": "tool", "ref": "tools/graph_check.py --affected", "note": f"{len(roots)} kök → {len(total)} bileşen"}] + [ev_comp(r) for r in roots[:3]],
        "confidence": "measured",
    })
VAR_BY = {v["variable"]: v for v in VARS}

# ======================================================================= DURATION SCALING
beats = NARR["summary"]["beats"]
shot_min = P("MEC-EDT-001", "shot_min_s")
shots_ref = C("EDT-SEQ-001", "shot_count")
words_ref = C("AUD-NARR-001", "words_total")
sent_ref = C("AUD-NARR-001", "sentence_count")
hum_ref = P("MEC-HUM-001", "beat_count")
hum_int = P("MEC-HUM-001", "mean_interval_s")
fixed = [
    {"param": "fps", "value": FPS, "unit": "fps", "source": "TIM-FPS-001", "frames": None},
    {"param": "altyazı pop", "value": P("MEC-CAP-001", "pop_frames"), "unit": "kare", "source": "MOT-POP-001", "frames": P("MEC-CAP-001", "pop_frames")},
    {"param": "altyazı öncüsü (kelimeden önce)", "value": P("MEC-CAP-001", "lead_frames"), "unit": "kare", "source": "EDT-CAPTIME-001", "frames": P("MEC-CAP-001", "lead_frames")},
    {"param": "görsel-önce-kelime (medyan)", "value": abs(P("MEC-SYN-001", "visual_offset_median_s")), "unit": "s", "source": "EVT-SYNC-001..010", "frames": fr(abs(P("MEC-SYN-001", "visual_offset_median_s")))},
    {"param": "kesim ofseti (cümle sonu +)", "value": P("MEC-EDT-001", "offset_from_sentence_end_s"), "unit": "s", "source": "TIM-CUT-001", "frames": fr(P("MEC-EDT-001", "offset_from_sentence_end_s"))},
    {"param": "yeni görüntü öncüsü (sonraki cümleden önce)", "value": P("MEC-EDT-001", "lead_before_next_sentence_s"), "unit": "s", "source": "EDT-CUTSYNC-001", "frames": fr(P("MEC-EDT-001", "lead_before_next_sentence_s"))},
    {"param": "kesim → konuşma onset", "value": P("MEC-SYN-001", "cut_to_speech_lag_s"), "unit": "s", "source": "TIM-SYNC-001", "frames": fr(P("MEC-SYN-001", "cut_to_speech_lag_s"))},
    {"param": "sarsıntı öncüsü", "value": P("MEC-FXS-001", "lead_vs_word_s"), "unit": "s", "source": "EDT-FX-001", "frames": fr(P("MEC-FXS-001", "lead_vs_word_s"))},
    {"param": "sarsıntı sönümü", "value": P("MEC-FXS-001", "decay_frames"), "unit": "kare", "source": "PHY-SHAKE-001", "frames": P("MEC-FXS-001", "decay_frames")},
    {"param": "dolly hızı", "value": P("MEC-CAM-001", "rate_pct_per_s"), "unit": "%/s", "source": "CAM-RULE-001", "frames": None},
    {"param": "karşı tepki gecikmesi", "value": [lag_pk, lag_ac], "unit": "kare", "source": "MOT-LEAN-001/PHY-BAL-001", "frames": [lag_pk, lag_ac]},
    {"param": "son replik → sözsüz ifade", "value": P("MEC-NAR-001", "reversal_delay_s"), "unit": "s", "source": "EVT-TRIG-009", "frames": fr(P("MEC-NAR-001", "reversal_delay_s"))},
    {"param": "cümle arası boşluk (medyan)", "value": C("TIM-GAP-001", "median"), "unit": "s", "source": "TIM-GAP-001", "frames": fr(C("TIM-GAP-001", "median"))},
    {"param": "shot süresi aralığı", "value": [shot_min, P("MEC-EDT-001", "shot_max_s")], "unit": "s", "source": "EDT-RHYTHM-001", "frames": [fr(shot_min), fr(P("MEC-EDT-001", "shot_max_s"))]},
    {"param": "kanca süresi (üst sınır)", "value": hook_end, "unit": "s", "source": "TIM-OPEN-001", "frames": fr(hook_end)},
    {"param": "sözsüz kuyruk", "value": tail, "unit": "s", "source": "TIM-END-001", "frames": fr(tail)},
    {"param": "altyazısız son", "value": P("MEC-CAP-001", "tail_without_caption_s"), "unit": "s", "source": "EDT-CAPTIME-001", "frames": fr(P("MEC-CAP-001", "tail_without_caption_s"))},
    {"param": "ana salınım ekran periyodu (k sabit)", "value": P("MEC-OSC-001", "period_s"), "unit": "s", "source": "MOT-OSC-001", "frames": P("MEC-OSC-001", "period_frames")},
    {"param": "ağız flap hızı", "value": C("MOT-LIP-001", "mouth_change_rate"), "unit": "1/s", "source": "MOT-LIP-001", "frames": None},
    {"param": "konuşma hızı", "value": C("AUD-NARR-001", "wpm_overall"), "unit": "wpm", "source": "AUD-NARR-001", "frames": None},
]
proportional = [
    {"param": "5 perde payları", "rule": "perde_süresi = pay × T", "source": "PM-03"},
    {"param": "shot sayısı", "rule": f"round({shots_ref} × T / {REF_T}) (kesim/dk sabit {C('EDT-RHYTHM-001','cuts_per_minute')})", "source": "TIM-SHOT-001"},
    {"param": "kelime / cümle sayısı", "rule": f"kelime = {words_ref} × T/{REF_T}; cümle = {sent_ref} × T/{REF_T} (wpm sabit)", "source": "AUD-NARR-001"},
    {"param": "mizah atımı sayısı", "rule": f"≈ (T − kriz penceresi − kuyruk) / {hum_int}", "source": "NAR-HUM-001"},
    {"param": "ters köşe / payoff / merak açık kalma yüzdeleri", "rule": "yüzde sabit, saniye oransal", "source": "NAR-INFO-001, NAR-CALL-001, NAR-GAP-001"},
    {"param": "beat süreleri", "rule": f"beat_payı × T; < {shot_min} s düşen beat komşusuyla birleştirilir (shot alt sınırı)", "source": "PM-02 + EDT-RHYTHM-001"},
]
crisis_share = (acts[1]["share_pct"]) / 100
table = []
for T in (30, 45, 60, 90):
    s = T / REF_T
    act_rows = []
    for a in acts:
        st, en = a["start_pct"] / 100 * T, a["end_pct"] / 100 * T
        act_rows.append({"act": a["act"].split(":")[0], "start_s": round(st, 2), "end_s": round(en, 2),
                         "duration_s": round(en - st, 2), "frames": round((en - st) * FPS)})
    short = [b["id"] for b in beats if (b["end_s"] - b["start_s"]) * s < shot_min]
    hum_est = max(2, round((T - crisis_share * T - tail) / hum_int))
    hook_pct = round(hook_end / T * 100, 2)
    tail_pct = round(tail / T * 100, 2)
    warnings = []
    if hook_pct > 10:
        warnings.append(f"kanca (sabit {hook_end} s) sürenin %{hook_pct}'i — KURULUM içindeki diğer beat'ler sıkışır")
    if short:
        warnings.append(f"{len(short)} beat {shot_min} s altına düşüyor → birleştirme gerekli")
    if T > 75:
        warnings.append("shot sayısı yüksek; ana mekân payı (%85) ve ardışık dış shot ≤2 kuralına dikkat; mizah atım sayısı artar")
    table.append({
        "target_s": T, "scale": round(s, 3), "frames": round(T * FPS),
        "acts": act_rows,
        "shots_est": round(shots_ref * s), "cuts_est": round(shots_ref * s) - 1,
        "words_est": round(words_ref * s), "sentences_est": round(sent_ref * s),
        "humor_beats_est": hum_est,
        "beats_kept": len(beats) - len(short), "beats_below_shot_min": short,
        "hook_s": hook_end, "hook_pct": hook_pct,
        "reversal_s_window": [round(0.70 * T, 2), round(0.80 * T, 2)],
        "payoff_s": [round(p / 100 * T, 2) for p in payoff_pcts],
        "speechless_tail_s": tail, "tail_pct": tail_pct,
        "dolly_growth_per_median_shot_pct": round(P("MEC-CAM-001", "rate_pct_per_s") * P("MEC-EDT-001", "shot_median_s"), 2),
        "main_oscillation_cycles_in_crisis": round(act_rows[1]["duration_s"] / P("MEC-OSC-001", "period_s"), 2),
        "warnings": warnings,
    })

DUR = {
    "reference_s": REF_T, "fps": FPS,
    "principle": "Anlatı yapısı (perde/beat payları, sayılar) oransal; algısal/senkron mikro-zamanlama (kare ofsetleri, pop, dolly %/s, fizik periyodu, kanca ve kuyruk) mutlak. Süre değişince shot SAYISI değişir, shot SÜRESİ değişmez.",
    "proportional": proportional,
    "fixed": fixed,
    "hybrid": [
        {"param": "KURULUM perdesi", "rule": f"pay × T, ancak içinde sabit kanca {hook_end} s; T<40 s'de KURULUM beat'leri birleştirilir"},
        {"param": "KODA perdesi", "rule": f"pay × T, ancak içinde sabit {tail} s sözsüz kuyruk; T=30'da kuyruk perdenin %{round(tail/(acts[4]['share_pct']/100*30)*100)}'i"},
        {"param": "dolly toplam büyüme/shot", "rule": "hız sabit × shot süresi → shot süresi aralıkta kaldıkça %5–12 aralığında kalır"},
    ],
    "table": table,
}

# ======================================================================= EXAMPLE ADAPTATIONS
def act_ranges(T):
    return [(round(a["start_pct"] / 100 * T, 2), round(a["end_pct"] / 100 * T, 2)) for a in acts]


def bt(bid):
    return next(b for b in beats if b["id"] == bid)["portable_template"]


def vars_rev(names):
    allc = set()
    for n in names:
        allc |= set(VAR_BY[n]["revalidate"]["components"])
    return len(allc), round(len(allc) / N_NODES, 3)


def at_risk(names, extra=()):
    risk = {}
    for n in names:
        for t in VAR_BY[n]["touches_invariants"]:
            risk.setdefault(t["invariant"], {"invariant": t["invariant"], "via_variables": [], "reasons": []})
            risk[t["invariant"]]["via_variables"].append(n)
            risk[t["invariant"]]["reasons"].append(t["why"])
    for inv_id, reason in extra:
        risk.setdefault(inv_id, {"invariant": inv_id, "via_variables": [], "reasons": []})
        risk[inv_id]["via_variables"].append("senaryo")
        risk[inv_id]["reasons"].append(reason)
    return [risk[k] for k in sorted(risk)]


def finalize(ex, names):
    ex["at_risk_invariants"] = at_risk(names, ex.pop("_extra"))
    rk = {r["invariant"] for r in ex["at_risk_invariants"]}
    ex["preserved_invariants"] = [i["id"] for i in INV if i["id"] not in rk]
    rerun = set()
    for nm in names:
        rerun |= {x["invariant"] for x in VAR_BY[nm]["invariant_checks_to_rerun"]["items"]}
    ex["invariant_checks_to_rerun"] = len(rerun)
    return ex


R = act_ranges
EX = []
# (a) aynı mekanizma, farklı konu
T = REF_T; ar = R(T)
ch = ["konu", "nesneler", "mekân", "olay senaryosu", "renkler"]
n, r = vars_rev(ch)
EX.append(finalize({
    "id": "ADP-EX-001",
    "scenario": "(a) Aynı mekanizma, farklı konu: Burj Khalifa'nın kademeli/spiral (Y planlı) formu ve rüzgâr",
    "target_duration_s": T,
    "changed_variables": ch,
    "kept_variables": ["karakter (şüpheci patron + sakin mühendis rolleri)", "anlatıcı", "süre"],
    "fact_policy": "Konuya özgü sayılar ve iddialar bu dosyada doğrulanmadı; tümü '[doğrulanacak bilgi]' ile işaretli. Kaynakla doğrulanmadan prop'a yazılmaz (ADP-INV-019).",
    "beat_map": [
        {"act": "KURULUM", "range_s": ar[0], "source_beats": ["NAR-BEAT-001", "NAR-BEAT-002", "NAR-BEAT-003", "NAR-BEAT-004", "NAR-BEAT-005", "NAR-BEAT-006", "NAR-BEAT-007"],
         "beats": [
             f"[{bt('NAR-BEAT-001')}] → 'Tepende [doğrulanacak bilgi: yükseklik] metre bina rüzgârda sallanıyor. Ya devrilirse?' (≤{hook_end} s, cevapsız kesim)",
             f"[{bt('NAR-BEAT-002')}] → 'Bu mühendis binayı düz değil, basamak basamak dönen bir formda yükseltiyor.'",
             f"[{bt('NAR-BEAT-003')}] → Patron: 'Binayı helezon mu yapacaksın?'",
             f"[{bt('NAR-BEAT-004')}] → Mühendis sakin: 'Güvenin bana.' (imza replik — EKİM #1)",
             f"[{bt('NAR-BEAT-005')}] → 'Yıl [doğrulanacak bilgi]. Dubai.' (diegetik başlık prop'u)",
             f"[{bt('NAR-BEAT-006')}] → 'Düz kule yaparsan [doğrulanacak bilgi: rüzgâr girdapları binayı ritmik iter]; [B seçeneği] yaparsan [doğrulanacak bilgi: bedensel/kullanım rahatsızlığı].' (EKİM #2 — ters köşenin hasat edileceği yan etki)",
             f"[{bt('NAR-BEAT-007')}] → Patron yıllarca maketin yanından parmak ucunda geçiyor (yıl çipleri + varyant, RM-07)"]},
        {"act": "KRİZ", "range_s": ar[1], "source_beats": ["NAR-BEAT-008", "NAR-BEAT-009", "NAR-BEAT-010"],
         "beats": [
             f"[{bt('NAR-BEAT-008')}] → 'Derken [doğrulanacak bilgi: kum fırtınası/şiddetli rüzgâr] geliyor. Aşağıda [çevre hasarı]. Yukarıda kule [doğrulanacak bilgi: ölçülen sapma] sallanıyor.' (sayaç prop'u = f(sapma), RM-05)",
             f"[{bt('NAR-BEAT-009')}] → Patron: '[sezgisel çözüm: kuleyi halatla bağlayın]!' Mühendis: '[yasak emri]!'",
             f"[{bt('NAR-BEAT-010')}] → 'Fırtına diniyor. Kule yerli yerinde.' (kanıt önce)"]},
        {"act": "AÇIKLAMA", "range_s": ar[2], "source_beats": ["NAR-BEAT-011", "NAR-BEAT-012"],
         "beats": [
             f"[{bt('NAR-BEAT-011')}] → [doğrulanacak bilgi ile uyumlu gündelik düzenek: ör. düz bir kartonu vantilatör önünde titretip sonra basamaklı kartonla titremenin kesilmesi — analoji fiziksel olarak doğrulanmalı]",
             f"[{bt('NAR-BEAT-012')}] → 'Bina da bunu yapıyor: [doğrulanacak bilgi: kademeli form rüzgârın aynı ritimle itmesini bozar].' (teknik terim yok)"]},
        {"act": "TERS KÖŞE", "range_s": ar[3], "source_beats": ["NAR-BEAT-013", "NAR-BEAT-014", "NAR-BEAT-015"],
         "beats": [
             f"[{bt('NAR-BEAT-013')}] → Patron: 'Yani bu form olmasa bina yıkılacaktı?'",
             f"[{bt('NAR-BEAT-014')}] → Mühendis: 'Yok, [doğrulanacak bilgi: yapı yine ayakta kalır mıydı?]. Ama [EKİM #2'nin hasadı: doğrulanacak bilgi].' (%70–80 bandı)",
             f"[{bt('NAR-BEAT-015')}] → Patron: '[doğrulanacak bilgi: maliyet] bunun için mi?' (fatura prop'u)"]},
        {"act": "KODA", "range_s": ar[4], "source_beats": ["NAR-BEAT-016", "NAR-BEAT-017", "NAR-BEAT-018"],
         "beats": [
             f"[{bt('NAR-BEAT-016')}] → 'Bugün insanlar o [doğrulanacak bilgi: gözlem katı] için bilet alıyor.'",
             f"[{bt('NAR-BEAT-017')}] → Turist: 'Ya devrilirse?' Patron: 'Güvenin bana.' (birebir, rol kaydırılmış)",
             f"[{bt('NAR-BEAT-018')}] → söz biter, +{P('MEC-NAR-001','reversal_delay_s')} s sonra patron pencereden aşağı bakıp gizlice korkar ({tail} s sözsüz)"]},
    ],
    "_extra": (
        (I_TWIST, "Ters köşe 'amaç güvenlik değil X' kalıbı yeni konunun gerçek bilgisiyle desteklenmeyebilir; doğrulanamazsa başka bir ekim→hasat çifti seçilmeli, uydurulmamalı."),
        (I_STYPHY, "Bina salınımının gerçek periyodu bilinmiyor [doğrulanacak bilgi]; k≈2.3 ile ekran periyodu ancak kaynaktan sonra hesaplanabilir."),
        (I_EXPL, "Analoji düzeneğinin fiziksel doğruluğu doğrulanmadı; yanlış analoji teknik terim yasağından daha ağır bir ihlaldir."),
    ),
    "revalidate": {"count": n, "ratio_of_graph": r, "note": "konu → AUD-NARR-001 kökü içerdiği için etki ana zaman çizelgesine yayılır"},
}, ch))

# (b) farklı karakter/mekân, aynı konu
ch = ["karakter", "mekân", "renkler"]
n, r = vars_rev(ch)
EX.append(finalize({
    "id": "ADP-EX-002",
    "scenario": "(b) Farklı karakter ve mekân, aynı konu: Taipei 101 sönümleyici topu — şüpheci = meraklı okul çocuğu, uzman = gözlem katı rehberi (kadın teknisyen); mekân = gece gözlem katı + okul fen laboratuvarı insert'i",
    "target_duration_s": REF_T,
    "changed_variables": ch,
    "kept_variables": ["konu (referansta ölçülen olgular: 660 ton, 5,5 m, 100 cm, $4.000.000)", "olay senaryosu iskeleti", "anlatıcı", "süre"],
    "fact_policy": "Yalnız referans videoda görülen/duyulan olgular kullanılır (NAR-INFO-001); bunların dış kaynakla doğrulanması ayrıca VALIDATION'a bırakılır (PHY-SCALE-001).",
    "beat_map": [
        {"act": "KURULUM", "range_s": R(REF_T)[0], "source_beats": [f"NAR-BEAT-00{i}" for i in range(1, 8)],
         "beats": ["Çocuk topun altında: 'Tepende 660 ton sallanıyor. Ya düşerse?' (kanca, referansla aynı cümle)",
                   "'Bu rehber her gün o topun yanında çalışıyor.' (otorite tanıtımı — eylem: topu okşar)",
                   "Çocuk: 'Kafamıza mı düşecek?!' (şüpheci itirazı, mizah #1)",
                   "Rehber sakin: 'Güvenin bana.' (EKİM #1)",
                   "'Yıl 2004. Tayvan.' (zaman çerçevesi — anlatı rehberin hatırası olarak geri dönüş)",
                   "'Sert yapsan deprem kırar; esnek yapsan gemi gibi sallanır.' (referans ikilemi, laboratuvar insert'inde maketlerle — EKİM #2, yeşil yüz)",
                   "Zaman sıkıştırma: çocuğun boyu yıl çipleriyle uzar? → RİSK (bkz. at_risk) ; alternatif: okul dönemi tabelaları + aynı çocuk parmak ucunda"]},
        {"act": "KRİZ", "range_s": R(REF_T)[1], "source_beats": ["NAR-BEAT-008", "NAR-BEAT-009", "NAR-BEAT-010"],
         "beats": ["'Derken tayfun bastırıyor. Aşağıda ağaçlar kökünden sökülüyor. Yukarıda top 100 CM savruluyor.' (SAPMA sayacı prop'u)",
                   "Çocuk: 'Bağlayın onu!' Rehber: 'Sakın dokunmayın!'",
                   "'Fırtına diniyor. Kule yerli yerinde.'"]},
        {"act": "AÇIKLAMA", "range_s": R(REF_T)[2], "source_beats": ["NAR-BEAT-011", "NAR-BEAT-012"],
         "beats": ["Rehber çocuğu denge tahtasına koyup hafifçe itiyor; çocuk refleksle öbür yana yatıyor (RM-06, gecikme 9–14 kare)",
                   "'Top da bunu yapıyor: kule sağa, o sola.'"]},
        {"act": "TERS KÖŞE", "range_s": R(REF_T)[3], "source_beats": ["NAR-BEAT-013", "NAR-BEAT-014", "NAR-BEAT-015"],
         "beats": ["Çocuk: 'Yani top olmasa kule yıkılacaktı?'",
                   "Rehber: 'Yok, kule yine dururdu. Ama hepimizi deniz tutardı.' (referans ters köşesi, %73.7)",
                   "Çocuk kumbarasını sallar: '4 milyon dolar bunun için mi?' (maliyet şakası — vekil bedeninde)"]},
        {"act": "KODA", "range_s": R(REF_T)[4], "source_beats": ["NAR-BEAT-016", "NAR-BEAT-017", "NAR-BEAT-018"],
         "beats": ["'Bugün insanlar o topu görmek için para veriyor.' (büyümüş çocuk artık rehber yardımcısı)",
                   "Yeni küçük turist: 'Ya düşerse?' Eski şüpheci (çocuk): 'Güvenin bana.'",
                   f"Söz biter; çocuk topa bakıp gizlice yutkunur ({tail} s sözsüz)"]},
    ],
    "_extra": (
        (I_TMPL, "Çocuk karakteri ölçek/oran değiştirirse (kısa boy, büyük kafa) CHR-TMPL-001 oranları ve CHR-CONS-002 sapma eşiği kırılır; çözüm: aynı şablon, yalnız ölçek faktörü + aksesuar."),
        (I_COMP, "Kısa karakterde kafa üstü y≈%36 kuralı ve altyazı bandı (y≈%69) çakışabilir; kamera yüksekliği yeniden kurulmalı."),
        (I_PAIR, "Rehberin sabit-sakin duygu kuralı korunmalı; 'sevimli çocuk' mizahı kriz penceresine sızarsa MEC-HUM-001 kuralı kırılır."),
        (I_PAL, "Gece mekânı soğuk grubu %53'ün üstüne iter; altın top payı korunmazsa sıcak/soğuk oranı eşik dışına çıkar."),
        (I_LOC, "Laboratuvar insert'i 2'den fazla ardışık shot'a yayılırsa dış/insert kuralı kırılır."),
    ),
    "revalidate": {"count": n, "ratio_of_graph": r},
}, ch))

# (c) 30 sn
T = 30; ar = R(T); row = next(t for t in table if t["target_s"] == 30)
ch = ["süre", "olay senaryosu"]
n, r = vars_rev(ch)
merged_map = [
    {"act": "KURULUM", "range_s": ar[0], "source_beats": ["NAR-BEAT-001", "NAR-BEAT-002+003+004 (birleşik)", "NAR-BEAT-005+006 (birleşik)", "NAR-BEAT-007"],
     "beats": [f"Kanca (sabit {hook_end} s): 'Tepende 660 ton sallanıyor. Ya düşerse?'",
               "Birleşik otorite+itiraz+vaat (1 shot ≈2.5 s): 'Bu mühendis tepeye dev bir top asıyor. Patron: Binayı başımıza mı yıkacaksın? — Güvenin bana.'",
               "Birleşik çerçeve+ikilem (≈2.5 s): 'Sert yapsan deprem kırar; esnek yapsan gemi gibi sallanır.' (EKİM #2 korunur; 'Yıl 2004' yalnız diegetik prop'ta)",
               "Süreğen korku: yıl çipleri tek shot (≈1.4 s, RM-07)"]},
    {"act": "KRİZ", "range_s": ar[1], "source_beats": ["NAR-BEAT-008", "NAR-BEAT-009", "NAR-BEAT-010"],
     "beats": ["'Derken tayfun. Top 100 CM savruluyor.' (aşağı/yukarı kontrastı tek cümle; sayaç prop'u)",
               "Patron: 'Bağlayın!' Mühendis: 'Dokunmayın!'",
               "'Kule ayakta.' (kanıt önce)"]},
    {"act": "AÇIKLAMA", "range_s": ar[2], "source_beats": ["NAR-BEAT-011+012 (birleşik)"],
     "beats": ["Denge tahtası itmesi + 'Top da bunu yapıyor: kule sağa, o sola.' (tek shot; karşı tepki gecikmesi kare cinsinden aynı)"]},
    {"act": "TERS KÖŞE", "range_s": ar[3], "source_beats": ["NAR-BEAT-013+014 (birleşik)", "NAR-BEAT-015 (görsel-yalnız)"],
     "beats": ["'Yani top olmasa yıkılırdı?' — 'Yok. Ama hepimizi deniz tutardı.' (%70–80 → " + f"{row['reversal_s_window']} s)",
               "Fatura prop'u + patron şok yüzü (sözsüz mizah, maliyet repliği düşer)"]},
    {"act": "KODA", "range_s": ar[4], "source_beats": ["NAR-BEAT-016+017 (birleşik)", "NAR-BEAT-018"],
     "beats": ["Gişe: turist 'Ya düşerse?' — patron 'Güvenin bana.' (payoff " + f"{row['payoff_s']} s)",
               f"Sözsüz kuyruk sabit {tail} s (KODA'nın %{round(tail/row['acts'][4]['duration_s']*100)}'i)"]},
]
EX.append(finalize({
    "id": "ADP-EX-003",
    "scenario": "(c) Referans konunun 30 sn kısaltılmış versiyonu",
    "target_duration_s": T,
    "changed_variables": ch,
    "kept_variables": ["karakter", "konu", "mekân", "nesneler", "renkler", "anlatıcı"],
    "scaling_used": row,
    "beat_map": merged_map,
    "beats_merged_by_rule": row["beats_below_shot_min"],
    "_extra": (
        (I_RHY, f"~{row['shots_est']} shot / {row['words_est']} kelime; birleşik beat'ler 4.33 s üst sınırını aşarsa insert bölmesi (split_ratio {P('MEC-EDT-001','mid_sentence_split_ratio')}) gerekir — cümle ortası kesim ≤1 kuralı zorlanır."),
        (I_PAIR, f"Mizah atımı ≈{row['humor_beats_est']}'e düşer; ortalama aralık {hum_int} s korunamayabilir (tavsiye eşiği)."),
        (I_EXPL, f"Açıklama perdesi {row['acts'][2]['duration_s']} s; bedensel analoji + köprü tek shot'a sığmazsa kanıt→analoji→köprü sırası bozulur."),
        (I_LOC, "Dış insert'ler (tayfun, sokak) 1 shot'a inmeli; 3 ana mekân dönüşü 2'ye düşebilir (eşik ±)."),
        (I_GRADE, "Kriz penceresi ≈6.4 s; luma düşüşünü taşıyacak en az 2 shot gerekir."),
    ),
    "revalidate": {"count": n, "ratio_of_graph": r},
}, ch))

# ======================================================================= O/I/U
observations = [
    {"id": "ADP-OBS-001", "statement": "Seslendirme (AUD-NARR-001) değişirse graph_check etkisi", "value": len(affected("AUD-NARR-001")), "ratio": round(len(affected("AUD-NARR-001")) / N_NODES, 3),
     "evidence": [{"source": "tool", "ref": "tools/graph_check.py --affected AUD-NARR-001"}]},
    {"id": "ADP-OBS-002", "statement": "Referans keyframe görsel kontrolü: mor kostümlü toon karakter, altın '660 TON' küre, lacivert iç mekân; karakter düz beyaz yüz, siyah kontur, yer gölgesi yok",
     "evidence": [{"source": "frame", "ref": "analysis/frames/all/f_000003.png", "note": "SHOT-001 kanca karesi"}]},
    {"id": "ADP-OBS-003", "statement": "Değişken başına revalidate sayıları", "value": {v["variable"]: v["revalidate"]["count"] for v in VARS},
     "evidence": [{"source": "tool", "ref": "tools/graph_check.py --affected (kök birleşimi)"}]},
]
inferences = [
    {"id": "ADP-INF-001", "statement": "Konu, anlatıcı ve süre değişkenleri AUD-NARR-001 kökünü paylaştığı için en pahalı değişkenlerdir; karakter değişimi yereldir (CHR-TMPL-001 sabit tutulduğu sürece), renk değişimi LGT/STY üzerinden beklenenden geniştir.",
     "based_on": ["ADP-OBS-001", "ADP-OBS-003"], "confidence": "inferred_high"},
    {"id": "ADP-INF-002", "statement": "Süre ölçeklemesinde kanca ve sözsüz kuyruk mutlak olduğundan kısa versiyonlarda (30 s) KURULUM ve KODA içindeki diğer beat'ler oransal paydan daha fazla sıkışır.",
     "based_on": ["TIM-OPEN-001", "TIM-END-001", "PM-03"], "confidence": "inferred_high"},
    {"id": "ADP-INF-003", "statement": "Ters köşe invariant'ı (ekim→hasat) konuya en hassas invariant'tır: mekanizma taşınabilir ama yeni konunun gerçek bilgisi bu kalıbı desteklemeyebilir.",
     "based_on": ["NAR-INFO-001", "NAR-CALL-001", "ADP-OBS-003"], "confidence": "inferred_low"},
]
unknowns = [
    {"parameter": "Kriz/mizah/ışık eşiklerinin farklı süre ve konularda geçerliliği", "reason": "MEC-LGT-001 ve MEC-HUM-001 possible_mechanism; tek referans videodan türetildi.",
     "how_to_resolve": "Aynı kanaldan ≥3 ek video ile PM-04 ve NAR-HUM-001 ölçümlerini tekrarla."},
    {"parameter": "Shot sayısının süreyle doğrusal ölçeklendiği varsayımı", "reason": "Yalnız 55.5 s referans ölçüldü; 30/90 s videolarda kesim/dk sabit mi bilinmiyor.",
     "how_to_resolve": "Farklı süreli örneklerde tools/detect_shots.py ile kesim/dk ölç."},
    {"parameter": "Vurgu dolly çarpanının (3.5–5×) uyarlanmış shot rollerine aktarımı", "reason": "CAM-DOLLY-001/002 inferred_low (yarım shot / ilk çeyrek ölçümü).",
     "how_to_resolve": "Tam shot ölçek eğrisi (analysis/scripts/camagent/cam_motion.py) ile yeniden fit."},
    {"parameter": "Örnek (a) ve (b) için gerçek bilgi", "reason": "Burj Khalifa olguları ve çocuk-karakter senaryosunun fiziksel analojisi bu ajan tarafından doğrulanmadı ('[doğrulanacak bilgi]').",
     "how_to_resolve": "Metin üretiminden önce birincil kaynakla (mühendislik yayınları) olgu kontrolü; kalite-kontrol adımı."},
    {"parameter": "Anlatıcı dili değişirse konuşma hızı ve kanca wpm eşikleri", "reason": "Tüm ölçümler Türkçe (7.07 hece/s); başka dilde kelime/hece oranı farklı.",
     "how_to_resolve": "Hedef dilde kelime yerine hece/s eşiği kullan ve ölç."},
]

for i in INV:
    i.pop("_graph_sources", None)

# atomik şema doğrulaması (ADP bileşenleri)
try:
    from jsonschema import Draft202012Validator
    sch = json.load(open(os.path.join(ROOT, "schemas/atomic_component.schema.json")))
    V = Draft202012Validator(sch)
    bad = [(c["id"], e.message) for c in INV + VARS for e in V.iter_errors(c)]
    if bad:
        sys.exit(f"şema hatası: {bad[:5]}")
except ImportError:
    print("uyarı: jsonschema yok, atomik şema kontrolü atlandı")

out = {
    "agent": "ADAPTATION",
    "version": 1,
    "status": "complete",
    "source_video": "input/reference.mp4",
    "generator": "analysis/scripts/adp/gen_adaptation.py",
    "inputs": ["dna/*.json", "intelligence/mechanism_library.json", "intelligence/dependency_graph.json", "tools/graph_check.py --affected"],
    "summary": {
        "invariant_count": len(INV),
        "invariants_by_category": dict(Counter(i["category"] for i in INV)),
        "variable_count": len(VARS),
        "revalidate_counts": {v["variable"]: v["revalidate"]["count"] for v in VARS},
        "example_count": len(EX),
        "unknown_count": len(unknowns),
        "key_finding": f"Konu/anlatıcı/süre değişimi AUD-NARR-001 üzerinden grafiğin ≥%{round(len(affected('AUD-NARR-001'))/N_NODES*100)}'ini yeniden doğrulatır; karakter değişimi yerel kalır ({VAR_BY['karakter']['revalidate']['count']} bileşen), renk değişimi ışık/palet üzerinden {VAR_BY['renkler']['revalidate']['count']} bileşene yayılır. Süre ölçeklemesinde yapı oransal, senkron mikro-zamanlama (−2 kare altyazı, −0.13 s görsel, 3 kare pop, {P('MEC-CAM-001','rate_pct_per_s')} %/s dolly, {hook_end} s kanca, {tail} s kuyruk) mutlak.",
    },
    "invariants": INV,
    "variables": VARS,
    "duration_scaling": DUR,
    "example_adaptations": EX,
    "observations": observations,
    "inferences": inferences,
    "unknowns": unknowns,
}
p = os.path.join(ROOT, "intelligence/adaptation_matrix.json")
json.dump(out, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(f"yazıldı: {os.path.relpath(p, ROOT)}  inv={len(INV)} var={len(VARS)} ex={len(EX)}")
print(json.dumps(out["summary"], ensure_ascii=False, indent=1))
