# Tersine mühendislik sonuçları: "Bu Gökdelenin Tepesinde Neden 660 Tonluk Top Var"

Bu repo tek bir referans videonun tersine mühendislik **sonuçlarını** içerir.
Sonuçları üreten motor (araçlar, şemalar, agent tanımları):
https://github.com/rarnazan/tersinem-hendislik

> Durum: **FAZ 6 iterasyon 3 tamam: yeniden üretim Three.js 2.5D'ye taşındı (gri SSIM 0.238→0.293; ffmpeg SSIM, PSNR ve palet biraz kötüleşti)**.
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
| `dna/camera_dna.json` | in_progress | 36 | 17 | 10 | 8 |
| `dna/character_dna.json` | complete | 20 | 18 | 9 | 8 |
| `dna/editing_dna.json` | complete | 16 | 24 | 8 | 8 |
| `dna/environment_dna.json` | in_progress | 62 | 21 | 10 | 9 |
| `dna/event_dna.json` | complete | 54 | 10 | 6 | 7 |
| `dna/lighting_dna.json` | complete | 14 | 13 | 7 | 7 |
| `dna/motion_dna.json` | complete | 16 | 20 | 11 | 9 |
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
| `output/render_three_silent.mp4` | 3 | Three.js 0.187.0, headless Chromium (SwiftShader WebGL2): 3D ortam ve ışık, kameraya bakan 2D karakter kartları |
| `output/render_silent.mp4` | 2 | Python + Pillow: düz 2.5D taslak |

Three.js renderer'ın kodu `reconstruction/threejs/` altında (`npm install` sonra `node render.mjs`).

Ölçümler (`tools/compare.py`, referansa karşı):

| Ölçüm | İterasyon 2 | İterasyon 3 |
|---|---|---|
| SSIM (gri) | 0.238 | 0.293 |
| SSIM (ffmpeg) | 0.455 | 0.453 |
| PSNR | 14.27 dB | 13.45 dB |
| Renk paleti mesafesi (düşük daha iyi) | 25.43 | 28.97 |
| Hareket enerjisi korelasyonu | 0.780 | 0.808 |

Genel görüntü düzeni referansa yaklaştı (25 sahnenin 22'sinde gri SSIM arttı). Ancak 3D ayrıntı referansla hizalı olmadığı için ffmpeg SSIM, PSNR ve palet biraz geriledi (DEV-015). Ayrıntılar: `validation/validation_report.json`, `validation/deviations.json`.
