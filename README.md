# Tersine mühendislik sonuçları: "Bu Gökdelenin Tepesinde Neden 660 Tonluk Top Var"

Bu repo tek bir referans videonun tersine mühendislik **sonuçlarını** içerir.
Sonuçları üreten motor (araçlar, şemalar, agent tanımları):
https://github.com/rarnazan/tersinem-hendislik

> Durum: **FAZ 6 iterasyon 2 tamam: DEV-009/004/010 düzeldi, DEV-005 kısmi, DEV-003 geri alındı (SSIM gri 0.217→0.238, PSNR 13.95→14.27 dB, palet 29.07→25.43)**.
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

## Yeniden üretilen video

`output/render_silent.mp4`: iterasyon 2 sonrası yeniden üretim (720x1280, 30 fps, 55.5 sn, sessiz). Görüntüler DNA parametrelerinden Python/Pillow ile çizildi; referans videodan kare kullanılmadı. Referansın sesi telif nedeniyle eklenmedi.
