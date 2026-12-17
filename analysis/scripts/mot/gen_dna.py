#!/usr/bin/env python3
"""dna/motion_dna.json üretici (MOTION agent). Sayılar analysis/scripts/mot/data/ altındaki ölçüm dosyalarından okunur.
Kareler: ffmpeg -i input/reference.mp4 -vsync 0 -start_number 0 -q:v 2 <D>/%05d.jpg  (720x1280, 1665 kare);
ölçüm betiklerindeki D yolu bu klasörü göstermelidir."""
import json, os
R = '/home/user/tersinem-hendislik'
P = 'analysis/scripts/mot/'
DD = os.path.join(R, P, 'data')
J = lambda n: json.load(open(os.path.join(DD, n)))
ev = lambda src, ref, note=None: ({'source': src, 'ref': ref, 'note': note} if note else {'source': src, 'ref': ref})
pm = lambda v, c, unit=None, rng=None, curve=None: {k: x for k, x in
     dict(value=v, confidence=c, unit=unit, range=rng, curve=curve).items() if x is not None}
FR = lambda f: f'analysis/frames/all/f_{f - f % 3:06d}.png'

def samples(fn, key, step, a=None, b=None, extra=()):
    out = []
    for r in J(fn):
        f = r['frame']
        if (a is None or f >= a) and (b is None or f <= b) and (f - (a or 0)) % step == 0 and key in r:
            s = {'frame': f, 'value': r[key]}
            for e in extra:
                if e in r: s[e] = r[e]
            out.append(s)
    return out

cnt = J('counter_values.json'); cfit = J('counter_fit.json'); cvb = J('counter_vs_ball.json')
b13, b14, b15 = J('s13_ball_fit.json'), J('s14_ball_fit.json'), J('s15_ball_fit.json')
half = J('s13_half_fit.json'); sway = J('s09_sway_fit.json'); bend = J('s19_bend_fit.json')
chips = J('s10_chips.json'); chipfit = J('s10_chips_fit.json')
step = J('s17_step_fit.json'); brise = J('s18_board_rise_fit.json'); bfall = J('s18_board_fall_fit.json')
leanfit = J('s18_lean_fit.json'); cap = J('cappop.json'); capfit = J('cappop_fit_p75.json'); capmed = J('cappop_fit_med.json')
lip = J('lipsync.json')
extrema = [716.3, 758.5, 800.7, 846.7, 893.1]
period_global = round((extrema[-1] - extrema[0]) / 2, 1)

obs = [
 {'id': 'MOT-OBS-001', 'statement': "Animasyon 'on ones': motion_energy unique_frame_ratio 0.9994, holds=[]; efektif animasyon fps 29.98. Karakter ağız şekilleri ise 1-3 kare tutuluyor (SHOT-020/023 açık-kapalı koşu medyanı 2 kare).",
  'evidence': [ev('tool', 'analysis/motion_energy.json', 'unique_frame_ratio, holds'), ev('tool', P + 'data/lipsync.json', 'open_closed_run_median_frames')], 'confidence': 'measured'},
 {'id': 'MOT-OBS-002', 'statement': 'SAPMA sayacı her kare okundu (k710-776): 34 cm sabit k710-716, k717=35 ilk artış, k746=91 renk sarı→kırmızı, k754=100 ve k776 sonuna kadar 100. Kare başına artış 1→2-3 (k727-745)→1 (k747-753).',
  'evidence': [ev('tool', P + 'data/counter_values.json', 'kare kare değer'), ev('frame', FR(711)), ev('frame', FR(747)), ev('frame', FR(753))], 'confidence': 'measured'},
 {'id': 'MOT-OBS-003', 'statement': f"Sayaç eğrisi (k716-754, 38 kare) cubic-bezier{tuple(cfit['best_fit']['cubic_bezier'])} rmse {cfit['best_fit']['rmse']}; ease-in-out preset rmse {cfit['preset_rmse']['ease-in-out']}, linear {cfit['preset_rmse']['linear']}.",
  'evidence': [ev('tool', P + 'data/counter_fit.json', 'tools/fit_easing.py çıktısı')], 'confidence': 'measured'},
 {'id': 'MOT-OBS-004', 'statement': f"660 TON küresi SHOT-013/014/015'te yatay salınıyor ('TON' yazısı NCC takibi, statik tabela/zemin yazısına göre ve ölçeğe bölünerek kamera dolly'si çıkarıldı). Uç noktalar (parabol tepe): {extrema} (max, min, max, min, max). Yarım periyotlar 42.2, 42.3, 46.0, 46.4 kare; global periyot ≈ {period_global} kare ({round(period_global/30,2)} s).",
  'evidence': [ev('tool', P + 'data/s13_ball.json'), ev('tool', P + 'data/s14_ball.json'), ev('tool', P + 'data/s15_ball.json'), ev('frame', FR(710)), ev('frame', FR(758)), ev('frame', FR(801))], 'confidence': 'measured'},
 {'id': 'MOT-OBS-005', 'statement': f"Shot bazlı sinüs uydurma (fit_osc.py): SHOT-013 P={b13['period_frames']} kare, A={b13['amplitude_at_start']} kare gen., r2={b13['r2']}; SHOT-014 P={b14['period_frames']}, A={b14['amplitude_at_start']}, r2={b14['r2']}; SHOT-015 P={b15['period_frames']}, A={b15['amplitude_at_start']}, r2={b15['r2']}. Sönüm parametresi her shot'ta ≈0 veya hafif negatif (genlik azalmıyor).",
  'evidence': [ev('tool', P + 'data/s13_ball_fit.json'), ev('tool', P + 'data/s14_ball_fit.json'), ev('tool', P + 'data/s15_ball_fit.json')], 'confidence': 'measured'},
 {'id': 'MOT-OBS-006', 'statement': f"Top yarım salınımı (k716→758) easing: cubic-bezier{tuple(half['best_fit']['cubic_bezier'])} rmse {half['best_fit']['rmse']} (ease-in-out preset {half['preset_rmse']['ease-in-out']}) — sinüs yarım dalgası.",
  'evidence': [ev('tool', P + 'data/s13_half_fit.json')], 'confidence': 'measured'},
 {'id': 'MOT-OBS-007', 'statement': f"Sayaç ilerlemesi ile topun yer değiştirmesi k716-754 arasında Pearson r={cvb['pearson_counter_vs_ball_disp']}; ortalama ilerleme farkı {cvb['mean_abs_progress_diff']}. Sayaç 100'e k754'te, top dip noktasına k758.5'te varıyor.",
  'evidence': [ev('tool', P + 'data/counter_vs_ball.json')], 'confidence': 'measured'},
 {'id': 'MOT-OBS-008', 'statement': 'motion_energy, SHOT-013 ve SHOT-014 içinde top hızıyla r=0.93/0.95 korelasyonlu (sahnedeki hareket enerjisinin baskın kaynağı top). SHOT-015\'te r=0.03; oradaki k846 tepe patron yüz değişimi (k843-849).',
  'evidence': [ev('tool', 'analysis/motion_energy.json', 'energy dizisi'), ev('tool', P + 'data/s15_ball.json'), ev('frame', FR(846))], 'confidence': 'measured'},
 {'id': 'MOT-OBS-009', 'statement': f"SHOT-009 esnek (yeşil çizgili) maket salınıyor: eğim tepe değerleri +10.4° (k450), -16.7° (k474), +15.7° (k496); sönümlü sinüs uydurma P={sway['period_frames']} kare ({sway['period_s']} s), başlangıç genliği {sway['amplitude_at_start']}°, büyüme λ={round(sway['decay_per_frame'],4)}/kare (negatif = genlik büyüyor), r2={sway['r2']}. Hareket k440 civarı başlıyor.",
  'evidence': [ev('tool', P + 'data/s09_sway.json'), ev('tool', P + 'data/s09_sway_fit.json'), ev('frame', FR(450)), ev('frame', FR(474)), ev('frame', FR(498))], 'confidence': 'measured'},
 {'id': 'MOT-OBS-010', 'statement': f"SHOT-019 maketi: kule tepe x'i 0.633'te sabit (k1104-1136), k1137-1150 arasında 0.729'a eğiliyor (sağa), k1160'a kadar tutuyor, sonra yavaş geri dönüyor (k1168 0.710). Turuncu top mutlak x≈0.632-0.638 sabit kalıyor; kule eksenine göre ofseti +0.012 → -0.048. Eğilme easing cubic-bezier{tuple(bend['best_fit']['cubic_bezier'])} rmse {bend['best_fit']['rmse']} (ease-out/ease).",
  'evidence': [ev('tool', P + 'data/s19_maket.json'), ev('tool', P + 'data/s19_bend_fit.json'), ev('frame', FR(1136)), ev('frame', FR(1150))], 'confidence': 'measured'},
 {'id': 'MOT-OBS-011', 'statement': 'SHOT-017 (denge tahtası, iki kişi): patron k975-995 tahtaya çıkıyor — kafa x 0.239→0.320, y 0.443→0.378 (ease-out, rmse 0.009). k996-1035 tahta açısı -3…+1° (yatay), patron dik. Mühendisin sol kolu k1024-1029 bükük, k1030-1031 uzanıyor, k1032-1039 patronun sağ yanına temas; geri çekme (wind-up) görülmüyor. Tahta açısı k1036 +1.5° → k1046 +10.7° (sağ uç aşağı); patron kafası k1035-1046 0.306→0.274 sola kayıyor; mühendis gövde merkezi k1040-1046 0.69→0.80 sağa (itme sonrası geri adım).',
  'evidence': [ev('tool', P + 'data/s17_board.json'), ev('tool', P + 'data/s17_lean.json'), ev('tool', P + 'data/s17_step_fit.json'), ev('frame', FR(1030)), ev('frame', FR(1036)), ev('frame', FR(1044))], 'confidence': 'measured'},
 {'id': 'MOT-OBS-012', 'statement': f"SHOT-018 (patron tek, denge tahtası): tahta açısı k1047 +13.5° → tepe +24.3° (k1061) → k1097 +3.3° (sönüyor, tekrar karşı yöne geçmiyor). Yükselme easing cubic-bezier{tuple(brise['best_fit']['cubic_bezier'])} (ease-out, rmse {brise['best_fit']['rmse']}); iniş cubic-bezier{tuple(bfall['best_fit']['cubic_bezier'])} (ease-in-out, rmse {bfall['best_fit']['rmse']}). Patron eğilmesi (kafa−tahta merkezi vektörünün düşeyle açısı) -1.3° → -0.4° (k1053, ters yöne küçük kıpırdama) → -7.1° (k1069-1071) → -3.5…-4.2° (k1092-1103); tahta eğimine zıt yönde.",
  'evidence': [ev('tool', P + 'data/s18_board.json'), ev('tool', P + 'data/s18_lean.json'), ev('tool', P + 'data/s18_lean_fit.json'), ev('frame', FR(1061)), ev('frame', FR(1071)), ev('frame', FR(1100))], 'confidence': 'measured'},
 {'id': 'MOT-OBS-013', 'statement': "Board sahnesinde (SHOT-017/018) küre 'TON' yazısı yalnızca dolly kaynaklı yavaş kayma gösteriyor (SHOT-017 x 0.600→0.615; SHOT-018 0.632→0.667→0.656); SHOT-013-015'teki ±0.2 genlikli salınım yok.",
  'evidence': [ev('tool', P + 'data/s17_ton.json'), ev('tool', P + 'data/s18_ton.json')], 'confidence': 'measured'},
 {'id': 'MOT-OBS-014', 'statement': f"SHOT-010 yıl tabelaları (direkli, zemine basan çipler) sağdan sola sabit hızla kayıyor: ortalama -11.62 px/kare (σ 0.37) = -0.0161 kare gen./kare = -0.484 kare gen./s; k505-511'de 6→11 px rampa, k600-604'te 11→7 px yavaşlama; toplam -1139 px (1.58 kare genişliği). Easing: linear rmse {chipfit['preset_rmse']['linear']}. Aynı karelerde küre/korkuluk bandı ≈0 px/kare (toplam -37 px), zemin bandı -12…-21 px/kare.",
  'evidence': [ev('tool', P + 'data/s10_chips.json'), ev('tool', P + 'data/s10_rail.json'), ev('tool', P + 'data/s10_floor.json'), ev('tool', P + 'data/s10_chips_fit.json'), ev('frame', FR(504)), ev('frame', FR(600))], 'confidence': 'measured'},
 {'id': 'MOT-OBS-015', 'statement': 'SHOT-010 patron parmak ucu yürüyüşü ekran merkezinde kalıyor (kafa x trend 0.0044/s); kafa y\'de periyodik tek-karelik çökme tepeleri k521, 529, 537, 544, 552, 560, 568, 576, 583, 591, 599 (≈7.8 kare aralık = 3.85 adım/s), genlik ≈0.010 kare yüksekliği. Bacaklar sırayla değişiyor.',
  'evidence': [ev('tool', P + 'data/s10_head.json'), ev('frame', FR(521)), ev('frame', FR(529))], 'confidence': 'measured'},
 {'id': 'MOT-OBS-016', 'statement': f"Konuşan karakterlerde kafa konumu (dolly trendi çıkarılmış) artık std: SHOT-020 {lip['s20_mouth.json']['head_y_resid_std_headwidths']}, SHOT-023 {lip['s23_mouth.json']['head_y_resid_std_headwidths']}, SHOT-005 {lip['s05_mouth.json']['head_y_resid_std_headwidths']} kafa genişliği (y); x için {lip['s20_mouth.json']['head_x_resid_std_headwidths']}/{lip['s23_mouth.json']['head_x_resid_std_headwidths']}/{lip['s05_mouth.json']['head_x_resid_std_headwidths']}. Yani <%1 kafa genişliği; ölçülebilir idle salınım yok.",
  'evidence': [ev('tool', P + 'data/lipsync.json'), ev('frame', FR(1320)), ev('frame', FR(1200))], 'confidence': 'measured'},
 {'id': 'MOT-OBS-017', 'statement': f"Ağız açıklığı vekili (yüz alt bölgesi koyu piksel oranı) ses RMS ile: SHOT-023 en iyi r={lip['s23_mouth.json']['best_corr']} (gecikme {lip['s23_mouth.json']['best_lag_frames']} kare), SHOT-020 r={lip['s20_mouth.json']['best_corr']} (gecikme +{lip['s20_mouth.json']['best_lag_frames']}). Alıntı repliklerinde ağız değişimi {lip['s23_mouth.json']['mouth_changes_per_s']}–{lip['s20_mouth.json']['mouth_changes_per_s']} /s; ağız şekilleri 1-3 kare tutuluyor (k1310-1312 açık, k1328-1332 açık, k1353 açık). SHOT-026'da r={lip['s26_mouth.json']['best_corr']} (kamera hareketi + gülümseme ifadesi).",
  'evidence': [ev('tool', P + 'data/lipsync.json'), ev('tool', P + 'data/s23_mouth.json'), ev('tool', P + 'data/s20_mouth.json'), ev('frame', FR(1311)), ev('frame', FR(1332))], 'confidence': 'measured'},
 {'id': 'MOT-OBS-018', 'statement': f"Altyazı pop: {cap['n_words']} kelimede değişim karesinden itibaren genişlik/nihai oranı medyan {cap['median_width_ratio_by_frame'][:5]}, p75 {cap['p75'][:5]}; yükseklik medyan {cap['median_height_ratio_by_frame'][:5]}. Kare 3'te 1.0'a oturuyor. p75 eğrisi cubic-bezier{tuple(capfit['best_fit']['cubic_bezier'])} rmse {capfit['best_fit']['rmse']} (ease-out preset {capfit['preset_rmse']['ease-out']}).",
  'evidence': [ev('tool', P + 'data/cappop.json'), ev('tool', P + 'data/cappop_fit_p75.json'), ev('tool', P + 'data/cappop_fit_med.json'), ev('frame', FR(102))], 'confidence': 'measured'},
 {'id': 'MOT-OBS-019', 'statement': 'motion_energy kesim dışı tepeleri hareketlerle eşleşiyor: k200-206 disk istifleme (SHOT-003), k409 deprem sarsıntısı (SHOT-007), k627/630 şimşek (SHOT-011), k690-707 ağaç devrilmesi (SHOT-012), k846 patron yüz değişimi (SHOT-015), k1620-1658 final korku yüzü + kamera geri çekilmesi (SHOT-026). Diğer 25 tepe kesim karesi.',
  'evidence': [ev('tool', 'analysis/motion_energy.json', 'peaks'), ev('tool', 'analysis/shots.json')], 'confidence': 'measured'},
 {'id': 'MOT-OBS-020', 'statement': "Mühendis (beyaz baretli) yüzü için beyaz-blob ağız ölçümü güvenilmez: baret de beyaz, SHOT-019'da kareler %91 değişmez, SHOT-005 r=0.09.",
  'evidence': [ev('tool', P + 'data/s19_mouth.json'), ev('tool', P + 'data/s05_mouth.json'), ev('frame', FR(300))], 'confidence': 'measured'},
]

inf = [
 {'id': 'MOT-INF-001', 'statement': "Kamera ve karakter hareketi ayrı katmanlar: kamera her shot'ta sabit hızlı doğrusal dolly-in (CAM-RULE-001, ~4.35 %/s, easing yok); karakter/nesne hareketleri bunun üstüne eklenen, kendi easing'i olan yerel animasyonlar (sayaç ease-in-out, top sinüs, tahta ease-out/ease-in-out, maket ease-out). Bu DNA'daki tüm konumlar statik referansa göre ve ölçeğe bölünerek kamera etkisi çıkarılmış değerlerdir.",
  'based_on': ['MOT-OBS-004', 'MOT-OBS-010', 'MOT-OBS-012', 'CAM-RULE-001'], 'confidence': 'inferred_high'},
 {'id': 'MOT-INF-002', 'statement': "Sayaç değeri bağımsız bir tween değil, topun yer değiştirmesine bağlı bir sürücü (r=0.993): 34→100 cm, topun tepe→dip yarım salınımının ilk ~38 karesine eşlenmiş, 100'de kenetleniyor (clamp).",
  'based_on': ['MOT-OBS-002', 'MOT-OBS-007'], 'alternatives': ['Ayrı ease-in-out tween (bezier ≈ 0.5,0.3,0.5,0.7) elle top salınımına hizalanmış'], 'confidence': 'inferred_low'},
 {'id': 'MOT-INF-003', 'statement': f"Küre salınımı SHOT-013→014→015 kesimleri boyunca faz-sürekli tek bir sinüs (yarım periyotlar 42-46 kare; global P≈{period_global} kare ≈ {round(period_global/30,2)} s); kesimler salınımı sıfırlamıyor. Genlik azalmıyor → sönümsüz (ya da gözlem penceresinde ölçülemeyecek kadar az sönümlü) döngüsel animasyon.",
  'based_on': ['MOT-OBS-004', 'MOT-OBS-005', 'MOT-OBS-006'], 'confidence': 'inferred_high'},
 {'id': 'MOT-INF-004', 'statement': "Denge tahtası: itme anticipation'sız (geri çekme yok), kol direkt uzanıp temas ediyor (k1030-1039). Tahtanın eğilmesi temasın ~4-6 kare ardından başlıyor (k1036); patron eğilmesi tahta tepe açısından ~9 kare sonra tepe yapıyor (k1061 → k1070) → overlapping action/follow-through. Mühendisin itme sonrası sağa geri çekilmesi (k1040-1046) follow-through. Patronun k1053 çevresindeki ~0.9°lik ters kıpırdaması küçük bir anticipation olabilir.",
  'based_on': ['MOT-OBS-011', 'MOT-OBS-012'], 'alternatives': ["k1053 kıpırdaması segmentasyon gürültüsü (±1°) olabilir"], 'confidence': 'inferred_low'},
 {'id': 'MOT-INF-005', 'statement': "Patronun 'öbür yana yatma'sı tahta eğimine zıt (counter-lean) ve tahta sönümlenirken kalıcı ~-4° ofsette kalıyor; tahta tek tepe yapıp sönümlü dönüyor (overshoot yok) — ease-out yükselme + ease-in-out dönüş, yaylı fizik değil keyframe.",
  'based_on': ['MOT-OBS-012'], 'confidence': 'inferred_low'},
 {'id': 'MOT-INF-006', 'statement': "SHOT-019 maketi bir 'pose-to-pose' bükülme: kule ~13 karede ease-out ile sağa eğilip tutuyor, top dünyada sabit kalıyor (kule onun etrafında hareket ediyor) → 'kule sağa, o sola' mesajı göreli hareketle veriliyor, salınım yok.",
  'based_on': ['MOT-OBS-010'], 'confidence': 'inferred_high'},
 {'id': 'MOT-INF-007', 'statement': "SHOT-009 esnek maket büyüyen genlikli sinüs (P≈1.58 s, ~1.5 döngü, genlik 10°→16°): 'rüzgârda gemi gibi sallanır' vurgusu için genlik kasıtlı büyütülüyor; patronun yüzünün yeşile dönmesi (k474) ikinci (−16.7°) tepeyle çakışıyor.",
  'based_on': ['MOT-OBS-009'], 'confidence': 'inferred_low'},
 {'id': 'MOT-INF-008', 'statement': "SHOT-010 yıl tabelalarının kayması bir 2D grafik animasyonu değil, sahnedeki direkli tabelaların kayan ön plan/zemin katmanı ile birlikte hareketi; küre/korkuluk sabit, patron yerinde yürüyor → 'treadmill' benzeri kayan ön plan + sabit arka plan; hareket doğrusal (sabit hız) ve kısa giriş/çıkış rampalı.",
  'based_on': ['MOT-OBS-014', 'MOT-OBS-015'], 'alternatives': ['Küre etrafında orbit yapan kamera (pivot küre derinliğinde) — ön plan kayar, pivot derinliği sabit görünür', 'Tabelalar ayrı 2D overlay katmanı (direk tabanlarının zeminle aynı hızda kayması bunu zayıflatıyor)'], 'confidence': 'inferred_low'},
 {'id': 'MOT-INF-009', 'statement': "Lip-sync fonem düzeyinde değil: anlatıcı dış ses (3. şahıs) olduğundan ağız çoğu shot'ta konuşmaya bağlı değil; alıntı repliklerinde (SHOT-020, SHOT-023) ağız rastgele/döngüsel şekil değiştirme ('flap', ~10/s, 1-3 kare tutuş) ile animasyonlanmış; ses zarfıyla korelasyon zayıf (r≤0.37) ve gecikme tutarsız (-3 vs +5 kare).",
  'based_on': ['MOT-OBS-017', 'MOT-OBS-001'], 'confidence': 'inferred_low'},
 {'id': 'MOT-INF-010', 'statement': "Idle hareket yok: konuşan karakterlerin kafası/gövdesi kamera dışı salınım göstermiyor (<%1 HU); canlılık hissi yalnız kamera dolly'si, yüz swap'ları ve kol jestleriyle veriliyor.",
  'based_on': ['MOT-OBS-016', 'CAM-RULE-001'], 'confidence': 'inferred_high'},
 {'id': 'MOT-INF-011', 'statement': f"Altyazı pop: lineer ölçek ≈1.09 (medyan)–1.16 (p75) → 1.0, 3 karede ease-out; EDT-CAPPOP-001'in alan oranı 1.30 (lineer ≈1.14) ile tutarlı. Opaklık geçişi yok.",
  'based_on': ['MOT-OBS-018', 'EDT-CAPPOP-001'], 'confidence': 'inferred_high'},
]

unk = [
 {'parameter': 'Küre salınımının sönüm oranı (ζ)', 'reason': 'Gözlem penceresi ~2 periyot ve üç farklı kamera kadrajına bölünmüş; genlik birimleri shot\'lar arası karşılaştırılamıyor, shot içi sönüm ≈0.', 'how_to_resolve': 'Tek kadrajda >3 periyot gösteren bir sahne yok; reconstruction\'da ζ=0 varsayılan (hypothesis) olarak işaretlenmeli.'},
 {'parameter': 'Küre salınımının dünya birimlerinde genliği (m)', 'reason': 'Kadraj ölçeği bilinmiyor; sayaç 100 cm diyor ama bu anlatı değeri.', 'how_to_resolve': 'Kürenin ekran çapı ile genlik oranı: SHOT-013\'te genlik ≈0.18 kare gen. / küre çapı ≈0.75 kare gen. — çap birimine çevirip environment_dna ölçeğiyle eşleştir.'},
 {'parameter': 'SHOT-001 kürenin sallanma (sallanıyor) hareketi', 'reason': 'Hızlı dolly (15 %/s) ve düşük açı nedeniyle bu oturumda ölçülmedi.', 'how_to_resolve': 'track.py ile 660 TON yazısını k0-92 takip et, dolly ölçeğini CAM-DOLLY-001 ile çıkar.'},
 {'parameter': 'Eklem rotasyonları (omuz/dirsek/diz açıları)', 'reason': 'Çubuk uzuvlar 0.08 HU kalınlıkta, spline kollar; numpy segmentasyonla açı güvenilir çıkmıyor.', 'how_to_resolve': 'Anahtar karelerde (k1030-1046 itme, k243-270 kâğıt sallama, k777-825 kement) elle 3 nokta işaretleme veya iskelet uydurma.'},
 {'parameter': 'Ağırlık merkezi (COM) yörüngesi', 'reason': 'Gövde segmentasyonu (mor PCA) kol/yaka ile kirleniyor; eksen açısı ±4° gürültülü.', 'how_to_resolve': 'Gövde+kafa maskesi alan-ağırlıklı merkez, tahta temas noktasına göre; daha temiz renk maskesi.'},
 {'parameter': 'Mühendis ağız lip-sync\'i', 'reason': 'Beyaz baret yüz blobuyla birleşiyor (MOT-OBS-020).', 'how_to_resolve': 'Baret maskesini (üst %35) dışlayan yüz kırpması ile mouth.py tekrar çalıştır (SHOT-005, 019, 021).'},
 {'parameter': 'Kement dönüşü (SHOT-014) açısal hızı, kâğıt sallama (SHOT-004), kol kaldırma (SHOT-001) eğrileri', 'reason': 'Bu oturumda ölçülmedi; ince çizgi nesneler NCC ile takip edilemiyor.', 'how_to_resolve': 'Kement halkası merkezinin kare kare elle/renk maskesiyle takibi; periyot için FFT.'},
 {'parameter': 'SHOT-010 tabela kaymasının mekanizması (katman kaydırma vs. orbit kamera)', 'reason': 'Küre/korkuluk ≈ sabit, zemin ve tabelalar kayıyor; iki model de açıklıyor.', 'how_to_resolve': 'Zemin çizgilerinin yakınlaşma noktası değişiyor mu ölç (orbit → değişir, düz kaydırma → değişmez).'},
 {'parameter': 'Ağaç devrilmesi (SHOT-012) ve deprem sarsıntısı (SHOT-007) eğrileri', 'reason': 'Bu oturumda ölçülmedi.', 'how_to_resolve': 'track.py ile ağaç tepesi / gri maket üst parçası takibi, fit_easing.'},
]

def comp(id_, type_, func, init, fin, params, trig, deps, cons, tr, evid, conf):
    return dict(id=id_, type=type_, function=func, initial_state=init, final_state=fin, parameters=params, trigger=trig,
                dependencies=deps, constraints=cons, time_range=tr, evidence=evid, confidence=conf)
T = lambda a, b: {'start_frame': a, 'end_frame': b, 'start_s': round(a / 30, 3), 'end_s': round(b / 30, 3)}

comps = [
 comp('MOT-RULE-001', 'animation_rate', "Tüm hareketlerin örnekleme kuralı: on ones (her kare yeni poz); ağız şekilleri 1-3 kare tutulur",
      'n/a', 'n/a', {'animation_on': pm('ones', 'measured'), 'unique_frame_ratio': pm(0.9994, 'measured'), 'holds': pm(0, 'measured', 'adet'),
      'mouth_hold_frames': pm(2, 'measured', 'kare (medyan)', [1, 3])}, None, [], ['Kamera dolly ayrı katman: CAM-RULE-001'], T(0, 1664),
      [ev('tool', 'analysis/motion_energy.json'), ev('tool', P + 'data/lipsync.json')], 'measured'),
 comp('MOT-SEP-001', 'camera_character_separation', "Kamera hareketini karakter/nesne hareketinden ayırma kuralı",
      'ekran-uzayı konum = kamera(dolly ölçeği, merkez) ∘ nesne dünya konumu', 'nesne yerel animasyonu', {
      'camera_layer': pm("doğrusal dolly-in ~4.35 %/s, easing yok (CAM-RULE-001)", 'measured', curve='linear'),
      'character_layer': pm("yerel tween'ler: ease-in-out / ease-out / sinüs", 'measured'),
      'compensation_method': pm("x_rel = (x_nesne - x_statik_ref) / ölçek_statik_ref (track.py NCC + ölçek arama)", 'measured')},
      None, ['CAM-RULE-001'], ["SHOT-009/010/015/018 kamera ölçümü güvenilmez (camera_dna); bu shot'larda statik referans bandı kullanıldı"], None,
      [ev('tool', P + 'track.py'), ev('component', 'CAM-RULE-001')], 'inferred_high'),
 comp('MOT-CNT-001', 'counter_value_curve', 'SAPMA sayacının 34→100 cm sayma eğrisi',
      {'value_cm': 34, 'color': 'sarı', 'frame': 716}, {'value_cm': 100, 'color': 'kırmızı', 'frame': 754}, {
      'start_value': pm(34, 'measured', 'cm'), 'end_value': pm(100, 'measured', 'cm'),
      'hold_before': pm(7, 'measured', 'kare', [710, 716]), 'duration': pm(38, 'measured', 'kare', [716, 754]),
      'easing': pm(cfit['best_fit']['cubic_bezier'], 'measured', curve='cubic-bezier(%s)' % ','.join(map(str, cfit['best_fit']['cubic_bezier']))),
      'peak_rate': pm(3, 'measured', 'cm/kare', [2, 3]), 'color_switch_frame': pm(746, 'measured', 'kare'),
      'color_switch_value': pm(91, 'measured', 'cm'),
      'samples': pm([{'frame': x['frame'], 'value': x['value']} for x in cnt if x['frame'] % 3 == 2 or x['frame'] in (716, 746, 754)], 'measured', '[kare, cm]'),
      'driver': pm('top yer değiştirmesi (r=0.993)', 'inferred_low')},
      "anlatı 'Yukarıda top tam 1 metre savruluyor' + MOT-OSC-001 tepe (k716)", ['MOT-OSC-001', 'EDT-GFX-003'], ['Değer 100\'de kenetlenir (k754-776)'], T(710, 776),
      [ev('tool', P + 'data/counter_values.json'), ev('tool', P + 'data/counter_fit.json'), ev('frame', FR(711)), ev('frame', FR(747))], 'measured'),
 comp('MOT-OSC-001', 'pendulum_oscillation', '660 tonluk sönümleyici kürenin yatay salınımı (SHOT-013→015, kesimler boyunca faz-sürekli)',
      {'phase': 'sağ tepe', 'frame': 716}, {'phase': 'sağ tepe', 'frame': 893}, {
      'model': pm('x(t)=c + A·cos(2π(t−t0)/P), sönümsüz', 'measured', curve='sine'),
      'period_global': pm(period_global, 'measured', 'kare', [84.4, 92.8]),
      'period_s': pm(round(period_global / 30, 3), 'measured', 's'),
      'extrema_frames': pm(extrema, 'measured', 'kare'),
      'amplitude_shot013': pm(b13['amplitude_at_start'], 'measured', 'kare genişliği (k710 ölçeğinde)'),
      'amplitude_shot014': pm(b14['amplitude_at_start'], 'measured', 'kare genişliği'),
      'amplitude_shot015': pm(b15['amplitude_at_start'], 'measured', 'kare genişliği'),
      'fit_r2': pm([b13['r2'], b14['r2'], b15['r2']], 'measured'),
      'damping_zeta': pm(0.0, 'hypothesis', rng=[0.0, 0.01]),
      'half_swing_easing': pm(half['best_fit']['cubic_bezier'], 'measured', curve='cubic-bezier(%s)' % ','.join(map(str, half['best_fit']['cubic_bezier']))),
      'peak_speed_shot013': pm(0.0135, 'measured', 'kare gen./kare (k737-745)'),
      'vertical_motion': pm('yok (|Δy| < 0.01)', 'measured'),
      'samples_shot013': pm(samples('s13_ball.json', 'ball_rel_x', 6, 710, 776), 'measured', 'x_rel (tabelaya göre)'),
      'samples_shot014': pm(samples('s14_ball.json', 'ball_rel_x', 6, 777, 829), 'measured', 'x_rel (zemin yazısına göre)'),
      'samples_shot015': pm(samples('s15_ball.json', 'ball_rel_x', 6, 830, 898), 'measured', 'x_rel (zemin yazısına göre)')},
      "anlatı 'tayfun bastırıyor' (SHOT-011) sonrası", ['MOT-SEP-001'], ['Kesimlerde faz korunur', 'Board sahnesinde (SHOT-017/018) salınım yok'], T(710, 898),
      [ev('tool', P + 'data/s13_ball.json'), ev('tool', P + 'data/s13_ball_fit.json'), ev('tool', P + 'data/s14_ball_fit.json'), ev('tool', P + 'data/s15_ball_fit.json'), ev('frame', FR(716)), ev('frame', FR(758))], 'measured'),
 comp('MOT-OSC-002', 'model_sway_growing', 'SHOT-009 esnek kule maketinin büyüyen genlikli salınımı',
      {'tilt_deg': 0, 'frame': 440}, {'tilt_deg': 13.2, 'frame': 502}, {
      'period': pm(sway['period_frames'], 'measured', 'kare'), 'period_s': pm(sway['period_s'], 'measured', 's'),
      'amplitude_start': pm(sway['amplitude_at_start'], 'measured', '°'),
      'growth_rate': pm(round(-sway['decay_per_frame'], 4), 'measured', '1/kare (pozitif = büyüme)'),
      'peaks': pm([[450, 10.4], [474, -16.7], [496, 15.7]], 'measured', '[kare, °]'),
      'pivot': pm('taban (taban x ±0.02 sabit)', 'measured'),
      'samples': pm(samples('s09_sway.json', 'tilt_deg', 4, 440, 503, ('top_x',)), 'measured', '° (+ = üst sağa)')},
      "anlatı 'esnek yapsan rüzgârda...'", ['MOT-SEP-001'], ['Üst bantta yeşilleşen yüz ölçümü k474 civarı hafif kirletebilir'], T(440, 503),
      [ev('tool', P + 'data/s09_sway.json'), ev('tool', P + 'data/s09_sway_fit.json'), ev('frame', FR(474))], 'measured'),
 comp('MOT-BEND-001', 'model_bend_pose', 'SHOT-019 maket kulesinin sağa bükülmesi, topun yerinde kalması',
      {'tower_top_x': 0.633, 'ball_off_axis_x': 0.012}, {'tower_top_x': 0.729, 'ball_off_axis_x': -0.048}, {
      'start_frame': pm(1137, 'measured'), 'end_frame': pm(1150, 'measured'), 'hold_until': pm(1160, 'measured'),
      'return': pm('yavaş geri dönüş k1160-1169 (0.729→0.710)', 'measured'),
      'easing': pm(bend['best_fit']['cubic_bezier'], 'measured', curve='cubic-bezier(%s)' % ','.join(map(str, bend['best_fit']['cubic_bezier']))),
      'ball_world_x': pm(0.634, 'measured', 'normalize', [0.630, 0.638]),
      'samples': pm(samples('s19_maket.json', 'tower_top_x', 3, 1130, 1169, ('ball_x', 'ball_off_axis_x')), 'measured')},
      "anlatı 'Kule sağa' (k1140 civarı)", ['MOT-SEP-001'], [], T(1104, 1169),
      [ev('tool', P + 'data/s19_maket.json'), ev('tool', P + 'data/s19_bend_fit.json'), ev('frame', FR(1150))], 'measured'),
 comp('MOT-STEP-001', 'step_onto_board', 'Patronun denge tahtasına çıkışı (SHOT-017)',
      {'head': [0.239, 0.443]}, {'head': [0.320, 0.378]}, {
      'duration': pm(20, 'measured', 'kare', [975, 995]),
      'easing': pm(step['best_fit']['cubic_bezier'], 'measured', curve='ease-out'),
      'samples': pm(samples('s17_lean.json', 'head_x', 3, 963, 996, ('head_y',)), 'measured')},
      "anlatı 'patronu denge tahtasına çıkarıp'", ['MOT-SEP-001'], [], T(975, 995),
      [ev('tool', P + 'data/s17_lean.json'), ev('tool', P + 'data/s17_step_fit.json')], 'measured'),
 comp('MOT-PUSH-001', 'push_action', 'Mühendisin patronu hafifçe itmesi (SHOT-017)',
      'mühendis kolu bükük (k1024-1029)', 'tahta +10.7°, mühendis sağa çekilmiş (k1046)', {
      'arm_extend_frames': pm([1030, 1031], 'observed', 'kare'), 'contact_frames': pm([1032, 1039], 'observed', 'kare'),
      'anticipation': pm('yok (geri çekme gözlenmedi)', 'observed'),
      'board_response_start': pm(1036, 'measured', 'kare'), 'board_angle_at_cut': pm(10.66, 'measured', '°'),
      'patron_head_shift': pm(-0.032, 'measured', 'kare gen. (k1035-1046)'),
      'engineer_follow_through': pm(0.11, 'measured', 'kare gen. sağa (k1040-1046)'),
      'samples': pm(samples('s17_board.json', 'board_angle_deg', 2, 1024, 1046, ('eng_cx',)), 'measured', '°')},
      "anlatı 'hafifçe itiyor' (k1031 'itiyor')", ['MOT-STEP-001'], [], T(1024, 1046),
      [ev('tool', P + 'data/s17_board.json'), ev('frame', FR(1030)), ev('frame', FR(1036)), ev('frame', FR(1044))], 'observed'),
 comp('MOT-BAL-001', 'balance_board_tilt', 'Denge tahtasının eğilip sönümlenmesi (SHOT-018)',
      {'angle_deg': 13.5, 'frame': 1047}, {'angle_deg': 3.3, 'frame': 1097}, {
      'peak_angle': pm(24.3, 'measured', '°'), 'peak_frame': pm(1061, 'measured'),
      'rise_easing': pm(brise['best_fit']['cubic_bezier'], 'measured', curve='ease-out'),
      'fall_easing': pm(bfall['best_fit']['cubic_bezier'], 'measured', curve='ease-in-out'),
      'overshoot': pm(False, 'measured'),
      'samples': pm(samples('s18_board.json', 'board_angle_deg', 3, 1047, 1103), 'measured', '° (+ = sağ uç aşağı)')},
      'MOT-PUSH-001', ['MOT-PUSH-001'], ['Kesim (k1047) boyunca açı sürekli: k1046 10.7° → k1047 13.5°'], T(1047, 1103),
      [ev('tool', P + 'data/s18_board.json'), ev('frame', FR(1061))], 'measured'),
 comp('MOT-LEAN-001', 'counter_lean', "Patronun tahtaya zıt yöne eğilmesi ('öbür yana yatıyor')",
      {'lean_deg': -1.3}, {'lean_deg': -4.2}, {
      'peak_lean': pm(-7.1, 'measured', '° (− = sola, tahta eğimine zıt)'), 'peak_frame': pm(1070, 'measured'),
      'lag_after_board_peak': pm(9, 'measured', 'kare'),
      'anticipation': pm('olası ~+0.9° ters kıpırdama k1053', 'inferred_low'),
      'easing': pm(leanfit['best_fit']['cubic_bezier'], 'measured', curve='cubic-bezier(%s)' % ','.join(map(str, leanfit['best_fit']['cubic_bezier']))),
      'arms': pm('kollar açık, dengelemek için yana', 'observed'),
      'samples': pm(samples('s18_lean.json', 'lean_deg', 3, 1047, 1103), 'measured', '°')},
      'MOT-BAL-001', ['MOT-BAL-001'], [], T(1047, 1103),
      [ev('tool', P + 'data/s18_lean.json'), ev('tool', P + 'data/s18_lean_fit.json'), ev('frame', FR(1071))], 'measured'),
 comp('MOT-TRAJ-001', 'year_chip_scroll', 'SHOT-010 yıl tabelalarının sağdan sola kayması (2004→2015)',
      {'visible': ['2004', '2007']}, {'visible': ['2013', '2015']}, {
      'direction': pm('sağdan sola (−x)', 'measured'),
      'speed': pm(-11.62, 'measured', 'px/kare @720', [-12.03, -11.16]),
      'speed_norm': pm(-0.484, 'measured', 'kare gen./s'),
      'total_travel': pm(-1139, 'measured', 'px @720'),
      'ramp_in': pm([505, 511], 'measured', 'kare (6→11 px)'), 'ramp_out': pm([600, 604], 'measured', 'kare (11→7 px)'),
      'easing': pm('linear', 'measured', curve='linear'),
      'background_band_speed': pm(-0.37, 'measured', 'px/kare (küre/korkuluk)'),
      'samples': pm([{'frame': r['frame'], 'value': r['cum_px']} for r in chips if (r['frame'] - 504) % 10 == 0], 'measured', 'kümülatif px')},
      "anlatı 'Patron 11 yıl boyunca...'", ['EDT-GFX-001'], [], T(504, 604),
      [ev('tool', P + 'data/s10_chips.json'), ev('tool', P + 'data/s10_rail.json'), ev('tool', P + 'data/s10_chips_fit.json'), ev('frame', FR(504)), ev('frame', FR(570))], 'measured'),
 comp('MOT-CYC-001', 'tiptoe_walk_cycle', 'SHOT-010 patron parmak ucu yürüyüş döngüsü (yerinde)',
      'el ağızda, sol bacak önde', 'aynı döngü', {
      'step_period': pm(7.8, 'measured', 'kare', [7, 8]), 'cadence': pm(3.85, 'measured', 'adım/s'),
      'head_dip_amplitude': pm(0.010, 'measured', 'kare yüksekliği'),
      'screen_drift': pm(0.0044, 'measured', 'kare gen./s'),
      'dip_frames': pm([521, 529, 537, 544, 552, 560, 568, 576, 583, 591, 599], 'measured')},
      None, ['MOT-TRAJ-001'], [], T(504, 604),
      [ev('tool', P + 'data/s10_head.json'), ev('frame', FR(521)), ev('frame', FR(529))], 'measured'),
 comp('MOT-IDLE-001', 'talking_idle', 'Konuşan karakter idle hareketi (kafa/gövde salınımı)',
      'nötr duruş', 'nötr duruş', {
      'head_sway_std': pm(0.005, 'measured', 'kafa genişliği', [0.002, 0.0075]),
      'idle_frequency': pm('yok (tepe yok)', 'measured'),
      'note': pm('ölçülebilir idle yok; kafa kamera dışında sabit', 'measured')},
      None, ['MOT-SEP-001'], [], None,
      [ev('tool', P + 'data/lipsync.json'), ev('frame', FR(1320))], 'measured'),
 comp('MOT-LIP-001', 'mouth_flap', 'Alıntı repliklerinde ağız açma-kapama (lip-flap)',
      'ağız kapalı', 'ağız kapalı', {
      'mouth_change_rate': pm(10.4, 'measured', '1/s', [10.0, 10.8]),
      'mouth_hold': pm(2, 'measured', 'kare (medyan)', [1, 3]),
      'audio_corr': pm([lip['s23_mouth.json']['best_corr'], lip['s20_mouth.json']['best_corr']], 'measured', 'Pearson (SHOT-023, SHOT-020)'),
      'lag': pm([lip['s23_mouth.json']['best_lag_frames'], lip['s20_mouth.json']['best_lag_frames']], 'measured', 'kare (tutarsız)'),
      'phoneme_sync': pm(False, 'inferred_low'),
      'samples_shot023': pm([{'frame': r['frame'], 'value': r['mouth_dark']} for r in J('s23_mouth.json') if r['frame'] % 2 == 1], 'measured', 'ağız koyu piksel oranı')},
      'alıntı repliği aktif (kelime aralığı)', ['MOT-RULE-001'], ['Anlatıcı (dış ses) cümlelerinde ağız konuşmaya bağlı değil'], T(1170, 1382),
      [ev('tool', P + 'data/lipsync.json'), ev('tool', P + 'data/s23_mouth.json'), ev('frame', FR(1311))], 'measured'),
 comp('MOT-POP-001', 'caption_pop_scale', 'Altyazı kelimesi giriş ölçek eğrisi',
      {'scale': 1.09}, {'scale': 1.0}, {
      'first_frame_scale_median': pm(cap['median_width_ratio_by_frame'][0], 'measured'),
      'first_frame_scale_p75': pm(cap['p75'][0], 'measured'),
      'duration': pm(3, 'measured', 'kare'),
      'curve_median': pm(cap['median_width_ratio_by_frame'][:5], 'measured', 'ölçek/kare'),
      'curve_p75': pm(cap['p75'][:5], 'measured', 'ölçek/kare'),
      'easing': pm(capfit['best_fit']['cubic_bezier'], 'measured', curve='ease-out'),
      'opacity': pm('fade yok', 'observed')},
      'kelime start_s − ~2 kare (EDT-CAPTIME-001)', ['EDT-CAPPOP-001', 'EDT-CAPTIME-001'], [], None,
      [ev('tool', P + 'data/cappop.json'), ev('tool', P + 'data/cappop_fit_p75.json')], 'measured'),
 comp('MOT-TRANS-001', 'motion_across_cuts', 'Hareketlerin kesimler arası geçişi',
      'shot sonu poz', 'sonraki shot başlangıç pozu', {
      'ball_phase_continuity': pm(True, 'measured'),
      'board_angle_continuity': pm('k1046 10.7° → k1047 13.5° (yeni açıdan devam)', 'measured'),
      'counter_continuity': pm("sayaç sadece SHOT-013'te", 'observed')},
      None, ['MOT-OSC-001', 'MOT-BAL-001'], ['Kesim hareketi sıfırlamaz; aksiyon shot\'lar arasında süreklidir (match on action)'], None,
      [ev('tool', P + 'data/s14_ball.json'), ev('tool', P + 'data/s18_board.json')], 'inferred_high'),
]

dna = {
 'agent': 'MOTION', 'version': 1, 'status': 'complete', 'source_video': 'input/reference.mp4',
 'summary': {
  'animation_on': 'ones (karakter pozları); ağız şekilleri 1-3 kare tutuluyor',
  'camera_vs_character': 'Kamera: her shot doğrusal dolly-in ~4.35 %/s, easing yok. Karakter/nesne: kendi easing\'li yerel tween\'ler. Tüm konumlar statik referansa göre ve ölçeğe bölünerek kamerasız verildi.',
  'key_finding': f"Küre SHOT-013→015 kesimleri boyunca faz-sürekli, sönümsüz sinüs (P≈{period_global} kare≈{round(period_global/30,2)} s); SAPMA sayacı topun yer değiştirmesine bağlı (r=0.993), 34→100 cm 38 karede ease-in-out.",
  'motions_measured': ['sayaç', 'küre salınımı', 'esnek maket salınımı', 'maket bükülmesi', 'tahtaya çıkış', 'itme', 'tahta eğimi', 'karşı eğilme', 'yıl tabelası kayması', 'yürüyüş döngüsü', 'idle', 'lip-flap', 'altyazı pop'],
  'idle': 'yok (<%1 HU)', 'lip_sync': 'fonem senkronu yok; alıntı repliklerinde ~10/s flap',
  'measurement_note': 'Ölçüm betikleri ve veriler analysis/scripts/mot/ (track.py NCC+ölçek takipçisi, fit_osc.py, board.py, maket.py, sway09.py, strip_shift.py, mouth.py, lipsync.py, cappop.py, gen_dna.py). Kareler ffmpeg ile tam çözünürlük (720x1280, tüm 1665 kare) scratch klasörüne çekildi; betiklerdeki D yolu yeniden ayarlanmalı.'},
 'scope': ['Başlangıç koordinatları', 'Bitiş koordinatları', 'Hareket yönü', 'Hareket yörüngesi', 'Hız', 'İvme', 'Açısal hız', 'Eklem rotasyonları',
           'Ağırlık merkezi', 'Easing eğrileri', 'Anticipation', 'Follow through', 'Overlapping action', 'Hareket döngüleri', 'Hareketler arası geçiş'],
 'observations': obs, 'inferences': inf, 'unknowns': unk, 'components': comps}
json.dump(dna, open(os.path.join(R, 'dna/motion_dna.json'), 'w'), ensure_ascii=False, indent=1)
print('ok', len(comps), 'bileşen', len(unk), 'bilinmeyen')
