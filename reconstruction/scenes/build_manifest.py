#!/usr/bin/env python3
"""params.json + render_log.json + available_tools.json -> reconstruction/reconstruction_manifest.json"""
import json, os, subprocess

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
J = lambda p: json.load(open(os.path.join(ROOT, p), encoding="utf-8"))
P = J("reconstruction/scenes/params.json")
LOG = J("reconstruction/scenes/render_log.json")
TOOLS = J("reconstruction/available_tools.json")
old = J("reconstruction/reconstruction_manifest.json")
metrics = J("validation/metrics.json") if os.path.exists(os.path.join(ROOT, "validation/metrics.json")) else None


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-show_entries",
                        "stream=codec_type,codec_name,width,height,r_frame_rate,nb_read_frames,duration", "-of", "json",
                        os.path.join(ROOT, path)], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)["streams"]


avail = {}
for grp in ("binaries", "python_modules"):
    avail.update({k: v for k, v in TOOLS.get(grp, {}).items() if isinstance(v, dict) and v.get("available")})
used = ["python3", "numpy", "PIL", "ffmpeg", "ffprobe"]
tools_used = [{"name": n, "available": True, "role": r} for n, r in
              [("python3", "params/renderer/manifest betikleri"), ("numpy", "gradyan, küre sprite, derecelendirme istatistiği"),
               ("PIL", "kare çizimi (Pillow), metin, kompozit"), ("ffmpeg", "rawvideo stdin -> H.264, referans ses mux"),
               ("ffprobe", "çıktı doğrulama"), ("jsonschema", "REC bileşen şema kontrolü")] if n in avail]
assert all(n in avail for n in used), "kullanılan araç mevcut değil"

SHOT_MECS = {
    "SHOT-007": ["MEC-FXS-001", "MEC-PHY-001"], "SHOT-009": ["MEC-OSC-002"], "SHOT-010": ["MEC-TLP-001", "MEC-PRP-001"],
    "SHOT-013": ["MEC-OSC-001", "MEC-PHY-001", "MEC-PRP-001"], "SHOT-014": ["MEC-OSC-001", "MEC-PHY-001"],
    "SHOT-015": ["MEC-OSC-001", "MEC-PHY-001"], "SHOT-017": ["MEC-REA-001"], "SHOT-018": ["MEC-REA-001"],
    "SHOT-019": ["MEC-PRP-001"], "SHOT-021": ["MEC-PRP-001"], "SHOT-022": ["MEC-NAR-001"], "SHOT-023": ["MEC-PRP-001"],
    "SHOT-024": ["MEC-PRP-001"], "SHOT-025": ["MEC-NAR-001"], "SHOT-026": ["MEC-PRP-001", "MEC-NAR-001"],
}
SHOT_PROPS = {"SHOT-003": ["ENV-PROP-004"], "SHOT-004": ["ENV-PROP-006"], "SHOT-007": ["ENV-PROP-007", "ENV-SET-001"],
              "SHOT-008": ["ENV-PROP-007"], "SHOT-009": ["ENV-PROP-007", "ENV-PROP-008"], "SHOT-010": ["ENV-PROP-009", "CHR-VAR-001"],
              "SHOT-006": ["ENV-PROP-019"], "SHOT-012": ["ENV-PROP-020"], "SHOT-013": ["ENV-PROP-010"], "SHOT-014": ["ENV-PROP-011"],
              "SHOT-016": ["ENV-PROP-021"], "SHOT-017": ["ENV-PROP-012"], "SHOT-018": ["ENV-PROP-012"],
              "SHOT-019": ["ENV-PROP-013", "ENV-SET-002"], "SHOT-021": ["ENV-PROP-013", "ENV-SET-002"], "SHOT-023": ["ENV-PROP-015"],
              "SHOT-024": ["ENV-PROP-016"], "SHOT-025": ["ENV-PROP-016"], "SHOT-026": ["ENV-PROP-016"]}
CAST_SRC = {"patron": "CHR-CAST-001", "muhendis": "CHR-CAST-002", "isci": "CHR-CAST-003"}

scenes, comps = [], []
for s in P["shots"]:
    src = s["source_shots"]
    mecs = ["MEC-EDT-001", "MEC-CAM-001", "MEC-CAP-001", "MEC-STY-001", "MEC-LGT-001", "MEC-SYN-001"]
    for x in src:
        mecs += [m for m in SHOT_MECS.get(x, []) if m not in mecs]
    cast_ids = sorted({CAST_SRC.get(c, "CHR-CAST-004") for c in s["cast"]})
    dna_ids = s["camera"]["source"] + [s["location"], "ENV-MAP-001", "CHR-TMPL-001", "CAM-RULE-001"] + cast_ids
    for x in src:
        dna_ids += [p for p in SHOT_PROPS.get(x, []) if p not in dna_ids]
    sphere = s["proxy_kind"] in ("interior_observatory", "interior_ticket_booth", "exterior_rooftop_site") and src[0] not in ("SHOT-003", "SHOT-025")
    if sphere:
        dna_ids.append("ENV-PROP-001")
    flags = [a["name"] for a in P["assumed_values"] if a["name"].startswith(s["id"])]
    scenes.append({
        "id": s["id"], "source_shots": src, "start_frame": s["start_frame"], "end_frame": s["end_frame"],
        "start_s": s["start_s"], "end_s": s["end_s"], "timing_source": s["timing_source"],
        "proxy_kind": s["proxy_kind"], "location": s["location"], "sub_set": s["sub_set"],
        "cast": s["cast"], "components_used": dna_ids, "mechanisms_used": mecs,
        "camera": {"dolly_rate_pct_per_s": s["camera"]["dolly_rate_pct_per_s"], "confidence": s["camera"]["dolly_rate_confidence"],
                   "max_scale": s["camera"]["max_scale"]},
        "grade_target_mean_rgb": s["grade"]["target_mean_rgb"], "assumption_flags": flags,
        "tool": "python3+PIL+numpy -> ffmpeg", "script": "reconstruction/scenes/render.py", "output": "output/render.mp4",
    })
    low = s["camera"]["dolly_rate_confidence"] in ("inferred_low", "hypothesis") or bool(flags)
    comps.append({
        "id": f"REC-SHOT-{int(s['id'][-3:]):03d}", "type": "proxy_scene",
        "function": f"{'+'.join(src)} için 2.5D proxy sahne ({s['proxy_kind']}): mekanizma düzeyinde kurgu/kamera/altyazı/hareket/renk yeniden üretimi",
        "initial_state": {"frame": s["start_frame"], "camera_scale": 1.0},
        "final_state": {"frame": s["end_frame"]},
        "parameters": {
            "dolly_rate_pct_per_s": {"value": s["camera"]["dolly_rate_pct_per_s"], "unit": "%/s ln-ölçek", "curve": "linear",
                                     "confidence": s["camera"]["dolly_rate_confidence"] if s["camera"]["dolly_rate_confidence"] in
                                     ("measured", "observed", "inferred_high", "inferred_low", "hypothesis") else "inferred_low"},
            "grade_target_mean_rgb": {"value": s["grade"]["target_mean_rgb"], "confidence": "measured"},
            "cast": {"value": s["cast"], "confidence": "inferred_low"},
            "proxy_kind": {"value": s["proxy_kind"], "confidence": "inferred_low" if "proxy_kind_reason" in s else "observed"},
        },
        "trigger": "kesim (MEC-EDT-001, referans kesim karesi)",
        "dependencies": dna_ids + mecs,
        "constraints": ["3D geometri yok: Pillow 2D proxy", "karakter ışıksız düz dolgu, gölgesiz (MEC-STY-001)",
                        "altyazı kamera dışında en üst katman"],
        "time_range": {"start_frame": s["start_frame"], "end_frame": s["end_frame"], "start_s": s["start_s"], "end_s": s["end_s"]},
        "evidence": [{"source": "shot", "ref": "analysis/shots.json", "note": "+SHOTFIX-001"},
                     {"source": "component", "ref": s["camera"]["source"][0]},
                     {"source": "tool", "ref": "analysis/lighting_measurements.json", "note": "hedef ortalama RGB"}],
        "confidence": "inferred_low" if low else "inferred_high",
    })

not_reproduced = [
    {"item": "3D sahne geometrisi (kafes, halat, piston, gözlem katı, şehir)", "reason": "Blender/bpy/3D motor yok (available_tools); 2D proxy şekillerle temsil edildi"},
    {"item": "PBR-benzeri materyaller, cast shadow, AO, atmosfer perspektifi (MEC-STY-001 env_3d)", "reason": "ışık/gölge simülasyonu aracı yok; yalnız shot başına ortalama renk derecelendirmesi"},
    {"item": "Gerçek karakter çizimleri (ifade swap'ları CHR-EXPR-001..009, kostüm detayları, el pozları)", "reason": "çizim varlığı yok; CHR-TMPL-001 şablonundan geometrik proxy (sabit nötr yüz, kol pozları basit)"},
    {"item": "Karakter rig/eylem animasyonu (jestler, MOT-BEND-001 maket bükülmesi, MOT-STEP-001 tahtaya çıkış, MOT-PUSH-001 itme kolu)", "reason": "rig yok; yalnız ölçülmüş sayısal eğrisi olan hareketler (tahta/eğilme, salınım, yürüyüş fazı, maket sallanması) uygulandı"},
    {"item": "Dudak hareketi (MOT-LIP-001)", "reason": "fonem senkronu yok, generic flap bile uygulanmadı"},
    {"item": "Seslendirme ve müzik/SFX", "reason": "TTS/müzik aracı yok (sox yok); output/render.mp4'teki ses REFERANSTAN kopyalandı, yeniden üretilmedi"},
    {"item": "Şimşek, bulut/sis hacmi, yaprak parçacıkları, su yansımaları", "reason": "parçacık/hacim aracı yok; yağmur yalnız deterministik çizgilerle"},
    {"item": "Rakamların yazıyla bölünmüş altyazı kartları (ör. 'iki bin dört')", "reason": "alt-kelime zaman damgası yok; rakam tek kart"},
    {"item": "Altyazının koyu gölgesi (EDT-CAP-001 'kontur + koyu gölge')", "reason": "gölge ofseti ölçülmedi"},
    {"item": "Kamera tilt/pan (CAM-TILT-001/002, CAM-PAN-001) ve SHOT-001/024 vurgu dolly'sinin tam eğrisi", "reason": "yalnız merkezî ölçek uygulandı; vurgu shot'larında ölçek ölçülen maksimumda kenetli"},
    {"item": "Mizah ritmi (MEC-HUM-001) ve gerilim eğrisi sürekli modeli", "reason": "possible_mechanism; görsel atımlar yalnız yeşil yüz/turist durumu olarak temsil edildi"},
]
unknowns = [
    {"param": "küre shot başına konum/çap", "how_to_resolve": "shot başına küre bbox ölçümü (segmentasyon) ENVIRONMENT agent'a"},
    {"param": "grup karakterlerinin tek tek x/ölçek değerleri", "how_to_resolve": "CAM/CHARACTER agent kare bazlı bbox ölçümü"},
    {"param": "yıl çiplerinin başlangıç x yerleşimi", "how_to_resolve": "SHOT-010 karelerinde çip takibi"},
    {"param": "kol uzunluğu (CHR-CAST-001.arm_length=null)", "how_to_resolve": "kol açık pozlu karelerde ölçüm"},
]
scope = {
    "sahne_geometrisi": "proxy (2D gradyan + perspektif zemin + silüet)", "karakter_yapilandirma": "proxy (CHR-TMPL-001 oranları, CHR-CAST renkleri)",
    "materyaller": "not_reproduced (düz renk; ortam shot ortalama rengine derecelendirildi)", "rig": "not_reproduced (yalnız gövde eğimi/bacak fazı)",
    "zaman_cizelgesi": "reproduced (referans kesimleri; türetilmiş kesimler kaydedildi)", "fiziksel_etkilesimler": "reproduced (MEC-OSC-001/002, MEC-REA-001, MEC-FXS-001 formülleri)",
    "kamera": "reproduced (MEC-CAM-001 doğrusal dolly, MEC-FXS-001 sarsıntı); tilt/pan yok", "isiklandirma": "partial (MEC-LGT-001 basamak derecelendirme; ışık/gölge yok)",
    "ses_senkronu": "reference_audio_muxed (dahili karşılaştırma); altyazı MEC-CAP-001 ile kelime zamanına kilitli", "kurgu_sirasi": "reproduced (25 shot, sert kesim)",
}

manifest = {
    "agent": "RECONSTRUCTION", "version": int(old.get("version", 0)) + 1, "status": "complete",
    "source_video": "input/reference.mp4",
    "goal": "Mekanizma düzeyinde yeniden üretim (zaman çizelgesi, kurgu, kamera, altyazı, hareket, renk). Referansın 3D render ortamı birebir üretilmedi ve bu iddia edilmez.",
    "tools_used": tools_used,
    "tools_unavailable_relevant": [n for n in ("blender", "bpy", "manim", "sox", "cv2", "chromium") if n not in avail],
    "pipeline": ["reconstruction/scenes/build_params.py -> reconstruction/scenes/params.json",
                 "reconstruction/scenes/render.py -> ffmpeg rawvideo stdin -> output/render_silent.mp4",
                 "ffmpeg mux (referans ses kopyası) -> output/render.mp4",
                 "reconstruction/scenes/build_manifest.py -> bu dosya"],
    "params": "reconstruction/scenes/params.json",
    "mechanism_code_execution": "render.py MEC-CAM-001, MEC-OSC-001, MEC-REA-001, MEC-TLP-001, MEC-FXS-001, MEC-OSC-002, MEC-CAP-001 formula.code alanlarını intelligence/mechanism_library.json'dan doğrudan exec eder; build_params.py MEC-EDT-001 ve MEC-CAP-001'i.",
    "editing": {k: P["editing"][k] for k in ("used_for_render", "used_for_render_reason", "derived_vs_reference", "reference_cuts", "derived_cuts")},
    "audio": {"reproduced": False, "source": "input/reference.mp4 ses izi (aac, stream copy)", "purpose": "yalnız dahili ses-görüntü senkron karşılaştırması",
              "note": "Seslendirme/müzik yeniden üretilmedi; TTS/müzik aracı yok. Sessiz kopya: output/render_silent.mp4"},
    "scenes": scenes,
    "components": comps,
    "assumed_values": P["assumed_values"],
    "interpretation_tables": P["interpretation_tables"],
    "not_reproduced": not_reproduced,
    "unknowns": unknowns,
    "scope_coverage": scope,
    "output": {"video": "output/render.mp4", "video_silent": "output/render_silent.mp4",
               "ffprobe_render": probe("output/render.mp4"), "ffprobe_render_silent": probe("output/render_silent.mp4"),
               "matches_reference": {"width": 720, "height": 1280, "fps": 30, "frames": 1665}},
    "render_time_s": LOG["render_seconds"], "render_log": LOG,
    "self_check": None if metrics is None else {
        "tool": "tools/compare.py", "file": "validation/metrics.json", "note": "ölçüm; yorum/puanlama validation agent'ta",
        "ssim_ffmpeg_all": metrics.get("ssim_ffmpeg_all"), "psnr_ffmpeg_avg_db": metrics.get("psnr_ffmpeg_avg_db"),
        "ssim_gray_mean": metrics.get("ssim_gray_mean"), "cuts_matched": f"{metrics['cuts']['matched']}/{metrics['cuts']['total_ref']}",
        "motion_energy_correlation": metrics.get("motion_energy_correlation"), "palette_distance_rgb": metrics.get("palette_distance_rgb")},
}
v = manifest["output"]["ffprobe_render"][0]
assert (v["width"], v["height"], v["r_frame_rate"], int(v["nb_read_frames"])) == (720, 1280, "30/1", 1665)
json.dump(manifest, open(os.path.join(ROOT, "reconstruction/reconstruction_manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# atomik bileşen şema kontrolü
from jsonschema import Draft202012Validator
sch = J("schemas/atomic_component.schema.json")
errs = [(c["id"], e.message) for c in comps for e in Draft202012Validator(sch).iter_errors(c)]
print("manifest yazıldı | sahne:", len(scenes), "| varsayım:", len(P["assumed_values"]), "| REC şema hatası:", len(errs))
for e in errs[:10]:
    print("  ", e)
