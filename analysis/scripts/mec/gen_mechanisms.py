#!/usr/bin/env python3
"""MEKANİZMA ÇIKARIM MOTORU (FAZ 4) — intelligence/mechanism_library.json üretici.

Girdi : dna/*.json (atomik bileşenler), intelligence/dependency_graph.json
Çıktı : intelligence/mechanism_library.json

Kurallar (CLAUDE.md §7, O-1..O-8):
  * Tüm sayısal parametreler DNA bileşenlerinden OKUNUR (source_component + source_key).
  * Türetilen değerler (oran, medyan, uydurma) 'derived' notuyla ve kaynak listesiyle yazılır.
  * Hiçbir mekanizma henüz render ile yeniden üretilmedi → 'verified' kullanılmaz.
  * Her formül çalıştırılabilir Python kodudur; üretici kodu exec edip DNA örneklerine karşı
    'data_replay' kontrolü yapar (bu bir render doğrulaması DEĞİLDİR).

Çalıştırma: python3 analysis/scripts/mec/gen_mechanisms.py
"""
import glob
import json
import math
import os
import re
import statistics

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.path.join(ROOT, "intelligence", "mechanism_library.json")

# ---------------------------------------------------------------- DNA yükleme
D, FILE_OF = {}, {}
for f in sorted(glob.glob(os.path.join(ROOT, "dna", "*.json"))):
    data = json.load(open(f, encoding="utf-8"))
    for c in data["components"]:
        D[c["id"]] = c
        FILE_OF[c["id"]] = os.path.relpath(f, ROOT)
GRAPH = json.load(open(os.path.join(ROOT, "intelligence", "dependency_graph.json"), encoding="utf-8"))
TRANSCRIPT = json.load(open(os.path.join(ROOT, "analysis", "transcript.json"), encoding="utf-8"))
LGT_SUMMARY = json.load(open(os.path.join(ROOT, "dna", "lighting_dna.json"), encoding="utf-8"))["summary"]
NAR_SUMMARY = json.load(open(os.path.join(ROOT, "dna", "narrative_dna.json"), encoding="utf-8"))["summary"]


def raw(cid, key):
    return D[cid]["parameters"][key]


def V(cid, key):
    return raw(cid, key)["value"]


def P(name, cid, key, value=None, unit=None, confidence=None, note=None, rng=None):
    """DNA'dan okunan parametre kaydı."""
    r = raw(cid, key)
    rec = {
        "name": name,
        "value": r["value"] if value is None else value,
        "unit": unit if unit is not None else r.get("unit"),
        "source_component": cid,
        "source_key": key,
        "confidence": confidence or r.get("confidence"),
    }
    if rng is not None or r.get("range") is not None:
        rec["range"] = rng if rng is not None else r.get("range")
    if note:
        rec["note"] = note
    return rec


def DP(name, value, unit, sources, confidence, note):
    """Türetilmiş parametre (birden çok kaynaktan hesap)."""
    return {"name": name, "value": value, "unit": unit, "source_component": sources,
            "source_key": "derived", "confidence": confidence, "note": note}


def ev(cid, note):
    return {"source": "tool", "ref": f"{FILE_OF[cid]}#{cid}", "note": note}


def pearson(a, b):
    ma, mb = statistics.fmean(a), statistics.fmean(b)
    num = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    den = math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b))
    return num / den if den else float("nan")


def run(code):
    ns = {}
    exec(compile(code, "<mec>", "exec"), ns)
    return ns


FPS = V("TIM-FPS-001", "fps")
DUR = V("TIM-FPS-001", "duration")
NFRAMES = V("TIM-FPS-001", "frame_count")
mechanisms = []

# =================================================================== MEC-EDT-001
sentences = [(s["start_s"], s["end_s"]) for s in V("AUD-NARR-001", "sentences")]
measured_cuts = [c["cut_frame"] for c in V("EDT-CUT-001", "cuts")]
split_ratio = V("TIM-CUT-002", "split_ratio")
offset_end = V("TIM-CUT-001", "offset_from_sentence_end_median")
lead_next = V("EDT-CUTSYNC-001", "lead_before_next_sentence")
min_shot = V("EDT-RHYTHM-001", "min_s")
# cümle içi istisna: TIM-CUT-002 cut_time=5.0 hangi cümlede?
cut_t_exc = V("TIM-CUT-002", "cut_time")
insert_idx = [i for i, (s, e) in enumerate(sentences) if s < cut_t_exc < e]

CUT_CODE = '''
def cut_candidates(sentences, fps=30.0, offset_s=0.007, min_lead_s=0.07, inserts=(), split_ratio=0.448):
    """sentences: [[start_s, end_s], ...] -> aday kesim kareleri.
    Kural: kesim = cümle sonu + ofset (sonraki cümleden en az min_lead_s önce).
    İstisna: 'inserts' içindeki cümle indeksleri görsel insert için split_ratio noktasında bölünür."""
    cuts = []
    for i in range(len(sentences) - 1):
        e0 = sentences[i][1]
        s1 = sentences[i + 1][0]
        t = min(e0 + offset_s, s1 - min_lead_s)
        cuts.append(int(round(t * fps)))
    for i in inserts:
        s0, e0 = sentences[i]
        cuts.append(int(round((s0 + split_ratio * (e0 - s0)) * fps)))
    return sorted(set(cuts))


def select_cuts(candidates, fps=30.0, min_shot_s=1.33, keep=()):
    """Aday sınırlardan min shot süresini sağlayanları seç (1-2 cümle/shot)."""
    out, last = [], 0
    for c in candidates:
        if c in keep or (c - last) / fps >= min_shot_s:
            out.append(c)
            last = c
    return out
'''
ns = run(CUT_CODE)
cands = ns["cut_candidates"](sentences, FPS, offset_end, 0.07, insert_idx, split_ratio)
hit = [m for m in measured_cuts if any(abs(m - c) <= 2 for c in cands)]
sel = ns["select_cuts"](cands, FPS, min_shot)
sel_hit = [c for c in sel if any(abs(m - c) <= 2 for m in measured_cuts)]
mechanisms.append({
    "id": "MEC-EDT-001",
    "name": "Seslendirmeye kilitli kurgu (cümle sonu + ofset; cümle ortası insert istisnası)",
    "inputs": ["seslendirme cümle zaman damgaları (AUD-NARR-001.sentences)", "görsel insert gereken cümle indeksleri"],
    "operation": "Her cümle sınırı aday kesimdir: t_cut = cümle_sonu + ofset (≈0.007 s), yeni görüntü sonraki cümleden ≈0.22 s önce gelir (J-lead). Adaylardan shot başına 1–2 cümle düşecek şekilde seçilir; uzun cümlede görsel insert gerekiyorsa cümle ≈%45 noktasında bölünür.",
    "rules": [
        "Kesimler cümle sonuna kilitlenir (23/24 gerçek kesim).",
        "Geçiş daima sert kesim, 0 kare (EDT-CUT-001, TIM-TRANS-001).",
        "Shot süresi cümle uzunluğundan türer: 1.33–4.33 s, medyan 2.0 s.",
        "İstisna: tek uzun cümle (3.62 s) görsel insert için cümle içinde bölünebilir (split_ratio 0.448).",
        "İlk shot kanca cümlesinin sonunda (3.1 s, ofset 0) kesilir; son shot en uzundur ve sözsüz kuyruk taşır."
    ],
    "state_change": "Aktif shot/kamera kurulumu değişir; ses kesintisiz devam eder (kurgu sese göre).",
    "output": "Kesim kare listesi ve shot süreleri (kurgu zaman çizelgesi omurgası).",
    "stop_condition": "Son cümle bittiğinde son shot video sonuna kadar uzar (sözsüz kuyruk ≈2.08 s); başka kesim yok.",
    "formula": {
        "language": "python",
        "expression": "t_cut = min(sentence_end + offset_s, next_sentence_start - min_lead_s)",
        "js": "(e0, s1, off = 0.007, lead = 0.07) => Math.min(e0 + off, s1 - lead)",
        "code": CUT_CODE.strip(),
        "entry": "cut_candidates",
        "test_args": {"sentences": [[0.0, 3.1], [3.38, 7.0], [7.2, 8.12]], "fps": 30.0, "inserts": [1]},
    },
    "parameters": [
        P("offset_from_sentence_end_s", "TIM-CUT-001", "offset_from_sentence_end_median"),
        P("lead_before_next_sentence_s", "EDT-CUTSYNC-001", "lead_before_next_sentence"),
        P("offset_range_s", "EDT-CUTSYNC-001", "offset_from_prev_sentence_end"),
        P("sentence_boundary_ratio", "EDT-CUTSYNC-001", "sentence_boundary_ratio"),
        P("mid_sentence_split_ratio", "TIM-CUT-002", "split_ratio"),
        P("exception_sentence_duration_s", "TIM-CUT-002", "sentence_duration"),
        P("shot_min_s", "EDT-RHYTHM-001", "min_s"),
        P("shot_max_s", "EDT-RHYTHM-001", "max_s"),
        P("shot_median_s", "EDT-RHYTHM-001", "median_shot_s"),
        P("transition_frames", "EDT-CUT-001", "transition_duration"),
        P("inter_sentence_gap_median_s", "TIM-GAP-001", "median"),
        P("speechless_tail_s", "TIM-END-001", "speechless_tail"),
    ],
    "source_components": ["AUD-NARR-001", "AUD-PAUSE-001", "AUD-SYNC-001", "EDT-CUT-001", "EDT-CUTSYNC-001",
                          "EDT-RHYTHM-001", "TIM-CUT-001", "TIM-CUT-002", "TIM-GAP-001", "TIM-END-001", "PRC-PROD-002"],
    "status": "supported",
    "data_replay": {
        "note": "Formül DNA cümle listesine uygulandı; gerçek kesimlerle ±2 kare eşleşme (render doğrulaması değil).",
        "candidate_count": len(cands),
        "measured_cut_count": len(measured_cuts),
        "measured_cuts_covered_by_candidates": f"{len(hit)}/{len(measured_cuts)}",
        "uncovered_measured_cuts": [m for m in measured_cuts if m not in hit],
        "greedy_select_count": len(sel),
        "greedy_select_precision": f"{len(sel_hit)}/{len(sel)}",
        "insert_sentence_index": insert_idx,
    },
    "unknowns": [
        "Hangi cümle sınırlarının kesimsiz geçildiği (33 cümle → 24 kesim) içerik/görsel fikir sınırlarına bağlı; zaman verisinden türetilemiyor. Çözüm: senaryoda her cümleye 'görsel fikir' etiketi verip kesimi fikir değişimine bağlamak.",
        "Cümle içi istisnanın genel eşiği (hangi uzunlukta bölünür) tek örnekten belirsiz."
    ],
    "evidence": [ev("EDT-CUTSYNC-001", "23/24 kesim cümle sonunda"), ev("TIM-CUT-002", "5.0 s cümle içi istisna"),
                 ev("AUD-SYNC-001", "kesimlerin %64'ü duraklamada, şans %17")],
})

# =================================================================== MEC-CAP-001
pop_med = V("MOT-POP-001", "curve_median")
pop_p75 = V("MOT-POP-001", "curve_p75")
pop_n = V("MOT-POP-001", "duration")


def _fit_p(curve, n):
    s0 = curve[0]
    best = None
    for i in range(5, 401):
        p = i / 100
        err = sum((1 + (s0 - 1) * (1 - k / n) ** p - curve[k]) ** 2 for k in range(n))
        if best is None or err < best[1]:
            best = (p, err)
    return best


p_med, e_med = _fit_p(pop_med, pop_n)
p_p75, e_p75 = _fit_p(pop_p75, pop_n)

CAP_CODE = '''
def caption_track(words, fps=30.0, lead_frames=2, duration_s=55.5, tail_s=1.8):
    """words: [[text, start_s], ...] -> [[text, on_frame, off_frame], ...]
    Tek kelime kartı; kelime başlangıcından lead_frames önce gelir, sonraki kelimeye kadar
    (duraklama ve kesim boyunca) tutulur; son tail_s saniyede altyazı yoktur."""
    end_frame = int(round((duration_s - tail_s) * fps))
    on = [max(0, int(round(st * fps)) - lead_frames) for _, st in words]
    track = []
    for i, (txt, _) in enumerate(words):
        off = on[i + 1] if i + 1 < len(words) else end_frame
        track.append([txt, on[i], min(off, end_frame)])
    return track


def caption_scale(k, s0=1.089, pop_frames=3, p=2.0):
    """Pop girişi: k = karttaki kare indeksi; s0 -> 1.0, ease-out (opaklık fade yok)."""
    if k >= pop_frames:
        return 1.0
    return 1.0 + (s0 - 1.0) * (1.0 - k / pop_frames) ** p


def caption_layout(W, H, cx=0.499, cy=0.695, x_height=0.02, stroke=0.0043):
    return {"x": cx * W, "y": cy * H, "x_height_px": x_height * H, "stroke_px": stroke * H,
            "fill": "#FFFFFF", "stroke_color": "#000000"}
'''
ns = run(CAP_CODE)
words = [[w["word"], w["start_s"]] for w in TRANSCRIPT["words"]]
track = ns["caption_track"](words, FPS, 2, DUR, V("EDT-CAPTIME-001", "tail_without_caption"))
cov_frames = sum(t[2] - t[1] for t in track)
model_med = [round(ns["caption_scale"](k, pop_med[0], pop_n, p_med), 4) for k in range(len(pop_med))]
mechanisms.append({
    "id": "MEC-CAP-001",
    "name": "Kelime kelime altyazı motoru (−2 kare öncü, pop ölçek→1.0, %69.5 H)",
    "inputs": ["kelime zaman damgaları (analysis/transcript.json words)", "senaryo metni (yazım/rakam biçimi)", "kare boyutu W×H"],
    "operation": "Her kelime için kart açılış karesi = round(start·fps) − 2; kart sonraki kelimeye kadar tutulur. Kartın ilk 3 karesinde ölçek s0 (medyan 1.089, p75 1.16) değerinden 1.0'a ease-out iner; konum ekran-uzayında x=%49.9 W, y=%69.5 H.",
    "rules": [
        "Kart başına 1 kelime; beyaz dolgu, siyah kontur ≈0.0043·H, kalın geometrik sans.",
        "Kelime başlangıcından ≈2 kare önce (aralık −3…+1) görünür.",
        "Opaklık geçişi yok; yalnız ölçek pop'u (3–4 kare).",
        "Duraklama ve kesimlerde kart kaybolmaz (hold).",
        "Son ≈1.8 s altyazısız (sözsüz kapanış).",
        "Altyazı her zaman en üst katmandadır."
    ],
    "state_change": "Görünen kelime ve ölçek değişir; konum sabittir.",
    "output": "Kare başına (kelime, ölçek, konum) altyazı katmanı.",
    "stop_condition": "t ≥ süre − 1.8 s olduğunda kart kapanır.",
    "formula": {
        "language": "python",
        "expression": "scale = 1.0 + (s0 - 1.0) * (1.0 - min(k, n) / n) ** p",
        "js": "(k, s0 = 1.089, n = 3, p = 2.0) => k >= n ? 1.0 : 1.0 + (s0 - 1.0) * Math.pow(1.0 - k / n, p)",
        "code": CAP_CODE.strip(),
        "entry": "caption_track",
        "test_args": {"words": [["Tepende", 0.0], ["660", 0.8], ["ton", 1.58]], "fps": 30.0},
    },
    "parameters": [
        P("lead_frames", "EDT-CAPTIME-001", "change_vs_word_start", value=2, note="DNA değeri −2 (kelimeden önce); formülde pozitif öncü olarak kullanılır"),
        P("pop_first_scale_median", "MOT-POP-001", "first_frame_scale_median"),
        P("pop_first_scale_p75", "MOT-POP-001", "first_frame_scale_p75"),
        P("pop_frames", "MOT-POP-001", "duration"),
        P("pop_frames_alt", "EDT-CAPPOP-001", "duration"),
        P("pop_easing_bezier", "MOT-POP-001", "easing"),
        DP("pop_power_p_median", p_med, "üs", ["MOT-POP-001"], "inferred_low",
           f"curve_median'a en küçük kareler uyumu (hata {e_med:.2e})"),
        DP("pop_power_p_p75", p_p75, "üs", ["MOT-POP-001"], "inferred_low",
           f"curve_p75'e en küçük kareler uyumu (hata {e_p75:.2e})"),
        P("center_y_ratio", "STY-TYPO-001", "center_y_ratio"),
        P("center_x_ratio", "STY-TYPO-001", "center_x_ratio"),
        P("x_height_ratio_h", "STY-TYPO-001", "xheight_ratio_h"),
        P("stroke_ratio_h", "STY-TYPO-001", "stroke_ratio_h"),
        P("tail_without_caption_s", "EDT-CAPTIME-001", "tail_without_caption"),
        P("words_per_card", "STY-TYPO-001", "words_per_card"),
    ],
    "source_components": ["EDT-CAP-001", "EDT-CAPTIME-001", "EDT-CAPPOP-001", "MOT-POP-001", "STY-TYPO-001",
                          "TIM-WORD-001", "PRC-PROD-006", "AUD-NARR-001"],
    "status": "supported",
    "data_replay": {
        "note": "Transkript kelimelerine uygulandı (render doğrulaması değil).",
        "cards": len(track),
        "caption_frames": cov_frames,
        "caption_coverage_ratio": round(cov_frames / NFRAMES, 4),
        "measured_coverage_ref": V("STY-TYPO-001", "coverage"),
        "pop_curve_model_median": model_med,
        "pop_curve_measured_median": pop_med,
    },
    "unknowns": ["Yazı tipi adı bilinmiyor (STY-TYPO-001.font).",
                 "Pop başlangıç ölçeğinin kelime uzunluğu/vurguyla değişip değişmediği ölçülmedi (medyan 1.089, p75 1.16 dağılımı)."],
    "evidence": [ev("EDT-CAPTIME-001", "138 kelime değişimi, −2 kare medyan"), ev("MOT-POP-001", "ölçek eğrisi")],
})

# =================================================================== MEC-CAM-001
base_rate = V("CAM-RULE-001", "rate")
hook_rate = V("CAM-DOLLY-001", "rate")
reveal_rate = V("CAM-DOLLY-002", "rate")
m_hook, m_reveal = round(hook_rate / base_rate, 2), round(reveal_rate / base_rate, 2)
DOLLY_CODE = '''
import math


def dolly_scale(t, rate_pct_per_s=4.35, emphasis=1.0):
    """Shot başından t saniye sonra görüntü ölçeği. rate: ln-ölçek %/s (doğrusal, easing yok)."""
    return math.exp(rate_pct_per_s / 100.0 * emphasis * t)


def emphasis_for(shot_role, m_hook=3.48, m_reveal=5.07):
    """Vurgu shot'ları: kanca (açılış) ve ifşa (reveal)."""
    return {"hook": m_hook, "reveal": m_reveal}.get(shot_role, 1.0)


def shot_scale_curve(duration_s, fps=30.0, rate_pct_per_s=4.35, shot_role="default"):
    m = emphasis_for(shot_role)
    n = int(round(duration_s * fps))
    return [dolly_scale(i / fps, rate_pct_per_s, m) for i in range(n + 1)]
'''
ns = run(DOLLY_CODE)
mean_shot = V("EDT-RHYTHM-001", "mean_shot_s")
growth_mean = round((ns["dolly_scale"](mean_shot, base_rate) - 1) * 100, 2)
growth_max = round((ns["dolly_scale"](V("EDT-RHYTHM-001", "max_s"), base_rate) - 1) * 100, 2)
mechanisms.append({
    "id": "MEC-CAM-001",
    "name": "Sabit hızlı merkezî dolly-in kamera (+ vurgu shot'larında 3.5–5×)",
    "inputs": ["shot süresi", "shot rolü (default | hook | reveal)", "özne kadraj hedefi"],
    "operation": "Her shot başında kamera yeni kurulumdan başlar ve shot boyunca merkeze doğru sabit hızla ilerler: S(t)=exp(r·m·t), r=4.35 %/s (ln ölçek), m=1; kanca ve ifşa shot'larında m≈3.5–5.1.",
    "rules": [
        "Easing yok, doğrusal ölçek büyümesi; yatay/dikey sürüklenme ≈0.",
        "Zoom-out yok (0/26 shot); 21/26 shot ölçek artışı ≥%1.4.",
        "Mekanizma dolly (paralaks gözlendi), optik zoom değil.",
        "Her kesimde kamera sıfırlanır (yeni kurulum, sert kesim).",
        "Kompozisyon: özne x≈%45, kafa üstü y≈%36, altyazı bandı y≈%69 serbest bırakılır.",
        "Kamera katmanı karakter animasyonundan bağımsızdır (karakter tween'leri ayrı)."
    ],
    "state_change": "Kamera ölçeği/konumu shot içinde monoton artar.",
    "output": "Kare başına kamera ölçek eğrisi (shot başına toplam büyüme ≈%5–12).",
    "stop_condition": "Shot sonu (kesim); kamera bir sonraki kurulumla yeniden başlar.",
    "formula": {
        "language": "python",
        "expression": "S = math.exp(rate_pct_per_s / 100.0 * emphasis * t)",
        "js": "(t, r = 4.35, m = 1.0) => Math.exp(r / 100 * m * t)",
        "code": DOLLY_CODE.strip(),
        "entry": "shot_scale_curve",
        "test_args": {"duration_s": 2.0, "fps": 30.0, "rate_pct_per_s": 4.35, "shot_role": "hook"},
    },
    "parameters": [
        P("rate_pct_per_s", "CAM-RULE-001", "rate"),
        P("rate_mean", "CAM-RULE-001", "rate_mean"),
        P("rate_std", "CAM-RULE-001", "rate_std"),
        P("total_growth_per_shot_pct", "CAM-RULE-001", "total_growth_per_shot"),
        P("drift", "CAM-RULE-001", "drift"),
        P("hook_rate", "CAM-DOLLY-001", "rate"),
        P("reveal_rate", "CAM-DOLLY-002", "rate"),
        DP("emphasis_multiplier_hook", m_hook, "×", ["CAM-DOLLY-001", "CAM-RULE-001"], "inferred_low",
           "hook_rate / rate (kaynak hız inferred_low)"),
        DP("emphasis_multiplier_reveal", m_reveal, "×", ["CAM-DOLLY-002", "CAM-RULE-001"], "inferred_low",
           "reveal_rate / rate (kaynak hız inferred_low)"),
        P("subject_x_pct", "CAM-RULE-002", "subject_x"),
        P("head_top_y_pct", "CAM-RULE-002", "head_top_y"),
        P("subtitle_y_pct", "CAM-RULE-002", "subtitle_y"),
    ],
    "source_components": ["CAM-RULE-001", "CAM-RULE-002", "CAM-DOLLY-001", "CAM-DOLLY-002", "CAM-TRANS-001",
                          "MOT-SEP-001", "PRC-PROD-003"],
    "status": "supported",
    "data_replay": {
        "note": "Formülün ortalama/maks shot süresinde verdiği toplam büyüme; DNA aralığı %5–12.",
        "growth_at_mean_shot_pct": growth_mean,
        "growth_at_max_shot_pct": growth_max,
        "dna_total_growth_range_pct": V("CAM-RULE-001", "total_growth_per_shot"),
    },
    "unknowns": ["FOV/odak uzaklığı bilinmiyor (CAM-PERSP-001.fov_deg); dolly mesafesi metrik olarak çözülemez.",
                 "Vurgu çarpanı yalnız 2 shot'tan (inferred_low ölçüm) türetildi; görev tanımındaki '4–5×' yerine ölçülen 3.48× ve 5.07×.",
                 "Hangi shot'ın 'vurgu' sayılacağı kuralı (kanca + ifşa) iki örnekten genelleme.",
                 "En uzun shot'ta (4.33 s) formül %20.7 büyüme verir, DNA üst sınırı %12: son shot tilt'e geçtiği için (CAM-TILT-001) dolly süresi shot süresinden kısa olabilir."],
    "evidence": [ev("CAM-RULE-001", "medyan 4.35 %/s, n=13"), ev("CAM-DOLLY-002", "bilet gişesi ifşası 22.04 %/s")],
})

# =================================================================== MEC-STY-001
HYB_CODE = '''
import math

LAYER_ORDER = ["env_3d", "char_card_unlit", "caption_2d"]


def outline_width(theta_deg, H, thin=0.0047, thick=0.0082, thick_dir_deg=225.0, layer="char_card_unlit"):
    """Kontur kalınlığı (px). theta: kontur normalinin ekran açısı (0=sağ, 90=yukarı).
    Kalın taraf sol/sol-alt (225°). Ortam nesnelerine kontur yok."""
    if layer != "char_card_unlit":
        return 0.0
    w = max(0.0, math.cos(math.radians(theta_deg - thick_dir_deg)))
    return H * (thin + (thick - thin) * w)


def shade(layer, base_rgb, light=1.0):
    """env_3d: ışıktan etkilenir (burada skaler yaklaşık); char_card_unlit: sabit dolgu, gölge yok."""
    if layer == "char_card_unlit":
        return [int(v) for v in base_rgb]
    return [min(255, int(round(v * light))) for v in base_rgb]


def composite_order(layers):
    """Alttan üste katman sırası (sahne içi bilgi prop'ları env_3d'nin parçasıdır)."""
    return sorted(layers, key=LAYER_ORDER.index)
'''
mechanisms.append({
    "id": "MEC-STY-001",
    "name": "Hibrit render katmanı: 3D PBR-benzeri ortam + ışıksız toon karakter kartı + 2D altyazı",
    "inputs": ["3D sahne (geometri, materyal, ışık)", "parametrik karakter şablonu (CHR-TMPL-001)", "altyazı katmanı"],
    "operation": "Ortam ışıklı 3D render edilir (cast shadow, AO, atmosfer perspektifi, kontursuz); karakter 3D derinliğe yerleştirilmiş kameraya bakan ışıksız kart olarak çizilir (sabit dolgu, değişken kalınlıklı siyah kontur, tek kademe cel bandı baked); en üste 2D altyazı bindirilir.",
    "rules": [
        "Ortam nesnelerine kontur yok; karakterde saf siyah kontur (ince ≈0.0047·H, kalın ≈0.0082·H, kalın taraf sol/sol-alt).",
        "Karakter dolgusu sahne ışığından bağımsız (yüz #FEFAEA, kafa luma ≈249); ortamdan 1.6–3.6× parlak okunur.",
        "Karakter zemine gölge düşürmez; yüz daima cepheden (head_yaw yok).",
        "Gövde iki tonlu baked (sol açık, sağ koyu), doku yok.",
        "Katman sırası: 3D ortam (+sahne içi bilgi nesneleri) → karakter kartı → altyazı.",
        "Palet: lacivert ≈%53 / altın ≈%34 / nötr ≈%12; ana odak nesne doygun altın."
    ],
    "state_change": "Ortam ışığı/renk derecelendirmesi sahneye göre değişir; karakter görünümü değişmez.",
    "output": "Kompozit kare.",
    "stop_condition": "Kare başına uygulanır; durum taşımaz.",
    "formula": {
        "language": "python",
        "expression": "w = H * (thin + (thick - thin) * max(0.0, math.cos(math.radians(theta_deg - 225.0))))",
        "js": "(theta, H, thin = 0.0047, thick = 0.0082) => H * (thin + (thick - thin) * Math.max(0, Math.cos((theta - 225) * Math.PI / 180)))",
        "code": HYB_CODE.strip(),
        "entry": "outline_width",
        "test_args": {"theta_deg": 225.0, "H": 1280},
    },
    "parameters": [
        P("outline_thin_ratio_h", "STY-LINE-001", "width_thin_ratio_h"),
        P("outline_thick_ratio_h", "STY-LINE-001", "width_thick_ratio_h"),
        P("outline_thin_px_1280", "STY-LINE-001", "width_thin_px"),
        P("outline_thick_px_1280", "STY-LINE-001", "width_thick_px"),
        P("outline_variation", "STY-LINE-001", "variation"),
        P("face_fill_rgb", "STY-SHADE-001", "face_fill_rgb"),
        P("char_head_luma", "LGT-CHAR-001", "head_luma"),
        P("char_head_to_frame_luma_ratio", "LGT-CHAR-001", "head_to_frame_ratio"),
        P("char_cast_shadow", "STY-STRUCT-001", "character_cast_shadow"),
        P("env_cast_shadows", "STY-SHADE-002", "cast_shadows"),
        P("palette_cool_navy_ratio", "STY-PAL-001", "group_cool_navy_ratio"),
        P("palette_warm_gold_ratio", "STY-PAL-001", "group_warm_gold_ratio"),
        P("render_verdict", "CHR-RENDER-001", "verdict"),
    ],
    "source_components": ["STY-STRUCT-001", "STY-LINE-001", "STY-SHADE-001", "STY-SHADE-002", "STY-PAL-001",
                          "STY-CHAR-001", "LGT-CHAR-001", "CHR-TMPL-001", "CHR-RENDER-001", "CHR-CONS-001",
                          "EDT-LAYER-001"],
    "status": "supported",
    "unknowns": ["Karakterin 2D billboard mı ışıksız 3D mesh mi olduğu kesin değil (CHR-RENDER-001 inferred_low).",
                 "Kontur kalınlığının karakter boyutuyla ölçeklenip ölçeklenmediği bilinmiyor (STY-LINE-001.thickness_scales_with_size).",
                 "Ortam materyal roughness/metalness değerleri bilinmiyor."],
    "evidence": [ev("LGT-CHAR-001", "kafa luma 248–251 tüm sahnelerde"), ev("STY-LINE-001", "değişken kontur ölçümü")],
})

# =================================================================== MEC-OSC-001
T = V("MOT-OSC-001", "period_global")
ext = V("MOT-OSC-001", "extrema_frames")
s13 = V("MOT-OSC-001", "samples_shot013")
s14 = V("MOT-OSC-001", "samples_shot014")
s15 = V("MOT-OSC-001", "samples_shot015")
cnt = V("MOT-CNT-001", "samples")
OSC_CODE = '''
import math


def ball_x(f, A=0.1503, T=88.4, f_max=716.3, c=0.0):
    """Global kare f'de top yatay konumu (kare genişliği). Sönümsüz sinüs; faz kesimler boyunca süreklidir.
    x(f) = c + A*sin(2*pi*f/T + phi), phi = pi/2 - 2*pi*f_max/T (f_max: bilinen bir pozitif tepe)."""
    phi = math.pi / 2 - 2 * math.pi * f_max / T
    return c + A * math.sin(2 * math.pi * f / T + phi)


def counter_from_x(xs, v0=34, v1=100, x_start=None, x_end=None):
    """Bağlı sayaç: değer topun ilk yarım salınımdaki yer değiştirmesinin doğrusal fonksiyonu;
    tepe-tutmalı (geri dönüşte düşmez) ve v1'de kenetli."""
    x_start = xs[0] if x_start is None else x_start
    x_end = min(xs) if x_end is None else x_end
    out, peak = [], float(v0)
    for x in xs:
        u = (x_start - x) / (x_start - x_end)
        peak = max(peak, v0 + (v1 - v0) * min(1.0, max(0.0, u)))
        out.append(int(round(peak)))
    return out


def counter_color(v, threshold=91):
    return "kirmizi" if v >= threshold else "sari"
'''
ns = run(OSC_CODE)
fits = {}
for nm, smp in (("shot013", s13), ("shot014", s14), ("shot015", s15)):
    model = [ns["ball_x"](s["frame"], 1.0, T, ext[0], 0.0) for s in smp]
    fits[nm] = round(pearson(model, [s["value"] for s in smp]), 4)
cnt_frames = [s["frame"] for s in cnt]
xs = [ns["ball_x"](f, 1.0, T, ext[0], 0.0) for f in cnt_frames]
x_end = ns["ball_x"](ext[1], 1.0, T, ext[0], 0.0)
model_cnt = ns["counter_from_x"](xs, 34, 100, ns["ball_x"](ext[0], 1.0, T, ext[0], 0.0), x_end)
cnt_err = [m - s["value"] for m, s in zip(model_cnt, cnt)]
first100_model = next(f for f, v in zip(cnt_frames, model_cnt) if v >= 100)
first100_meas = next(s["frame"] for s in cnt if s["value"] >= 100)
mechanisms.append({
    "id": "MEC-OSC-001",
    "name": "Sinüs salınım + bağlı sayaç (top x(t)=A·sin(2πt/T+φ), sayaç=f(x))",
    "inputs": ["global kare indeksi f", "periyot T", "genlik A (shot ölçeğine göre)", "faz referansı (bilinen tepe karesi)"],
    "operation": "Top konumu global zamana bağlı sönümsüz sinüsle üretilir (kesimler fazı sıfırlamaz). SAPMA sayacı topun ilk yarım salınımdaki yer değiştirmesinin doğrusal fonksiyonudur: v = 34 + 66·u, u = (x_start − x)/(x_start − x_end), tepe-tutmalı, 100'de kenetli; 91 eşiğinde sarı→kırmızı.",
    "rules": [
        "Faz sürekliliği: SHOT-013→015 kesimleri boyunca tek global sinüs (r²≥0.999).",
        "Sönüm görsel olarak yok (ζ≈0); dikey hareket yok.",
        "Sayaç tepe tutar; top geri dönünce sayaç düşmez (peak-hold).",
        "Sayaç rengi değer ≥91 olduğunda kırmızıya geçer.",
        "Sayaç yalnız tek shot'ta (SHOT-013) görünür; salınım sonraki shot'larda sürer."
    ],
    "state_change": "Top konumu periyodik; sayaç monoton artan → kenetli; renk durumu sarı→kırmızı.",
    "output": "Kare başına top x konumu ve sayaç değeri/rengi.",
    "stop_condition": "Salınım sahne bitene kadar sürer (durma koşulu anlatısal: salınım shot'ları biter); sayaç v1=100'e ulaşınca sabitlenir.",
    "formula": {
        "language": "python",
        "expression": "x = c + A * math.sin(2 * math.pi * f / T + (math.pi / 2 - 2 * math.pi * f_max / T))",
        "js": "(f, A = 0.1503, T = 88.4, fmax = 716.3, c = 0) => c + A * Math.sin(2 * Math.PI * f / T + (Math.PI / 2 - 2 * Math.PI * fmax / T))",
        "code": OSC_CODE.strip(),
        "entry": "ball_x",
        "test_args": {"f": 758.5},
    },
    "parameters": [
        P("period_frames", "MOT-OSC-001", "period_global"),
        P("period_s", "MOT-OSC-001", "period_s"),
        P("extrema_frames", "MOT-OSC-001", "extrema_frames"),
        P("amplitude_shot013", "MOT-OSC-001", "amplitude_shot013"),
        P("amplitude_shot014", "MOT-OSC-001", "amplitude_shot014"),
        P("amplitude_shot015", "MOT-OSC-001", "amplitude_shot015"),
        P("damping_zeta", "MOT-OSC-001", "damping_zeta"),
        P("half_swing_easing", "MOT-OSC-001", "half_swing_easing"),
        P("counter_start", "MOT-CNT-001", "start_value"),
        P("counter_end", "MOT-CNT-001", "end_value"),
        P("counter_hold_before_frames", "MOT-CNT-001", "hold_before"),
        P("counter_duration_frames", "MOT-CNT-001", "duration"),
        P("counter_color_switch_value", "MOT-CNT-001", "color_switch_value"),
        P("counter_easing_bezier", "MOT-CNT-001", "easing"),
        P("counter_ball_correlation", "PHY-CNT-001", "corr_with_ball"),
    ],
    "source_components": ["MOT-OSC-001", "MOT-CNT-001", "PHY-TMD-001", "PHY-CNT-001", "EDT-GFX-003", "ENV-PROP-010",
                          "MOT-TRANS-001", "PRC-SM-003"],
    "status": "supported",
    "data_replay": {
        "note": "Tek global faz (f_max=extrema[0]) ile DNA örneklerine Pearson r; sayaç top modelinden türetildi.",
        "pearson_r_shot013": fits["shot013"],
        "pearson_r_shot014": fits["shot014"],
        "pearson_r_shot015": fits["shot015"],
        "counter_abs_error_max": max(abs(e) for e in cnt_err),
        "counter_abs_error_mean": round(statistics.fmean(abs(e) for e in cnt_err), 2),
        "counter_reaches_100_frame_model": first100_model,
        "counter_reaches_100_frame_measured": first100_meas,
    },
    "unknowns": ["Sayacın top konumuna mı yoksa ayrı bir bezier tween'e mi bağlı olduğu kesin değil (driver inferred_low); iki model de veriye uyuyor.",
                 "Genlik farkları (0.15/0.25/0.23) shot ölçek farkından mı gerçek genlikten mi — metrik dünya genliği çözülmedi.",
                 "Tek global periyotla SHOT-014'te r≈0.88: ölçülen tepe k800.7, model k804.7 (≈4 kare faz kayması; periyot aralığı 84.4–92.8). Faz sürekliliği yaklaşık; shot başına periyot düzeltmesi gerekebilir."],
    "evidence": [ev("MOT-OSC-001", "P=88.4 kare, r²≥0.999"), ev("PHY-CNT-001", "sayaç–top r=0.993")],
})

# =================================================================== MEC-REA-001
bal = V("MOT-BAL-001", "samples")
lean = V("MOT-LEAN-001", "samples")
REA_CODE = '''
def board_angle(f, f0=1036, f_peak=1061, peak=24.3, settle_frames=37, end_val=3.3, p_rise=2.0):
    """İtme sonrası tahta eğimi (°): ease-out yükseliş, overshoot yok, ease-in-out sönüm."""
    if f < f0:
        return 0.0
    if f <= f_peak:
        u = (f - f0) / (f_peak - f0)
        return peak * (1.0 - (1.0 - u) ** p_rise)
    u = min(1.0, (f - f_peak) / settle_frames)
    e = u * u * (3.0 - 2.0 * u)
    return peak + (end_val - peak) * e


def counter_lean(f, lag=9, gain=-0.292, residual=-4.0, f_peak=1061, settle_frames=37, end_val=3.3, **kw):
    """Gecikmeli karşı tepki: lean(f) = gain*board(f-lag) + kalıcı ofset rampası (aktif denge izi)."""
    b = board_angle(f - lag, f_peak=f_peak, settle_frames=settle_frames, end_val=end_val, **kw)
    off = residual - gain * end_val
    ramp = min(1.0, max(0.0, (f - f_peak - lag) / settle_frames))
    return gain * b + off * ramp
'''
ns = run(REA_CODE)
bf = [s["frame"] for s in bal]
bv = [s["value"] for s in bal]
best = None
for p10 in range(5, 41):
    p = p10 / 10
    m = [ns["board_angle"](f, p_rise=p) for f in bf]
    err = sum((a - b) ** 2 for a, b in zip(m, bv))
    if best is None or err < best[1]:
        best = (p, err)
p_rise = best[0]
board_rmse = round(math.sqrt(best[1] / len(bf)), 2)
lag_scan = {}
for lag in range(0, 21):
    m = [ns["counter_lean"](s["frame"], lag=lag, p_rise=p_rise) for s in lean]
    lag_scan[lag] = math.sqrt(statistics.fmean((a - s["value"]) ** 2 for a, s in zip(m, lean)))
best_lag = min(lag_scan, key=lag_scan.get)
peak_check = round(V("PHY-BAL-001", "lag_peak_to_peak"), 2)
mechanisms.append({
    "id": "MEC-REA-001",
    "name": "Gecikmeli karşı tepki (itme → tahta eğimi → 9–14 kare gecikmeli karşı eğilme)",
    "inputs": ["itme temas karesi", "tahta tepe açısı", "tepki gecikmesi (kare)", "kazanç"],
    "operation": "Tek itme (anticipation yok) tahtayı ease-out ile tek tepeye (24.3°) çıkarır ve overshoot'suz sönümler; karakter gövdesi aynı sinyali 9–14 kare gecikmeyle ve negatif kazançla (−0.292) izler: lean(f)=gain·board(f−lag); sönüm sonunda ≈−4° kalıcı ofset kalır.",
    "rules": [
        "Neden → sonuç → karşı tepki sırası korunur; karşı tepki daima eğime zıt yönde.",
        "Gecikme 9 kare (tepe-tepe), en iyi ters korelasyon 14 kare.",
        "Tahta karşı yöne geçmez (overshoot yok).",
        "Süreç kesim üstünden faz-sürekli devam eder (k1046 10.66° → k1047 13.49°).",
        "Kollar dengelemek için yana açılır (ikincil poz)."
    ],
    "state_change": "Tahta açısı 0→24.3°→≈3.3°; karakter eğimi 0→−7.1°→≈−4° (kalıcı).",
    "output": "Kare başına tahta açısı ve karakter gövde eğimi.",
    "stop_condition": "Tahta sönüm süresi (37 kare) dolunca; karakter kalıcı ofsette kalır.",
    "formula": {
        "language": "python",
        "expression": "lean = gain * board_angle(f - lag) + (residual - gain * end_val) * min(1.0, max(0.0, (f - f_peak - lag) / settle_frames))",
        "js": "(boardLagged, gain = -0.292) => gain * boardLagged",
        "code": REA_CODE.strip(),
        "entry": "counter_lean",
        "test_args": {"f": 1070},
    },
    "parameters": [
        P("push_contact_frames", "MOT-PUSH-001", "contact_frames"),
        P("board_response_start_frame", "MOT-PUSH-001", "board_response_start"),
        P("board_peak_deg", "MOT-BAL-001", "peak_angle"),
        P("board_peak_frame", "MOT-BAL-001", "peak_frame"),
        P("board_rise_easing", "MOT-BAL-001", "rise_easing"),
        P("board_fall_easing", "MOT-BAL-001", "fall_easing"),
        P("board_settle", "PRC-SM-004", "board_settle"),
        P("lean_peak_deg", "MOT-LEAN-001", "peak_lean"),
        P("lag_frames_peak", "MOT-LEAN-001", "lag_after_board_peak"),
        P("lag_frames_peak_to_peak_phy", "PHY-BAL-001", "lag_peak_to_peak"),
        P("lag_frames_best_anticorr", "PHY-BAL-001", "best_anticorr_lag"),
        P("anticorr_r", "PHY-BAL-001", "anticorr_r"),
        P("lean_easing", "MOT-LEAN-001", "easing"),
        P("lean_residual_deg", "PHY-BAL-001", "stylized_physics", value=-4.0, unit="°",
          note="metinden: 'patron −4° ofsette kalıyor'"),
        P("gain", "PHY-BAL-001", "stylized_physics", value=-0.292, unit="°/°", note="metinden: 'kazanç -0.292'"),
        DP("board_rise_power_fit", p_rise, "üs", ["MOT-BAL-001"], "inferred_low",
           f"board samples'a en küçük kareler uyumu, RMSE {board_rmse}°"),
    ],
    "source_components": ["MOT-PUSH-001", "MOT-BAL-001", "MOT-LEAN-001", "PHY-BAL-001", "PRC-SM-004", "EVT-TRIG-007",
                          "EVT-SYNC-008", "ENV-PROP-012", "MOT-TRANS-001"],
    "status": "supported",
    "data_replay": {
        "note": "DNA örneklerine karşı formül tekrarı (render değil).",
        "board_rmse_deg": board_rmse,
        "lean_best_lag_frames_by_rmse": best_lag,
        "lean_rmse_at_best_lag_deg": round(lag_scan[best_lag], 2),
        "lean_rmse_at_lag9_deg": round(lag_scan[9], 2),
        "lean_rmse_at_lag14_deg": round(lag_scan[14], 2),
        "gain_times_peak_deg": round(-0.292 * V("MOT-BAL-001", "peak_angle"), 2),
        "measured_lean_peak_deg": V("MOT-LEAN-001", "peak_lean"),
    },
    "unknowns": ["Fiziksel olarak aktif denge (geri besleme) ile pasif TMD eşitleniyor (PHY-BAL-001 sapma notu); mekanizma anlatısal analojidir.",
                 "k1053'teki ≈+0.9° ters kıpırdamanın kasıtlı anticipation olup olmadığı belirsiz (inferred_low)."],
    "evidence": [ev("MOT-LEAN-001", "9 kare gecikme"), ev("PHY-BAL-001", "14 kare ters korelasyon, r=−0.878")],
})

# =================================================================== MEC-TLP-001
f10, f90 = V("PRC-PAR-001", "hair_rise_10pct_frame"), V("PRC-PAR-001", "hair_rise_90pct_frame")
span = (f90 - f10) / 0.8
hair_f0, hair_f1 = round(f10 - 0.1 * span, 1), round(f90 + 0.1 * span, 1)
years = V("EDT-GFX-001", "years")
rng_chip = V("PRC-PROD-005", "year_chips_range")
f_start, f_end = rng_chip["start_frame"], rng_chip["end_frame"]
yrs_per_s = round((years[-1] - years[0]) / ((f_end - f_start) / FPS), 2)
TLP_CODE = '''
def _hex2rgb(h):
    h = h.lstrip("#")
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


def _rgb2hex(c):
    return "#%02x%02x%02x" % tuple(int(round(v)) for v in c)


def timelapse_state(f, f_start=504, f_end=604, hair_f0=540.0, hair_f1=580.0, hair_from="#1f192e",
                    hair_to="#a6a3a9", chip_speed_px=-11.62, ramp_in=6, ramp_out=4, step_period=7.8,
                    year_from=2004, year_to=2015):
    """Tek shot içinde paralel zaman atlaması demeti: tabela kayması ∥ yürüyüş döngüsü ∥ saç ağarması."""
    n_total = f_end - f_start
    n = min(max(f - f_start, 0), n_total)
    # tabela ofseti: rampa-in/out'lu sabit hız (kare başına toplam)
    off = 0.0
    for k in range(int(n)):
        if k < ramp_in:
            s = (k + 1) / ramp_in
        elif k >= n_total - ramp_out:
            s = (n_total - k) / ramp_out
        else:
            s = 1.0
        off += chip_speed_px * s
    u_hair = min(1.0, max(0.0, (f - hair_f0) / (hair_f1 - hair_f0)))
    hair = _rgb2hex([a + (b - a) * u_hair for a, b in zip(_hex2rgb(hair_from), _hex2rgb(hair_to))])
    year = year_from + (year_to - year_from) * n / n_total
    step_phase = (n % step_period) / step_period
    return {"chip_offset_px": round(off, 1), "hair_hex": hair, "hair_u": round(u_hair, 3),
            "year_float": round(year, 2), "step_phase": round(step_phase, 3)}
'''
ns = run(TLP_CODE)
end_state = ns["timelapse_state"](f_end, f_start, f_end, hair_f0, hair_f1)
mechanisms.append({
    "id": "MEC-TLP-001",
    "name": "Zamanı karakter varyantıyla anlatma (yıl tabelası kayması ∥ yürüyüş ∥ saç ağarması)",
    "inputs": ["zaman atlaması başlangıç/bitiş yılı", "shot kare aralığı", "karakter varyant çifti (genç/yaşlı saç rengi)"],
    "operation": "11 yıl tek shot'a (3.37 s) sıkıştırılır: yıl tabelaları sağdan sola sabit hızla (−11.62 px/kare @720, kısa rampa-in/out) akar; karakter yerinde parmak ucu yürüyüş döngüsü yapar (7.8 kare/adım); saç rengi shot ortasında ≈33 karede (10–90%) doğrusal olarak siyahtan griye geçer.",
    "rules": [
        "Üç alt süreç aynı shot'ta paralel çalışır; saç geçişi tabela akışının orta bölümüne gömülür.",
        "Saç değişimi ani swap değil, kademeli rampa.",
        "Varyant kalıcıdır: sonraki tüm iç sahnelerde karakter gri saçlı (EVT-EVENT-008).",
        "Yıl çipleri renkli ve eşit aralıklı değil (2004, 2007, 2010, 2013, 2015).",
        "Kamera bu shot'ta statik/hafif yanal; hareket nesne katmanında."
    ],
    "state_change": "Karakter yaş durumu genç → yaşlı (kalıcı); gösterilen yıl 2004 → 2015.",
    "output": "Kare başına tabela ofseti, saç rengi, yürüyüş fazı.",
    "stop_condition": "Shot sonu (k604): tabela rampa-out ile durur, saç gri platoda kalır.",
    "formula": {
        "language": "python",
        "expression": "hair = lerp(hair_from, hair_to, min(1.0, max(0.0, (f - hair_f0) / (hair_f1 - hair_f0))))",
        "js": "(f, f0 = 540, f1 = 580) => Math.min(1, Math.max(0, (f - f0) / (f1 - f0)))",
        "code": TLP_CODE.strip(),
        "entry": "timelapse_state",
        "test_args": {"f": 560},
    },
    "parameters": [
        P("chip_speed_px_per_frame_720", "MOT-TRAJ-001", "speed"),
        P("chip_speed_norm", "MOT-TRAJ-001", "speed_norm"),
        P("chip_total_travel_px", "MOT-TRAJ-001", "total_travel"),
        P("chip_ramp_in_frames", "MOT-TRAJ-001", "ramp_in"),
        P("chip_ramp_out_frames", "MOT-TRAJ-001", "ramp_out"),
        P("years", "EDT-GFX-001", "years"),
        P("year_chips_range", "PRC-PROD-005", "year_chips_range"),
        P("step_period_frames", "MOT-CYC-001", "step_period"),
        P("hair_from_hex", "CHR-VAR-001", "hair_from"),
        P("hair_to_hex", "CHR-VAR-001", "hair_to"),
        P("hair_rise_10pct_frame", "PRC-PAR-001", "hair_rise_10pct_frame"),
        P("hair_rise_90pct_frame", "PRC-PAR-001", "hair_rise_90pct_frame"),
        P("hair_L_black", "PRC-PAR-001", "hair_L_black_p50"),
        P("hair_L_grey", "PRC-PAR-001", "hair_L_grey_p50"),
        DP("hair_ramp_full_frames", [hair_f0, hair_f1], "kare", ["PRC-PAR-001"], "inferred_low",
           "10–90% noktalarından doğrusal rampa uçlarına ekstrapolasyon"),
        DP("story_years_per_screen_s", yrs_per_s, "yıl/s", ["EDT-GFX-001", "PRC-PROD-005"], "inferred_high",
           "(2015−2004)/shot süresi"),
    ],
    "source_components": ["PRC-PAR-001", "MOT-TRAJ-001", "MOT-CYC-001", "CHR-VAR-001", "EDT-GFX-001", "ENV-PROP-009",
                          "EVT-EVENT-008", "PRC-PROD-005", "CHR-CONS-002"],
    "status": "supported",
    "data_replay": {"note": "Shot sonu durumu (render değil).", "state_at_f_end": end_state,
                    "measured_total_travel_px": V("MOT-TRAJ-001", "total_travel")},
    "unknowns": ["Saç geçiş tekniği (renk tween / blend shape / texture swap) bilinmiyor (CHR-VAR-001.transition_type).",
                 "Tabelaların sahne içinde mi kayan nesne mi, kamera truck'ı mı olduğu belirsiz (ENV-PROP-009.motion inferred_low); arka plan bandı −0.37 px/kare ile neredeyse sabit → nesne kayması lehine."],
    "evidence": [ev("PRC-PAR-001", "saç rampası k544–576"), ev("MOT-TRAJ-001", "−11.62 px/kare doğrusal")],
})

# =================================================================== MEC-SYN-001
sync_ids = [f"EVT-SYNC-{i:03d}" for i in range(1, 11)]
offs = [V(i, "offset_s") for i in sync_ids]
med_off = round(statistics.median(offs), 3)
before = sum(1 for o in offs if o < 0)
SYN_CODE = '''
def anticipatory_frame(word_start_s, kind="visual", fps=30.0, offsets=None):
    """Görsel-önce-kelime senkron merdiveni: olay karesi = kelime başlangıcı + ofset (negatif = önce).
    kind: cut (sonraki cümle başına göre), visual, caption, shake."""
    offsets = offsets or {"cut": -0.22, "visual": -0.13, "caption": -2.0 / 30.0, "shake": -0.15}
    return int(round((word_start_s + offsets[kind]) * fps))
'''
mechanisms.append({
    "id": "MEC-SYN-001",
    "name": "Görsel-önce-kelime senkronu (görsel değişim kelimeden medyan 0.13 s önce)",
    "inputs": ["anahtar kelime zaman damgası", "olay türü (kesim / görsel eylem / altyazı / sarsıntı)"],
    "operation": "Kelimeyi resimleyen görsel değişim kelime başlangıcından biraz önce yerleştirilir; kademeli öncü merdiveni: kesim ≈0.22 s (sonraki cümleye göre) → sarsıntı ≈0.15 s → görsel eylem ≈0.13 s → altyazı ≈2 kare.",
    "rules": [
        "Görsel olay kelimeyle aynı anda ya da önce gelir (10 örnekte medyan −0.13 s).",
        "Shot başında zaten var olan durum (ör. uzatılmış bilet) kelimeden çok önce görünür (−0.93 s) — shot sınırına kayar.",
        "Kesim sonrası konuşma onset'i medyan 4 kare (0.133 s) sonra.",
        "Dudak senkronu fonem düzeyinde değil (~10/s generic flap); senkron eylem/kelime düzeyinde."
    ],
    "state_change": "Görsel durum (poz, ifade, nesne) kelimeden önce yeni duruma geçer.",
    "output": "Kelime → olay karesi eşlemesi.",
    "stop_condition": "Her anahtar kelime için bir kez uygulanır.",
    "formula": {
        "language": "python",
        "expression": "frame = int(round((word_start_s + offset_s) * fps))",
        "js": "(t, off = -0.13, fps = 30) => Math.round((t + off) * fps)",
        "code": SYN_CODE.strip(),
        "entry": "anticipatory_frame",
        "test_args": {"word_start_s": 13.78, "kind": "visual"},
    },
    "parameters": [
        DP("visual_offset_median_s", med_off, "s", sync_ids, "measured", "EVT-SYNC-001..010 offset_s medyanı"),
        DP("visual_offset_range_s", [min(offs), max(offs)], "s", sync_ids, "measured", "min/max"),
        DP("visual_before_or_equal_share", f"{before}/{len(offs)} önce", "oran", sync_ids, "measured", "offset<0 sayısı"),
        P("visual_offset_median_process", "PRC-PROD-004", "visual_vs_word_offset_median_s"),
        P("cut_lead_s", "EDT-CUTSYNC-001", "lead_before_next_sentence"),
        P("shake_lead_s", "EDT-FX-001", "lead_vs_word_deprem"),
        P("caption_lead_frames", "EDT-CAPTIME-001", "change_vs_word_start"),
        P("cut_to_speech_lag_s", "TIM-SYNC-001", "median_lag"),
        P("lip_phoneme_sync", "MOT-LIP-001", "phoneme_sync"),
    ],
    "source_components": sync_ids + ["PRC-PROD-004", "EDT-CUTSYNC-001", "EDT-FX-001", "EDT-CAPTIME-001",
                                     "TIM-SYNC-001", "MOT-LIP-001", "AUD-SYNC-002"],
    "status": "supported",
    "data_replay": {"offsets_s": offs, "median_s": med_off},
    "unknowns": ["Örneklem 10 olay; ofsetin olay türüne (giriş/ifade/fiziksel) göre değişip değişmediği ayrıştırılmadı."],
    "evidence": [ev("PRC-PROD-004", "medyan −0.13 s"), ev("TIM-SYNC-001", "kesim→konuşma 0.133 s")],
})

# =================================================================== MEC-PRP-001
prop_ids = ["ENV-PROP-009", "ENV-PROP-010", "ENV-PROP-013", "ENV-PROP-015", "ENV-PROP-016", "ENV-PROP-017",
            "ENV-PROP-019"]


def _bbox(s):
    m = re.search(r"\[([0-9.]+),\s*([0-9.]+),\s*([0-9.]+),\s*([0-9.]+)\]", s)
    return [float(x) for x in m.groups()] if m else None


bbs = [b for b in (_bbox(V("ENV-PROP-010", "bbox")), _bbox(V("ENV-PROP-013", "board_bbox")),
                   _bbox(V("ENV-PROP-015", "bbox"))) if b]
pw = round(statistics.median(b[2] - b[0] for b in bbs), 3)
ph = round(statistics.median(b[3] - b[1] for b in bbs), 3)
pcy = round(statistics.median((b[1] + b[3]) / 2 for b in bbs), 3)
PRP_CODE = '''
def place_info_prop(char_bbox, side="right", gap=0.02, width=0.33, height=0.18, cy=0.505):
    """Bilgi nesnesini karakterin yanına, aynı derinliğe yerleştir (normalize kare koordinatı).
    char_bbox: [x0, y0, x1, y1]. Dönüş: prop bbox."""
    x0, y0, x1, y1 = char_bbox
    if side == "right":
        px0 = min(x1 + gap, 1.0 - width)
    else:
        px0 = max(x0 - gap - width, 0.0)
    return [round(px0, 3), round(cy - height / 2, 3), round(px0 + width, 3), round(cy + height / 2, 3)]


PROP_FOR_FACT = {"olcum": "dijital ekran/sayaç", "yil": "yıl tabelası", "maliyet": "fatura",
                 "yon": "oklu pano", "sabit_olgu": "duvar bilgi ekranı", "yer_zaman": "başlık yazısı",
                 "cevap": "levha/tabela"}


def prop_for(fact_type):
    return PROP_FOR_FACT.get(fact_type, "tabela")
'''
mechanisms.append({
    "id": "MEC-PRP-001",
    "name": "Sahne içi bilgi grafiği prop'ları (bilgiyi 3D nesneye gömme)",
    "inputs": ["cümledeki sayısal/olgusal bilgi", "bilginin türü (ölçüm, yıl, maliyet, yön, sabit olgu, cevap)", "karakter kadraj kutusu"],
    "operation": "Ekran üstü bilgi grafiği yerine her olgu sahnede fiziksel bir nesneye (dijital ekran, tabela, fatura, oklu pano, levha) yazılır; nesne karakterin yanında aynı derinlikte durur, direk/kaide ile zemine basar, kamera dolly'siyle birlikte ölçeklenir ve olgunun söylendiği cümlenin shot'ında görünür.",
    "rules": [
        "Bir olgu → bir nesne; sayısal etiketler gerçek değerdedir (660 TON, 5,5 METRE, 100 CM, $4.000.000).",
        "Yerleşim: karakter orta plan merkez/sol, prop orta plan sağ (SHOT-013, 019, 021, 023).",
        "Prop zemine temas eder (direk, kaide, masa); havada süzülen grafik yok.",
        "Metin stili kalın condensed sans, sahneye gömülü doku.",
        "Prop, ilgili kelimeden önce shot başında görünür (MEC-SYN-001).",
        "Transkriptte geçmeyen bilgi (5,5 m) yalnız prop'ta verilebilir (görsel kanal yedekliği)."
    ],
    "state_change": "Prop içeriği anlatıyla değişebilir (sayaç değeri, kayan yıl); konum sahneye bağlı.",
    "output": "Sahne içi, dolly ile ölçeklenen bilgi nesnesi.",
    "stop_condition": "Shot sonu; prop bir sonraki shot'ta yeniden gerekmedikçe görünmez.",
    "formula": {
        "language": "python",
        "expression": "px0 = min(char_x1 + gap, 1.0 - width)",
        "js": "(x1, gap = 0.02, w = 0.33) => Math.min(x1 + gap, 1 - w)",
        "code": PRP_CODE.strip(),
        "entry": "place_info_prop",
        "test_args": {"char_bbox": [0.25, 0.30, 0.55, 0.90]},
    },
    "parameters": [
        P("placement_rule", "ENV-REL-001", "placement_rule"),
        P("contact_rule", "ENV-REL-001", "contact"),
        P("counter_bbox", "ENV-PROP-010", "bbox"),
        P("arrow_board_bbox", "ENV-PROP-013", "board_bbox"),
        P("invoice_bbox", "ENV-PROP-015", "bbox"),
        DP("prop_width_median", pw, "kare gen.", ["ENV-PROP-010", "ENV-PROP-013", "ENV-PROP-015"], "inferred_low",
           "3 bbox genişlik medyanı"),
        DP("prop_height_median", ph, "kare yük.", ["ENV-PROP-010", "ENV-PROP-013", "ENV-PROP-015"], "inferred_low",
           "3 bbox yükseklik medyanı"),
        DP("prop_center_y_median", pcy, "kare yük.", ["ENV-PROP-010", "ENV-PROP-013", "ENV-PROP-015"], "inferred_low",
           "3 bbox merkez-y medyanı"),
        P("dolly_scaled", "PRC-PROD-005", "dolly_scaled"),
        P("diegetic_text_style", "STY-TYPO-002", "style"),
        P("info_only_visual_example", "ENV-PROP-017", "narrative_link"),
    ],
    "source_components": prop_ids + ["ENV-REL-001", "PRC-PROD-005", "STY-TYPO-002", "EDT-GFX-001", "EDT-GFX-002",
                                     "EDT-GFX-003", "NAR-INFO-001", "PHY-SCALE-001"],
    "status": "supported",
    "unknowns": ["'TAYVAN 2004' başlığı ve yıl çiplerinin 2D overlay mi 3D nesne mi olduğu belirsiz (EDT-LAYER-001 inferred_low).",
                 "Prop boyut kuralı 3 örnekten; olgu türüne göre boyut seçimi ölçülmedi."],
    "evidence": [ev("ENV-REL-001", "prop MG sağ"), ev("ENV-PROP-010", "SAPMA ekranı direkle zemine")],
})

# =================================================================== MEC-NAR-001
cbs = V("NAR-CALL-001", "callbacks")
pay_pct = [round(50.56 / DUR * 100, 2), round(52.96 / DUR * 100, 2)]  # payoff zamanları NAR-CALL-001 metninden
NAR_CODE = '''
def schedule_callbacks(plants, duration_s, payoff_pcts=(91.1, 95.42), role_map=None, reversal_delay_s=0.567,
                       payoff_len_s=0.46):
    """plants: [{"line": str, "t": s, "speaker": str}] -> payoff listesi + sözsüz ironik dönüş zamanı.
    Payoff = aynı replik birebir, konuşan rol kaydırılmış; plant sırası korunur; koda bölgesine yerleşir."""
    role_map = role_map or {}
    out = []
    for p, pct in zip(plants, payoff_pcts):
        out.append({"line": p["line"], "t": round(duration_s * pct / 100.0, 2),
                    "speaker": role_map.get(p["speaker"], p["speaker"]), "gap_s": round(duration_s * pct / 100.0 - p["t"], 2)})
    last_end = max(o["t"] for o in out) + payoff_len_s if out else duration_s
    return {"payoffs": out, "nonverbal_reversal_t": round(last_end + reversal_delay_s, 2)}
'''
mechanisms.append({
    "id": "MEC-NAR-001",
    "name": "Anlatı döngüsü / callback ve rol değişimi (halka kompozisyon + sözsüz ironik dönüş)",
    "inputs": ["ekilen replikler (metin, zaman, konuşan)", "rol eşlemesi (eski konuşan → yeni konuşan)", "video süresi"],
    "operation": "Açılıştaki soru ve uzmanın imza cümlesi kodada birebir tekrarlanır, ancak konuşanlar kaydırılır (patron→turist, mühendis→patron). Son replikten ≈0.57 s sonra sözsüz bir yüz ifadesi açılış duygusuna döner ve merak boşluğunu ironik olarak yeniden açar. Ayrıca görsel bir ekim (yeşil yüz, 15.74 s) ters köşede hasat edilir (42.26 s).",
    "rules": [
        "Payoff repliği plant ile kelimesi kelimesine aynı.",
        "Rol kayması zorunlu: soru soran ve güven veren değişir.",
        "Plant sırası payoff'ta korunur; payoff'lar koda bölgesinde (%83–100), son ≈2 s sözsüz.",
        "Ana merak sorusu süresinin ≈%91'i boyunca açık tutulur.",
        "Ters köşe %70–80 bandında ve bir ekimin hasadıdır."
    ],
    "state_change": "Vekil karakterin rolü 'korkan' → 'güven veren' (yüzeysel); sözsüz sonda korku durumuna geri döner.",
    "output": "Payoff zamanları, konuşanları ve sözsüz ironik dönüş karesi.",
    "stop_condition": "Son payoff + sözsüz dönüş; video biter (end card yok).",
    "formula": {
        "language": "python",
        "expression": "t_payoff = duration_s * pct / 100.0",
        "js": "(D, pct) => D * pct / 100",
        "code": NAR_CODE.strip(),
        "entry": "schedule_callbacks",
        "test_args": {"plants": [{"line": "Ya düşerse?", "t": 2.56, "speaker": "patron"},
                                 {"line": "Güvenin bana.", "t": 10.58, "speaker": "muhendis"}],
                      "duration_s": 55.5, "role_map": {"patron": "turist", "muhendis": "patron"}},
    },
    "parameters": [
        P("callbacks", "NAR-CALL-001", "callbacks"),
        P("loop_type", "NAR-CALL-001", "loop_type"),
        DP("payoff_pcts", pay_pct, "%", ["NAR-CALL-001", "TIM-FPS-001"], "inferred_high",
           "payoff zamanları (50.56 s, 52.96 s) / süre"),
        P("gap_held_pct", "NAR-GAP-001", "gap_held_pct"),
        P("question_open_s", "NAR-GAP-001", "open_s"),
        P("ironic_reopen_s", "NAR-GAP-001", "ironic_reopen_s"),
        P("reversal_delay_s", "EVT-TRIG-009", "delta_s"),
        P("key_reveal_pct", "NAR-INFO-001", "key_reveal_pct"),
        P("speechless_tail_s", "TIM-END-001", "speechless_tail"),
    ],
    "source_components": ["NAR-CALL-001", "NAR-GAP-001", "NAR-GAP-002", "NAR-CHAR-001", "NAR-BEAT-017", "NAR-BEAT-018",
                          "EVT-EVENT-021", "EVT-STATE-012", "EVT-TRIG-008", "EVT-TRIG-009", "PRC-SM-005"],
    "status": "supported",
    "data_replay": {"callback_gaps_s": [c["gap_s"] for c in cbs]},
    "unknowns": ["Tek videodan çıkarıldı; payoff yüzdelerinin süreyle ölçeklenip ölçeklenmediği farklı süreli örneklerle test edilmedi."],
    "evidence": [ev("NAR-CALL-001", "2 sözlü + 1 görsel callback"), ev("EVT-TRIG-009", "0.567 s sonra korku yüzü")],
})

# =================================================================== MEC-LGT-001
curve = LGT_SUMMARY["exposure_curve_luma"]
pw0, pw1 = V("NAR-TENS-001", "peak_window_s")
shot_bounds = []
for i, s in enumerate(curve):
    t1 = curve[i + 1]["t"] if i + 1 < len(curve) else DUR
    shot_bounds.append((s, s["t"], t1))
in_peak = [s["luma"] for s, a, b in shot_bounds if a < pw1 and b > pw0]
out_peak = [s["luma"] for s, a, b in shot_bounds if not (a < pw1 and b > pw0)]
sat_in = [s["sat"] for s, a, b in shot_bounds if a < pw1 and b > pw0]
sat_out = [s["sat"] for s, a, b in shot_bounds if not (a < pw1 and b > pw0)]
phase_table = {
    "kanca": {"luma": V("LGT-EXP-001", "luma_mean"), "r_over_b": V("LGT-EXP-001", "r_over_b"), "src": "LGT-EXP-001"},
    "kurulum": {"luma": V("LGT-EXP-002", "luma_mean"), "sat": V("LGT-EXP-002", "saturation_mean"),
                "r_over_b": V("LGT-EXP-002", "r_over_b"), "src": "LGT-EXP-002"},
    "zaman_atlama": {"luma": V("LGT-EXP-003", "luma_mean"), "r_over_b": V("LGT-EXP-003", "r_over_b"), "src": "LGT-EXP-003"},
    "dis_tehdit_tayfun": {"luma": V("LGT-GRADE-001", "luma_mean"), "sat": V("LGT-GRADE-001", "saturation_mean"),
                          "r_over_b": V("LGT-GRADE-001", "r_over_b"), "src": "LGT-GRADE-001"},
    "kriz_tepe": {"luma": V("LGT-EXP-004", "luma_mean"), "r_over_b": V("LGT-EXP-004", "r_over_b"), "src": "LGT-EXP-004"},
    "rahatlama": {"luma": V("LGT-EXP-005", "luma_mean"), "r_over_b": V("LGT-EXP-005", "r_over_b"), "src": "LGT-EXP-005"},
    "aciklama": {"luma": V("LGT-EXP-006", "luma_mean"), "r_over_b": V("LGT-EXP-006", "r_over_b"), "src": "LGT-EXP-006"},
    "gag_dususu": {"luma": V("LGT-EXP-007", "luma_mean"), "sat": V("LGT-EXP-007", "saturation_mean"),
                   "r_over_b": V("LGT-EXP-007", "r_over_b"), "src": "LGT-EXP-007"},
    "gunumuz": {"luma": V("LGT-EXP-008", "luma_mean"), "src": "LGT-EXP-008"},
    "kapanis": {"luma": V("LGT-GRADE-002", "luma_mean"), "sat": V("LGT-GRADE-002", "saturation_mean"),
                "r_over_b": V("LGT-GRADE-002", "r_over_b"), "src": "LGT-GRADE-002"},
}
LGT_CODE = '''
PHASE_GRADE = __TABLE__


def grade_for_phase(phase, table=None):
    """Anlatı fazı -> ölçülen hedef pozlama/renk (luma 0-255, doygunluk 0-1, R/B oranı)."""
    return dict((table or PHASE_GRADE)[phase])


def luma_for_tension(tension, l_low=73.55, l_high=150.26):
    """OLASI mekanizma: sürekli gerilim (0..1) -> luma. Doğrusal form doğrulanmadı."""
    t = min(1.0, max(0.0, tension))
    return l_high - (l_high - l_low) * t
'''.replace("__TABLE__", json.dumps(phase_table, ensure_ascii=False))
mechanisms.append({
    "id": "MEC-LGT-001",
    "name": "Işık/doygunluk ↔ gerilim eğrisi (faz bazlı renk derecelendirme)",
    "inputs": ["anlatı fazı veya gerilim seviyesi", "mekân türü (iç/dış)"],
    "operation": "Pozlama ve renk sıcaklığı anlatı fazına göre seçilir: kurulum parlak-sıcak (luma ≈150), dış tehdit desatüre-soğuk (doygunluk ≈0.14–0.15, R/B<0.8), kriz tepesi karanlık iç (luma ≈74), açıklama orta (≈95), kapanış en sıcak/en doygun (R/B 2.41, doygunluk 0.51).",
    "rules": [
        "Gerilim tepe penceresinde (23.92–29.8 s) ortalama luma diğer shot'lardan belirgin düşük.",
        "Dış tehdit sahneleri desatüre ve mavi kaymalı; rahatlama dış sahnesi mavi gök (R/B 0.62) ama yüksek kontrast.",
        "Gag vurgusu (deniz tutması) kısa karanlık-soğuk düşüşle işaretlenir.",
        "Kapanış videonun en sıcak ve en doygun karesi.",
        "Karakter dolgusu bu derecelendirmeden etkilenmez (MEC-STY-001)."
    ],
    "state_change": "Global luma/doygunluk/R-B dengesi shot sınırlarında basamaklı değişir.",
    "output": "Shot başına hedef renk derecelendirme değerleri.",
    "stop_condition": "Shot sınırında yeni faz değeri; shot içinde sabit (basamak).",
    "formula": {
        "language": "python",
        "expression": "luma = l_high - (l_high - l_low) * min(1.0, max(0.0, tension))",
        "js": "(t, lo = 73.55, hi = 150.26) => hi - (hi - lo) * Math.min(1, Math.max(0, t))",
        "code": LGT_CODE.strip(),
        "entry": "grade_for_phase",
        "test_args": {"phase": "kriz_tepe"},
    },
    "parameters": [
        P("luma_setup", "LGT-EXP-002", "luma_mean"),
        P("luma_crisis", "LGT-EXP-004", "luma_mean"),
        P("luma_explanation", "LGT-EXP-006", "luma_mean"),
        P("sat_typhoon", "LGT-GRADE-001", "saturation_mean"),
        P("r_over_b_typhoon", "LGT-GRADE-001", "r_over_b"),
        P("r_over_b_close", "LGT-GRADE-002", "r_over_b"),
        P("sat_close", "LGT-GRADE-002", "saturation_mean"),
        P("tension_peak_window_s", "NAR-TENS-001", "peak_window_s"),
        P("tension_curve_qualitative", "NAR-TENS-001", "curve"),
        DP("luma_mean_in_tension_peak", round(statistics.fmean(in_peak), 2), "0-255",
           ["LGT-EXP-004", "NAR-TENS-001"], "measured", "tepe penceresiyle örtüşen shot'ların luma ortalaması"),
        DP("luma_mean_outside_peak", round(statistics.fmean(out_peak), 2), "0-255",
           ["LGT-EXP-001", "NAR-TENS-001"], "measured", "diğer shot'lar"),
        DP("sat_mean_in_tension_peak", round(statistics.fmean(sat_in), 3), "0-1", ["NAR-TENS-001"], "measured", "aynı"),
        DP("sat_mean_outside_peak", round(statistics.fmean(sat_out), 3), "0-1", ["NAR-TENS-001"], "measured", "aynı"),
    ],
    "source_components": ["LGT-EXP-001", "LGT-EXP-002", "LGT-EXP-003", "LGT-EXP-004", "LGT-EXP-005", "LGT-EXP-006",
                          "LGT-EXP-007", "LGT-EXP-008", "LGT-GRADE-001", "LGT-GRADE-002", "NAR-TENS-001",
                          "STY-CONS-001", "EVT-STATE-005"],
    "status": "possible_mechanism",
    "data_replay": {"peak_window_shot_count": len(in_peak), "other_shot_count": len(out_peak)},
    "unknowns": ["Gerilim eğrisi nitel (NAR-TENS-001 inferred_low); luma düşüşü gerilimden mi yoksa mekân değişiminden (iç/dış, gündüz/gece) mi kaynaklanıyor ayrıştırılamıyor → possible_mechanism.",
                 "Sürekli gerilim→luma doğrusal eşlemesi doğrulanmadı; yalnız faz tablosu ölçüldü."],
    "evidence": [ev("LGT-EXP-004", "kriz luma 73.55"), ev("LGT-GRADE-002", "kapanış R/B 2.41")],
})

# =================================================================== MEC-HUM-001
hum_beats = V("NAR-HUM-001", "beats")
hum_int = V("NAR-HUM-001", "intervals_s")
hum_cv = round(statistics.pstdev(hum_int) / statistics.fmean(hum_int), 3)
HUM_CODE = '''
def humor_schedule(duration_s, first_s=8.28, mean_gap_s=6.52, no_humor=((17.02, 27.9),), final_offset_s=1.6):
    """Mizah atımları: ilk atım kurulumda, ortalama aralıkla devam; kriz penceresinde atım yok
    (pencere sonuna ertelenir); son atım videonun bitişinden final_offset_s önce (sözsüz)."""
    beats, t = [], first_s
    end = duration_s - final_offset_s
    while t < end - 1e-9:
        for a, b in no_humor:
            if a < t < b:
                t = b
        if t >= end:
            break
        beats.append(round(t, 2))
        t += mean_gap_s
    beats.append(round(end, 2))
    return beats
'''
ns = run(HUM_CODE)
hs = ns["humor_schedule"](DUR)
mechanisms.append({
    "id": "MEC-HUM-001",
    "name": "Mizah ritmi (8 atım, ortalama ≈6.5 s aralık, kriz penceresinde mizah yok)",
    "inputs": ["video süresi", "kriz/gerilim pencereleri", "vekil karakter"],
    "operation": "Mizah atımları ortalama ≈6.5 s aralıkla dağıtılır; gerilim tepesi boyunca (17.02–27.9 s) mizah kesilir; atımların %62.5'i yalnız görsel ve hepsi vekil karakterin yüzüne/bedenine bağlıdır; son atım sözsüz ironik yüzdür.",
    "rules": [
        "Kriz/tayfun bölümünde mizah yok (en uzun aralık 10.88 s).",
        "Mizah daima vekil karakterin bedeninde/yüzünde (yeşil yüz, şok yüzü, parmak ucu yürüyüş).",
        "Çift atımlar: 1.28 s ve 1.54 s aralıklı ikili gag'ler (yeşil yüz→parmak ucu; deniz tutması→fatura).",
        "Son gag sözsüz ve video sonundan ≈1.6 s önce."
    ],
    "state_change": "İzleyici gerilimi kısa süreli boşalır; vekil karakter durum makinesinde komik poz.",
    "output": "Mizah atımı zaman listesi.",
    "stop_condition": "Son sözsüz ironik atım.",
    "formula": {
        "language": "python",
        "expression": "t_next = t_prev + mean_gap_s  # kriz penceresi içindeyse pencere sonuna ertelenir",
        "js": "(t, gap = 6.52) => t + gap",
        "code": HUM_CODE.strip(),
        "entry": "humor_schedule",
        "test_args": {"duration_s": 55.5},
    },
    "parameters": [
        P("beat_count", "NAR-HUM-001", "count"),
        P("mean_interval_s", "NAR-HUM-001", "mean_interval_s"),
        P("max_interval_s", "NAR-HUM-001", "max_interval_s"),
        P("intervals_s", "NAR-HUM-001", "intervals_s"),
        P("humor_free_zone", "NAR-HUM-001", "humor_free_zone"),
        P("visual_only_share", "NAR-HUM-001", "visual_only_share"),
        DP("interval_cv", hum_cv, "oran", ["NAR-HUM-001"], "measured", "std/ortalama — yüksek değişkenlik"),
        DP("first_beat_s", hum_beats[0]["t_s"], "s", ["NAR-HUM-001"], "measured", "ilk atım"),
        DP("final_offset_s", round(DUR - hum_beats[-1]["t_s"], 2), "s", ["NAR-HUM-001", "TIM-FPS-001"], "measured",
           "süre − son atım"),
    ],
    "source_components": ["NAR-HUM-001", "NAR-TENS-001", "NAR-CHAR-001", "CHR-EXPR-007", "EVT-STATE-003",
                          "EVT-STATE-012", "MOT-CYC-001"],
    "status": "possible_mechanism",
    "data_replay": {"model_beats_s": hs, "measured_beats_s": [b["t_s"] for b in hum_beats],
                    "model_count": len(hs), "measured_count": len(hum_beats)},
    "unknowns": [f"Aralık değişkenliği yüksek (CV={hum_cv}); düzenli periyot yerine 'çift atım + uzun boşluk' kalıbı da olası → periyodik zamanlayıcı possible_mechanism.",
                 "8 atım küçük örneklem; atımların cümle/kesim sınırına hizası ayrıca ölçülmedi."],
    "evidence": [ev("NAR-HUM-001", "8 atım, ortalama 6.52 s")],
})

# =================================================================== MEC-PHY-001
k_tmd = V("PHY-TMD-001", "period_ratio_real_over_video")
real_T = raw("PHY-TMD-001", "real_physics")["value"]["period_s"]
a_vid, a_real = V("PHY-TMD-001", "max_acc_video_A1m"), V("PHY-TMD-001", "max_acc_real_A1m")
k_sway = round(statistics.fmean(real_T) / V("PHY-SWAY-001", "period_s"), 2)
PHY_CODE = '''
def screen_period(T_real_s, k=2.26):
    """Stilize zaman sıkıştırma: ekran periyodu = gerçek periyot / k."""
    return T_real_s / k


def screen_accel(a_real, k=2.26):
    """Aynı genlikte ivme k^2 ile büyür (statik büyüklükler gerçek kalır)."""
    return a_real * k * k


def stylize(quantity, kind, k=2.26):
    """kind: 'static' (kütle, çap, genlik etiketi) -> değişmez; 'period' -> /k; 'accel' -> *k^2."""
    return {"static": quantity, "period": quantity / k, "accel": quantity * k * k}[kind]
'''
ns = run(PHY_CODE)
mechanisms.append({
    "id": "MEC-PHY-001",
    "name": "Stilize fizik zaman sıkıştırma (gerçek periyot / ekran periyodu ≈2.3)",
    "inputs": ["gerçek fiziksel periyot", "gerçek statik büyüklükler (kütle, çap, genlik)", "sıkıştırma katsayısı k"],
    "operation": "Statik sayısal büyüklükler gerçek değerde tutulur (660 t, 5.5 m, ≈1 m genlik), dinamik zaman sabitleri k kat kısaltılır: T_ekran = T_gerçek/k (TMD k≈2.26; deniz tutması sallantısı ≈4.9); aynı genlikte ivme k² ile büyür; sönüm ve kuvvet aktarımı gösterilmez.",
    "rules": [
        "Sayısal etiketler gerçek, periyotlar kısa.",
        "Sönüm görsel olarak sıfır (ζ≈0); enerji yutma canlandırılmaz.",
        "Faz ilişkisi sadeleştirilir: gerçek ≈90° yerine 'kule sağa, top sola' 180°.",
        "Deprem/yağmur gibi efektler prosedürel ve kısa (bkz. MEC-FXS-001)."
    ],
    "state_change": "Yok (zaman ölçeği dönüşümü).",
    "output": "Ekran periyodu/ivmesi.",
    "stop_condition": "Uygulanan her dinamik süreç için bir kez.",
    "formula": {
        "language": "python",
        "expression": "T_screen = T_real_s / k",
        "js": "(T, k = 2.26) => T / k",
        "code": PHY_CODE.strip(),
        "entry": "screen_period",
        "test_args": {"T_real_s": 6.7},
    },
    "parameters": [
        P("k_tmd", "PHY-TMD-001", "period_ratio_real_over_video"),
        P("period_screen_s", "PHY-TMD-001", "period_s"),
        P("period_real_s", "PHY-TMD-001", "real_physics", value=real_T, unit="s",
          note="reference_knowledge; videodan ölçülmedi"),
        P("max_acc_video_A1m", "PHY-TMD-001", "max_acc_video_A1m"),
        P("max_acc_real_A1m", "PHY-TMD-001", "max_acc_real_A1m"),
        P("seasick_sway_period_s", "PHY-SWAY-001", "period_s"),
        DP("k_seasick_sway", k_sway, "×", ["PHY-SWAY-001", "PHY-TMD-001"], "inferred_low",
           "ortalama gerçek kule periyodu / ekran sallantı periyodu"),
        P("antiphase_corr", "PHY-PHASE-001", "corr_tower_vs_ball_rel"),
        P("zeta", "PHY-TMD-001", "zeta"),
    ],
    "source_components": ["PHY-TMD-001", "PHY-SWAY-001", "PHY-FLEX-001", "PHY-PHASE-001", "PHY-SCALE-001",
                          "PHY-CHAIN-001", "MOT-OSC-001"],
    "status": "supported",
    "data_replay": {"note": "İvme ölçeklemesi tutarlılık kontrolü: a_real·k² vs a_video.",
                    "a_real_times_k2": round(ns["screen_accel"](a_real, k_tmd), 2), "a_video": a_vid,
                    "T_screen_from_real_mean": round(ns["screen_period"](statistics.fmean(real_T), k_tmd), 3),
                    "T_screen_measured": V("PHY-TMD-001", "period_s")},
    "unknowns": ["Gerçek periyot reference_knowledge'dan (web özeti), birincil kaynak açılamadı (PHY DNA notu).",
                 "k'nın sabit bir üretim kuralı mı yoksa ritme (müzik/kesim) uydurulmuş mu olduğu bilinmiyor; iki farklı k (2.26, ≈4.9) tek kural olmadığını gösteriyor."],
    "evidence": [ev("PHY-TMD-001", "2.95 s vs 6.7–7 s"), ev("PHY-SWAY-001", "1.40 s kamera sallantısı")],
})

# =================================================================== MEC-FXS-001
A_px, W_ref = V("PHY-SHAKE-001", "peak_px_180"), 180.0
FXS_CODE = '''
import math


def shake_offset(f, onset=408, amp=0.0233, decay_frames=11, tau_frames=None):
    """Deprem sarsıntısı: kare başına işaret değiştiren (≈fps/2 Hz) ve üstel sönen global kamera ofseti
    (kare genişliği oranı)."""
    k = f - onset
    if k < 0 or k > decay_frames:
        return 0.0
    tau = tau_frames if tau_frames else decay_frames / 3.0
    return amp * (-1) ** k * math.exp(-k / tau)
'''
mechanisms.append({
    "id": "MEC-FXS-001",
    "name": "Kelimeye kilitli kamera sarsıntısı (deprem jolt'u)",
    "inputs": ["tetik kelime zamanı ('deprem')", "genlik", "sönüm süresi"],
    "operation": "Tetik kelimeden ≈0.15 s önce global kamera ofseti başlar; her kare işaret değiştirir (≈15 Hz), tepe ≈%2.3 kare genişliği, 11 karede üstel söner.",
    "rules": ["Sarsıntı kamera katmanında, nesnelerde ayrı atalet yok.",
              "Başlangıç kelimeden önce (MEC-SYN-001 merdiveni).",
              "Sert maket kırılması sarsıntı bittikten ≈7 kare sonra (gecikmeli neden-sonuç)."],
    "state_change": "Kamera ofseti geçici; sonrasında kırılma durumu kalıcı.",
    "output": "Kare başına kamera x ofseti.",
    "stop_condition": "onset + 11 kare.",
    "formula": {
        "language": "python",
        "expression": "dx = amp * (-1) ** k * math.exp(-k / tau)",
        "js": "(k, amp = 0.0233, tau = 11 / 3) => amp * Math.pow(-1, k) * Math.exp(-k / tau)",
        "code": FXS_CODE.strip(),
        "entry": "shake_offset",
        "test_args": {"f": 410},
    },
    "parameters": [
        P("onset_frame", "PHY-SHAKE-001", "onset_frame"),
        P("peak_px_at_180w", "PHY-SHAKE-001", "peak_px_180"),
        DP("amp_frame_width", round(A_px / W_ref, 4), "kare gen.", ["PHY-SHAKE-001"], "measured", "4.19/180"),
        P("decay_frames", "PHY-SHAKE-001", "decay_frames"),
        P("freq_hz", "PHY-SHAKE-001", "freq_hz"),
        P("lead_vs_word_s", "EDT-FX-001", "lead_vs_word_deprem"),
        P("fracture_frame", "PHY-FRAC-001", "fracture_frame"),
        DP("tau_frames", round(11 / 3, 2), "kare", ["PHY-SHAKE-001"], "hypothesis",
           "decay_frames/3 varsayımı (≈%5 kalan) — DNA'da zaman sabiti yok"),
    ],
    "source_components": ["PHY-SHAKE-001", "EDT-FX-001", "PHY-FRAC-001", "EVT-SYNC-003", "EVT-TRIG-002", "PRC-SM-002"],
    "status": "supported",
    "unknowns": ["Sönüm zarfının biçimi (üstel/doğrusal) ölçülmedi; tau varsayımdır."],
    "evidence": [ev("PHY-SHAKE-001", "k408, 4.19 px@180, 11 kare"), ev("EDT-FX-001", "kelimeden 0.15 s önce")],
})

# =================================================================== MEC-OSC-002
peaks = V("MOT-OSC-002", "peaks")
OSC2_CODE = '''
import math


def growing_sway(f, f0=440, theta0=10.285, growth=0.009, P=47.5, phi=0.0):
    """Esnek maket: büyüyen genlikli sinüs eğilme (°), pivot tabanda."""
    k = f - f0
    return theta0 * math.exp(growth * k) * math.sin(2 * math.pi * k / P + phi)
'''
ns = run(OSC2_CODE)
mechanisms.append({
    "id": "MEC-OSC-002",
    "name": "Büyüyen genlikli salınım (esnek maket 'gemi gibi sallanır')",
    "inputs": ["başlangıç genliği", "büyüme oranı", "periyot", "pivot"],
    "operation": "Taban pivotlu maket θ(f)=θ0·e^{λ(f−f0)}·sin(2π(f−f0)/P) ile sallanır; ikinci tepede (k474) vekil karakterin yüzü yeşile döner (bedensel sonuç).",
    "rules": ["Pivot taban; taban x sabit (±0.02).", "Büyüme doyumsuz, ≈1.5 döngü gösterilir.",
              "Görsel sonuç (yeşil yüz) kelime 'gemi' ile eşzamanlı (+0.06 s)."],
    "state_change": "Maket eğilmesi büyür; karakter yüz dolgusu beyaz→yeşil.",
    "output": "Kare başına maket eğilme açısı.",
    "stop_condition": "Shot sonu (kesim).",
    "formula": {
        "language": "python",
        "expression": "theta = theta0 * math.exp(growth * (f - f0)) * math.sin(2 * math.pi * (f - f0) / P + phi)",
        "js": "(f, f0 = 440, th = 10.285, g = 0.009, P = 47.5) => th * Math.exp(g * (f - f0)) * Math.sin(2 * Math.PI * (f - f0) / P)",
        "code": OSC2_CODE.strip(),
        "entry": "growing_sway",
        "test_args": {"f": 452},
    },
    "parameters": [
        P("period_frames", "MOT-OSC-002", "period"),
        P("amplitude_start_deg", "MOT-OSC-002", "amplitude_start"),
        P("growth_per_frame", "MOT-OSC-002", "growth_rate"),
        P("peaks", "MOT-OSC-002", "peaks"),
        P("pivot", "MOT-OSC-002", "pivot"),
        P("face_green_hex", "CHR-EXPR-007", "face_fill"),
    ],
    "source_components": ["MOT-OSC-002", "PHY-FLEX-001", "EVT-SYNC-005", "EVT-TRIG-003", "CHR-EXPR-007", "PRC-SM-002"],
    "status": "supported",
    "data_replay": {"measured_peaks": peaks,
                    "model_abs_at_peak_frames": [round(abs(ns["growing_sway"](p[0], 440, 10.285, 0.009, 47.5,
                                                                              math.pi / 2 - 2 * math.pi * (450 - 440) / 47.5)), 2)
                                                 for p in peaks],
                    "note": "phi, ilk tepe k450'ye hizalandı; üçüncü tepe (15.7°) ikinciden küçük → büyüme tekdüze değil."},
    "unknowns": ["Üçüncü tepe ikinciden küçük (15.7° < 16.7°): saf üstel büyüme modeli tam uymuyor; anahtar kare animasyonu olası."],
    "evidence": [ev("MOT-OSC-002", "P=47.5 kare, λ=0.009")],
})

# =================================================================== reusable_modules
MEC = {m["id"]: m for m in mechanisms}


def schema_from(mids, names=None):
    out = {}
    for mid in mids:
        for p in MEC[mid]["parameters"]:
            if names and p["name"] not in names:
                continue
            v = p["value"]
            typ = ("number" if isinstance(v, (int, float)) and not isinstance(v, bool) else
                   "boolean" if isinstance(v, bool) else "array" if isinstance(v, list) else
                   "object" if isinstance(v, dict) else "string")
            out[f"{mid}.{p['name']}"] = {"type": typ, "default": v, "unit": p.get("unit"),
                                         "range": p.get("range"), "source": p["source_component"],
                                         "confidence": p["confidence"]}
    return out


reusable_modules = [
    {"id": "RM-01", "name": "VoiceLockedEditor", "mechanisms": ["MEC-EDT-001", "MEC-SYN-001"],
     "inputs": ["cümle zaman damgaları", "görsel fikir etiketleri", "insert cümle indeksleri"],
     "outputs": ["kesim kare listesi", "shot süreleri", "olay → kare eşlemesi"],
     "parameter_schema": schema_from(["MEC-EDT-001", "MEC-SYN-001"],
                                     {"offset_from_sentence_end_s", "lead_before_next_sentence_s", "mid_sentence_split_ratio",
                                      "shot_min_s", "shot_max_s", "visual_offset_median_s", "cut_to_speech_lag_s"})},
    {"id": "RM-02", "name": "WordCaptionEngine", "mechanisms": ["MEC-CAP-001"],
     "inputs": ["kelime zaman damgaları", "W×H"], "outputs": ["kare başına kelime/ölçek/konum"],
     "parameter_schema": schema_from(["MEC-CAP-001"])},
    {"id": "RM-03", "name": "ConstantDollyCamera", "mechanisms": ["MEC-CAM-001", "MEC-FXS-001"],
     "inputs": ["shot süresi", "shot rolü", "sarsıntı tetikleri"], "outputs": ["kare başına kamera ölçeği ve ofseti"],
     "parameter_schema": schema_from(["MEC-CAM-001", "MEC-FXS-001"])},
    {"id": "RM-04", "name": "HybridToonCompositor", "mechanisms": ["MEC-STY-001", "MEC-LGT-001"],
     "inputs": ["3D ortam render'ı", "karakter kartları", "altyazı", "faz etiketi"], "outputs": ["kompozit kare"],
     "parameter_schema": schema_from(["MEC-STY-001", "MEC-LGT-001"])},
    {"id": "RM-05", "name": "OscillatorWithReadout", "mechanisms": ["MEC-OSC-001", "MEC-OSC-002", "MEC-PHY-001"],
     "inputs": ["gerçek periyot", "k", "genlik", "faz referansı", "okuma aralığı (v0→v1)"],
     "outputs": ["nesne konumu/açısı", "bağlı sayaç değeri/rengi"],
     "parameter_schema": schema_from(["MEC-OSC-001", "MEC-OSC-002", "MEC-PHY-001"])},
    {"id": "RM-06", "name": "ImpulseCounterReaction", "mechanisms": ["MEC-REA-001"],
     "inputs": ["itme karesi", "tepe açı", "gecikme", "kazanç"], "outputs": ["tahta açısı", "karakter eğimi"],
     "parameter_schema": schema_from(["MEC-REA-001"])},
    {"id": "RM-07", "name": "TimeLapseVariantBundle", "mechanisms": ["MEC-TLP-001"],
     "inputs": ["yıl aralığı", "shot kare aralığı", "karakter varyant renkleri"],
     "outputs": ["tabela ofseti", "saç rengi", "yürüyüş fazı", "kalıcı varyant durumu"],
     "parameter_schema": schema_from(["MEC-TLP-001"])},
    {"id": "RM-08", "name": "DiegeticInfoProp", "mechanisms": ["MEC-PRP-001"],
     "inputs": ["olgu metni ve türü", "karakter bbox"], "outputs": ["prop türü", "prop bbox"],
     "parameter_schema": schema_from(["MEC-PRP-001"])},
    {"id": "RM-09", "name": "RingNarrativePlanner", "mechanisms": ["MEC-NAR-001", "MEC-HUM-001"],
     "inputs": ["plant replikleri", "rol eşlemesi", "kriz pencereleri", "süre"],
     "outputs": ["payoff zamanları/konuşanlar", "sözsüz dönüş karesi", "mizah atımı listesi"],
     "parameter_schema": schema_from(["MEC-NAR-001", "MEC-HUM-001"])},
]

# =================================================================== parameter_matrices
cam_rows = {}
for i in range(1, 27):
    cid = f"CAM-SHOT-{i:03d}"
    pr = D[cid]["parameters"]
    sc = pr.get("shot_scale", {}).get("value")
    rate = pr.get("scale_rate", {}).get("value")
    conf = pr.get("scale_rate", {}).get("confidence")
    mv = pr.get("move_type", {}).get("value")
    row = cam_rows.setdefault(sc, {"shots": [], "move_types": [], "rates_measured": [], "rates_all": []})
    row["shots"].append(cid)
    row["move_types"].append(mv)
    if rate is not None:
        row["rates_all"].append(rate)
        if conf == "measured":
            row["rates_measured"].append(rate)
for sc, row in cam_rows.items():
    row["median_rate_measured"] = round(statistics.median(row["rates_measured"]), 2) if row["rates_measured"] else None
    row["median_rate_all"] = round(statistics.median(row["rates_all"]), 2) if row["rates_all"] else None
    row["emphasis_multiplier_vs_base"] = (round(max(row["rates_all"]) / base_rate, 2) if row["rates_all"] else None)

beats = NAR_SUMMARY["beats"]
beat_rows = [{"beat": b["id"], "name": b["beat"], "start_s": b["start_s"], "end_s": b["end_s"],
              "duration_s": round(b["end_s"] - b["start_s"], 2), "share_pct": round(b["end_pct"] - b["start_pct"], 2)}
             for b in beats]
acts = NAR_SUMMARY["narrative_os"]["acts"]

easing_rows = [
    {"motion": "altyazı pop", "bezier": V("MOT-POP-001", "easing"), "source": "MOT-POP-001"},
    {"motion": "sayaç sayımı", "bezier": V("MOT-CNT-001", "easing"), "source": "MOT-CNT-001"},
    {"motion": "top yarım salınım", "bezier": V("MOT-OSC-001", "half_swing_easing"), "source": "MOT-OSC-001"},
    {"motion": "maket bükülmesi", "bezier": V("MOT-BEND-001", "easing"), "source": "MOT-BEND-001"},
    {"motion": "tahtaya çıkış", "bezier": V("MOT-STEP-001", "easing"), "source": "MOT-STEP-001"},
    {"motion": "tahta yükselişi", "bezier": V("MOT-BAL-001", "rise_easing"), "source": "MOT-BAL-001"},
    {"motion": "tahta sönümü", "bezier": V("MOT-BAL-001", "fall_easing"), "source": "MOT-BAL-001"},
    {"motion": "karşı eğilme", "bezier": V("MOT-LEAN-001", "easing"), "source": "MOT-LEAN-001"},
    {"motion": "kamera dolly", "bezier": "linear", "source": "CAM-RULE-001"},
    {"motion": "yıl tabelası", "bezier": "linear", "source": "MOT-TRAJ-001"},
]

sync_rows = [
    {"event": "kesim (sonraki cümleye göre)", "offset_s": -V("EDT-CUTSYNC-001", "lead_before_next_sentence"), "source": "EDT-CUTSYNC-001"},
    {"event": "kamera sarsıntısı", "offset_s": -V("EDT-FX-001", "lead_vs_word_deprem"), "source": "EDT-FX-001"},
    {"event": "görsel eylem/ifade (medyan)", "offset_s": med_off, "source": "EVT-SYNC-001..010"},
    {"event": "altyazı kartı", "offset_s": round(V("EDT-CAPTIME-001", "change_vs_word_start") / FPS, 3), "source": "EDT-CAPTIME-001"},
    {"event": "kesim → konuşma onset", "offset_s": V("TIM-SYNC-001", "median_lag"), "source": "TIM-SYNC-001"},
    {"event": "son replik → sözsüz korku yüzü", "offset_s": V("EVT-TRIG-009", "delta_s"), "source": "EVT-TRIG-009"},
]

osc_rows = [
    {"process": "TMD küre", "screen_period_s": V("PHY-TMD-001", "period_s"), "real_period_s": real_T,
     "k": k_tmd, "damping": V("PHY-TMD-001", "zeta"), "source": "PHY-TMD-001"},
    {"process": "deniz tutması kamera sallantısı", "screen_period_s": V("PHY-SWAY-001", "period_s"),
     "real_period_s": real_T, "k": k_sway, "damping": None, "source": "PHY-SWAY-001"},
    {"process": "esnek maket", "screen_period_s": V("PHY-FLEX-001", "period_s"), "real_period_s": None,
     "k": None, "damping": f"negatif (büyüme {V('PHY-FLEX-001', 'growth_per_frame')}/kare)", "source": "PHY-FLEX-001"},
]

parameter_matrices = [
    {"id": "PM-01", "name": "shot tipi × kamera hızı", "rows": "shot_scale (CAM-SHOT-*.shot_scale)",
     "columns": ["shots", "move_types", "median_rate_measured (%/s ln)", "median_rate_all", "emphasis_multiplier_vs_base"],
     "base_rate": base_rate, "data": cam_rows,
     "note": "Yalnız 'measured' hızlar medyan_measured'a girer; inferred_low hızlar (hook/reveal) median_all'da."},
    {"id": "PM-02", "name": "beat × süre payı", "rows": "NAR-BEAT-001..018", "columns": ["start_s", "end_s", "duration_s", "share_pct"],
     "data": beat_rows, "total_share_pct": round(sum(r["share_pct"] for r in beat_rows), 2)},
    {"id": "PM-03", "name": "perde × süre payı", "rows": "narrative_os.acts", "columns": ["start_pct", "end_pct", "share_pct"],
     "data": acts},
    {"id": "PM-04", "name": "anlatı fazı × renk derecelendirme", "rows": "faz", "columns": ["luma", "sat", "r_over_b"],
     "data": phase_table},
    {"id": "PM-05", "name": "olay türü × kelimeye göre zaman ofseti (senkron merdiveni)", "columns": ["offset_s"],
     "data": sync_rows},
    {"id": "PM-06", "name": "hareket türü × easing", "columns": ["bezier"], "data": easing_rows},
    {"id": "PM-07", "name": "salınım süreci × periyot (gerçek/ekran)", "columns": ["screen_period_s", "real_period_s", "k", "damping"],
     "data": osc_rows},
]

# =================================================================== üst düzey sınıflandırmalar
algorithms = [
    {"name": "Ses-öncelikli zaman çizelgesi (audio-first timeline)", "mechanisms": ["MEC-EDT-001", "MEC-CAP-001", "MEC-SYN-001"],
     "based_on": ["AUD-NARR-001", "PRC-DAG-001"], "note": "AUD-NARR-001 değişirse bileşenlerin %64.5'i etkilenir (dependency_graph impact_examples)."},
    {"name": "Global-zaman sürücülü prosedürel hareket (faz-sürekli)", "mechanisms": ["MEC-OSC-001", "MEC-REA-001"],
     "based_on": ["PRC-RULE-001", "MOT-TRANS-001"]},
    {"name": "Türetilmiş okuma (sayaç = f(nesne durumu))", "mechanisms": ["MEC-OSC-001"], "based_on": ["PHY-CNT-001"]},
    {"name": "Gecikmeli negatif geri besleme izleyicisi", "mechanisms": ["MEC-REA-001"], "based_on": ["PHY-BAL-001"]},
]
paradigms = [
    {"name": "Stil ↔ içerik ayrımı: sabit toon karakter, faz bazlı ortam derecelendirmesi", "mechanisms": ["MEC-STY-001", "MEC-LGT-001"]},
    {"name": "Gerçek sayılar + sıkıştırılmış zaman (stilize fizik)", "mechanisms": ["MEC-PHY-001", "MEC-PRP-001"]},
    {"name": "Kamera/karakter katman bağımsızlığı", "mechanisms": ["MEC-CAM-001", "MEC-REA-001"], "based_on": ["MOT-SEP-001"]},
]
design_patterns = [
    {"name": "Plant → payoff (ekim/hasat) + rol kaydırma", "mechanisms": ["MEC-NAR-001"]},
    {"name": "Paralel demet (bundle): tek shot'ta 3 eşzamanlı alt süreç", "mechanisms": ["MEC-TLP-001"]},
    {"name": "Öncü senkron merdiveni (anticipatory ladder)", "mechanisms": ["MEC-SYN-001", "MEC-EDT-001", "MEC-CAP-001", "MEC-FXS-001"]},
    {"name": "Diegetik bilgi (HUD yerine sahne nesnesi)", "mechanisms": ["MEC-PRP-001"]},
    {"name": "Vekil karakter bedeninde mizah ve açıklama", "mechanisms": ["MEC-HUM-001", "MEC-REA-001"], "based_on": ["NAR-CHAR-001", "NAR-EXPL-001"]},
]
optimization_techniques = [
    {"name": "Tek parametrik karakter şablonu + swap tabanlı yüz (rig maliyeti düşük)", "based_on": ["CHR-TMPL-001", "CHR-RIG-001"]},
    {"name": "Generic lip-flap (fonem senkronu yok, ~10/s)", "based_on": ["MOT-LIP-001"]},
    {"name": "Kamera yalnız sabit doğrusal dolly (anahtar kare yok)", "based_on": ["CAM-RULE-001"]},
    {"name": "Ana mekân yeniden kullanımı (2 varyant, %85 süre)", "based_on": ["EDT-LOC-001", "ENV-LOC-002"]},
    {"name": "Sadece sert kesim (geçiş efekti yok)", "based_on": ["EDT-CUT-001"]},
]

statuses = {}
for m in mechanisms:
    statuses[m["status"]] = statuses.get(m["status"], 0) + 1
all_unknowns = [{"mechanism": m["id"], "unknown": u} for m in mechanisms for u in m.get("unknowns", [])]
impact = GRAPH["summary"]["impact_examples"][0]

library = {
    "agent": "MECHANISM",
    "version": 1,
    "status": "complete",
    "source_video": json.load(open(os.path.join(ROOT, "dna", "timing_dna.json"), encoding="utf-8")).get("source_video"),
    "generator": "analysis/scripts/mec/gen_mechanisms.py",
    "inputs": ["dna/*.json", "intelligence/dependency_graph.json", "analysis/transcript.json"],
    "status_legend": {"verified": "yeniden üretimle doğrulandı (henüz yok)", "supported": "DNA kanıtıyla destekli",
                      "possible_mechanism": "görüntüden kesin çıkarılamaz"},
    "summary": {
        "mechanism_count": len(mechanisms),
        "status_counts": statuses,
        "reusable_module_count": len(reusable_modules),
        "parameter_matrix_count": len(parameter_matrices),
        "unknown_count": len(all_unknowns),
        "master_clock": {"component": impact["component"], "affected_ratio": impact["affected_ratio"],
                         "note": "Seslendirme ana zaman çizelgesidir; kurgu, altyazı, senkron ve prop zamanlaması ona bağlı."},
        "key_finding": "Video ses-öncelikli bir üretim sistemi: kesimler cümle sonuna (23/24), altyazı kelimeye (−2 kare), görsel olaylar kelimeye (medyan −0.13 s) kilitli; arka plan fiziği (küre sinüsü, tahta tepkisi) global zamanla faz-sürekli; statik sayılar gerçek, dinamik zaman ≈2.3× sıkıştırılmış.",
    },
    "mechanisms": mechanisms,
    "reusable_modules": reusable_modules,
    "parameter_matrices": parameter_matrices,
    "algorithms": algorithms,
    "paradigms": paradigms,
    "design_patterns": design_patterns,
    "optimization_techniques": optimization_techniques,
    "unknowns": all_unknowns,
}

# Doğrulama: tüm kaynak bileşenler DNA'da var mı?
missing = sorted({s for m in mechanisms for s in m["source_components"] if s not in D})
param_missing = sorted({p["source_component"] for m in mechanisms for p in m["parameters"]
                        if isinstance(p["source_component"], str) and p["source_component"] not in D})
assert not missing, f"bilinmeyen kaynak bileşen: {missing}"
assert not param_missing, f"bilinmeyen parametre kaynağı: {param_missing}"
assert all(m["status"] != "verified" for m in mechanisms)

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(library, fh, ensure_ascii=False, indent=2)
print(f"yazıldı: {os.path.relpath(OUT, ROOT)} — {len(mechanisms)} mekanizma, {statuses}, "
      f"{len(reusable_modules)} modül, {len(parameter_matrices)} matris, {len(all_unknowns)} bilinmeyen")
