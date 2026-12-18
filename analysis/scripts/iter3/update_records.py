#!/usr/bin/env python3
"""İterasyon 3 kayıt güncelleyici (Three.js 2.5D renderer).
Girdi (yalnız ölçüm/araç çıktıları, O-7): validation/metrics.json (tools/compare.py), validation/metrics_iter2.json,
validation/iter3_measurements.json (per_shot_compare.py), validation/iter3_color_check.json (color_check.py),
validation/iter3_light_direction.json (light_dir.py), validation/iter3_prop_crop.json (prop_crop.py),
validation/iter3_trials.json, reconstruction/threejs/{render_log.json, scene_config.json}.
Çıktı: reconstruction/reconstruction_manifest.json (v3), validation/deviations.json (iteration 3),
validation/validation_report.json (v3). Yeniden çalıştırılabilir: iter2 kopyaları *_iter2 alanlarından okunur."""
import ast, copy, glob, json, os, subprocess, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
J = lambda p: json.load(open(os.path.join(ROOT, p), encoding="utf-8"))


def W(p, d):
    json.dump(d, open(os.path.join(ROOT, p), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


met, m2 = J("validation/metrics.json"), J("validation/metrics_iter2.json")
meas, col, ld = J("validation/iter3_measurements.json"), J("validation/iter3_color_check.json"), J("validation/iter3_light_direction.json")
crop, trials = J("validation/iter3_prop_crop.json"), J("validation/iter3_trials.json")
rlog, cfg = J("reconstruction/threejs/render_log.json"), J("reconstruction/threejs/scene_config.json")
P = J("reconstruction/scenes/params.json")
THREE_VER = J("reconstruction/threejs/node_modules/three/package.json")["version"]
assert met["output"] == "output/render_three.mp4", "metrics.json iterasyon 3 çıktısını ölçmeli"

# iter2 kayıtlarının ilk hâli (yeniden çalıştırmada üzerine yazılmasın diye yedekten)
BK = "/tmp/claude-0/s/029102691507/scratchpad/records_iter2_backup"
os.makedirs(BK, exist_ok=True)
for f in ("reconstruction/reconstruction_manifest.json", "validation/deviations.json", "validation/validation_report.json"):
    b = os.path.join(BK, os.path.basename(f))
    if not os.path.exists(b):
        cur = J(f)
        if (cur.get("version") or cur.get("iteration")) == 3:
            sys.exit(f"yedek yok ama {f} zaten iterasyon 3: önce iter2 kaydını geri yükleyin")
        json.dump(cur, open(b, "w"), ensure_ascii=False, indent=1)
man2, dev2, rep2 = [json.load(open(os.path.join(BK, n))) for n in ("reconstruction_manifest.json", "deviations.json", "validation_report.json")]

# ---------------------------------------------------------------- ortak ölçüm özetleri
S = meas["summary"]
ps = meas["per_shot"]
mean = lambda xs: round(sum(xs) / len(xs), 4) if xs else None
col_mean = {k: {m: round(sum(r[k][m] for r in col["per_shot"]) / len(col["per_shot"]), 3) for m in ("sat", "blue_frac", "gold_frac")}
            for k in ("ref", "render_silent.mp4", "render_three_silent.mp4")}
M2 = {"ssim_ffmpeg_all": m2["ssim_ffmpeg_all"], "ssim_gray_mean": m2["ssim_gray_mean"], "psnr_db": m2["psnr_ffmpeg_avg_db"],
      "palette_distance_rgb": m2["palette_distance_rgb"], "motion_energy_corr": m2["motion_energy_correlation"]}
M3 = {"ssim_ffmpeg_all": met["ssim_ffmpeg_all"], "ssim_gray_mean": met["ssim_gray_mean"], "psnr_db": met["psnr_ffmpeg_avg_db"],
      "palette_distance_rgb": met["palette_distance_rgb"], "motion_energy_corr": met["motion_energy_correlation"]}
improved = sorted([r for r in ps if r["ssim_gray_delta"] > 0], key=lambda r: -r["ssim_gray_delta"])
worse = sorted([r for r in ps if r["ssim_gray_delta"] < 0], key=lambda r: r["ssim_gray_delta"])
ff_up = [r["source_shots"][0] for r in ps if r["ssim_ffmpeg_iter3"] > r["ssim_ffmpeg_iter2"]]
ff_down = [r["source_shots"][0] for r in ps if r["ssim_ffmpeg_iter3"] < r["ssim_ffmpeg_iter2"]]
brief = lambda r: {"shot": r["source_shots"][0], "rec": r["id"], "kind": r["proxy_kind"], "ssim_gray": [r["ssim_gray_iter2"], r["ssim_gray_iter3"]],
                   "ssim_ffmpeg": [r["ssim_ffmpeg_iter2"], r["ssim_ffmpeg_iter3"]], "psnr": [r["psnr_iter2"], r["psnr_iter3"]]}
LDs = ld["summary"]
trial_final = next(t for t in trials["full_renders"] if t.get("final"))


def ffprobe(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-show_entries",
                        "stream=codec_name,codec_type,width,height,r_frame_rate,duration,nb_read_frames", "-of", "json", os.path.join(ROOT, p)],
                       capture_output=True, text=True).stdout
    return [{k: v for k, v in s.items() if k not in ("index", "disposition")} for s in json.loads(r)["streams"]]


# ================================================================ 1) MANIFEST v3
man = copy.deepcopy(man2)
man["version"] = 3
man["iteration"] = 3
man["status"] = "complete"
man["goal"] = ("Mekanizma düzeyinde yeniden üretim, iterasyon 3: Three.js ile 2.5D. Ortam (mekân, set, prop) DNA geometrisinden gerçek 3D mesh "
               "(PBR-benzeri MeshStandardMaterial, yönlü ana ışık + PCF gölge haritası, hemisfer ortam ışığı, sis, emisif pratik ışıklar); karakterler "
               "kameraya bakan, ışıksız 2D kartlar (CHR-RENDER-001/STY-STRUCT-001 hipotezi); ön plan prop'ları karakterleri derinlik testiyle örter "
               "(ENV-LAYER-001/002). Zamanlama, kesimler, dolly, sarsıntı, top salınımı, sayaç, altyazı, küre ekran konumları params.json + "
               "mechanism_library formüllerinden okunur (yeniden türetilmedi). Referansın 3D varlıkları birebir değil: proxy geometri/doku; "
               "ışık yönü/yoğunluğu ve FOV hypothesis.")
man["renderer"] = {
    "primary": f"three.js {THREE_VER} (WebGL2, Playwright Chromium headless shell, ANGLE/SwiftShader yazılım GPU)",
    "webgl": rlog["webgl"],
    "deterministic": "kare kare: t = frame/30; her kare renderFrame(f) -> canvas toDataURL PNG -> ffmpeg image2pipe (gerçek zamanlı değil)",
    "previous_iteration_renderer": {"script": "reconstruction/scenes/render.py (Pillow 2.5D taslak)", "outputs": ["output/render.mp4", "output/render_silent.mp4"],
                                    "note": "karşılaştırma için korunuyor; iterasyon 2 ölçümleri validation/metrics_iter2.json"},
}
tools = [t for t in man2["tools_used"] if t["name"] not in ("PIL",)]
tools += [{"name": "PIL", "available": True, "role": "ölçüm betikleri (örnek kare okuma), iter2 renderer"},
          {"name": "node", "available": True, "role": "Three.js renderer sürücüsü (render.mjs, yerel HTTP sunucu)"},
          {"name": "three", "available": True, "version": THREE_VER, "role": "3D sahne, materyal, ışık, gölge, kamera (reconstruction/threejs/package.json ile sabit)"},
          {"name": "playwright", "available": True, "role": "Chromium headless shell'i başlatma, kare başına page.evaluate"},
          {"name": "chromium_headless_shell", "available": True, "version": rlog.get("browser"), "role": "WebGL2 bağlamı"},
          {"name": "webgl2_swiftshader", "available": True, "role": "yazılım rasterleştirici (--use-gl=angle --use-angle=swiftshader --enable-unsafe-swiftshader)",
           "evidence": rlog["webgl"]["renderer"]}]
man["tools_used"] = tools
man["tools_unavailable_relevant"] = [t for t in man2["tools_unavailable_relevant"] if t != "chromium"]
man["pipeline"] = [
    "reconstruction/scenes/build_params.py -> reconstruction/scenes/params.json (iterasyon 2'den, değişmedi)",
    "reconstruction/threejs/export_timeline.py -> timeline.json (render.py modül olarak içe aktarılır; MEC-CAM-001/FXS-001/OSC-001/OSC-002/REA-001/TLP-001/CAP-001 formülleri kare başına)",
    "reconstruction/threejs/build_scene_config.py -> scene_config.json (DNA'dan 3D'ye özgü parametreler; her değer value/confidence/source)",
    "reconstruction/threejs/render.mjs -> index.html + scene.js + chars.js (Three.js) -> kare başına PNG -> ffmpeg libx264 -> output/render_three_silent.mp4",
    "ffmpeg mux (referans ses kopyası) -> output/render_three.mp4",
    "analysis/scripts/iter3/update_records.py -> bu dosya",
]
comp3d = {
    "ENV-LOC-001": "çatı şantiyesi: zemin düzlemi, kırmızı çelik kafes (kutu kirişler), sarı korkuluk, gök gradyanı",
    "ENV-LOC-002": "gözlem katı: lacivert duvar silindiri, zemin, tavan halkası, cam korkuluk, halat demeti",
    "ENV-LOC-003": "panorama: bölümlü kule (Taipei-101 benzeri) + dağ/gök katmanları, ağaç kümesi",
    "ENV-LOC-004": "tayfun gecesi: kule + emisif pencere dokuları, yağmur çizgileri (kare tohumlu)",
    "ENV-LOC-005": "yağmurlu sokak: cepheler (emisif pencereler), ıslak zemin, sis, devrilen ağaç",
    "ENV-LOC-006": "gündüz sokak: kule + gökdelenler, yaprak parçaları",
    "ENV-LOC-007": "bilet gişesi seti (ENV-PROP-016 ile)",
    "ENV-SET-001": "ahşap masa + gri/yeşil kule maketleri + vantilatör (FG; maket sallanması/kırılması timeline'dan)",
    "ENV-SET-002": "kaide + KULE/TOP oklu pano",
    "ENV-PROP-001": "altın küre: 22 plaka katmanlı küre + oluklar, '660 TON' küre yüzeyi kabuğuna basılı (penetrasyonsuz), MEC-OSC-001 salınımı",
    "ENV-PROP-002": "askı halatları (silindir demetleri)",
    "ENV-PROP-007": "kule maketleri (bölümlü kutular, pivotlu sallanma)",
    "ENV-PROP-008": "masa vantilatörü (silindir + gövde)",
    "ENV-PROP-009": "yıl çipleri (MEC-TLP-001 kayması)",
    "ENV-PROP-010": "SAPMA ekranı (canvas dokulu kutu, MOT-CNT-001 değerleri)",
    "ENV-PROP-011": "kement halat (torus)",
    "ENV-PROP-013": "KULE/TOP oklu pano + kaide",
    "ENV-PROP-015": "fatura kartı",
    "ENV-PROP-016": "gişe tezgâhı (çıta dokulu kutu) + BİLET tabelası + MERAK ETMEYİN plakası (FG örtücü)",
    "ENV-PROP-017": "duvar bilgi ekranları '660 TON / 5,5 METRE' (emisif)",
    "ENV-PROP-018": "zemin yazısı TAIPEI 101 (zemin düzlemi dokusu)",
    "ENV-PROP-019": "'TAYVAN 2004' tepe yazısı",
    "ENV-LAYER-001": "iç mekân derinlik katmanları: küre Dsph, karakter kartı Dc, FG tezgâh 0.8·Dc (oranlar hypothesis)",
    "ENV-LAYER-002": "çatı derinlik katmanları: FG masa 0.72·Dc + maketler 0.8·Dc",
    "ENV-LAYER-003": "dış mekân FG/MG/BG katmanları (ağaç, kule, dağ/gök; yağmur kamera-yerel)",
    "LGT-KEY-001": "DirectionalLight + PCF gölge haritası (sert kenar: shadow_edge=hard); yön hypothesis (metinle çelişen ölçüm, bkz. DEV-016)",
    "LGT-AMB-001": "HemisphereLight: iç mekânda baskın lacivert tonu, dışta baskın gök mavisi",
    "LGT-PRAC-001": "emisif pencere/neon dokuları (tayfun, yağmurlu sokak)",
    "STY-SHADE-002": "MeshStandardMaterial (PBR-benzeri), altın metalik/pürüzlülük hypothesis, sis = atmosfer perspektifi",
    "STY-STRUCT-001": "3D ortam + 2D toon karakter kartı + 2D altyazı katman yapısı",
    "CAM-PERSP-001": "PerspectiveCamera (vfov 45° hypothesis), ufuk CAM-RULE-003'ten",
    "CAM-INF-002": "dolly = kamera ötelemesi dz = Dref·(1-1/S) (paralaks üretir); sarsıntı setViewOffset",
    "CHR-RENDER-001": "karakterler kameraya bakan ışıksız düzlem kart (MeshBasicMaterial, canvas dokusu); gölge atmaz",
}
allids = set()
for fn in glob.glob(os.path.join(ROOT, "dna/*.json")):
    d = json.load(open(fn, encoding="utf-8"))
    allids |= {c["id"] for c in d.get("components", [])} | {c["id"] for c in d.get("inferences", [])} | {c["id"] for c in d.get("observations", [])}
missing = [k for k in comp3d if k not in allids]
assert not missing, missing


def flat_cfg(c, pre=""):
    out = []
    for k, v in c.items():
        if not isinstance(v, dict):
            continue
        if "confidence" in v and "value" in v:
            out.append((pre + k, v))
        for kk, vv in v.items():
            if isinstance(vv, dict) and "confidence" in vv and "value" in vv:
                out.append((pre + k + "." + kk, vv))
    return out


hyps = [{"name": f"threejs.{n}", "value": v["value"], "confidence": v["confidence"], "source": v.get("source"), "reason": v.get("note", "")}
        for n, v in flat_cfg(cfg) if v["confidence"] in ("hypothesis", "inferred_low")]
man["threejs"] = {
    "version": THREE_VER, "package": "reconstruction/threejs/package.json (three sabit sürüm)",
    "files": ["reconstruction/threejs/" + f for f in ("package.json", "export_timeline.py", "timeline.json", "build_scene_config.py", "scene_config.json",
                                                      "index.html", "scene.js", "chars.js", "render.mjs", "render_log.json", "probe_gains.mjs", "PROGRESS.txt")],
    "dna_components_produced_in_3d": [{"id": k, "how": v} for k, v in comp3d.items()],
    "screen_space_layers": ["altyazı (MEC-CAP-001) canvas 2D, kamera dışında en üst katman", "karakter çizimi canvas 2D -> kart dokusu (chars.js, render.py draw_char portu)"],
    "fg_occlusion": cfg["fg_occlusion"],
    "grade": "shot başına renk kazancı (MEC-LGT-001, render.py grade_gains formülü, karakter kapsama telafili, [0.7,1.4] sınırlı); kazanç sınır dışındaysa ışık pozlama çarpanı (en çok 4 tur)",
    "hypotheses_and_low_confidence": hyps,
    "known_render_bug_fixed_in_iteration": "R1-R4: FG örtme çalışmıyordu (derinlik, depthTest kapalı tam-ekran geçişte gl_FragDepth ile yazılmak isteniyordu; GL bu durumda derinlik tamponunu güncellemez). R5: FG örtücüler katman 1'de yalnız-derinlik geçişi.",
    "trials": "validation/iter3_trials.json",
}
sinfo = {s["si"]: s for s in rlog["shots"]}
inter = cfg["key_light"]["dir_vector_cam_space_interior"]["value"]
exter = cfg["key_light"]["dir_vector_cam_space"]["value"]
for i, (sc, c) in enumerate(zip(man["scenes"], man["components"])):
    shot = P["shots"][i]
    assert sc["id"] == c["id"] == shot["id"]
    si = sinfo[i]
    kind, s0 = shot["proxy_kind"], shot["source_shots"][0]
    interior = kind.startswith("interior")
    fg = (shot.get("sub_set") and kind == "exterior_rooftop_site") or kind == "interior_ticket_booth"
    front = [r for r in shot["cast"] if any(r.startswith(p) for p in cfg["fg_occlusion"]["front_roles_by_shot"].get(s0, []))]
    sc["tool"] = f"three.js {THREE_VER} (WebGL2/SwiftShader, Chromium headless) -> ffmpeg"
    sc["script"] = "reconstruction/threejs/scene.js (+chars.js, render.mjs)"
    sc["output"] = "output/render_three.mp4"
    sc["threejs"] = {"char_card_depth": round(si["Dc"], 4), "sphere_depth": round(si["Dsph"], 4), "floor_y": round(si["yFloor"], 4),
                     "grade_gain_rgb": [round(g, 4) for g in si["gain"]], "raw_gain_rgb": [round(g, 4) for g in si["rawGain"]],
                     "light_exposure": round(si["exposure"], 4), "key_dir_cam_space": inter if interior else exter,
                     "fg_occlusion": bool(fg), "front_roles": front}
    sc["components_used"] = sorted(set(sc["components_used"]) | {"STY-STRUCT-001", "STY-SHADE-002", "CHR-RENDER-001", "CAM-PERSP-001",
                                                                  "LGT-AMB-001" if interior else "LGT-KEY-001"})
    c["type"] = "threejs_scene"
    c["function"] = (f"{s0} için Three.js 2.5D sahne ({kind}): DNA mekân geometrisi 3D mesh + ışıksız karakter kartı; "
                     "kurgu/kamera/altyazı/hareket/renk mekanizmaları params.json + timeline.json'dan")
    c["parameters"]["char_card_depth"] = {"value": round(si["Dc"], 4), "unit": "sahne birimi (küre çapı 5.5 m ölçeğinde)", "confidence": "inferred_low"}
    c["parameters"]["grade_gain_rgb"] = {"value": [round(g, 4) for g in si["gain"]], "confidence": "inferred_low"}
    c["parameters"]["key_light_dir_cam_space"] = {"value": inter if interior else exter, "confidence": "hypothesis"}
    deps = set(c["dependencies"]) | {"STY-STRUCT-001", "STY-SHADE-002", "CHR-RENDER-001", "CAM-PERSP-001", "LGT-AMB-001" if interior else "LGT-KEY-001"}
    c["dependencies"] = sorted(deps)
    cons = [x for x in c["constraints"] if not x.startswith("3D geometri yok") and not x.startswith("karakter ışıksız")]
    cons = ["3D ortam: Three.js mesh (MeshStandardMaterial), DirectionalLight + PCF gölge, HemisphereLight, Fog",
            "karakter: kameraya bakan ışıksız kart (MeshBasicMaterial), gölge atmaz (STY-STRUCT-001)"] + cons
    if fg:
        cons.append("FG prop'lar (ENV-LAYER-001/002) karakter kartını derinlik testiyle örter" + (f"; önde (örtülmeyen) roller: {front}" if front else ""))
    c["constraints"] = cons
    ev = [e for e in c["evidence"] if e.get("ref") not in ("reconstruction/threejs/scene_config.json", "reconstruction/threejs/render_log.json")]
    ev += [{"source": "tool", "ref": "reconstruction/threejs/scene_config.json", "note": "3D parametreleri (value/confidence/source)"},
           {"source": "tool", "ref": "reconstruction/threejs/render_log.json", "note": "kart derinliği, kazanç, pozlama"}]
    c["evidence"] = ev
man["assumed_values"] = [a for a in man2["assumed_values"]] + hyps
man["not_reproduced"] = [
    {"item": "Referansın 3D varlıkları birebir (halat demeti ayrıntısı, amortisör pistonları ENV-PROP-003, vinç kancası/disk plakalar ENV-PROP-004, gözlem katı mimarisi, şehir siluetinin gerçek modelleri)",
     "reason": "Three.js ile proxy geometri üretildi; varlık modelleri ve shot başına kamera pozu/FOV ölçülmedi (CAM-PERSP-001 fov null)"},
    {"item": "AO, IBL/ortam yansımaları, hacimsel bulut/sis, şimşek, ıslak zemin yansıması, yaprak/toz parçacıkları",
     "reason": "WebGL2/SwiftShader ile mümkün ama DNA parametreleri ölçülmedi; uygulanmadı (yağmur yalnız çizgi, sis yalnız mesafe sisi)"},
] + [x for x in man2["not_reproduced"] if not x["item"].startswith("3D sahne geometrisi") and not x["item"].startswith("PBR-benzeri")] + [
    {"item": "Karakterler arası derinlik farkı (CHR-OBS-012: SHOT-024 dolly'sinde turist x1.86, levha x1.94, patron x1.70)",
     "reason": "tüm roller tek kart derinliğinde (Dc); yalnız FG örtme sırası rol bazında (SHOT-024 turistler önde)"},
]
man["unknowns"] = man2["unknowns"] + [
    {"param": "ana ışık yönü açısı, ışık yoğunlukları, gölge açısı (LGT-KEY-001 shadow_angle_deg null)", "how_to_resolve": "LIGHTING agent: küre speküler konumu + yaygın gölge eğimi + gölge yönü ölçümü (bkz. validation/iter3_light_direction.json)"},
    {"param": "kamera FOV ve shot başına kamera pozu (CAM-PERSP-001)", "how_to_resolve": "CAMERA agent: ufuk/kaçış noktası ve bilinen ölçek (küre 5.5 m) ile shot başına poz kestirimi"},
    {"param": "FG derinlik oranları (masa/gişe/levha) ve rol başına karakter derinliği", "how_to_resolve": "CHR-OBS-012 türü dolly ölçek oranlarının diğer shotlarda ölçümü"},
]
sc_cov = dict(man2["scope_coverage"])
sc_cov.update({
    "sahne_geometrisi": "partial (Three.js 3D mesh: mekân, kafes, korkuluk, kule, gişe, masa/maket, küre; proxy, varlık ayrıntısı yok)",
    "materyaller": "partial (MeshStandardMaterial PBR-benzeri; altın metalik; canvas dokuları: çıta, pencere, ekran, zemin yazısı; değerler hypothesis)",
    "kamera": "reproduced (PerspectiveCamera; MEC-CAM-001 dolly gerçek öteleme + paralaks; MEC-FXS-001 sarsıntı setViewOffset); tilt/pan yok; FOV hypothesis",
    "isiklandirma": "partial (DirectionalLight + PCF sert gölge, HemisphereLight, Fog, emisif pratikler + MEC-LGT-001 shot kazancı; yön/yoğunluk hypothesis)",
    "karakter_yapilandirma": "proxy (CHR-TMPL-001 oranları, CHR-CAST renkleri; ışıksız 3D kart, CHR-RENDER-001)",
})
man["scope_coverage"] = sc_cov
man["audio"] = dict(man2["audio"]); man["audio"]["note"] = "Seslendirme/müzik yeniden üretilmedi; TTS/müzik aracı yok. Sessiz kopya: output/render_three_silent.mp4"
man["output"] = {"video": "output/render_three.mp4", "video_silent": "output/render_three_silent.mp4",
                 "ffprobe_render": ffprobe("output/render_three.mp4"), "ffprobe_render_silent": ffprobe("output/render_three_silent.mp4"),
                 "matches_reference": man2["output"]["matches_reference"]}
man["previous_iteration_output"] = {"video": man2["output"]["video"], "video_silent": man2["output"]["video_silent"], "renderer": "Pillow (reconstruction/scenes/render.py)"}
man["render_time_s"] = rlog["render_seconds"]
man["render_log"] = {k: rlog[k] for k in ("renderer", "three_version", "browser", "webgl", "frames", "render_seconds", "sec_per_frame", "outputs")}
man["render_log"]["file"] = "reconstruction/threejs/render_log.json"
man["render_log"]["caption_font"] = J("reconstruction/threejs/timeline.json")["font_file"]
man["self_check"] = {"tool": "tools/compare.py", "file": "validation/metrics.json", "note": "ölçüm; yorum/puanlama validation agent'ta",
                     "ssim_ffmpeg_all": met["ssim_ffmpeg_all"], "psnr_ffmpeg_avg_db": met["psnr_ffmpeg_avg_db"], "ssim_gray_mean": met["ssim_gray_mean"],
                     "cuts_matched": f'{met["cuts"]["matched"]}/{met["cuts"]["total_ref"]}', "motion_energy_correlation": met["motion_energy_correlation"],
                     "palette_distance_rgb": met["palette_distance_rgb"]}
# REC bileşen şema kontrolü
from jsonschema import Draft202012Validator
sch = json.load(open(os.path.join(ROOT, "schemas/atomic_component.schema.json")))
errs = [f'{c["id"]}: {e.message}' for c in man["components"] for e in Draft202012Validator(sch).iter_errors(c)]
assert not errs, errs[:5]
man["schema_check"] = {"schema": "schemas/atomic_component.schema.json", "components": len(man["components"]), "errors": 0}
W("reconstruction/reconstruction_manifest.json", man)

# ================================================================ 2) DEVIATIONS (iteration 3)
dev = copy.deepcopy(dev2)
dev["iteration"] = 3
D = {d["id"]: d for d in dev["deviations"]}


def affected(seeds):
    out = set(seeds)
    for s in seeds:
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools/graph_check.py"), "--affected", s], capture_output=True, text=True, cwd=ROOT).stdout
        for line in r.splitlines():
            if "değişirse etkilenen" in line:
                out |= set(ast.literal_eval(line.split(": ", 1)[1]))
    return sorted(out)


me_ratio = S["within_shot_motion_energy_ratio"]; me_corr = S["within_shot_motion_corr_excl_cuts"]; me_med = S["median_per_shot_motion_corr"]
d1 = D["DEV-001"]
d1["status"] = "open"
d1["fixability"] = "partially_fixable"
d1["deviation"] = ("İterasyon 3: ortam artık Three.js ile gerçek 3D (mesh, PBR-benzeri materyal, yönlü ışık + gölge haritası, hemisfer ortam, sis, emisif pratikler). "
                   "Kalan: proxy geometri/doku referans varlıklarıyla birebir değil (halat/piston/vinç ayrıntısı, şehir modeli), AO/IBL/parçacık/şimşek yok; "
                   "3D ayrıntı referansla faz uyumsuz olduğundan yerel yapı metrikleri (ffmpeg SSIM, PSNR) iyileşmedi.")
d1["measurement"]["iteration_3"] = {
    "before_iter2": M2, "after_iter3": M3, "tool": "tools/compare.py (validation/metrics.json; iter2: validation/metrics_iter2.json)",
    "per_shot": {"tool": "analysis/scripts/iter3/per_shot_compare.py (validation/iter3_measurements.json)",
                 "shots_improved_ssim_gray": S["shots_improved_ssim_gray"], "shots_worse_ssim_gray": S["shots_worse_ssim_gray"],
                 "shots_ssim_ffmpeg_up": len(ff_up), "shots_ssim_ffmpeg_down": len(ff_down),
                 "ssim_ffmpeg_down_shots": ff_down, "psnr_mean": S["psnr_mean"]},
}
d1["root_cause"] = ("İterasyon 3'te araç sınırı kalktı (three.js + Chromium/SwiftShader WebGL2, reconstruction/available_tools.json). Kalan sapmanın nedeni: "
                    "(a) proxy 3D geometri/doku referans varlıklarının konum ve fazıyla hizalı değil (yerel SSIM/PSNR cezası), (b) kamera FOV/pozu ve ışık "
                    "yön/yoğunluğu DNA'da ölçülmemiş (CAM-PERSP-001 fov null, LGT unknowns) ve hypothesis, (c) AO/IBL/parçacık uygulanmadı. DNA yapısı "
                    "(STY-STRUCT-001 env_3d + toon kart) ölçümle çelişmedi.")
d1["fix"] = ("Kısmen yapıldı (iterasyon 3). Sonraki: shot başına kamera pozu/FOV kestirimi (CAMERA), ışık yönünün ölçümle DNA'ya yazılması (DEV-016), "
             "kafes/halat/piston geometrisinin referans karelerinden yerleşimi, IBL/AO denemesi; her adım compare.py ile ölçülerek.")
d1["dna_root_cause"] = "partial"
d1["evidence"] = d1["evidence"] + ["validation/metrics.json (iter3) vs validation/metrics_iter2.json", "validation/iter3_measurements.json",
                                   "validation/iter3_trials.json", "validation/side_by_side/iter3_m1.jpg, iter3_m2.jpg"]
d1["iteration3_fix_applied"] = "reconstruction/threejs (three.js 0.187.0): DNA mekân/prop geometrisi 3D, MeshStandardMaterial, DirectionalLight + PCF gölge, HemisphereLight, Fog, emisif dokular, FG örtme; karakterler ışıksız kart."

d2 = D["DEV-002"]
d2["measurement"]["iteration_3"] = {"tool": "analysis/scripts/iter3/per_shot_compare.py (|Δgri| shot içi, kesim kareleri hariç)",
                                    "within_shot_motion_energy_ratio": me_ratio, "within_shot_motion_corr_excl_cuts": me_corr,
                                    "median_per_shot_motion_corr": me_med, "compare_py_corr": [m2["motion_energy_correlation"], met["motion_energy_correlation"]]}
d2["iteration3_note"] = ("Three.js dolly'si gerçek kamera ötelemesi (paralaks) üretiyor: kesimsiz korelasyon arttı, enerji oranı yalnız "
                         f"{me_ratio['iter2']} -> {me_ratio['iter3']}; shot başına medyan korelasyon {me_med['iter2']} -> {me_med['iter3']} düştü. "
                         "Rig/jest/idle/dudak yok; durum open.")
d5 = D["DEV-005"]
d5["measurement"]["iteration_3"] = {
    "sphere_ab_SHOT_013": trials["sphere_ab_SHOT_013"],
    "gold_area_per_shot": {"tool": "analysis/scripts/iter3/light_dir.py (validation/iter3_light_direction.json, altın maske alanı, satır kırpması düzeltilmiş)",
                           "values": {r["source_shots"][0]: [r["reference"]["gold_area"], (r.get("output/render_three_silent.mp4") or {}).get("gold_area")]
                                      for r in ld["shots"] if r["reference"]}},
    "note": "küre ekran konumları params.json'dan (ENV-SPH-NNN; geometry_applied=false olanlar fallback). 3D'de SHOT-013 için ölçülmüş geometri denendi: IoU düştü, gri SSIM arttı (karışık) -> iter2 kararı korundu.",
}
d8 = D["DEV-008"]
d8["measurement"]["iteration_3"] = {"tool": "analysis/scripts/iter3/color_check.py (90x160, shot ortalamaları; validation/iter3_color_check.json)",
                                    "sat_mean": {"ref": col_mean["ref"]["sat"], "iter2": col_mean["render_silent.mp4"]["sat"], "iter3": col_mean["render_three_silent.mp4"]["sat"]},
                                    "blue_frac_mean": {"ref": col_mean["ref"]["blue_frac"], "iter2": col_mean["render_silent.mp4"]["blue_frac"], "iter3": col_mean["render_three_silent.mp4"]["blue_frac"]},
                                    "gold_frac_mean": {"ref": col_mean["ref"]["gold_frac"], "iter2": col_mean["render_silent.mp4"]["gold_frac"], "iter3": col_mean["render_three_silent.mp4"]["gold_frac"]},
                                    "palette_distance_rgb": [m2["palette_distance_rgb"], met["palette_distance_rgb"]]}
_sr, _s2, _s3 = col_mean["ref"]["sat"], col_mean["render_silent.mp4"]["sat"], col_mean["render_three_silent.mp4"]["sat"]
d8["iteration3_note"] = (f"Gerçek ışık/gölge eklendi. Doygunluk ortalaması ref {_sr} / iter2 {_s2} / iter3 {_s3} "
                         f"({'referansa yaklaştı' if abs(_s3 - _sr) < abs(_s2 - _sr) else 'referansa yaklaşmadı'}); palet mesafesi {m2['palette_distance_rgb']} -> {met['palette_distance_rgb']} "
                         f"({'kötüleşti' if met['palette_distance_rgb'] > m2['palette_distance_rgb'] else 'iyileşti'}; tanı: soluk altın = 8-bit hedefte R kanalı kırpılması + kazanç, "
                         "gri-mavi = mavi kazanç 1.4 sınırı). Işık yönü/eğimi ayrı kayıt: DEV-016. Durum open.")
d11 = D["DEV-011"]
d11["measurement"]["iteration_3"] = crop["summary"]
d11["measurement"]["iteration_3"]["tool"] = "analysis/scripts/iter3/prop_crop.py (validation/iter3_prop_crop.json)"
cs_ = crop["summary"]
pe = {k: cs_[f"{k}_plate_frames_at_edge"] for k in ("reference", "iter2", "iter3")}
if cs_.get("iter3_all_inside") and cs_.get("iter2_any_cropped"):
    d11["status"] = "fixed"
elif pe["iter3"] > pe["iter2"]:
    d11["status"] = "regressed"
d11["iteration3_note"] = (f"Plaka kadraj kenarında: referans {pe['reference']}/{cs_['n_frames']}, iter2 {pe['iter2']}/{cs_['n_frames']}, iter3 {pe['iter3']}/{cs_['n_frames']} kare "
                          "(SHOT-024/026, her 4. kare). Neden: Three.js dolly'si gerçek kamera ötelemesi; plaka FG derinliğinde (0.788·Dc, hypothesis) karakter "
                          "düzleminden hızlı büyüyüp aşağı/sola kayıyor; SHOT-024 plaka bbox'ı DNA ölçümü değil render.py varsayılanı. Tabela maskesi iter3'te "
                          f"ışık/derecelendirme renk kayması yüzünden yalnız {cs_['iter3_sign_frames_found']}/{cs_['n_frames']} karede bulundu: tabela için iddia yok "
                          f"(referans tabela da SHOT-026'da sol kenarda: {cs_['reference_sign_frames_at_edge']}/{cs_['reference_sign_frames_found']}).")
# yeni sapmalar
new = []
new.append({
    "id": "DEV-015", "area": "görsel stil / yerel yapı ve renk (3D ayrıntı)",
    "deviation": ("Three.js render'da genel gri SSIM arttı ama yerel yapı metrikleri iyileşmedi: ffmpeg SSIM ve PSNR iter2'nin altında, palet mesafesi kötüleşti. "
                  f"ffmpeg SSIM düşen shotlar: {', '.join(ff_down)} (çatı, yağmurlu sokak, gişe, gündüz sokak); iç mekânlarda yükseldi."),
    "measurement": {"reference": "input/reference.mp4", "output": "output/render_three.mp4",
                    "delta": {"ssim_ffmpeg_all": [M2["ssim_ffmpeg_all"], M3["ssim_ffmpeg_all"]], "psnr_db": [M2["psnr_db"], M3["psnr_db"]],
                              "palette_distance_rgb": [M2["palette_distance_rgb"], M3["palette_distance_rgb"]],
                              "shots_ssim_ffmpeg_down": len(ff_down), "shots_ssim_ffmpeg_up": len(ff_up)},
                    "tool": "tools/compare.py + analysis/scripts/iter3/per_shot_compare.py"},
    "root_cause": ("3D proxy ayrıntısı (kafes kirişleri, korkuluk, plaka olukları, zemin gölgelendirmesi) referansın ayrıntısıyla konum/faz olarak hizalı değil: "
                   "8x8 blok SSIM ve piksel MSE hizasız kontrastı cezalandırıyor (iter2 düz renkli proxy ortalamaya yakın kalıyordu). Kamera FOV/pozu ve materyal "
                   "parametreleri ölçülmemiş (CAM-PERSP-001 fov null, STY-SHADE-002 roughness_metalness null). Palet: soluk altın (R kırpılması) ve gri-mavi (kazanç sınırı)."),
    "affected_module": "dna/style_dna.json",
    "fix": ("Shot başına kamera pozu/FOV kestirimi ve kafes/korkuluk yerleşiminin referans karelerinden ölçümü; altın için ton eşleme/kırpma kontrolü "
            "(sRGB hedefte vurgu sıkıştırma); mavi kazanç sınırının ışık rengiyle giderilmesi. Her değişiklik compare.py ile ölçülmeli."),
    "status": "open", "severity_rank": 3, "fixability": "fixable_with_current_tools", "dna_root_cause": "partial",
    "graph_check_seeds": ["STY-SHADE-002", "CAM-PERSP-001"],
    "evidence": ["validation/metrics.json", "validation/metrics_iter2.json", "validation/iter3_measurements.json", "validation/iter3_trials.json"],
})
new.append({
    "id": "DEV-016", "area": "renk ve ışık (ışık yönü / gölgelendirme eğimi)",
    "deviation": ("Küre (altın maske) gölgelendirme eğimi referanstan güçlü ve üstten: corr(y,luma) çatı/iç mekân ref "
                  f"{LDs['rooftop_LGT-KEY-001']['reference']['corr_y_mean']}/{LDs['interior']['reference']['corr_y_mean']}, render "
                  f"{LDs['rooftop_LGT-KEY-001']['output/render_three_silent.mp4']['corr_y_mean']}/{LDs['interior']['output/render_three_silent.mp4']['corr_y_mean']}; "
                  f"corr(x,luma) ref {LDs['rooftop_LGT-KEY-001']['reference']['corr_x_mean']}/{LDs['interior']['reference']['corr_x_mean']}, render "
                  f"{LDs['rooftop_LGT-KEY-001']['output/render_three_silent.mp4']['corr_x_mean']}/{LDs['interior']['output/render_three_silent.mp4']['corr_x_mean']}. "
                  "Ayrıca LGT-KEY-001 metni ('arka-sağ-üst') ölçülen yaygın gölge yönüyle (sol parlak) çelişiyor; render yönü ölçümle seçildi."),
    "measurement": {"reference": {g: LDs[g]["reference"] for g in ("rooftop_LGT-KEY-001", "interior")},
                    "output": {g: LDs[g]["output/render_three_silent.mp4"] for g in ("rooftop_LGT-KEY-001", "interior")},
                    "delta": "yukarıda; corr_x<0 = sol parlak, corr_y<0 = üst parlak",
                    "tool": "analysis/scripts/iter3/light_dir.py (validation/iter3_light_direction.json)"},
    "root_cause": ("LGT-KEY-001.direction_screen inferred_low ve speküler gözleme dayalı; açı/yoğunluk ölçülmemiş (shadow_angle_deg null). İç mekân ana ışık yönü DNA'da "
                   "yok. Render yönü/yoğunluğu hypothesis; referans altın yüzeyi daha düz (güçlü ortam/dolgu ışığı) görünüyor."),
    "affected_module": "dna/lighting_dna.json",
    "fix": ("LIGHTING agent: yaygın gölge eğimi + speküler konumu + zemin gölge yönünü ölçüp LGT-KEY-001 yönünü güncellesin; iç mekân için ayrı ana ışık bileşeni; "
            "render'da dolgu/ortam oranı ölçülen eğime göre ayarlanmalı."),
    "status": "open", "severity_rank": 9, "fixability": "fixable_with_current_tools", "dna_root_cause": "yes",
    "graph_check_seeds": ["LGT-KEY-001", "LGT-AMB-001"],
    "evidence": ["validation/iter3_light_direction.json", "reconstruction/threejs/scene_config.json#key_light"],
})
for n in new:
    n["affected_components"] = affected(n["graph_check_seeds"])
    D[n["id"]] = n
order = sorted(D.values(), key=lambda d: (d.get("severity_rank", 99), d["id"]))
# önem sırasını yeniden numarala (yeni kayıtlar araya girdi)
for k, d in enumerate(order, 1):
    d["severity_rank"] = k
dev["deviations"] = order
dev["note"] = (dev2["note"].split(" | Iterasyon 3")[0] + " | Iterasyon 3 (Three.js 2.5D): DEV-001 wont_fix -> open (partially_fixable; 3D ortam üretildi, "
               "gri SSIM arttı, ffmpeg SSIM/PSNR/palet iyileşmedi); DEV-011 " + d11["status"] + " (prop_crop ölçümü); DEV-002/005/008'e iterasyon 3 ölçümleri eklendi "
               "(durum değişmedi); yeni DEV-015 (yerel yapı/palet, 3D ayrıntı) ve DEV-016 (ışık yönü/gölge eğimi). Diğerlerine dokunulmadı. "
               "Ölçümler: validation/iter3_measurements.json, iter3_color_check.json, iter3_light_direction.json, iter3_prop_crop.json, iter3_trials.json. "
               "severity_rank yeni kayıtlar araya girdiği için 1..N yeniden numaralandı (göreli sıra korundu).")
W("validation/deviations.json", dev)

# ================================================================ 3) VALIDATION REPORT v3
rep = copy.deepcopy(rep2)
rep["version"] = 3
rep["iteration"] = 3
rep["status"] = "complete"
rep["measurements_file"] = "validation/val_measurements.json (iter1-2) + validation/iter3_measurements.json (iter3)"
devs = dev["deviations"]
cnt = lambda key: {v: sum(1 for d in devs if d.get(key) == v) for v in sorted({d.get(key) for d in devs})}
sm = rep["summary"]
sm["overall"] = ("İterasyon 3: Three.js 2.5D render (3D ortam + ışıksız karakter kartı). Zamanlama/kurgu/altyazı/sayısal hareket eğrileri iter2 ile aynı kaynaktan. "
                 f"Genel gri SSIM {M2['ssim_gray_mean']} -> {M3['ssim_gray_mean']}, ffmpeg SSIM {M2['ssim_ffmpeg_all']} -> {M3['ssim_ffmpeg_all']}, PSNR "
                 f"{M2['psnr_db']:.2f} -> {M3['psnr_db']:.2f} dB, palet {M2['palette_distance_rgb']} -> {M3['palette_distance_rgb']}: büyük ölçekli parlaklık düzeni "
                 "yaklaştı, yerel yapı/piksel/palet metrikleri iyileşmedi.")
sm["measured_scores"] = {"ssim_ffmpeg_all": M3["ssim_ffmpeg_all"], "ssim_gray_mean": M3["ssim_gray_mean"], "psnr_db": M3["psnr_db"],
                         "palette_distance_rgb": M3["palette_distance_rgb"],
                         "cuts_matched": f'{met["cuts"]["matched"]}/{met["cuts"]["total_ref"]} (render kesimleri referanstan alındığı için girdi eşleşmesi)',
                         "motion_energy_corr": M3["motion_energy_corr"], "motion_energy_corr_excluding_cuts": me_corr["iter3"],
                         "within_shot_motion_energy_ratio": me_ratio["iter3"]}
sm["deviation_count"] = len(devs)
sm["by_status"] = cnt("status")
sm["by_fixability"] = cnt("fixability")
sm["dna_root_cause_yes"] = [d["id"] for d in devs if d.get("dna_root_cause") == "yes"]
sm["dna_root_cause_partial_or_possible"] = [d["id"] for d in devs if d.get("dna_root_cause") in ("partial", "possible")]
sm["top5"] = [d["id"] for d in devs if d["status"] in ("open", "regressed")][:5]
sm["iteration_3"] = {
    "renderer": f"three.js {THREE_VER} (Chromium headless shell + SwiftShader WebGL2)",
    "status_changes": {"DEV-001": "wont_fix -> open", "DEV-011": f"open -> {d11['status']}"},
    "new": ["DEV-015", "DEV-016"], "measurements_added": ["DEV-002", "DEV-005", "DEV-008"],
    "metrics_before": M2, "metrics_after": M3, "improvement_ssim_pct": met.get("improvement_ssim_pct"),
    "per_shot": {"improved_ssim_gray": S["shots_improved_ssim_gray"], "worse_ssim_gray": S["shots_worse_ssim_gray"],
                 "most_improved": [brief(r) for r in improved[:5]], "most_worsened": [brief(r) for r in worse[:5]],
                 "ssim_ffmpeg_up": ff_up, "ssim_ffmpeg_down": ff_down},
    "render_seconds": rlog["render_seconds"], "sec_per_frame": rlog["sec_per_frame"],
    "trials": "validation/iter3_trials.json (5 tam render, örnek-kare denemeleri)",
    "details": "validation/iter3_measurements.json",
    "note": ("ssim_gray_mean (compare.py) tüm kare istatistiksel SSIM'dir (160 px): büyük ölçekli parlaklık düzenine duyarlı; ffmpeg SSIM 8x8 blok yereldir. "
             "İkisi zıt yönde: iyileşme yalnız gri SSIM'de. R1-R4'te FG örtme hatası vardı (karakterler masa/gişe önünde), R5'te düzeltildi."),
}
area = rep["areas"]
area["gorsel_stil"]["measurements"].append({"tool": "python3 tools/compare.py (iterasyon 3)", "path": "validation/metrics.json", "value": M3})
area["gorsel_stil"]["measurements"].append({"tool": "analysis/scripts/iter3/per_shot_compare.py", "path": "validation/iter3_measurements.json",
                                            "value": {"shots_improved_ssim_gray": S["shots_improved_ssim_gray"], "shots_worse_ssim_gray": S["shots_worse_ssim_gray"],
                                                      "ssim_ffmpeg_down": ff_down}})
area["gorsel_stil"]["observations"].append({"text": "İterasyon 3: ortam Three.js 3D (perspektif, gölge, PBR-benzeri altın, sis); karakter kartları ışıksız. Referansa göre proxy geometri sade; "
                                                    "kafes/halat/piston ayrıntısı ve parçacıklar yok.", "evidence": ["validation/side_by_side/iter3_m1.jpg", "validation/side_by_side/iter3_m2.jpg"]})
area["gorsel_stil"]["deviations"] = sorted(set(area["gorsel_stil"]["deviations"]) | {"DEV-015"})
area["renk_isik"]["measurements"].append({"tool": "analysis/scripts/iter3/color_check.py", "path": "validation/iter3_color_check.json", "value": col_mean})
area["renk_isik"]["measurements"].append({"tool": "analysis/scripts/iter3/light_dir.py", "path": "validation/iter3_light_direction.json",
                                          "value": {g: {k: LDs[g][k] for k in ("reference", "output/render_three_silent.mp4")} for g in ("rooftop_LGT-KEY-001", "interior")}})
area["renk_isik"]["unknowns"] = ["Işık açısı/yoğunluğu ve AO ölçülmedi; render'da yön/yoğunluk hypothesis (scene_config.json)."]
area["renk_isik"]["deviations"] = sorted(set(area["renk_isik"]["deviations"]) | {"DEV-016"})
area["nesne_penetrasyonu"]["observations"].append({"text": "İterasyon 3: '660 TON' yazısı düz düzlem olarak oluklu küreye gömülüyordu (f765, koordinatör gözlemi); küre yüzeyi kabuğuna (1.012R) taşındı. "
                                                           "R1-R4'te karakterler FG masa/gişe önüne çiziliyordu (derinlik yazımı hatası); R5'te FG örtücüler derinlik testiyle karakter kartını örtüyor, "
                                                           "SHOT-024 turistleri DNA'ya göre (EVT-EVENT-020) önde.", "evidence": ["validation/iter3_trials.json", "validation/side_by_side/iter3_m2.jpg"]})
area["nesne_penetrasyonu"]["unknowns"] = ["Penetrasyon sayısal ölçülmedi (3D sahne var ama referans derinliği yok)."]
area["perspektif"]["observations"].append({"text": "İterasyon 3: gerçek perspektif kamera ve 3D geometri; FOV 45° hypothesis, ufuk CAM-RULE-003'ten. Referansla perspektif uyumu sayısal ölçülmedi.",
                                           "evidence": ["reconstruction/threejs/scene_config.json#vfov_deg"]})
area["kamera_hareketleri"]["observations"].append({"text": "İterasyon 3: dolly gerçek kamera ötelemesi (paralaks), ölçek eğrisi MEC-CAM-001 ile aynı; sarsıntı setViewOffset (MEC-FXS-001).",
                                                   "evidence": ["reconstruction/threejs/scene.js#makeCamera"]})
area["hareket_zamanlamasi"]["measurements"].append({"tool": "analysis/scripts/iter3/per_shot_compare.py", "path": "validation/iter3_measurements.json",
                                                    "value": {"within_shot_motion_energy_ratio": me_ratio, "within_shot_motion_corr_excl_cuts": me_corr,
                                                              "median_per_shot_motion_corr": me_med, "compare_py_motion_corr": [m2["motion_energy_correlation"], met["motion_energy_correlation"]]}})
area["nesne_konumlari"]["measurements"].append({"tool": "analysis/scripts/iter3/prop_crop.py", "path": "validation/iter3_prop_crop.json", "value": crop["summary"]})
rep["dna_validation"]["dna_errors_found"].append({"component": "LGT-KEY-001.direction_screen ('arka-sağ-üst', inferred_low)",
                                                  "finding": (f"altın maske yaygın gölge eğimi referansta sol parlak: corr(x,luma) çatı {LDs['rooftop_LGT-KEY-001']['reference']['corr_x_mean']} "
                                                              f"(6 shotun {6 - LDs['rooftop_LGT-KEY-001']['reference']['n_right_brighter']}'sı sol parlak), iç mekân {LDs['interior']['reference']['corr_x_mean']}; "
                                                              "speküler gözlemine dayalı 'sağ' yönüyle çelişiyor (validation/iter3_light_direction.json)"),
                                                  "deviation": "DEV-016"})
rep["caveats"] = rep2["caveats"] + [
    "compare.py ssim_gray_mean tüm-kare istatistiksel SSIM'dir (160 px, tek pencere): büyük ölçekli parlaklık/kontrast düzenine duyarlı, yerel yapıya değil; iterasyon 3 iyileşmesi yalnız bu metrikte.",
    "Işık yönü/yoğunluğu ve birkaç materyal değeri örnek-kare metrikleriyle seçildi (validation/iter3_trials.json); hypothesis olarak işaretli, DNA değerinin yerine geçmez.",
    "analysis/scripts/val/obj_pos.py altın maskesi 'üst %70' yerine sağ %30 sütunu kırpıyor (m[:, 0.7*W:]); iterasyon 1-2 DEV-005 merkez ölçümleri bu yanlılığı taşır. iter3 light_dir.py satır kırpmasıyla ölçer.",
    "SwiftShader yazılım rasterleştiricisi kullanıldı (GPU yok); aynı girdiyle kare çıktısı deterministik (render_log, aynı 4 kare iki ayrı çalıştırmada md5 aynı; validation/iter3_trials.json#determinism).",
]
rep["tools_used"] = sorted(set(rep2["tools_used"]) | {"analysis/scripts/iter3/*.py", f"three.js {THREE_VER} + playwright chromium headless shell (SwiftShader WebGL2)"})
rep["artifacts"] = {"scripts": ["analysis/scripts/val/", "analysis/scripts/iter2/", "analysis/scripts/iter3/"],
                    "side_by_side": rep2["artifacts"]["side_by_side"] + ["validation/side_by_side/iter3_m1.jpg (ref | iter2 | iter3)", "validation/side_by_side/iter3_m2.jpg (ref | iter2 | iter3)"]}
hist = [h for h in rep2["history"] if h["iteration"] != 3]
hist.append({"iteration": 3, "ssim_ffmpeg_all": M3["ssim_ffmpeg_all"], "ssim_gray_mean": M3["ssim_gray_mean"], "psnr_db": M3["psnr_db"],
             "motion_energy_correlation": M3["motion_energy_corr"], "palette_distance_rgb": M3["palette_distance_rgb"],
             "cuts_matched": f'{met["cuts"]["matched"]}/{met["cuts"]["total_ref"]}', "improvement_ssim_pct": met.get("improvement_ssim_pct"),
             "renderer": f"three.js {THREE_VER}",
             "note": "iterasyon 3: Three.js 2.5D; DEV-001 open (kısmi), DEV-011 " + d11["status"] + ", yeni DEV-015/016; gri SSIM arttı, ffmpeg SSIM/PSNR/palet kötüleşti; kaynak: tools/compare.py"})
rep["history"] = hist
imp = met.get("improvement_ssim_pct")
rep["stop_recommended"] = bool(imp is not None and imp < 1.0 and (rep2["history"][-1].get("improvement_ssim_pct") or 100) < 1.0)
rep["stop_reason"] = (f"iyileşme %{imp} (ssim_gray_mean, >= %1); iki iterasyon üst üste <%1 koşulu sağlanmadı; iterasyon 3/5. "
                      "Not: ffmpeg SSIM/PSNR/palet bu iterasyonda kötüleşti (DEV-015).")
W("validation/validation_report.json", rep)
print("manifest v3, deviations iteration 3, validation_report v3 yazıldı")
print(json.dumps({"M2": M2, "M3": M3, "improved": S["shots_improved_ssim_gray"], "worse": S["shots_worse_ssim_gray"], "DEV-011": d11["status"]}, ensure_ascii=False))
