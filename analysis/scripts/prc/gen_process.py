#!/usr/bin/env python3
"""PROCESS AGENT — dna/process_dna.json üreticisi.
Girdiler: dna/event_dna.json, dna/motion_dna.json, dna/timing_dna.json, dna/editing_dna.json,
dna/camera_dna.json, dna/audio_dna.json, dna/character_dna.json, analysis/transcript.json,
analysis/probe.json ve PRC ölçümü hair.json (hair_grey.py çıktısı).
Kullanım: python3 analysis/scripts/prc/gen_process.py [hair.json yolu]
Paralel süreçler aralık kesişimiyle (intersect) hesaplanır; süreler kare + saniye.
"""
import json, os, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
J = lambda p: json.load(open(os.path.join(ROOT, p), encoding="utf-8"))
probe = J("analysis/probe.json")
FPS = probe["video"]["fps"]
NF = probe["video"]["frame_count"]
ev = {e["id"]: e for e in J("dna/event_dna.json")["summary"]["events"]}
mot = {c["id"]: c for c in J("dna/motion_dna.json")["components"]}
tim = J("dna/timing_dna.json")
edt = {c["id"]: c for c in J("dna/editing_dna.json")["components"]}
aud = {c["id"]: c for c in J("dna/audio_dna.json")["components"]}
segs = J("analysis/transcript.json")["segments"]
HAIR = sys.argv[1] if len(sys.argv) > 1 else "/tmp/claude-0/s/029102691507/scratchpad/prc/hair.json"
hair = json.load(open(HAIR)) if os.path.exists(HAIR) else None

s = lambda f: round(f / FPS, 3)
f_of = lambda t: int(round(t * FPS))


def tr(a, b):
    return {"start_frame": a, "end_frame": b, "start_s": s(a), "end_s": s(b)}


def dur(a, b):
    return {"frames": b - a + 1, "s": round((b - a + 1) / FPS, 3)}


def P(v, conf, unit=None, **kw):
    d = {"value": v, "confidence": conf}
    if unit: d["unit"] = unit
    d.update(kw)
    return d


def E(src, ref, note=None):
    d = {"source": src, "ref": ref}
    if note: d["note"] = note
    return d


def inter(a, b):
    lo, hi = max(a[0], b[0]), min(a[1], b[1])
    return (lo, hi) if lo <= hi else None


def overlap_rec(name_a, a, name_b, b):
    x = inter(a, b)
    return {"a": name_a, "a_range": list(a), "b": name_b, "b_range": list(b),
            "intersection": list(x) if x else None,
            "overlap": dur(*x) if x else None,
            "parallel": bool(x)}


KF = "/tmp/claude-0/s/029102691507/scratchpad/prc/kf/k_{}.png"
REF = "input/reference.mp4@frame{}"

# ---------------------------------------------------------------- saç ağarması (PRC ölçümü)
hair_param = {}
if hair:
    valid = [h for h in hair if h["n_px"] >= 2200]  # saç tam kırpıntı içinde (k540+)
    base = [h["L_p50"] for h in valid if h["frame"] <= 542]
    plat = [h["L_p50"] for h in valid if h["frame"] >= 584]
    b0, b1 = sum(base) / len(base), sum(plat) / len(plat)
    lo, hi = b0 + 0.1 * (b1 - b0), b0 + 0.9 * (b1 - b0)
    f10 = next(h["frame"] for h in valid if h["L_p50"] >= lo)
    f90 = next(h["frame"] for h in valid if h["L_p50"] >= hi)
    hair_param = {
        "L_black_p50": P(round(b0, 1), "measured", "parlaklık 0-255 (k540-542)"),
        "L_grey_p50": P(round(b1, 1), "measured", "parlaklık 0-255 (k584-604 plato)"),
        "rise_10pct_frame": P(f10, "measured", "kare"),
        "rise_90pct_frame": P(f90, "measured", "kare"),
        "rise_10_90": P(dur(f10, f90), "measured", "kare/s"),
        "curve": P("kademeli, yaklaşık doğrusal rampa (ani swap değil)", "measured", curve="linear"),
        "samples": P([{"frame": h["frame"], "value": h["L_p50"]} for h in hair if h["frame"] % 4 == 0],
                     "measured", "L_p50 (k504-538 kırpıntı kısmi: n_px<2200, güvenilmez)"),
        "measurement_limit": P("k504-538 arası kafa kısmen kırpıntı dışında (dolly + sürüklenme); başlangıç kenarı ≤k540 olabilir",
                               "observed"),
    }
    HAIR_RANGE = (f10, f90)
else:
    HAIR_RANGE = (540, 580)

# ---------------------------------------------------------------- A. HİKÂYE İÇİ DURUM MAKİNELERİ
osc = mot["MOT-OSC-001"]["parameters"]
ext = osc["extrema_frames"]["value"]
comps, obs, infs, unknowns = [], [], [], []

# A1 Top kurulumu
comps.append({
    "id": "PRC-SM-001", "type": "state_machine",
    "function": "Top kurulumu: vinçle disk plakalarının istiflenip kürenin asılı hâle gelmesi ve bunun patron itirazını tetiklemesi",
    "initial_state": "ayrık disk plakaları, kanca üstte (k150)", "final_state": "tam küre asılı; patron kadrajda itiraz ediyor (k219+)",
    "parameters": {
        "states": P(["montaj_alani_tanitim", "disk_istifleme", "kure_tamam_asili", "patron_girisi"], "observed"),
        "transitions": P([
            {"from": "montaj_alani_tanitim", "to": "disk_istifleme", "condition": "cümle içi kesim (5.0 sn, 'binasının') → istif görüntüsü", "frame": 150},
            {"from": "disk_istifleme", "to": "kure_tamam_asili", "condition": "son disk yerleşti, kanca üstte (en geç)", "frame": 207},
            {"from": "kure_tamam_asili", "to": "patron_girisi", "condition": "kesim (7.0 sn) + 'Patron' kelimesi; rulo ucu kadraja girer", "frame": 219},
        ], "observed"),
        "duration_build": P(dur(93, 209), "measured", "kare/s"),
        "trigger_to_result_gap": P({"frames": 12, "s": 0.4}, "measured", "k207→k219 (EVT-TRIG-001)"),
    },
    "trigger": "anlatı S02 'Bu mühendis ... dev bir top asıyor' (3.38 sn)",
    "dependencies": ["EVT-EVENT-002", "EVT-EVENT-003", "TIM-CUT-002"],
    "constraints": ["İstiflemenin hangi karede tamamlandığı k150-k207 arasında ölçülmedi (bkz. unknowns)"],
    "time_range": tr(93, 284),
    "evidence": [E("frame", KF.format(150), "ayrık diskler, altyazı 'binasının'"), E("frame", KF.format(207), "tam küre, 'asıyor.'"),
                 E("component", "EVT-TRIG-001")],
    "confidence": "observed"})

# A2 Tasarım ikilemi (sert / esnek maket)
o2 = mot["MOT-OSC-002"]["parameters"]
comps.append({
    "id": "PRC-SM-002", "type": "state_machine",
    "function": "Tasarım ikilemi gösterimi: sert maket deprem sarsıntısıyla kırılır, esnek maket rüzgârla büyüyen genlikte sallanır ve patronun midesi bulanır",
    "initial_state": "iki maket dik (k381)", "final_state": "sert maket kırık; esnek maket ±16° salınımda, patron yeşil yüzlü (k503)",
    "parameters": {
        "states": P(["iki_maket_dik", "sert_maket_isaret", "deprem_sarsintisi", "sert_maket_kirik",
                     "esnek_maket_ruzgar", "esnek_salinim_buyuyen", "patron_yuz_yesil"], "observed"),
        "transitions": P([
            {"from": "iki_maket_dik", "to": "sert_maket_isaret", "condition": "'sert' kelimesi; mühendis işaret eder", "frame": 399},
            {"from": "sert_maket_isaret", "to": "deprem_sarsintisi", "condition": "kare farkı 1.5→15.4 ('deprem' −0.213 sn)", "frame": 407},
            {"from": "deprem_sarsintisi", "to": "sert_maket_kirik", "condition": "üst bölüm yerinden çıkar", "frame": 429},
            {"from": "sert_maket_kirik", "to": "esnek_maket_ruzgar", "condition": "kesim 14.4 sn (cümle sonu)", "frame": 432},
            {"from": "esnek_maket_ruzgar", "to": "esnek_salinim_buyuyen", "condition": "vantilatör; tilt 0.34° → ilk tepe 10.4°", "frame": 440},
            {"from": "esnek_salinim_buyuyen", "to": "patron_yuz_yesil", "condition": "'gemi' kelimesi; maket −16.7° tepede", "frame": 474},
        ], "observed"),
        "shake_duration": P(dur(407, 420), "measured", "kare/s"),
        "sway_period": P(o2["period"]["value"], "measured", "kare (≈1.583 s)"),
        "sway_growth_rate": P(o2["growth_rate"]["value"], "measured", "1/kare"),
        "sway_peaks": P(o2["peaks"]["value"], "measured", "[kare, °]"),
    },
    "trigger": "anlatı S09-S10 (12.94-16.72 sn)",
    "dependencies": ["EVT-EVENT-006", "EVT-EVENT-007", "MOT-OSC-002", "EDT-FX-001", "EVT-SYNC-003", "EVT-SYNC-005"],
    "constraints": ["Yeşil yüz geçişi esnek salınımın 2. tepesine (k474) denk: salınım sürerken başlar"],
    "time_range": tr(381, 503),
    "evidence": [E("component", "MOT-OSC-002"), E("component", "EVT-TRIG-002", "k407→k429 22 kare"),
                 E("component", "EVT-TRIG-003", "k450→k474 24 kare"), E("shot", "analysis/shots.json#SHOTFIX-001", "k409 sahte kesim")],
    "confidence": "observed"})

# A3 11 yıllık zaman atlaması (3 paralel alt süreç)
yt = mot["MOT-TRAJ-001"]["parameters"]
cyc = mot["MOT-CYC-001"]["parameters"]
s11 = next(x for x in segs if x["text"].startswith("Patron 11"))
narr11 = (f_of(s11["start_s"]), f_of(s11["end_s"]))
par_A3 = [
    overlap_rec("yil_tabelasi_kaymasi", (504, 604), "parmak_ucu_yuruyus", (504, 604)),
    overlap_rec("yil_tabelasi_kaymasi", (504, 604), "sac_agarmasi", HAIR_RANGE),
    overlap_rec("parmak_ucu_yuruyus", (504, 604), "sac_agarmasi", HAIR_RANGE),
    overlap_rec("anlati_S11", narr11, "yil_tabelasi_kaymasi", (504, 604)),
]
comps.append({
    "id": "PRC-PAR-001", "type": "parallel_process",
    "function": "11 yıllık zaman atlaması: yıl tabelası kayması, parmak ucu yürüyüş döngüsü ve saç ağarması aynı shot içinde eşzamanlı çalışan üç alt süreç",
    "initial_state": "2004/2007 tabelaları görünür, saç siyah (#1f192e), yürüyüş başlıyor (k504)",
    "final_state": "2013/2015 tabelaları, saç gri (#a6a3a9), yürüyüş döngüsü sürüyor (k604)",
    "parameters": {
        "subprocesses": P([
            {"id": "yil_tabelasi_kaymasi", "states": ["ramp_in", "dogrusal_kayma", "ramp_out"],
             "transitions": [{"from": "ramp_in", "to": "dogrusal_kayma", "condition": "hız 6→11 px/kare", "frame": 511},
                             {"from": "dogrusal_kayma", "to": "ramp_out", "condition": "hız 11→7 px/kare", "frame": 600}],
             "range": [504, 604], "speed_px_per_frame": yt["speed"]["value"], "total_px": yt["total_travel"]["value"]},
            {"id": "parmak_ucu_yuruyus", "states": ["dongu"], "transitions": [],
             "range": [504, 604], "step_period_frames": cyc["step_period"]["value"], "dip_frames": cyc["dip_frames"]["value"]},
            {"id": "sac_agarmasi", "states": ["siyah", "agariyor", "gri"],
             "transitions": [{"from": "siyah", "to": "agariyor", "condition": "L_p50 %10 eşiği aşıldı", "frame": HAIR_RANGE[0]},
                             {"from": "agariyor", "to": "gri", "condition": "L_p50 %90 eşiği aşıldı", "frame": HAIR_RANGE[1]}],
             "range": list(HAIR_RANGE)},
        ], "measured"),
        "intersections": P(par_A3, "measured", "kare aralığı kesişimi"),
        **{"hair_" + k: v for k, v in hair_param.items()},
        "steps_in_shot": P(len(cyc["dip_frames"]["value"]), "measured", "baş düşüşü sayısı k521-599"),
    },
    "trigger": "anlatı S11 'Patron 11 yıl boyunca...' (17.02 sn, k511)",
    "dependencies": ["MOT-TRAJ-001", "MOT-CYC-001", "CHR-VAR-001", "EDT-GFX-001", "EVT-EVENT-008"],
    "constraints": ["Üç alt süreç aynı shot (SHOT-010) sınırları içinde başlar/biter; saç ağarması tabela kaymasının iç aralığına gömülü",
                    "Tabela kayması doğrusal (easing yok), saç rampası da yaklaşık doğrusal → ikisi de 'sabit hızda zaman akışı' kodlar"],
    "time_range": tr(504, 604),
    "evidence": [E("frame", "/tmp/claude-0/s/029102691507/scratchpad/prc/sheet10.png", "k506,530,545,560,575,600 kontak"),
                 E("tool", "analysis/scripts/prc/hair_grey.py", "saç L_p50 zaman serisi"),
                 E("component", "MOT-TRAJ-001"), E("component", "MOT-CYC-001"), E("component", "CHR-VAR-001")],
    "confidence": "measured"})

# A4 Tayfun → salınım → sayaç → panik → engelleme → sakinleşme
cnt = mot["MOT-CNT-001"]["parameters"]
crisis_states = [
    ("tayfun_baslangic", 605, 652), ("cevre_hasari", 653, 709), ("sayac_bekleme", 710, 716),
    ("sayac_sayma", 716, 754), ("doruk_100_bekleme", 754, 776), ("panik_kement", 777, 829),
    ("engelleme", 830, 898), ("sakinlesme", 899, 961)]
par_A4 = [overlap_rec("kure_salinimi(MOT-OSC-001)", (710, 898), n, (a, b)) for n, a, b in crisis_states[2:7]]
par_A4.append(overlap_rec("sayac_sayma", (716, 754), "kure_yari_salinim(tepe→tepe)", (round(ext[0]), round(ext[1]))))
comps.append({
    "id": "PRC-SM-003", "type": "state_machine",
    "function": "Kriz zinciri: tayfun → çevre hasarı → küre salınımı ölçümü (SAPMA sayacı) → panik/kement → mühendis engellemesi → fırtınanın dinmesi",
    "initial_state": "gece şehir, kule dik (k605)", "final_state": "fırtına dindi, kule ayakta, hasar yok (k961)",
    "parameters": {
        "states": P([c[0] for c in crisis_states], "observed"),
        "state_durations": P({n: dur(a, b) for n, a, b in crisis_states}, "measured", "kare/s"),
        "transitions": P([
            {"from": "tayfun_baslangic", "to": "cevre_hasari", "condition": "kesim 21.767 sn; ağaç devrilmeye başlar", "frame": 653},
            {"from": "cevre_hasari", "to": "sayac_bekleme", "condition": "kesim 23.667 sn ('Yukarıda'); sayaç 34 CM sarı", "frame": 710},
            {"from": "sayac_bekleme", "to": "sayac_sayma", "condition": "küre sağ tepe (salınım ekstremumu k716.3)", "frame": 716},
            {"from": "sayac_sayma", "to": "doruk_100_bekleme", "condition": "değer 100 cm (renk sarı→kırmızı eşiği k746 @91)", "frame": 754},
            {"from": "doruk_100_bekleme", "to": "panik_kement", "condition": "cümle sonu kesimi 25.9 sn; 'Patron bağırıyor'", "frame": 777},
            {"from": "panik_kement", "to": "engelleme", "condition": "kesim 27.667 sn; mühendis kadraja girer k837", "frame": 830},
            {"from": "engelleme", "to": "sakinlesme", "condition": "kesim 29.967 sn; 'Fırtına diniyor'", "frame": 899},
        ], "observed"),
        "counter_hold_before": P(cnt["hold_before"]["value"], "measured", "kare (k710-716)"),
        "counter_count_duration": P(dur(716, 754), "measured", "kare/s"),
        "counter_easing": P(cnt["easing"]["value"], "measured", curve=cnt["easing"]["curve"]),
        "counter_vs_half_swing": P({"count_frames": 38, "half_swing_frames": round(ext[1] - ext[0], 1),
                                    "count_end_minus_ball_extremum": round(754 - ext[1], 1)}, "measured", "kare"),
        "ball_extrema": P(ext, "measured", "kare"),
        "ball_period": P(osc["period_global"]["value"], "measured", "kare (≈2.947 s)"),
        "intersections": P(par_A4, "measured", "kare aralığı kesişimi"),
        "boss_face_sequence": P([{"frame": 711, "state": "dehşet"}, {"frame": 807, "state": "öfke/bağırma"},
                                 {"frame": 843, "state": "şaşkın"}, {"frame": 849, "state": "irkilme"},
                                 {"frame": 852, "state": "korku"}, {"frame": 897, "state": "kement kendine dolanmış"}], "observed"),
    },
    "trigger": "anlatı S12 'Derken tayfun bastırıyor' (20.48 sn)",
    "dependencies": ["EVT-EVENT-009", "EVT-EVENT-010", "EVT-EVENT-011", "EVT-EVENT-012", "EVT-EVENT-013", "EVT-EVENT-014",
                     "MOT-OSC-001", "MOT-CNT-001", "EVT-TRIG-004", "EVT-TRIG-005", "EVT-TRIG-006"],
    "constraints": ["Küre salınımı 3 shot (013-015) boyunca faz-sürekli → arka plan süreci kesimlerden bağımsız akar; ön plan durumları kesimlerle değişir",
                    "Sayaç sayma süresi (38 kare) yarım salınımdan (42.2 kare) 4.5 kare kısa: 100 cm küre ekstremumundan önce kilitlenir"],
    "time_range": tr(605, 961),
    "evidence": [E("frame", KF.format(716), "SAPMA 34 CM sarı"), E("frame", KF.format(754), "100 CM kırmızı"),
                 E("frame", KF.format(807), "kement, 'Bağlayın'"), E("frame", KF.format(852), "mühendis araya girdi, patron korku"),
                 E("component", "MOT-OSC-001"), E("component", "MOT-CNT-001")],
    "confidence": "measured"})

# A5 Denge tahtası gösterimi + analoji transferi
bal, lean, push, step = (mot[k]["parameters"] for k in ["MOT-BAL-001", "MOT-LEAN-001", "MOT-PUSH-001", "MOT-STEP-001"])
bend = mot["MOT-BEND-001"]["parameters"]
comps.append({
    "id": "PRC-SM-004", "type": "state_machine",
    "function": "Denge tahtası gösterimi: çıkış → itme → tahta eğilmesi → karşı eğilme → denge; ardından aynı ilkenin kule-top maketine aktarılması",
    "initial_state": "patron tahtanın yanında gülümsüyor (k962)", "final_state": "tahta ~3°, patron zıt yönde −4° dengede (k1103); maket kule sağa, top sola (k1150-1160)",
    "parameters": {
        "states": P(["bekleme", "tahtaya_cikis", "tahtada_bekleme", "kol_uzatma", "itme_temas", "tahta_egilme",
                     "karsi_egilme", "sonum_denge", "analoji_maket_bukulme", "maket_tutma", "maket_geri_donus"], "observed"),
        "transitions": P([
            {"from": "bekleme", "to": "tahtaya_cikis", "condition": "'çıkarıp' bölgesi; baş x yükselmeye başlar", "frame": 975},
            {"from": "tahtaya_cikis", "to": "tahtada_bekleme", "condition": "ease-out oturma", "frame": 995},
            {"from": "tahtada_bekleme", "to": "kol_uzatma", "condition": "mühendis kolu uzanır (anticipation yok)", "frame": 1030},
            {"from": "kol_uzatma", "to": "itme_temas", "condition": "el teması ('itiyor' −0.027 sn)", "frame": 1032},
            {"from": "itme_temas", "to": "tahta_egilme", "condition": "tahta tepkisi başlar (temas içinde)", "frame": 1036},
            {"from": "tahta_egilme", "to": "karsi_egilme", "condition": "tahta tepe 24.3° (k1061); gövde zıt yöne geçer", "frame": 1061},
            {"from": "karsi_egilme", "to": "sonum_denge", "condition": "gövde tepe −7.1° (k1070, 9 kare gecikme) sonrası sönüm", "frame": 1070},
            {"from": "sonum_denge", "to": "analoji_maket_bukulme", "condition": "kesim 36.8 sn; 'Top da bunu yapıyor'; 'sağa' kelimesi", "frame": 1137},
            {"from": "analoji_maket_bukulme", "to": "maket_tutma", "condition": "kule tepe x 0.729'a ulaştı", "frame": 1150},
            {"from": "maket_tutma", "to": "maket_geri_donus", "condition": "tutma bitti", "frame": 1160},
        ], "measured"),
        "step_duration": P(dur(975, 995), "measured", "kare/s"),
        "push_contact": P(dur(1032, 1039), "measured", "kare/s"),
        "board_rise": P(dur(1036, 1061), "measured", "kare/s (10.66°@1046 kesim → 24.3°@1061)"),
        "board_peak_deg": P(bal["peak_angle"]["value"], "measured", "°"),
        "board_settle": P(dur(1061, 1097), "measured", "kare/s (24.3°→3.3°)"),
        "lean_peak_deg": P(lean["peak_lean"]["value"], "measured", "°"),
        "lean_lag": P(lean["lag_after_board_peak"]["value"], "measured", "kare"),
        "cut_inside_process": P({"frame": 1047, "board_deg_before": 10.66, "board_deg_after": 13.49}, "measured", "°"),
        "intersections": P([
            overlap_rec("tahta_egilmesi", (1036, 1097), "karsi_egilme", (1053, 1101)),
            overlap_rec("itme_temas", (1032, 1039), "tahta_egilmesi", (1036, 1097)),
            overlap_rec("maket_kule_bukulme", (1137, 1169), "top_dunya_x_sabit", (1130, 1169)),
        ], "measured"),
        "model_bend_duration": P(dur(1137, 1150), "measured", "kare/s"),
        "ball_world_x": P(bend["ball_world_x"]["value"], "measured", "normalize (sabit)"),
    },
    "trigger": "anlatı S21 'Mühendis patronu denge tahtasına çıkarıp hafifçe itiyor' (32.3 sn)",
    "dependencies": ["MOT-STEP-001", "MOT-PUSH-001", "MOT-BAL-001", "MOT-LEAN-001", "MOT-BEND-001", "EVT-EVENT-015", "EVT-EVENT-016", "EVT-TRIG-007"],
    "constraints": ["İtme süreci kesim (k1046/1047) boyunca devam eder: tahta açısı kesimde 10.66°→13.49° sürekli",
                    "Karşı eğilme tahta tepesinden 9 kare sonra tepe yapar (tepki gecikmesi)"],
    "time_range": tr(962, 1169),
    "evidence": [E("frame", KF.format(1035), "itme, 'itiyor.'"), E("frame", KF.format(1061), "tahta tepe, 'düşmemek'"),
                 E("frame", KF.format(1070), "gövde zıt yöne, 'için'"), E("frame", KF.format(1146), "maket sağa, top sola; 'sağa,'"),
                 E("component", "MOT-BAL-001"), E("component", "MOT-LEAN-001")],
    "confidence": "measured"})

# A6 Bilet gişesi kapanış
q = next(x for x in segs if x["text"] == "Ya düşerse?" and x["start_s"] > 40)
g = segs[-1]
cap_end = edt["EDT-CAP-001"]["time_range"]["end_frame"]
fade = aud["AUD-BED-001"]["parameters"]["fade_out_frames"]["value"]
closing_states = [("turist_yaklasma", 1383, 1487), ("soru", f_of(q["start_s"]), f_of(q["end_s"])),
                  ("bilet_uzatilmis", 1539, 1588), ("guvence_repligi", f_of(g["start_s"]), f_of(g["end_s"])),
                  ("gulumseme_tutma", 1603, 1614), ("gozler_buyur", 1617, 1620), ("korku_yuzu", 1626, 1664)]
comps.append({
    "id": "PRC-SM-005", "type": "state_machine",
    "function": "Bilet gişesi kapanışı: turistler gelir → 'Ya düşerse?' → patron bilet uzatıp 'Güvenin bana' → konuşma biter → sözsüz korku; kamera yukarı tilt ve müzik fade paralel",
    "initial_state": "turistler gişeye yürüyor (k1383)", "final_state": "patron yukarı (küreye) bakan korku yüzü, müzik sönmüş (k1664)",
    "parameters": {
        "states": P([c[0] for c in closing_states], "observed"),
        "state_ranges": P({n: dict(range=[a, b], **dur(a, b)) for n, a, b in closing_states}, "measured"),
        "transitions": P([
            {"from": "turist_yaklasma", "to": "soru", "condition": "kesim 49.6 sn; 'Biri soruyor.'→'Ya düşerse?'", "frame": f_of(q["start_s"])},
            {"from": "soru", "to": "bilet_uzatilmis", "condition": "kesim 51.167 sn; bilet shot başında zaten uzatılmış (EVT-SYNC-010)", "frame": 1535},
            {"from": "bilet_uzatilmis", "to": "guvence_repligi", "condition": "'Güvenin bana.' başlar", "frame": f_of(g["start_s"])},
            {"from": "guvence_repligi", "to": "gulumseme_tutma", "condition": "son kelime biter (53.42 sn)", "frame": f_of(g["end_s"])},
            {"from": "gulumseme_tutma", "to": "gozler_buyur", "condition": "sözsüz; konuşma bitişinden 14 kare sonra", "frame": 1617},
            {"from": "gozler_buyur", "to": "korku_yuzu", "condition": "ter damlası k1626", "frame": 1626},
        ], "observed"),
        "intersections": P([
            overlap_rec("korku_donusu(1617-1664)", (1617, 1664), "kamera_tilt_up(CAM-TILT-001)", (1600, 1664)),
            overlap_rec("korku_donusu(1617-1664)", (1617, 1664), "altyazi_katmani", (0, cap_end)),
            overlap_rec("korku_donusu(1617-1664)", (1617, 1664), "muzik_fade_out", tuple(fade)),
            overlap_rec("korku_donusu(1617-1664)", (1617, 1664), "SFX_adayi(k1622)", (1622, 1622)),
        ], "measured"),
        "speechless_tail": P(dur(f_of(g["end_s"]) + 1, NF - 1), "measured", "kare/s"),
    },
    "trigger": "anlatı S29 'Bugün insanlar o topu görmek için...' (46.4 sn)",
    "dependencies": ["EVT-EVENT-020", "EVT-EVENT-021", "EVT-TRIG-008", "EVT-TRIG-009", "CAM-TILT-001", "AUD-BED-001", "EDT-END-001"],
    "constraints": ["Korku dönüşü altyazı bittikten (k1607) sonra başlar: kapanış ironisi yalnız görüntü ile taşınır",
                    "k1622 SFX adayı hypothesis (AUD-SFX-001)"],
    "time_range": tr(1383, 1664),
    "evidence": [E("frame", KF.format(1539), "bilet uzatılmış, 'düşerse?'"), E("frame", KF.format(1600), "'bana.' gülümseme"),
                 E("frame", KF.format(1620), "gözler büyümüş, altyazı yok"), E("frame", KF.format(1662), "korku yüzü, kadraj yukarı açılmış"),
                 E("component", "EVT-TRIG-009"), E("component", "AUD-BED-001")],
    "confidence": "observed"})

# A7 Patron duygusal ark (makro durum makinesi)
arc = J("dna/event_dna.json")["summary"]["boss_arc"]
comps.append({
    "id": "PRC-SM-006", "type": "state_machine",
    "function": "Patronun video boyu duygusal durum makinesi (korku→öfke→bulantı→süreğen korku→panik→öfke→korku→şok/ikna→sahiplenme→gizli korku); halka yapı",
    "initial_state": arc[0]["state"], "final_state": arc[-1]["state"],
    "parameters": {
        "states": P([{"state": b["state"], "range": [b["start_frame"], b["end_frame"]], **dur(b["start_frame"], b["end_frame"])} for b in arc], "observed"),
        "transitions": P([{"from": a["state"], "to": b["state"], "condition": f"{b['event']} başlangıcı", "frame": b["start_frame"]}
                          for a, b in zip(arc, arc[1:])], "observed"),
        "loop": P("başlangıç (korku, k0-92) ve bitiş (gizli korku, k1617-1664) aynı duygu sınıfı → halka", "observed"),
    },
    "trigger": None,
    "dependencies": [b["id"] for b in arc],
    "constraints": ["Durumlar arasında boşluklar (patronun kadrajda olmadığı shotlar) var; durum kadraj dışında da korunur varsayımı inferred"],
    "time_range": tr(0, 1664),
    "evidence": [E("component", "EVT-STATE-001"), E("component", "EVT-STATE-012")],
    "confidence": "observed"})

# ---------------------------------------------------------------- B. ÜRETİM SÜRECİ
cutsync = tim["summary"]["cut_sentence_alignment"]
gaps = tim["summary"]["sentence_gap_s"]
prod = [
    ("PRC-PROD-001", "script_and_voiceover", "Senaryo metni → seslendirme (anlatıcı + alıntı replikleri)",
     [], "konu/olay bilgisi (dış kaynak)", "33 cümlelik metin + tek ses kaydı (0-53.42 sn)",
     {"sentences": P(33, "measured"), "speech_span": P(dur(0, f_of(53.42)), "measured", "kare/s"),
      "speech_ratio": P(0.833, "measured"), "sentence_gap_median_s": P(gaps["median"], "measured", "s", range=[gaps["min"], gaps["max"]]),
      "sentence_gap_std_s": P(gaps["std"], "measured", "s"), "wpm_active": P(180.4, "measured", "kelime/dk"),
      "voice_source": P("belirlenemedi (TTS/insan)", "hypothesis")},
     [E("tool", "analysis/transcript.json", "33 segment"), E("component", "AUD-NARR-001"), E("component", "TIM-GAP-001")],
     "inferred_high", tr(0, f_of(53.42))),
    ("PRC-PROD-002", "voiceover_locked_edit", "Seslendirmeye kilitli kurgu: kesimler cümle sonlarına, yeni görüntü sonraki cümleden ~0.22 sn önce",
     ["PRC-PROD-001"], "ses kaydı + cümle zaman damgaları", "25 shotluk zaman çizelgesi (24 hard cut)",
     {"cuts_on_sentence_end": P("23/24", "measured"), "median_offset_from_sentence_end_s": P(cutsync["median_offset_from_end_s"], "measured", "s"),
      "lead_before_next_sentence_s": P(-cutsync["median_offset_from_next_sentence_start_s"], "measured", "s"),
      "mid_sentence_exception": P({"frame": 150, "s": 5.0, "reason": "görsel vuruş 'dev bir top'"}, "observed"),
      "shot_duration_median": P({"frames": 60, "s": 2.0}, "measured"), "shot_count": P(25, "measured"),
      "transition": P("hard cut ×24, dissolve 0", "measured")},
     [E("component", "TIM-CUT-001"), E("component", "EDT-CUTSYNC-001"), E("shot", "analysis/shots.json#SHOTFIX-001")],
     "inferred_high", tr(0, NF - 1)),
    ("PRC-PROD-003", "per_shot_scene_camera", "Shot başına 3D sahne kurulumu + sabit hızlı doğrusal dolly-in",
     ["PRC-PROD-002"], "shot listesi + süreler", "25 kamera kurulumu; her biri easing'siz dolly-in",
     {"dolly_rate_median": P(4.35, "measured", "%/s ölçek"), "dolly_easing": P("yok (doğrusal)", "measured", curve="linear"),
      "push_in_shots": P(21, "measured"), "fast_dolly_shots": P(["SHOT-001", "SHOT-024"], "measured"),
      "camera_duration_equals_shot": P(True, "inferred_low")},
     [E("component", "CAM-RULE-001"), E("tool", "analysis/scripts/camagent/cam_motion.json")],
     "inferred_low", tr(0, NF - 1)),
    ("PRC-PROD-004", "character_layer", "Karakter katmanı: tek parametrik şablondan türetilmiş 2D kartlar, ifade swap'ları kelimelere zamanlı",
     ["PRC-PROD-003", "PRC-PROD-001"], "karakter şablonu + kelime zaman damgaları + sahne", "poz/ifade swap'lı karakter animasyonu (on ones)",
     {"visual_vs_word_offset_median_s": P(-0.13, "measured", "s (EVT-SYNC-001..010)"),
      "lip_sync": P("fonem senkronu yok; ~10/s generic flap", "measured"),
      "render": P("3D derinlikte 2D billboard", "inferred_low"), "animation_rate": P("ones", "measured")},
     [E("component", "CHR-RENDER-001"), E("component", "MOT-LIP-001"), E("component", "EVT-SYNC-008", "'itiyor' ↔ temas −0.027 sn")],
     "inferred_high", tr(0, NF - 1)),
    ("PRC-PROD-005", "in_scene_graphic_props", "Sahne içi grafik prop'ları: SAPMA sayacı, yıl tabelaları, TAYVAN 2004 başlığı, BİLET/'TOP DÜŞMEZ' tabelaları",
     ["PRC-PROD-003", "PRC-PROD-002"], "sahne + anlatı cümle zamanları (+ sayaç için küre salınımı)", "sahne içine gömülü animasyonlu tabelalar",
     {"counter_driver": P("küre yer değiştirmesi r=0.993", "inferred_low"), "counter_range": P(tr(710, 776), "measured"),
      "year_chips_range": P(tr(504, 604), "measured"), "year_chips_speed": P(-11.62, "measured", "px/kare"),
      "title_range": P(tr(336, 380), "measured"),
      "dolly_scaled": P("prop'lar dolly ile birlikte ölçeklenir (sahne içi)", "observed")},
     [E("component", "EDT-GFX-001"), E("component", "EDT-GFX-002"), E("component", "EDT-GFX-003"), E("component", "MOT-CNT-001"),
      E("frame", KF.format(754), "sayaç 3D sahnede direk üstünde")],
     "inferred_low", tr(336, NF - 1)),
    ("PRC-PROD-006", "word_caption_layer", "Tek kelimelik altyazı katmanı: kelime başlangıcından ~2 kare önce pop, sonraki kelimeye kadar tutma, kesimlerden bağımsız",
     ["PRC-PROD-001", "PRC-PROD-002"], "kelime zaman damgaları + senaryo metni + final zaman çizelgesi", "en üst katmanda 138 kelime kartı",
     {"lead_frames": P(-2, "measured", "kare", range=[-3, 1]), "pop_duration": P(4, "measured", "kare", range=[3, 5]),
      "pop_first_scale": P(1.09, "measured"), "y_ratio": P(0.69, "observed"),
      "caption_span": P(tr(0, cap_end), "measured"), "hold_across_cuts": P(True, "observed"),
      "text_source": P("senaryo metni (transkript değil: 'yıkılacaktık?' soru işareti)", "inferred_high")},
     [E("component", "EDT-CAPTIME-001"), E("component", "EDT-CAPPOP-001"), E("component", "MOT-POP-001"), E("component", "EVT-EVENT-017")],
     "inferred_high", tr(0, cap_end)),
    ("PRC-PROD-007", "music_bed", "Müzik altlığı: sürekli alçak frekans yatağı, sonda fade-out; kesimlerle ritmik bağ yok",
     ["PRC-PROD-002"], "final süre (1665 kare)", "müzik + ses miksi (−13 LUFS)",
     {"low_band_level": P(-20.5, "measured", "dBFS"), "fade_out": P(tr(fade[0], min(fade[1], NF - 1)), "measured"),
      "tempo_bpm": P(None, "hypothesis"), "integrated_lufs": P(-13.0, "measured", "LUFS"),
      "speech_over_bed_db": P(5.0, "measured", "dB (−15.5 vs −20.5)")},
     [E("component", "AUD-BED-001"), E("component", "AUD-LVL-001")],
     "hypothesis", tr(0, NF - 1)),
    ("PRC-PROD-008", "render_export", "Çıktı: 720×1280, 30 fps, h264 + AAC 44.1 kHz stereo",
     ["PRC-PROD-004", "PRC-PROD-005", "PRC-PROD-006", "PRC-PROD-007"], "tüm katmanlar", "input/reference.mp4",
     {"resolution": P("720x1280", "measured"), "fps": P(30, "measured"), "frames": P(NF, "measured"), "duration_s": P(55.5, "measured", "s")},
     [E("tool", "analysis/probe.json")], "measured", tr(0, NF - 1)),
]
order_evidence = {
    "PRC-PROD-001": "Kurgu kesimleri ölçülen ses cümle sonlarına oturuyor (23/24); cümle arası boşluk dar dağılımlı (std 0.079 s) → ses görüntüye göre esnetilmemiş, önce kaydedilmiş",
    "PRC-PROD-002": "Kesim zamanı = cümle sonu + ~0 sn (medyan 0.007 s); shot süreleri cümle sürelerinden türetiliyor",
    "PRC-PROD-003": "Dolly hızı shot süresinden bağımsız sabit (4.35 %/s) → kamera hız parametresiyle, shot süresi belli olduktan sonra uygulanmış olabilir; alternatif: kamera önce, kurgu sonra kırpıldı",
    "PRC-PROD-004": "İfade/eylem değişimleri kelimelerden medyan 0.13 s önce → animasyon kelime zaman damgalarına göre yerleştirilmiş",
    "PRC-PROD-005": "Sayaç küre konumunu izliyor (r=0.993) → küre animasyonundan sonra ya da ona bağlı; yıl tabelaları S11 cümlesi içine sığdırılmış",
    "PRC-PROD-006": "Altyazı kesimlerde kaybolmuyor ve kelimeden ~2 kare önce değişiyor → final zaman çizelgesi + kelime zamanlarıyla en son üst katman",
    "PRC-PROD-007": "Müzikte tempo/kesim bağı bulunamadı; fade-out son 9 karede → süre kesinleştikten sonra eklenmiş olabilir",
    "PRC-PROD-008": "Dosya meta verisi",
}
for pid, typ, fn, deps, inp, outp, params, evid, conf, trange in prod:
    params = dict(params)
    params["precondition"] = P([f"{d} tamamlanmış" for d in deps] or ["yok (kök adım)"], conf if conf != "measured" else "measured")
    params["input"] = P(inp, "observed")
    params["output"] = P(outp, "observed")
    params["timeline_coverage"] = P(dur(trange["start_frame"], trange["end_frame"]), "measured", "kare/s")
    params["order_evidence"] = P(order_evidence[pid], conf)
    params["labor_time"] = P("bilinmiyor", "hypothesis")
    comps.append({"id": pid, "type": "production_step", "function": fn,
                  "initial_state": inp, "final_state": outp, "parameters": params,
                  "trigger": deps[0] if deps else None, "dependencies": deps,
                  "constraints": ["Sıra iddiası doğrudan görülemez; güven seviyesi '" + conf + "'"] if conf not in ("measured",) else [],
                  "time_range": trange, "evidence": evid, "confidence": conf})

# Üretim grafiği (DAG) bileşeni
comps.append({
    "id": "PRC-DAG-001", "type": "production_dag",
    "function": "Üretim adımlarının bağımlılık grafiği, kritik yol ve paralelleştirilebilir dallar",
    "initial_state": "senaryo", "final_state": "render",
    "parameters": {
        "edges": P([[d, p[0]] for p in prod for d in p[3]], "inferred_low"),
        "critical_path": P(["PRC-PROD-001", "PRC-PROD-002", "PRC-PROD-003", "PRC-PROD-004", "PRC-PROD-008"], "inferred_low"),
        "parallel_branches": P([["PRC-PROD-004", "PRC-PROD-005"], ["PRC-PROD-006", "PRC-PROD-007"]], "hypothesis"),
        "layer_order_bottom_to_top": P(["3D sahne+kamera", "karakter kartları", "sahne içi prop'lar (dolly ile ölçeklenir)", "kelime altyazı"], "inferred_low"),
    },
    "trigger": None, "dependencies": [p[0] for p in prod],
    "constraints": ["Topolojik sıra kanıta dayalı; DAG dışı gerçek iş akışı (iterasyon, geri dönüş) gözlenemez"],
    "time_range": tr(0, NF - 1),
    "evidence": [E("component", "EDT-LAYER-001"), E("component", "TIM-CUT-001"), E("component", "EDT-CAPTIME-001")],
    "confidence": "inferred_low"})

# Süreç-kesim ilişkisi kuralı
comps.append({
    "id": "PRC-RULE-001", "type": "process_cut_rule",
    "function": "Hikâye içi süreçlerin kesimlerle ilişkisi: ön plan durum geçişleri kesimlere (cümle sonlarına) hizalanır, arka plan fiziksel süreçleri (küre salınımı, tahta eğimi) kesimler boyunca sürekli akar",
    "initial_state": None, "final_state": None,
    "parameters": {
        "continuous_across_cuts": P([{"process": "MOT-OSC-001", "cuts": [777, 830]}, {"process": "PRC-SM-004 tahta", "cuts": [1047]}], "measured"),
        "transitions_on_cuts": P([653, 710, 777, 830, 899, 1104], "measured", "kare (PRC-SM-003/004 geçişleri = kesim)"),
        "intra_shot_transitions": P([716, 754, 1036, 1061, 1070, 1617], "measured", "kare (shot içi, fiziksel/sayısal koşullu)"),
    },
    "trigger": None, "dependencies": ["PRC-SM-003", "PRC-SM-004", "TIM-CUT-001", "MOT-TRANS-001"],
    "constraints": [], "time_range": tr(0, NF - 1),
    "evidence": [E("component", "MOT-OSC-001", "3 shotta faz-sürekli"), E("component", "MOT-BAL-001")],
    "confidence": "inferred_high"})

# ---------------------------------------------------------------- observations / inferences / unknowns
obs = [
    {"id": "PRC-OBS-001", "statement": "SHOT-010'da yıl tabelası kayması (k504-604), yürüyüş döngüsü (k504-604) ve saç ağarması (k%d-%d) kesişiyor; saç ağarması tabela aralığının tamamen içinde." % HAIR_RANGE,
     "evidence": [E("tool", "analysis/scripts/prc/hair_grey.py"), E("component", "MOT-TRAJ-001"), E("component", "MOT-CYC-001")], "confidence": "measured"},
    {"id": "PRC-OBS-002", "statement": "Saç ağarması ani swap değil kademeli: L_p50 %s→%s, %%10-%%90 yükselişi k%d→k%d (%d kare, %.2f s)." % (
        hair_param.get("L_black_p50", {}).get("value"), hair_param.get("L_grey_p50", {}).get("value"), HAIR_RANGE[0], HAIR_RANGE[1],
        HAIR_RANGE[1] - HAIR_RANGE[0] + 1, (HAIR_RANGE[1] - HAIR_RANGE[0] + 1) / FPS),
     "evidence": [E("tool", "analysis/scripts/prc/hair_grey.py"), E("frame", "/tmp/claude-0/s/029102691507/scratchpad/prc/sheet10.png")], "confidence": "measured"},
    {"id": "PRC-OBS-003", "statement": "SAPMA sayacı küre sağ ekstremumunda (k716.3) saymaya başlar, 38 karede 100'e ulaşır (k754); sonraki ekstremum k758.5.",
     "evidence": [E("component", "MOT-CNT-001"), E("component", "MOT-OSC-001")], "confidence": "measured"},
    {"id": "PRC-OBS-004", "statement": "Küre salınımı (k710-898) sayaç, panik ve engelleme durumlarının tamamıyla kesişir ve kesimler k777, k830'da faz kopmadan sürer.",
     "evidence": [E("component", "MOT-OSC-001")], "confidence": "measured"},
    {"id": "PRC-OBS-005", "statement": "Denge tahtası: temas k1032-1039, tahta tepkisi k1036, tepe 24.3° k1061, gövde karşı eğilme tepe −7.1° k1070 (9 kare gecikme), sönüm k1097 3.3°.",
     "evidence": [E("component", "MOT-PUSH-001"), E("component", "MOT-BAL-001"), E("component", "MOT-LEAN-001"), E("frame", KF.format(1061))], "confidence": "measured"},
    {"id": "PRC-OBS-006", "statement": "Kapanışta konuşma k1603'te biter, altyazı k1607'de söner, gözler k1617'de büyür, ter k1626, müzik fade k1656-1665; tilt-up k1600-1664 hepsiyle kesişir.",
     "evidence": [E("frame", KF.format(1620)), E("frame", KF.format(1662)), E("component", "AUD-BED-001"), E("component", "CAM-TILT-001")], "confidence": "observed"},
    {"id": "PRC-OBS-007", "statement": "24 gerçek kesimin 23'ü cümle sonunda (medyan ofset 0.007 s); tek istisna k150 cümle içi.",
     "evidence": [E("component", "TIM-CUT-001"), E("component", "EDT-CUTSYNC-001")], "confidence": "measured"},
    {"id": "PRC-OBS-008", "statement": "Altyazı kelimesi konuşulan kelimeden ~2 kare önce değişir (−3..+1), kesimlerde kaybolmaz; altyazı metni 'yıkılacaktık?' soru işaretini taşırken transkript nokta taşır.",
     "evidence": [E("component", "EDT-CAPTIME-001"), E("component", "EVT-EVENT-017"), E("tool", "analysis/transcript.json")], "confidence": "measured"},
    {"id": "PRC-OBS-009", "statement": "Görsel olaylar anlatı kelimesinden medyan 0.13 s önce/aynı anda gerçekleşir (10 eşleşme).",
     "evidence": [E("component", "EVT-SYNC-001"), E("component", "EVT-SYNC-010")], "confidence": "measured"},
    {"id": "PRC-OBS-010", "statement": "Sahne içi prop'lar (SAPMA sayacı, BİLET tabelası) dolly-in ile sahneyle birlikte ölçeklenir; altyazı ölçeklenmez.",
     "evidence": [E("frame", KF.format(716)), E("frame", KF.format(754)), E("frame", KF.format(1539)), E("frame", KF.format(1662))], "confidence": "observed"},
]
infs = [
    {"id": "PRC-INF-001", "statement": "11 yıllık zaman akışı iki bağımsız kanalda doğrusal kodlanmış (tabela −11.6 px/kare sabit; saç parlaklığı yaklaşık doğrusal rampa) ve tek shotta paralel oynatılıyor: 'zaman atlaması = paralel doğrusal süreç demeti' kalıbı.",
     "based_on": ["PRC-OBS-001", "PRC-OBS-002"], "confidence": "inferred_high"},
    {"id": "PRC-INF-002", "statement": "SAPMA sayacı bağımsız bir sayaç değil, küre salınımının yarım periyoduna bağlı türetilmiş süreçtir (yarım salınım içinde 34→100); 100'e ekstremumdan 4.5 kare önce kilitlenmesi okunabilirlik için tutma süresi sağlar.",
     "based_on": ["PRC-OBS-003", "PRC-OBS-004"], "alternatives": ["Sayaç anlatı kelimesine ('savruluyor' −0.167 s) göre elle anahtarlandı, küre ile uyum dolaylı"], "confidence": "inferred_low"},
    {"id": "PRC-INF-003", "statement": "Kriz sürecinde ön plan durum geçişleri kesimlerle (cümle sonları) yapılırken arka plan fiziksel süreç (küre) kesimler arası sürekli simüle/anahtarlanmış: iki katmanlı süreç mimarisi.",
     "based_on": ["PRC-OBS-004", "PRC-OBS-007"], "confidence": "inferred_high"},
    {"id": "PRC-INF-004", "statement": "Denge tahtası süreci neden→tepki gecikmeli zincir olarak kurgulanmış: itme→tahta (0 gecikme, temas içinde) → gövde karşı eğilme (9 kare gecikme); bu gecikme 'refleks' anlamını taşır ve maket analojisine (kule sağa, top sola) aktarılır.",
     "based_on": ["PRC-OBS-005"], "confidence": "inferred_high"},
    {"id": "PRC-INF-005", "statement": "Üretim sırası: senaryo/seslendirme kök adımdır; kurgu seslendirmeye kilitlidir (ses → görüntü yönü).",
     "based_on": ["PRC-OBS-007", "PRC-OBS-009"], "alternatives": ["Animatik önce yapılıp seslendirme ona göre kaydedildi (dar cümle-arası boşluk dağılımı bunu zayıflatır)"], "confidence": "inferred_high"},
    {"id": "PRC-INF-006", "statement": "Altyazı katmanı senaryo metninden ve kelime zaman damgalarından, final zaman çizelgesi üzerinde en son üretilmiştir (2 kare öne çekme sabit ofset kuralı).",
     "based_on": ["PRC-OBS-008"], "alternatives": ["Otomatik altyazı aracı transkripti senaryoyla düzeltti"], "confidence": "inferred_high"},
    {"id": "PRC-INF-007", "statement": "Karakter ve sahne içi prop animasyonu kamera kurulumundan sonra, kelime zamanlarına göre yerleştirilmiş; prop'lar sahneye gömülü olduğundan kompozit değil sahne aşamasında üretilmiş.",
     "based_on": ["PRC-OBS-009", "PRC-OBS-010"], "confidence": "inferred_low"},
    {"id": "PRC-INF-008", "statement": "Müzik altlığı kurgudan bağımsız, süre kesinleştikten sonra eklenmiş ve sona fade uygulanmış.",
     "based_on": ["PRC-OBS-006"], "alternatives": ["Müzik baştan sabit uzunlukta seçildi, kurgu ona sığdırıldı"], "confidence": "hypothesis"},
    {"id": "PRC-INF-009", "statement": "Kapanış süreci 'konuşma biter → altyazı söner → sözsüz tepki' sırasıyla tasarlanmış: ironik ters köşe yalnız görüntüye bırakılmış, kamera tilt-up ve müzik fade bu sözsüz aralığa paralel bindirilmiş.",
     "based_on": ["PRC-OBS-006"], "confidence": "inferred_high"},
]
unknowns = [
    {"parameter": "Top kurulumunda son diskin yerleştiği kare (k150-k207 arası)", "reason": "SHOT-003 içinde vinç/disk takibi yapılmadı", "how_to_resolve": "k150-209 kareleri çıkarıp disk sayısını/üst kenar y'sini kare kare izle"},
    {"parameter": "Fırtına dinerken (k899-961) küre salınımı devam ediyor mu", "reason": "SHOT-016 dış çekim; küre görünmüyor", "how_to_resolve": "Ölçülemez; reconstruction'da salınımı k898 sonrası tanımsız bırak"},
    {"parameter": "Saç ağarmasının k540 öncesi gerçek başlangıcı", "reason": "k504-538 kafa kısmen sabit kırpıntı dışında (n_px<2200)", "how_to_resolve": "Kafa izleyici (MOT track.py) ile kafaya göre kırpıntı kaydırarak yeniden ölç"},
    {"parameter": "Üretim adımlarının gerçek iş sırası ve emek süresi", "reason": "Videodan yalnız bağımlılıklar çıkarılabilir; gerçek iş akışı (iterasyon, paralel ekip) görünmez", "how_to_resolve": "Ölçülemez; reconstruction'da DAG topolojik sırasıyla yürüt"},
    {"parameter": "Seslendirme kaynağı (TTS / insan) ve alıntı replikleri ayrı ses mi", "reason": "Tek anlatıcı doğrulanmadı (AUD)", "how_to_resolve": "Speaker diarization / F0 kümeleme"},
    {"parameter": "Üretim aracı (3D yazılım, kompozit, altyazı aracı)", "reason": "O-6: kanıt yok", "how_to_resolve": "Ölçülemez; render artefaktlarından dolaylı ipucu ara"},
    {"parameter": "SAPMA sayacının sürücüsü (küre konumuna prosedürel bağ mı, elle anahtar mı)", "reason": "Yalnız korelasyon (r=0.993) var", "how_to_resolve": "Sayaç örneklerini cos modeline fit edip artıkları incele"},
    {"parameter": "Müzik tempo/tür ve kurgu ile ilişkisi", "reason": "AUD-BED-001 tempo null", "how_to_resolve": "Konuşma bastırılmış kaynak ayrımı (Demucs) sonrası beat tracking"},
]

base = J("dna/process_dna.json")
out = {
    "agent": "PROCESS", "version": base.get("version", 0) + 1, "status": "complete",
    "source_video": "input/reference.mp4",
    "summary": {
        "fps": FPS, "frame_count": NF,
        "story_processes": ["PRC-SM-001 top kurulumu", "PRC-SM-002 tasarım ikilemi", "PRC-PAR-001 11 yıl zaman atlaması (3 paralel alt süreç)",
                            "PRC-SM-003 tayfun→salınım→sayaç→panik→engelleme→sakinleşme", "PRC-SM-004 denge tahtası + maket analojisi",
                            "PRC-SM-005 bilet gişesi kapanış", "PRC-SM-006 patron duygusal arkı"],
        "production_order": ["senaryo/seslendirme", "seslendirmeye kilitli kurgu", "shot başına sahne+sabit dolly",
                             "karakter katmanı ∥ sahne içi prop'lar", "kelime altyazı ∥ müzik altlığı", "render"],
        "key_finding": "Video iki katmanlı süreç mimarisiyle çalışıyor: ön plan durum geçişleri cümle sonu kesimlerine kilitli, arka plan fiziksel süreçler (küre salınımı, tahta eğimi) kesimler boyunca sürekli; zaman atlaması ise tabela kayması + yürüyüş + kademeli saç ağarması (k%d-%d) paralel demetiyle kodlanmış." % HAIR_RANGE,
        "measurement_note": "Betikler analysis/scripts/prc/ (gen_process.py, hair_grey.py); geçici kareler /tmp/claude-0/s/029102691507/scratchpad/prc/",
        "component_count": len(comps), "unknown_count": len(unknowns),
    },
    "scope": base.get("scope", []),
    "observations": obs, "inferences": infs, "unknowns": unknowns, "components": comps,
}
json.dump(out, open(os.path.join(ROOT, "dna/process_dna.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("yazıldı:", len(comps), "bileşen,", len(unknowns), "bilinmeyen; saç", HAIR_RANGE)
