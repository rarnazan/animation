#!/usr/bin/env python3
"""FAZ 5 iterasyon 4 — karakter hareket zaman çizelgesi (MOT-*/CHR-* DNA'dan, kare başına).

export_timeline.py tarafından içe aktarılır; her kare için `mot` sözlüğü üretir. Hareket grupları ayrı
anahtarlarda tutulur ki chars.js/scene.js her grubu bayrakla (motion_config.json / --override) açıp
kapatabilsin (ablasyon). Hiçbir sayısal parametre burada uydurulmaz: DNA'dan okunur; DNA'da olmayan
seçimler HYP sözlüğünde `hypothesis` olarak listelenir ve manifeste yazılır.

Birimler: dx/dy kamera-öncesi (dolly'siz) ekran kesri (W/H), MOT-SEP-001/MOT-INF-001 ile aynı uzay.
"""
import json, math, os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
J = lambda p: json.load(open(os.path.join(ROOT, p)))
MOT = {c["id"]: c for c in J("dna/motion_dna.json")["components"]}
CHR = {c["id"]: c for c in J("dna/character_dna.json")["components"]}
TR = J("analysis/transcript.json")
FPS = 30.0
pv = lambda cid, k: MOT[cid]["parameters"][k]["value"]

# --- DNA'da olmayan, varsayılan seçilen değerler (O-4: manifestte hypothesis) ---
HYP = {
    "idle_noise": {"value": "3 kare kutu filtreli tohumlu gauss gürültü, std = MOT-IDLE-001.head_sway_std", "confidence": "hypothesis",
                   "why": "MOT-IDLE-001 idle_frequency 'yok (tepe yok)' -> periyodik değil; düzgünleştirme penceresi ölçülmedi"},
    "idle_scope": {"value": "yalnız konuşan karakter, kendi replik kelime aralıklarında, kadrodaysa", "confidence": "hypothesis"},
    "lip_open_shape": {"value": "açık oval ağız (ifadenin ağzı yerine; gülümseme ifadesinde küçük açık ağız, CHR-EXPR-004)", "confidence": "hypothesis"},
    "lip_hold_pattern": {"value": "faz = (f-f_kelime)*rate/FPS; durum = floor(faz)%2 -> 2-3 kare tutuş, ortalama FPS/rate", "confidence": "hypothesis",
                         "why": "MOT-LIP-001 rate 10.4/s ve hold medyan 2 [1,3] birlikte; dizilim ölçülmedi"},
    "lip_speaker_map": {"value": "AUD-OBS-014 replikleri; konuşan atama anlatıcı tanıtımı + kare bağlamı (narrative_dna 'alıntı replik ataması yalnızca bağlam ve kareye dayanıyor'); 'Biri soruyor' -> kadronun ilk turisti",
                        "confidence": "inferred_low"},
    "lip_outside_measured_range": {"value": "MOT-LIP-001 ölçüm aralığı k1170-1382; aynı kural diğer replik aralıklarına da uygulandı", "confidence": "inferred_low"},
    "cyc_dip_shape": {"value": "dip karesinde tam, ±1 karede yarım (üçgen)", "confidence": "hypothesis"},
    "cyc_leg_swing": {"value": "iki dip arası salınan ayak ileri, tepe kaldırma 0.10 HU (sin), ayak açıklığı ±0.15 HU; parmak ucu = topuk kalkık ayak noktası", "confidence": "hypothesis"},
    "cyc_extrapolate": {"value": "dip_frames dışında (504-520, 600-604) step_period ile dış değerleme", "confidence": "hypothesis"},
    "step_legs": {"value": "k975-985 ön (sağ) ayak, k985-995 arka ayak 0.25 HU kalkar (sin)", "confidence": "hypothesis"},
    "push_arm_targets": {"value": "bükük: el omuz önünde 0.3 HU; uzanma/temas: el patron gövdesinin sağ kenarında omuz+0.3 HU; k1040-1046 dinlenmeye dönüş", "confidence": "hypothesis"},
    "push_patron_shift_easing": {"value": "patron kafa kayması (-0.032 W, k1035-1046) MOT-PUSH-001 tahta açısı örnekleriyle normalize edilerek zamanlanır", "confidence": "hypothesis"},
    "board_pre_push": {"value": "k962-1023 tahta 0° (MOT-OBS-011 '-3…+1° yatay')", "confidence": "inferred_low"},
    "lean_pivot": {"value": "eğilme ayak/tahta temas noktası etrafında (ölçüm kafa−tahta merkezi vektörü); CHR-RIG-001 kalça pivotu inferred_low", "confidence": "hypothesis"},
    "chin_hand_side": {"value": "karakterin sağ eli (ekranda sol kol) çenede, diğer kol yana-aşağı (k521-529 kareleri)", "confidence": "observed"},
}


def interp(samples, f, key="value"):
    xs = [s["frame"] for s in samples]
    if f <= xs[0]:
        return samples[0][key]
    if f >= xs[-1]:
        return samples[-1][key]
    for a, b in zip(samples, samples[1:]):
        if a["frame"] <= f <= b["frame"]:
            t = (f - a["frame"]) / (b["frame"] - a["frame"])
            return a[key] + (b[key] - a[key]) * t


# --- MOT-LIP-001 / MOT-IDLE-001: replik aralıkları (AUD-OBS-014) ve kelime damgaları ---
# (cümle başlangıcı s, konuşan rol önekleri); konuşan ataması: AUD-OBS-014 + narrative_dna (OBS-NAR-006 vb.)
REPLIK = [(8.28, "patron"), (10.58, "muhendis"), (26.96, "patron"), (28.82, "muhendis"), (39.24, "patron"),
          (40.88, "muhendis"), (42.26, "muhendis"), (43.8, "patron"), (50.56, "turist"), (52.96, "patron")]


def replik_words():
    out = []  # (speaker, f0, f1) her kelime için
    segs = TR["segments"]
    for s0, who in REPLIK:
        seg = min(segs, key=lambda s: abs(s["start_s"] - s0))
        for w in TR["words"]:
            if w["start_s"] >= seg["start_s"] - 1e-3 and w["end_s"] <= seg["end_s"] + 1e-3:
                out.append((who, int(round(w["start_s"] * FPS)), int(round(w["end_s"] * FPS)) - 1, seg["text"]))
    return out


WORDS = replik_words()
LIP_RATE = pv("MOT-LIP-001", "mouth_change_rate")
IDLE_STD = pv("MOT-IDLE-001", "head_sway_std")


def speaker_role(who, cast):
    if who == "turist":
        t = [r for r in cast if r.startswith("turist")]
        return t[0] if t else None
    return who if who in cast else None


def _gauss(seed):
    # deterministik: tohumlu Box-Muller
    a = (seed * 2654435761) % 4294967296 / 4294967296.0 + 1e-9
    b = (seed * 40503 + 12345) % 65536 / 65536.0
    return math.sqrt(-2 * math.log(a)) * math.cos(2 * math.pi * b)


def idle_offset(role, f):
    k = sum(ord(c) for c in role)
    sx = sum(_gauss(k * 7919 + (f + d) * 2 + 0) for d in (-1, 0, 1)) / math.sqrt(3)
    sy = sum(_gauss(k * 7919 + (f + d) * 2 + 1) for d in (-1, 0, 1)) / math.sqrt(3)
    return [IDLE_STD * sx, IDLE_STD * sy]  # HU (kafa genişliği) birimi


# --- MOT-CYC-001 ---
CYC = MOT["MOT-CYC-001"]
DIPS = list(pv("MOT-CYC-001", "dip_frames"))
PER = pv("MOT-CYC-001", "step_period")
c0, c1 = CYC["time_range"]["start_frame"], CYC["time_range"]["end_frame"]
while DIPS[0] - PER >= c0 - PER:
    DIPS.insert(0, round(DIPS[0] - PER))
while DIPS[-1] + PER <= c1 + PER:
    DIPS.append(round(DIPS[-1] + PER))


def cyc_state(f):
    dip = 0.0
    for d in DIPS:
        if f == d:
            dip = 1.0
        elif abs(f - d) == 1:
            dip = max(dip, 0.5)
    k = max(i for i, d in enumerate(DIPS) if d <= f) if f >= DIPS[0] else 0
    a, b = DIPS[k], DIPS[min(k + 1, len(DIPS) - 1)]
    u = 0.0 if b == a else (f - a) / (b - a)
    return {"dip_H": dip * pv("MOT-CYC-001", "head_dip_amplitude"), "lead": k % 2, "u": round(u, 3),
            "drift_W": pv("MOT-CYC-001", "screen_drift") * (f - c0) / FPS}


# --- MOT-STEP-001 ---
STEP = pv("MOT-STEP-001", "samples")
STEP_END = (STEP[-1]["value"], STEP[-1]["head_y"])


def step_state(f):
    x = interp(STEP, f, "value"); y = interp(STEP, f, "head_y")
    s0, s1 = MOT["MOT-STEP-001"]["time_range"]["start_frame"], MOT["MOT-STEP-001"]["time_range"]["end_frame"]
    lift = [0.0, 0.0]
    if s0 <= f <= s1:
        m = (s0 + s1) / 2
        if f < m:
            lift[1] = math.sin(math.pi * (f - s0) / (m - s0))
        else:
            lift[0] = math.sin(math.pi * (f - m) / (s1 - m))
    return {"dx_W": x - STEP_END[0], "dy_H": y - STEP_END[1], "lift": [round(v, 3) for v in lift]}


# --- MOT-PUSH-001 ---
PUSH = pv("MOT-PUSH-001", "samples")
ext = pv("MOT-PUSH-001", "arm_extend_frames"); con = pv("MOT-PUSH-001", "contact_frames")
p0, p1 = MOT["MOT-PUSH-001"]["time_range"]["start_frame"], MOT["MOT-PUSH-001"]["time_range"]["end_frame"]
shift = pv("MOT-PUSH-001", "patron_head_shift")
bstart = pv("MOT-PUSH-001", "board_response_start")


def push_state(f):
    o = {}
    if f < p0:
        return None
    if f < ext[0]:
        arm, t = "bent", 1.0
    elif f <= ext[1]:
        arm, t = "extend", (f - ext[0] + 1) / (ext[1] - ext[0] + 1)
    elif f <= con[1]:
        arm, t = "contact", 1.0
    else:
        arm, t = "retract", min(1.0, (f - con[1]) / (p1 - con[1]))
    o["eng_dx_W"] = interp(PUSH, f, "eng_cx") - PUSH[0]["eng_cx"]
    o["arm"] = arm; o["arm_t"] = round(t, 3)
    a0, a1 = interp(PUSH, bstart - 1), PUSH[-1]["value"]
    k = 0.0 if f < bstart - 1 else max(0.0, min(1.0, (interp(PUSH, f) - a0) / (a1 - a0)))
    o["patron_head_shift_W"] = shift * k
    return o


def board_angle(s0, f):
    if s0 == "SHOT-017":
        return 0.0 if f < p0 else interp(PUSH, f)
    if s0 == "SHOT-018":
        return interp(pv("MOT-BAL-001", "samples"), f)
    return None


def lean_angle(f):
    return interp(pv("MOT-LEAN-001", "samples"), f)


def motion_state(s, f):
    src = s["source_shots"]; s0 = src[0]; cast = s["cast"]
    m = {}
    # konuşma: lip + idle
    lip, idle = {}, {}
    for who, a, b, _t in WORDS:
        if a <= f <= b:
            r = speaker_role(who, cast)
            if r:
                # MOT-LIP-001: kelime başında kapalı, her FPS/rate karede durum değişir (MOT-RULE-001 tutuş 2-3 kare)
                lip[r] = int(math.floor((f - a) * LIP_RATE / FPS)) % 2
                idle[r] = [round(v, 5) for v in idle_offset(r, f)]
    if lip:
        m["lip"] = lip
    if idle:
        m["idle"] = idle
    if "SHOT-010" in src and "patron" in cast:
        m["cyc"] = cyc_state(f)
        m["chin"] = {"patron": 1}  # CHR-EXPR-009 el çenede
    if s0 == "SHOT-017":
        m["step"] = step_state(f)
        ps = push_state(f)
        if ps:
            m["push"] = ps
        m["bal"] = board_angle(s0, f)
    if s0 == "SHOT-018":
        m["bal"] = board_angle(s0, f)
        m["lean"] = {"patron": round(lean_angle(f), 3), "arms_out": 1}  # MOT-LEAN-001 arms: kollar açık
    return m


def manifest_info():
    return {"generator": "reconstruction/threejs/motion_timeline.py", "hypotheses": HYP, "lip_words": len(WORDS),
            "cyc_dip_frames_used": DIPS}
