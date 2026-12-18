# Tersine mühendislik sonuçları: "Bu Gökdelenin Tepesinde Neden 660 Tonluk Top Var"

Bu repo tek bir referans videonun tersine mühendislik **sonuçlarını** içerir.
Sonuçları üreten motor (araçlar, şemalar, agent tanımları):
https://github.com/rarnazan/tersinem-hendislik

> Durum: **FAZ 6 iterasyon 5 tamam: kamera yolu, karakter eğrileri, yağmur ve şimşek eklendi; hareket oranı arka plan 0,33→0,53, karakter 0,22→0,47**.
> Referans video ve çıkarılan kareler bu repoda yoktur.

## Referans
| Özellik | Değer (ölçülen) |
|---|---|
| Format | 720×1280 (9:16), 30 fps, h264 + AAC |
| Süre | 55.5 sn, 1665 kare |
| Sahne | 25 (24 düz kesim; araç 26 buldu, kare 409 yanlış pozitif — `analysis/shots.json` → `corrections`) |
| Anlatım | Türkçe, 139 kelime, 156 kelime/dk (konuşma süresine göre 180) |
| Ses | -13 LUFS, sessizlik yok, alçak frekanslı müzik altlığı |

## DNA dosyaları
| Dosya | Durum | Bileşen | Gözlem | Çıkarım | Bilinmeyen |
|---|---|---|---|---|---|
| `dna/audio_dna.json` | complete | 8 | 15 | 7 | 6 |
| `dna/camera_dna.json` | in_progress | 40 | 21 | 13 | 10 |
| `dna/character_dna.json` | complete | 21 | 19 | 10 | 9 |
| `dna/editing_dna.json` | complete | 16 | 24 | 8 | 8 |
| `dna/environment_dna.json` | in_progress | 65 | 24 | 11 | 10 |
| `dna/event_dna.json` | complete | 54 | 10 | 6 | 7 |
| `dna/lighting_dna.json` | complete | 14 | 13 | 7 | 7 |
| `dna/motion_dna.json` | complete | 19 | 23 | 12 | 10 |
| `dna/narrative_dna.json` | complete | 26 | 12 | 7 | 6 |
| `dna/physics_dna.json` | complete | 14 | 19 | 14 | 12 |
| `dna/process_dna.json` | complete | 17 | 10 | 9 | 8 |
| `dna/style_dna.json` | complete | 9 | 14 | 6 | 7 |
| `dna/timing_dna.json` | complete | 15 | 18 | 8 | 7 |

## Klasörler
- `analysis/` — ölçüm araçlarının çıktıları (probe, sahne, hareket enerjisi, ses, palet, transkript, gözlemler)
- `analysis/scripts/` — agent'ların ölçüm için yazdığı betikler ve küçük veri dosyaları (kanıtların yeniden üretilebilmesi için)
- `dna/` — 13 uzman agent'ın çıktısı; her dosyada `observations` / `inferences` / `unknowns` / `components`
- `reconstruction/available_tools.json` — yeniden üretimde kullanılabilecek araçlar

Güven seviyeleri: `measured` > `observed` > `inferred_high` > `inferred_low` > `hypothesis`.

## Yeniden üretim
`reconstruction/scenes/` içindeki betikler (`build_params.py`, `render.py`, `build_manifest.py`) DNA ve mekanizma
dosyalarından parametre okuyarak videoyu Python + Pillow + ffmpeg ile **mekanizma düzeyinde** yeniden üretir
(3D motor yok; ortamlar 2.5D proxy). Çıkan video referansın görüntüsünü birebir vermez; ölçümler `validation/metrics.json`'da.
Render videoları (referanstan kopyalanan ses içerdiği için) bu repoda yoktur.

## Yeniden üretilen videolar

Her iki video da 720x1280, 30 fps, 55.5 sn ve sessizdir. Görüntüler DNA parametrelerinden çizildi; referans videodan kare kullanılmadı. Referansın sesi telif nedeniyle eklenmedi.

| Dosya | İterasyon | Renderer |
|---|---|---|
| `output/render_three_silent.mp4` | 5 | Three.js 0.187.0, headless Chromium (SwiftShader WebGL2): 3D ortam ve ışık, kameraya bakan 2D karakter kartları, karakter eylemleri, ölçülen kamera yolu, ölçülen karakter eğrileri, yağmur ve şimşek |
| `output/render_silent.mp4` | 2 | Python + Pillow: düz 2.5D taslak |

(Önceki Three.js sürümleri git geçmişinde: iterasyon 3 `8d4264f`, iterasyon 4 `723ddab`.)
Three.js renderer'ın kodu `reconstruction/threejs/` altında (`npm install` sonra `node render.mjs`).

Ölçümler (`tools/compare.py`, referansa karşı):

| Ölçüm | İter. 2 | İter. 3 | İter. 4 | İter. 5 |
|---|---|---|---|---|
| SSIM (gri) | 0.238 | 0.293 | 0.293 | 0.294 |
| SSIM (ffmpeg) | 0.455 | 0.453 | 0.453 | 0.450 |
| PSNR | 14.27 dB | 13.45 dB | 13.45 dB | 13.46 dB |
| Renk paleti mesafesi (düşük daha iyi) | 25.43 | 28.97 | 28.71 | 29.06 |
| Hareket enerjisi korelasyonu | 0.780 | 0.808 | 0.806 | 0.900 |

Hareket oranları (çıktı / referans, kaba ölçüm: `analysis/scripts/iter5/motion_ratio.py`, 180x320 gri kare farkı):

| | İter. 4 | İter. 5 |
|---|---|---|
| Arka plan | 0.33 | 0.53 |
| Karakter bölgesi | 0.22 | 0.47 |
| Hareketli piksel | 0.25 | 0.53 |

Video hâlâ referansın hareketinin yaklaşık yarısında. Referansın hareket enerjisinin ~%30'u açıklanamıyor (doku titremesi, sıkıştırma gürültüsü, 3B gölgelendirme değişimi). Yağmurun hareket oranına katkısı gri SSIM'i hafif düşürüyor (DEV-018). Ayrıntılar: `validation/iter5_energy_budget.json`, `validation/iter5_ablation.json`, `validation/deviations.json`.
