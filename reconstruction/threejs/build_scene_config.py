#!/usr/bin/env python3
"""DNA -> reconstruction/threejs/scene_config.json (Three.js sahnesinin 3D'ye özgü parametreleri).

Her değer {value, confidence, source, note}. DNA'da olmayan değerler `hypothesis` olarak işaretlenir
(O-4: varsayılan olarak kullanılabilir, manifestte işaretlenir). Zamanlama/kesim/kamera dolly/sarsıntı/
salınım/sayaç/altyazı/küre ekran konumları burada DEĞİL: params.json + timeline.json'dan gelir.
"""
import json, math, os, statistics

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
dna = lambda n: json.load(open(os.path.join(ROOT, f"dna/{n}_dna.json"), encoding="utf-8"))
comp = lambda d, cid: next(c for c in d["components"] if c["id"] == cid)

env, cam, lgt, sty, chr_ = dna("environment"), dna("camera"), dna("lighting"), dna("style"), dna("character")

# 1) karakter derinliği / arka plan derinliği: dolly paralaks bantlarından (CAM-INF-002)
#    ln(S_top)/ln(S_mid) = D_mid/D_top (kamera ötelemesi dz küçükken). Yalnız reliable_points==4 ve S_mid>1.02 shotlar.
ratios, used = [], []
for c in cam["components"]:
    if not c["id"].startswith("CAM-SHOT-"):
        continue
    p = c["parameters"]
    b = (p.get("band_scale_top_mid_low") or {}).get("value")
    if b and (p.get("reliable_points") or {}).get("value") == 4 and b[1] > 1.02 and b[0] <= b[1]:
        ratios.append(math.log(max(b[0], 1.0)) / math.log(b[1]))
        used.append(c["id"])
depth_ratio = statistics.median(ratios)

sph_d = comp(env, "ENV-PROP-001")["parameters"]["world_diameter_label"]["value"]
key = comp(lgt, "LGT-KEY-001")["parameters"]
shade = comp(sty, "STY-SHADE-002")["parameters"]
struct = comp(sty, "STY-STRUCT-001")["parameters"]
amb = comp(lgt, "LGT-AMB-001")["parameters"]
rule3 = comp(cam, "CAM-RULE-003")["parameters"]

H = lambda v, note, src=None: {"value": v, "confidence": "hypothesis", "source": src, "note": note}

cfg = {
    "generator": "reconstruction/threejs/build_scene_config.py",
    "sphere_world_diameter_m": {"value": sph_d, "confidence": "observed", "source": "ENV-PROP-001.world_diameter_label",
                                "note": "küre derinliği = (çap/2)·f_px / r_px (ENV-SPH-NNN ölçülen r ile)"},
    "char_depth_over_sphere_depth": {"value": round(depth_ratio, 4), "confidence": "inferred_low",
                                     "source": [f"{u}.band_scale_top_mid_low" for u in used],
                                     "note": f"ln(S_top)/ln(S_mid) medyanı, n={len(ratios)} değer={[round(r, 3) for r in ratios]}; üst bant=küre/arka duvar varsayımı"},
    "vfov_deg": H(45.0, "CAM-PERSP-001.fov_deg=null (hypothesis); FOV yalnız derinlik/paralaks ölçeğini etkiler, ekran yerleşimi ölçülen kesirlerden", "CAM-PERSP-001"),
    "horizon_y_frac": {"value": sum(rule3["horizon_y"]["value"]) / 200.0, "confidence": rule3["horizon_y"]["confidence"], "source": "CAM-RULE-003.horizon_y",
                       "note": "kamera eğimi = atan((h-0.5)·H/f) yukarı (göz hizası-hafif alt açı)"},
    "high_angle_pitch_deg": H(-50.0, "CAM-RULE-003.exceptions SHOT-003 'yüksek açı' (observed); açı değeri ölçülmedi", "CAM-RULE-003"),
    "key_light": {"direction_text": key["direction_screen"]["value"], "direction_confidence": key["direction_screen"]["confidence"],
                  "dir_vector_cam_space": H([-0.8, 0.9, 0.7], "Ölçümle seçildi, LGT-KEY-001 metniyle ('arka-sağ-üst', inferred_low) ÇELİŞİR. Denemeler (örnek kareler, analysis/scripts/iter3/sample_eval.py, gri SSIM): arka-sağ-üst [0.55,1,-0.9] küre ön yüzünü kararttı (düşük); ön taraf x taraması +0.5 -> 0.1929, 0 -> 0.2024, -0.4 -> 0.2196, -0.8 -> 0.2328. Bağımsız doğrudan ölçüm (analysis/scripts/iter3/light_dir.py, validation/iter3_light_direction.json): referansta altın maske içi parlaklık soldan sağa azalıyor, corr(x,luma) çatı shotlarında -0.128 (6/6 shot sol parlak), iç mekânda -0.147 (15 shotun 13'ü). Yani yaygın gölgelendirme ışığın ekran-SOLUNDAN geldiğini gösteriyor; DNA metnindeki 'sağ-üst' speküler gözlemiyle uyuşmuyor. Açı ölçülmedi (LGT unknowns)", "LGT-KEY-001"),
                  "dir_vector_cam_space_interior": H([-0.5, 0.35, 1.0], "İç mekân (gözlem katı, gişe) ana ışık yönü DNA'da yok: LGT-KEY-001 yalnız k93-503 dış mekân güneşi; iç mekân LGT-AMB-001 + LGT-PRAC-001 (tavan ışıkları). Daha alçak/önden ışık: referans altın maske dikey parlaklık eğimi ~0 (corr(y,luma) iç mekân -0.038; dış yön [-0.8,0.9,0.7] ile render -0.409, bu değerle -0.301; scratchpad ldpng). Örnek karelerde (83) iç mekân shotlarında gri SSIM ort. +0.03, yerel SSIM ~nötr; aynı değer çatı shotlarında gri SSIM'i düşürdüğü için dış mekâna uygulanmadı (validation/iter3_trials.json R5)", "LGT-PRAC-001"),
                  "shadow_edge": key["shadow_edge"]["value"], "shadow_edge_confidence": key["shadow_edge"]["confidence"],
                  "source": "LGT-KEY-001"},
    "cast_shadows_env": {"value": shade["cast_shadows"]["value"], "confidence": shade["cast_shadows"]["confidence"], "source": "STY-SHADE-002.cast_shadows"},
    "character_cast_shadow": {"value": struct["character_cast_shadow"]["value"], "confidence": struct["character_cast_shadow"]["confidence"], "source": "STY-STRUCT-001"},
    "character_lit": {"value": False, "confidence": "measured", "source": "LGT-CHAR-001.directional_shading / lighting_response", "note": "MeshBasicMaterial (ışıksız)"},
    "env_material_model": {"value": "MeshStandardMaterial", "confidence": shade["model"]["confidence"], "source": "STY-SHADE-002.model (PBR benzeri stilize 3D)"},
    "gold_roughness_metalness": H([0.4, 0.25], "STY-SHADE-002.roughness_metalness=null; 'metalik altın, speküler parlama' gözlemi; ortam haritası (IBL) olmadığından yüksek metaliklik küreyi karartıyor -> 0.25", "STY-SHADE-002"),
    "default_roughness_metalness": H([0.8, 0.0], "ortam yüzeyleri için", "STY-SHADE-002"),
    "light_intensity": H({"key": 2.5, "hemi": 1.2}, "LGT unknowns: yoğunluk geri çıkarılamaz; luma hedefi shot başı derecelendirme kazancıyla (MEC-LGT-001, params.grade) eşlenir", "LGT-EXP-*"),
    "interior_ambient_hue": {"value": amb["ambient_hue"]["value"], "confidence": amb["ambient_hue"]["confidence"], "source": "LGT-AMB-001.ambient_hue + ENV-LOC-002.walls",
                             "use_navy_hue": True,
                             "note": "hemisfer gök rengi = baskın lacivertin tonu (max kanal 255, %20 beyaz); duvar albedosu = baskın lacivert (sıcak ortalama ile karıştırılmadan). Gerekçe: iter3 ilk test karelerinde mavi piksel oranı ölçümü (analysis/scripts/iter3/color_check.py) SHOT-013/023/001'de ref 0.37/0.34/0.28 iken 0.03/0.04/0.02"},
    "sphere_label": {"elev_over_r": {"value": 0.34, "confidence": "inferred_low", "source": "CAM-RULE-002.background_anchor (yazı y %20-35) + ENV-SPH medyan cy~0.37H, r~0.28H",
                                     "note": "(0.37-0.275)/0.28; shot başına yazı konumu ölçülmedi"},
                     "phi_len": H(1.6, "etiket kabuğu açısal genişliği (rad); yazı genişliği ~1.05R (f765 görsel)"),
                     "theta_len": H(0.4, "etiket kabuğu açısal yüksekliği (rad)")},
    "exterior_sky_light_from_palette": H(True, "dış mekân hemisfer gök rengi = shot baskın mavi rengi (render #3'te sıcak ortalama renkten türetiliyordu; mavi kazanç 1.4 sınırına takılıyordu: render_log rawGain)"),
    "interior_hemi_factor": H(1.5, "iç mekân mavi ortam ışığı çarpanı (LGT-AMB-001 mavi ortam, observed); yoğunluk ölçülmedi"),
    "atmospheric_perspective": {"value": shade["atmospheric_perspective"]["value"], "confidence": shade["atmospheric_perspective"]["confidence"],
                                "source": "STY-SHADE-002", "fog_far_over_ref_depth": H(6.0, "sis mesafesi ölçülmedi")},
    "exterior_ref_depth_m": H(400.0, "dış mekân kule derinliği; ölçek yalnız paralaksı etkiler", "ENV-LOC-003/004/006"),
    "street_camera_height_m": H(1.6, "SHOT-012 sokak kamerası yüksekliği ölçülmedi", "ENV-LOC-005"),
    "fg_depth_factors": H({"table": 0.72, "models": 0.8, "booth_counter": 0.8, "booth_sign": 0.85, "info_props": 1.12, "board": 1.02, "chips": 1.3},
                          "ENV-LAYER-001/002 katman SIRASI gözlendi (FG/MG/BG); oranlar ölçülmedi. Karakter kartı derinliği=1.0", "ENV-LAYER-001"),
    "fg_occlusion": {"value": {"occluders": ["ENV-SET-001 ahşap masa + maketler + vantilatör (SHOT-007..009; ENV-LAYER-002 FG)",
                                             "ENV-PROP-016 gişe tezgâhı + üst şerit + BİLET tabelası + MERAK ETMEYİN plakası (SHOT-024..026; ENV-LAYER-001 FG)"],
                               "method": "FG örtücüler katman 1'de yalnız-derinlik geçişiyle derinlik tamponuna yazılır; karakter kartı (Dc) derinlik testli çizilir"},
                     "front_roles_by_shot": {"SHOT-024": ["turist"]},
                     "confidence": "observed",
                     "source": ["ENV-LAYER-001.foreground", "ENV-LAYER-002.foreground", "ENV-OBS-010 (patron tezgâh arkasında)", "EVT-EVENT-020 (önde turist kuyruğu)",
                                "EVT-EVENT-007 (patron masada maketin arkasında)", "ENV-OBS-011 (SHOT-025 ters açı: turistler tezgâhın arkasında, pencere önünde)"],
                     "note": "SHOT-024'te turistler tezgâhın önünde (örtülmez), patron arkasında. CHR-OBS-012 dolly ölçek oranları (turist x1.86, levha x1.94, patron x1.70) farklı derinlikleri gösterir; tek kart derinliği (Dc) bu farkı üretmez (bilinen kalan sapma)."},
    "floor_height_clamp_m_over_char_depth": H([0.15, 0.6], "zemin yüksekliği karakter ayak noktasından; kesik (masa/gişe arkası) shotlarda sınırlandı"),
    "sphere_plate_count": {"value": 22, "confidence": "hypothesis", "source": "ENV-PROP-001.geometry ('yatay altın plaka katmanları', observed); sayı ölçülmedi; render.py bant periyodu r/11 ile aynı"},
    "sphere_groove_inset": H(0.985, "plaka arası oluk derinliği (yarıçap oranı); ölçülmedi. 0.95 denemesi örnek karelerde yerel SSIM'i düşürdü (faz uyumsuz doku)"),
    "rain_segments": H(170, "render.py ile aynı yoğunluk (iter2)", "ENV-LOC-004/005"),
}
json.dump(cfg, open(os.path.join(os.path.dirname(__file__), "scene_config.json"), "w"), ensure_ascii=False, indent=1)
print("scene_config.json depth_ratio", round(depth_ratio, 4), used)
