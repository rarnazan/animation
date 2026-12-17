#!/usr/bin/env python3
"""dna/physics_dna.json üreticisi (PHYSICS AGENT). Önce phy_measure.py çalıştırılmalı.
Kullanım: python3 analysis/scripts/phy/gen_dna.py
"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
D = "analysis/scripts/phy/data/"
M = "analysis/scripts/mot/data/"
J = lambda n: json.load(open(os.path.join(ROOT, D, n)))
arc, ph, bl, eq, der = J("pendulum_arc.json"), J("phase_s19.json"), J("board_lean_lag.json"), J("pendulum_equiv.json"), J("derived.json")
qk, s22, s12 = J("shake_quake.json"), J("shake_s22_tourists.json"), J("shake_s12_typhoon.json")


def P(value, conf, unit=None, **kw):
    d = {"value": value, "confidence": conf}
    if unit: d["unit"] = unit
    d.update(kw)
    return d


def E(src, ref, note=None):
    e = {"source": src, "ref": ref}
    if note: e["note"] = note
    return e


def RP(real, stylized, deviation, conf_real="inferred_high", conf_sty="measured", conf_dev="inferred_high"):
    """real_physics / stylized_physics / deviation_from_real üçlüsü (parametre nesneleri)."""
    return {"real_physics": P(real, conf_real), "stylized_physics": P(stylized, conf_sty),
            "deviation_from_real": P(deviation, conf_dev)}


# ---------------------------------------------------------------- reference knowledge (VİDEODAN ÖLÇÜLMEDİ)
REF = [
    {"id": "PHY-REF-001", "statement": "Taipei 101 TMD: ~660 t (metrik) çelik küre, ~5.5 m çap, 92. kattan asılı, 87–92. katlar arasında sarkaç; 4 çift (8) çelik halatla asılı, altında viskoz (hidrolik) sönümleyiciler.",
     "source": "Genel yayımlanmış bilgi (Wikipedia 'Taipei 101'; STRUCTURE dergisi alıntısı 'four pairs of steel cables' — web araması özeti, 2026-12-17). Birincil sayfalar bu oturumda açılamadı (ağ izni yok).",
     "verification": "kısmi (web araması özeti); videodaki '660 TON' ve '5,5 METRE' etiketleriyle tutarlı", "confidence": "inferred_high"},
    {"id": "PHY-REF-002", "statement": "Kulenin temel mod frekansı ≈0.15 Hz → periyot ≈6.7 s; TMD bu moda ayarlı. Görev metnindeki 6.8–7 s değeriyle aynı mertebe; kabul aralığı 6.7–7 s.",
     "source": "ESC2016-603 (Soudelor tayfunu sırasında Taipei 101 ölçümü) özeti, web araması: 'fundamental-mode frequency ... about 0.15 Hz'. T=1/f aritmetiği bu ajana ait. Birincil PDF açılamadı.",
     "verification": "kısmi (özet cümlesi)", "confidence": "inferred_high"},
    {"id": "PHY-REF-003", "statement": "TMD'nin kayıtlı en büyük salınımı ≈1 m: Ağustos 2015, Soudelor tayfunu. Tasarımdaki en büyük yer değiştirme ≈1.5 m.",
     "source": "Wikipedia 'Taipei 101' (web araması özeti: 'farthest it has swung is 1 m ... August 2015 during Typhoon Soudelor'; 'maximum extension 1.5 m').",
     "verification": "kısmi (özet)", "confidence": "inferred_high"},
    {"id": "PHY-REF-004", "statement": "Ayar, halatların serbest boyunu değiştirerek yapılıyor (sarkacın periyodu kulenin periyoduna eşitleniyor).",
     "source": "STRUCTURE dergisi alıntısı (web araması özeti). Halatın boyu sayısal olarak bulunamadı.", "verification": "kısmi", "confidence": "inferred_high"},
    {"id": "PHY-REF-005", "statement": "TMD'nin asıl amacı rüzgârın oluşturduğu salınımı ve ivmeyi, yani konforu iyileştirmek. Yapısal güvenliği ana taşıyıcı sistem (mega kolonlar, çerçeve) sağlıyor. Popüler basında 'depremden koruyor' başlıkları da var (Yahoo News: '660-ton pendulum protects ... from earthquakes'), bu iddia mühendislik kaynaklarıyla tartışmalı.",
     "source": "Genel yapı mühendisliği bilgisi + Wikipedia; karşı iddia web araması başlığı. Salınım azaltma yüzdesi doğrulanamadı (bkz. unknowns).",
     "verification": "nitel düzeyde yüksek; sayısal azaltma oranı doğrulanmadı", "confidence": "inferred_high"},
    {"id": "PHY-REF-006", "statement": "TMD kuramı (Den Hartog, Mechanical Vibrations): optimum ayarlı ve sönümlü TMD rezonansta, kuleye göre ≈90° faz gecikmesiyle salınır. 180° karşı faz yalnızca sönümsüz emicinin tam ayarlandığı limitte, uyarma kuvvetine göre geçerli; bu limitte ana yapı neredeyse durur. TMD'nin genliği kulenin genliğinin birkaç katıdır.",
     "source": "Ders kitabı bilgisi (Den Hartog 1947 ve standart titreşim ders kitapları). Bu oturumda alıntı doğrulanmadı.", "verification": "ders kitabı (doğrulanmadı)", "confidence": "inferred_high"},
    {"id": "PHY-REF-007", "statement": "İnsanın ayakta denge tutması aktif bir geri besleme kontrolü: vestibüler, görsel ve proprioseptif algı + kas torku (ayak bileği ve kalça stratejileri), algı-tepki gecikmesi yüzlerce ms mertebesinde. TMD ise algısız ve pasif: eylemsizlik + yerçekimi geri getirici kuvveti + viskoz sönüm.",
     "source": "Genel biyomekanik/kontrol bilgisi; sayısal gecikme bu oturumda doğrulanmadı.", "verification": "nitel", "confidence": "hypothesis"},
    {"id": "PHY-REF-008", "statement": "Sert/esnek ikilemi: çok esnek (uzun periyotlu) yüksek yapılar rüzgârda büyük öteleme ve ivme yaşar, sakinler hareket hastalığı/rahatsızlık duyar. Depremde belirleyici olan 'sertlik' değil, süneklik ve periyot-spektrum ilişkisi; 'sert yapı deprem kırar' bir basitleştirme.",
     "source": "Genel deprem/rüzgâr mühendisliği bilgisi (ders kitabı düzeyi); bu oturumda kaynak alıntısı yok.", "verification": "nitel", "confidence": "hypothesis"},
    {"id": "PHY-REF-009", "statement": "TMD maliyeti ≈4 milyon ABD doları (videodaki FATURA '$4.000.000' ile aynı).",
     "source": "Yaygın yayımlanmış bilgi (Wikipedia); bu oturumda doğrulanmadı.", "verification": "doğrulanmadı", "confidence": "hypothesis"},
]

# ---------------------------------------------------------------- observations
OBS = [
    {"id": "PHY-OBS-001", "statement": f"Küre salınım periyodu (MOT-OSC-001) 88.4 kare = {eq['T_video_ball_s']} s. Eşdeğer basit sarkaç boyu L=gT²/4π² = {eq['L_equiv_video_m']} m. Gerçek kule periyodu (PHY-REF-002, ≈{eq['T_real_ref_s']} s) için L = {eq['L_equiv_real_m']} m. Video, gerçeğin {eq['time_scale_real_over_video']}× hızında.",
     "evidence": [E("tool", D + "pendulum_equiv.json"), E("component", "MOT-OSC-001"), E("tool", M + "s13_ball_fit.json")], "confidence": "measured"},
    {"id": "PHY-OBS-002", "statement": "Küre genliği SHOT-013→015 boyunca azalmıyor (fit sönümü ≈0 veya hafif negatif); yarım periyotlar 42.2/42.3/46.0/46.4 kare.",
     "evidence": [E("tool", M + "s13_ball_fit.json"), E("tool", M + "s14_ball_fit.json"), E("tool", M + "s15_ball_fit.json")], "confidence": "measured"},
    {"id": "PHY-OBS-003", "statement": f"Sarkaç yayı testi: dolly trendi çıkarıldıktan sonra kürenin dikey konumu x'e göre parabolle zayıf açıklanıyor. SHOT-013: r²={arc['s13']['r2_y_vs_x']}, uçlarda yükselme {arc['s13']['rise_at_extremes_frameh']} kare yük.; SHOT-014: r²={arc['s14']['r2_y_vs_x']}, {arc['s14']['rise_at_extremes_frameh']}; SHOT-015: r²={arc['s15']['r2_y_vs_x']}, {arc['s15']['rise_at_extremes_frameh']}. İşaret hep 'uçlarda yukarı' yönünde ama büyüklük shot'tan shot'a tutarsız.",
     "evidence": [E("tool", D + "pendulum_arc.json"), E("tool", M + "s13_ball.json")], "confidence": "measured"},
    {"id": "PHY-OBS-004", "statement": "Küre ekran ölçümü: SHOT-013'te genlik A=0.150 kare genişliği (MOT-OSC-001); kürenin görünen çapı ≈0.73–0.78 kare genişliği (k716 ve k758'de sağ kenardan kırpık). Duvar ekranında '5,5 METRE' yazıyor.",
     "evidence": [E("frame", "analysis/frames/all/f_000717.png", "küre sağ tepe (k716.3)"), E("frame", "input/reference.mp4#f758", "küre sol tepe, SAPMA 100 CM"), E("component", "ENV-OBS-001")], "confidence": "observed"},
    {"id": "PHY-OBS-005", "statement": "SAPMA sayacı k716'da 34'ten k754'te 100 CM'ye çıkıyor ve küre geri dönerken de (k758→800) 100'de kalıyor. Topun yer değiştirmesiyle r=0.993 korelasyonlu.",
     "evidence": [E("tool", M + "counter_values.json"), E("tool", M + "counter_vs_ball.json"), E("component", "MOT-CNT-001")], "confidence": "measured"},
    {"id": "PHY-OBS-006", "statement": f"SHOT-019 maketi: kule tepesi +{ph['tower_top_disp_max']} kare gen. sağa eğiliyor; topun mutlak konumu yalnızca {ph['ball_abs_disp_range']} aralığında değişiyor (≈sabit); topun kule eksenine göre ofseti kule yer değiştirmesiyle r={ph['corr_tower_vs_ball_rel_axis']} (eğim {ph['ratio_ball_rel_over_tower']}). Göreli olarak 180° karşı faz var; mutlak olarak top hareket etmiyor.",
     "evidence": [E("tool", D + "phase_s19.json"), E("tool", M + "s19_maket.json"), E("frame", "analysis/frames/all/f_001149.png", "kule sağa eğik, top ortada")], "confidence": "measured"},
    {"id": "PHY-OBS-007", "statement": "SHOT-013–015 iç mekânında kule (bina) hareketi görünmüyor: kamera binaya bağlı, yalnızca küre salınıyor. Kule–top fazı bu shot'larda ölçülemez.",
     "evidence": [E("tool", M + "s13_floor101.json", "zemin yazısı statik referans"), E("tool", M + "s13_signtop.json")], "confidence": "measured"},
    {"id": "PHY-OBS-008", "statement": f"Denge tahtası (SHOT-017/018): tahta tepesi {bl['board_peak'][1]}° (k{bl['board_peak'][0]}), patron eğilmesi en düşük {bl['lean_min'][1]}° (k{bl['lean_min'][0]}). Tepeler arası gecikme {bl['lean_min'][0]-bl['board_peak'][0]} kare. En iyi ters korelasyon gecikmesi {bl['best_anticorr_lag_frames']} kare (r={bl['best_r']}); kazanç {bl['gain_lean_per_board_deg']} °/°. Tahta tek tepe yapıp karşı yöne geçmeden sönüyor (k1097 +3.3°).",
     "evidence": [E("tool", D + "board_lean_lag.json"), E("tool", M + "s18_lean.json"), E("component", "MOT-BAL-001"), E("component", "MOT-LEAN-001")], "confidence": "measured"},
    {"id": "PHY-OBS-009", "statement": "İtme teması k1032–1039 (kol uzanıyor, geri çekme yok); tahta eğilmesi k1036'da başlıyor.",
     "evidence": [E("component", "MOT-PUSH-001"), E("frame", "input/reference.mp4#f1036")], "confidence": "observed"},
    {"id": "PHY-OBS-010", "statement": "SHOT-009 esnek maket: vantilatör önünde P=47.5 kare (1.583 s), genlik 10.3°'den 16.7°'ye büyüyor (λ=−0.009/kare). Eşdeğer sarkaç boyu 0.62 m. Küre/maket periyot oranı 1.86.",
     "evidence": [E("tool", M + "s09_sway_fit.json"), E("tool", D + "pendulum_equiv.json"), E("component", "MOT-OSC-002")], "confidence": "measured"},
    {"id": "PHY-OBS-011", "statement": f"Deprem sarsıntısı (SHOT-007/008): global kare kayması k408'de başlıyor, tepe k409 ({der['quake_shake']['peak_px']} px @180 gen. ≈ %2.3 gen.), dx işareti k408–411 her kare değişiyor (≈15 Hz). {der['quake_shake']['frames_until_below_0p3px']} karede 0.3 px altına sönüyor. Zemin dalgası ya da yavaş yer hareketi yok.",
     "evidence": [E("tool", D + "shake_quake.json"), E("tool", D + "derived.json"), E("frame", "analysis/frames/all/f_000408.png")], "confidence": "measured"},
    {"id": "PHY-OBS-012", "statement": "Sert (gri) maket: sarsıntı sönümlendikten sonra k426 civarında orta-üst bölgesinde çatlak/kopma; üst parça k427–431'de kırık kenar etrafında sağa devrilip kayıyor, k432 kesiminden sonra (SHOT-009) düşmeye devam ediyor ve ≈k438'de masaya yatay konuyor. Yeşil esnek maket aynı sarsıntıda hasar görmüyor.",
     "evidence": [E("frame", D + "break.jpg", "montaj k416-438 (2 kare adım)"), E("frame", D + "fall.jpg", "montaj k426-441"), E("frame", "input/reference.mp4#f429"), E("component", "EVT-EVENT-006")], "confidence": "observed"},
    {"id": "PHY-OBS-013", "statement": f"Ağaç devrilmesi (SHOT-012): taç (yeşil maske) ağırlık merkezinin x hızı k655–670 {der['tree_cx_vel_k655_670']}, k670–688 {der['tree_cx_vel_k670_688']}, k688–695 {der['tree_cx_vel_k688_695']} kare gen./kare (≈5× hızlanma). Ardından taç tepesi k696–704'te {der['tree_top_y_vel_k696_704']} kare yük./kare düşüyor. Kök kümesi yerden kalkıyor (k699 civarı). k687–695'te küçük kamera titremesi var (≤0.83 px).",
     "evidence": [E("tool", D + "tree_fall.json"), E("tool", D + "derived.json"), E("tool", D + "shake_s12_typhoon.json"), E("frame", D + "tree.jpg", "montaj k660-704")], "confidence": "measured"},
    {"id": "PHY-OBS-014", "statement": "SHOT-011/012: yoğun, düz çapraz yağmur çizgileri; SHOT-012'de ardışık kare farkı sabit ≈16 (yağmur gürültüsü), k627 şimşek. Su birikintisi, sıçrama ya da ıslanma gözlenmiyor.",
     "evidence": [E("tool", D + "shake_s12_typhoon.json", "absdiff ≈15-18"), E("frame", "analysis/frames/keyframes/mid_SHOT-011_000628.png"), E("component", "MOT-OBS-019")], "confidence": "measured"},
    {"id": "PHY-OBS-015", "statement": f"SHOT-022 (yeşil yüzlü turistler, 'deniz tutardı'): tüm kare (zemin yazısı dahil) yatayda sinüzoidal kayıyor: P={der['s22_camera_sway']['period_frames']} kare ({der['s22_camera_sway']['period_s']} s), genlik {der['s22_camera_sway']['amp_frame_w']} kare gen., r²={der['s22_camera_sway']['r2']}, ≈1 döngü görünüyor. Dikey kayma ihmal edilebilir.",
     "evidence": [E("tool", D + "shake_s22_tourists.json"), E("tool", D + "derived.json"), E("frame", D + "tourist.jpg", "montaj k1262-1302")], "confidence": "measured"},
    {"id": "PHY-OBS-016", "statement": "Videoda karakter ya da nesne serbest düşmesi yalnızca iki yerde var: sert maket parçası (k427–438) ve ağaç devrilmesi (k688–704). Küre hiç düşmüyor; patron parmak ucunda yürüyor, sıçrama ya da uçuş yok.",
     "evidence": [E("component", "EVT-EVENT-006"), E("component", "EVT-EVENT-010"), E("component", "MOT-CYC-001")], "confidence": "observed"},
    {"id": "PHY-OBS-017", "statement": "Anlatı: 'Kuleyi sert yapsan deprem kırar' (12.94 s), 'Esnek yapsan rüzgarda gemi gibi sallanır' (14.64 s), 'Yukarıda top tam 1 metre savruluyor' (23.92 s), 'Kule sağa, o sola', 'Yok, kule yine dururdu. Ama hepimizi deniz tutardı', '4 milyon doları midemiz bulanmasın diye mi verdim?'.",
     "evidence": [E("audio", "analysis/transcript.json")], "confidence": "measured"},
    {"id": "PHY-OBS-018", "statement": "SHOT-010 kronolojisi 2004→2015 (11 yıl), tayfun ve 1 m salınım bunun sonunda geliyor.",
     "evidence": [E("component", "MOT-TRAJ-001"), E("component", "EVT-EVENT-008")], "confidence": "observed"},
]

# ---------------------------------------------------------------- inferences
INF = [
    {"id": "PHY-INF-001", "statement": "Küre periyodu fiziksel ölçekte değil, okunabilirlik için seçilmiş: 2.95 s, gerçek ≈6.7–7 s'nin ≈2.3 katı hızlı. Eşdeğer sarkaç 2.2 m (gerçek ≈11 m) ve kürenin 5.5 m çapından bile kısa. 1 m genlikte en büyük ivme 4.6 m/s² (gerçekte ≈0.9 m/s²).",
     "based_on": ["PHY-OBS-001", "PHY-REF-002"], "alternatives": ["Zaman sıkıştırma (time-lapse benzeri hızlandırma), kısa shot sürelerine (1.8–2.3 s) bir tam salınım sığdırmak için"], "confidence": "inferred_high"},
    {"id": "PHY-INF-002", "statement": "ζ≈0 görünümü tek başına fiziksel hata değil: tayfun sürekli zorladığında sönümlü TMD de sabit genlikli kararlı durumda salınır. Ancak videoda zorlama kaynağı (kule hareketi) gösterilmediği için animasyon 'serbest, sönümsüz sinüs döngüsü' olarak üretilmiş. Viskoz sönümleyiciler (PHY-REF-001) görselde var ama işlevleri canlandırılmamış.",
     "based_on": ["PHY-OBS-002", "PHY-OBS-007", "PHY-REF-001"], "confidence": "inferred_high"},
    {"id": "PHY-INF-003", "statement": "Küre hareketi pratikte yatay bir öteleme sinüsü: dikey yay küçük ve shot'lar arasında tutarsız, yani sarkaç kinematiği (y=L(1−cosθ)) tutarlı biçimde uygulanmamış. Bu, sarkaç yerine 'x-ötelemeli döngü' animasyonuna işaret ediyor.",
     "based_on": ["PHY-OBS-003"], "alternatives": ["Gerçek bir rotasyon pivotu var ama perspektif/kamera açısı yayı bastırıyor (SHOT-015'te yay daha belirgin)"], "confidence": "inferred_low"},
    {"id": "PHY-INF-004", "statement": "Ekran genliği/çap oranı (0.150/≈0.75 = 0.20) × 5.5 m ≈ 1.1 m. Anlatıdaki 'tam 1 metre' ve Soudelor kaydıyla (PHY-REF-003) aynı mertebe: genlik ölçeği gerçeğe sadık, periyot değil.",
     "based_on": ["PHY-OBS-004", "PHY-OBS-017", "PHY-REF-003"], "alternatives": ["Çap ölçümü kırpık kenar nedeniyle ±%10 belirsiz → 1.0–1.3 m"], "confidence": "inferred_low"},
    {"id": "PHY-INF-005", "statement": "SAPMA sayacı gerçek bir yer değiştirme sensörü gibi değil, 'tepe tutma' göstergesi gibi davranıyor: küre geri dönerken de 100'de kalıyor. Gerçek anlık yer değiştirme göstergesi sinüs gibi inip çıkardı. Bu, gerilim tırmanması için stilize edilmiş.",
     "based_on": ["PHY-OBS-005"], "confidence": "inferred_high"},
    {"id": "PHY-INF-006", "statement": "'Kule sağa, o sola' maket gösterimi (SHOT-019) fiziksel olarak 'eylemsiz kütle yerinde kalır, kule onun altında kayar' modelini çiziyor (mutlak top hareketi ≈0, göreli 180°). Gerçek ayarlı TMD'de kule ve kütlenin ikisi de salınır; kütlenin genliği daha büyüktür ve rezonansta faz farkı ≈90°'dir (PHY-REF-006). Saf 180° ancak sönümsüz emici limitinde uyarma kuvvetine göre geçerli; bu limitte kule değil kütle hareket eder. Yani videodaki görsel limitin tam tersi.",
     "based_on": ["PHY-OBS-006", "PHY-REF-006"], "confidence": "inferred_high"},
    {"id": "PHY-INF-007", "statement": "Denge tahtası analojisinin doğru yanı: bozucu etkiye karşı yönde bir kütle hareketi, bileşke eğimi azaltır. Kırıldığı yerler: (1) patronun karşı eğilmesi algı + kas torkuyla yapılan aktif kontrol, TMD pasif ve rezonansa ayarlı; (2) tahta tek bir itmeye tek tepeyle cevap veriyor, periyodik zorlama ve ayar frekansı yok; (3) ölçülen 10–14 kare gecikme bir tepki gecikmesi, TMD'nin ≈90° fazı ise frekansa bağlı ve rastlantısal değil; (4) patron eğilerek ağırlık merkezini kaydırıp yerçekimi torku üretiyor, TMD kuvveti halat geriliminin yatay bileşeniyle ve sönümleyicilerle aktarıyor; (5) tahta sönümlenirken patron kalıcı −4° ofsette kalıyor (geri besleme), TMD dengeye döner.",
     "based_on": ["PHY-OBS-008", "PHY-OBS-009", "PHY-REF-007", "PHY-REF-006"], "confidence": "inferred_high"},
    {"id": "PHY-INF-008", "statement": "Esnek maketin sabit vantilatör önünde büyüyen genlikle sallanması, rezonans ya da aeroelastik (girdap kopması / galloping) uyarılmanın nitel bir resmi. Genlikte doyum yok, kısa sürede (1.5 döngü) %60 artıyor. 1.58 s periyot, masa üstü maket ölçeği için (eşdeğer 0.62 m sarkaç) aşırı yavaş, okunabilirlik için seçilmiş.",
     "based_on": ["PHY-OBS-010", "PHY-REF-008"], "confidence": "inferred_low"},
    {"id": "PHY-INF-009", "statement": "Deprem prosedürel bir kamera sarsıntısı (≈15 Hz değişen ofset, üstel sönüm, ≈11 kare). Yer hareketi veya maketlere ayrı ayrı etki eden atalet kuvveti simüle edilmemiş. Neden-sonuç gecikmeli: kırılma (≈k426) sarsıntı sönümlendikten 7+ kare sonra geliyor, oysa gerçekte kırılma en büyük yük anında olurdu.",
     "based_on": ["PHY-OBS-011", "PHY-OBS-012"], "confidence": "inferred_high"},
    {"id": "PHY-INF-010", "statement": "Sert maketin üst parçasının devrilip düşmesi katı cisim kinematiğine nitel olarak uyuyor: kırık kenar etrafında dönme, sonra serbest düşme ve kesimden geçen hareket sürekliliği. Bu bir rigid-body simülasyonu ya da elle canlandırılmış bir parça olabilir. Kesim ve ölçek yüzünden efektif g ölçülemiyor.",
     "based_on": ["PHY-OBS-012", "PHY-OBS-016"], "alternatives": ["Keyframe'li parça animasyonu (kırılma deseninin düzgün dilimli olması bunu destekler)"], "confidence": "inferred_low"},
    {"id": "PHY-INF-011", "statement": "Ağaç devrilmesi iki evreli: yavaş eğilme (rüzgâr yükü), ardından ≈5× hızlanan devrilme ve taç düşüşü. Bu, kök çevresinde yerçekimiyle hızlanan bir çubuk dönmesine (θ̈∝sinθ) nitel olarak uygun. Kök kümesinin topraktan sökülmesi anlatıya ('kökünden') uyuyor. Yağmur parçacıkları düz, tek yönlü ve etkileşimsiz (stilize).",
     "based_on": ["PHY-OBS-013", "PHY-OBS-014"], "confidence": "inferred_low"},
    {"id": "PHY-INF-012", "statement": "'Deniz tutması' bina içinde kamera salınımıyla temsil ediliyor (P=1.40 s, ±%2.5 kare gen.). Bu periyot esnek maketinkine (1.58 s) yakın, gerçek kulenin ≈6.7 s'sinden çok kısa. Gerçekte 6–7 s'lik düşük frekanslı salınım (≈0.15 Hz) hareket hastalığı için tipik olarak daha provokatif bant aralığına yakındır, ama bu ajan bunu doğrulamadı (unknowns).",
     "based_on": ["PHY-OBS-015", "PHY-OBS-010", "PHY-REF-002"], "confidence": "inferred_low"},
    {"id": "PHY-INF-013", "statement": "'Yok, kule yine dururdu. Ama hepimizi deniz tutardı' iddiası referans bilgiyle uyumlu: TMD'nin işlevi konfor ve ivme azaltma, yapısal stabilite değil (PHY-REF-005). Videonun en fiziksel doğru iddiası bu; patronun 'o olmasa yıkılacaktık' çıkarımı ise bilinçli olarak yanlış kurulmuş ve düzeltiliyor.",
     "based_on": ["PHY-OBS-017", "PHY-REF-005"], "confidence": "inferred_high"},
    {"id": "PHY-INF-014", "statement": "Sayısal 'gerçek' ipuçları (660 TON, 5,5 METRE, 1 m savrulma, 2004→2015 / Soudelor, $4.000.000) referans bilgiyle örtüşüyor. Zaman ölçekli büyüklükler (periyot, ivme, sallanma frekansı) ise sistematik olarak 2–2.4× hızlandırılmış. Stilizasyon kuralı: statik büyüklükler gerçek, dinamik zaman sabitleri kısaltılmış.",
     "based_on": ["PHY-INF-001", "PHY-INF-004", "PHY-INF-012", "PHY-OBS-018", "PHY-REF-001", "PHY-REF-003", "PHY-REF-009"], "confidence": "inferred_high"},
]

UNK = [
    {"parameter": "Gerçek Taipei 101 TMD sarkaç periyodu (ayar değeri) ve fiziksel halat boyu", "reason": "Yalnızca kule temel frekansı ≈0.15 Hz özeti bulundu (PHY-REF-002); TMD'nin kesin ayar periyodu ve halat boyu sayısal olarak doğrulanamadı. 11 m eşdeğer boy basit sarkaç varsayımı.", "how_to_resolve": "Kourakis (MIT 2007) tezi veya Motioneering/Thornton Tomasetti belgeleri; ağ izni gerekiyor (dspace.mit.edu)."},
    {"parameter": "TMD'nin kule ivmesini/salınımını azaltma oranı (%)", "reason": "Popüler kaynaklarda farklı değerler var; bu oturumda birincil kaynak açılamadı.", "how_to_resolve": "Birincil mühendislik makalesi (ESC2016-603 tam metni, CTBUH yayınları)."},
    {"parameter": "TMD/kule kütle oranı ve TMD sönüm oranı ζ", "reason": "Kule modal kütlesi ve sönümleyici katsayıları bilinmiyor; video ζ≈0 gösteriyor (PHY-INF-002).", "how_to_resolve": "Tasarım raporu; ya da Soudelor ivme kayıtlarından modal tanılama."},
    {"parameter": "Kule–top fazının videoda ölçümü (SHOT-013–015)", "reason": "İç mekân kamerası binaya bağlı; kule hareketi görünmüyor (PHY-OBS-007).", "how_to_resolve": "Yok: videoda dış görünümde eşzamanlı top + kule gösteren shot bulunmuyor. Reconstruction'da kule hareketi gösterilecekse fazı PHY-REF-006'ya göre (≈90°) ya da anlatıya göre (180°) seçip işaretle."},
    {"parameter": "Efektif yerçekimi (ekran_yüksekliği/s²)", "reason": "Tek serbest düşüş (sert maket parçası k427–438) kesim boyunca sürüyor (k432) ve iki shot'ta ölçek farklı. Ağaç dönmesi kısmen maskeden taşıyor. Parabol uydurulacak tek-kadraj düşüş yok.", "how_to_resolve": "Parça k432–438'i SHOT-009 kadrajında elle işaretleyip (6 nokta) parabol uydur; masa yüksekliğini ölçek olarak kullan."},
    {"parameter": "Kırılma mekanizması (rigid-body simülasyonu mu, keyframe mi)", "reason": "Kırık yüzeylerin şekli düşük çözünürlükte ayırt edilemiyor; parça sayısı belirsiz.", "how_to_resolve": "k424–432 tam çözünürlük kareler; parça sayısı ve dönme ekseni takibi."},
    {"parameter": "Ağaç devrilmesinde efektif açısal ivme", "reason": "Yeşil maske taç ağırlık merkezini ölçüyor ama sol kenar maskesi (x<0.30) son karelerde tacı kesiyor. Gövde ekseni açısı ölçülmedi.", "how_to_resolve": "Gövde (kahverengi) maskesiyle eksen açısı θ(t), sonra θ̈ ile sinθ karşılaştırması."},
    {"parameter": "Masa üstü maketlerin gerçek ölçeği ve maket–kule benzerlik ölçeklemesi", "reason": "Ölçek referansı yok (yalnızca karakter elleri).", "how_to_resolve": "Masa yüksekliği ≈0.75 m varsayımıyla tek-görüntü metrolojisi; hypothesis olarak işaretlenmeli."},
    {"parameter": "Squash & stretch (cisim deformasyonu)", "reason": "Küre ve maketlerde en/boy değişimi ölçülmedi. Küre NCC takibi SHOT-014/015'te karakter örtmesi yüzünden düşük (min 0.33/0.13) ve deformasyon göstergesi olarak kullanılamıyor.", "how_to_resolve": "Küre altın maskesinin bbox en/boy oranını örtülmeyen karelerde (SHOT-013 k710–776) ölç."},
    {"parameter": "Düşük frekanslı salınım ile hareket hastalığı ilişkisi (gerçek eşik bantları)", "reason": "Bu oturumda kaynak doğrulanmadı (PHY-INF-012).", "how_to_resolve": "ISO 2631 / ISO 10137 konfor kriterleri literatürü."},
    {"parameter": "SHOT-001 'sallanıyor' küre hareketi ve SHOT-014 kement dinamiği", "reason": "MOTION ajanı ölçmedi; hızlı dolly.", "how_to_resolve": "track.py ile 660 TON takibi (k0–92); kement halkası takibi."},
    {"parameter": "Rüzgâr/tayfun kuvvetinin küreye ve kuleye iletimi (görsel)", "reason": "Videoda rüzgâr→kule→küre bağlantısı gösterilmiyor; yalnızca kesimle ima ediliyor (SHOT-012→013).", "how_to_resolve": "Yok (anlatı tercihi); reconstruction'da kesim üzerinden ima korunmalı."},
]

# ---------------------------------------------------------------- components
C = []
C.append({"id": "PHY-TMD-001", "type": "tuned_mass_damper_pendulum", "function": "660 t kürenin ayarlı kütle sönümleyici olarak salınımı (SHOT-013→015); videonun fiziksel çekirdeği",
  "initial_state": {"phase": "sağ tepe", "frame": 716}, "final_state": {"phase": "sağ tepe", "frame": 893, "note": "genlik azalmadan sürüyor"},
  "parameters": {
    **RP({"mass_t": 660, "diameter_m": 5.5, "period_s": [6.7, 7.0], "equiv_pendulum_m": eq["L_equiv_real_m"], "max_recorded_amp_m": 1.0, "design_max_m": 1.5, "damping": "viskoz sönümleyiciler (ζ>0)", "motion": "halatlı sarkaç: yay + yatay öteleme", "basis": "PHY-REF-001/002/003/004"},
         {"period_s": eq["T_video_ball_s"], "period_frames": 88.4, "equiv_pendulum_m": eq["L_equiv_video_m"], "amp_est_m": 1.1, "zeta": 0.0, "motion": "≈yatay sinüs öteleme, tutarsız küçük yay", "waveform": "sinüs (yarım salınım bezier 0.5,0.1,0.6,0.9)"},
         "Periyot ≈2.3× kısa (2.95 s vs ≈6.7–7 s); ivme 1 m genlikte ≈5× büyük; sönüm görsel olarak yok; sarkaç yayı tutarsız. Kütle, çap ve genlik gerçeğe sadık.",
         conf_real="inferred_high", conf_sty="measured", conf_dev="inferred_high"),
    "period_s": P(eq["T_video_ball_s"], "measured", "s", range=[2.81, 3.09]),
    "period_ratio_real_over_video": P(eq["time_scale_real_over_video"], "inferred_high"),
    "amplitude_m_est": P(1.1, "inferred_low", "m", range=[1.0, 1.3]),
    "max_acc_video_A1m": P(eq["max_acc_video_if_A1m_mps2"], "inferred_high", "m/s²"),
    "max_acc_real_A1m": P(eq["max_acc_real_if_A1m_mps2"], "inferred_high", "m/s²"),
    "zeta": P(0.0, "hypothesis", range=[0.0, 0.01]),
    "arc_rise_at_extremes": P({k: v["rise_at_extremes_frameh"] for k, v in arc.items()}, "measured", "kare yüksekliği"),
  },
  "trigger": "EVT-EVENT-009 (tayfun) → kesimle ima", "dependencies": ["MOT-OSC-001", "ENV-PROP-001", "PHY-WIND-001"],
  "constraints": ["Kesimler boyunca faz sürekli (MOT-TRANS-001)", "Küre korkuluk içinde; karakter teması yok", "Statik büyüklükler (660 t, 5.5 m, 1 m) gerçek değerlerle tutarlı tutulmalı"],
  "time_range": {"start_frame": 710, "end_frame": 898, "start_s": 23.667, "end_s": 29.967},
  "evidence": [E("tool", D + "pendulum_equiv.json"), E("tool", D + "pendulum_arc.json"), E("component", "MOT-OSC-001"), E("tool", "PHY-REF-002", "web özeti ESC2016-603")], "confidence": "measured"})

C.append({"id": "PHY-CNT-001", "type": "displacement_readout", "function": "SAPMA sayacının fiziksel yer değiştirmeyi göstermesi (34→100 CM)",
  "initial_state": {"cm": 34, "frame": 716}, "final_state": {"cm": 100, "frame": 754, "hold": "küre dönüşünde de 100"},
  "parameters": {**RP("Anlık yer değiştirme göstergesi küreyle birlikte sinüs gibi iner-çıkar; en büyük kayıt ≈100 cm (Soudelor, PHY-REF-003)",
                      "Topun ilk yarım salınımına bağlı (r=0.993), 100'de kenetlenen tepe-tutma göstergesi; 91'de sarı→kırmızı eşiği",
                      "Gösterge küre geri dönünce düşmüyor (peak-hold). Tepe değer (1 m) gerçek kayıtla örtüşüyor.", conf_dev="inferred_high"),
                 "corr_with_ball": P(0.9928, "measured")},
  "trigger": "PHY-TMD-001", "dependencies": ["MOT-CNT-001", "PHY-TMD-001"], "constraints": ["Değer 100'ü geçmez (clamp)"],
  "time_range": {"start_frame": 710, "end_frame": 776}, "evidence": [E("tool", M + "counter_vs_ball.json"), E("tool", M + "counter_values.json")], "confidence": "measured"})

C.append({"id": "PHY-PHASE-001", "type": "antiphase_relation", "function": "'Kule sağa, o sola' faz ilişkisi (SHOT-019 maketi + anlatı)",
  "initial_state": {"tower_top_x": 0.633, "ball_x": 0.638}, "final_state": {"tower_top_x": 0.729, "ball_x": "≈0.632–0.638"},
  "parameters": {**RP("Ayarlı ve sönümlü TMD rezonansta kuleye göre ≈90° gecikir; kule de kütle de salınır, kütlenin genliği daha büyük. 180° yalnızca sönümsüz emici limitinde kuvvete göre geçerli (bu limitte kule neredeyse durur). PHY-REF-006",
                      f"Top mutlak uzayda sabit (aralık {ph['ball_abs_disp_range']}), kule {ph['tower_top_disp_max']} kare gen. eğiliyor; göreli ofset r={ph['corr_tower_vs_ball_rel_axis']} → göreli 180°. Tek pozdan poza bükülme, salınım yok.",
                      "Videodaki 'eylemsiz kütle yerinde, kule hareket ediyor' resmi, gerçek TMD limitinin tersi; faz 90° yerine 180°. Anlatısal sadeleştirme: yön zıtlığı vurgulanıyor.", conf_real="inferred_high"),
                 "corr_tower_vs_ball_rel": P(ph["corr_tower_vs_ball_rel_axis"], "measured"),
                 "corr_tower_vs_ball_abs": P(ph["corr_tower_vs_ball_abs"], "measured", note="mutlak hareket çok küçük, r anlamsız"),
                 "ball_abs_motion_range": P(ph["ball_abs_disp_range"], "measured", "kare gen.")},
  "trigger": "Anlatı 'Kule sağa' (~37.98 s)", "dependencies": ["MOT-BEND-001", "EVT-EVENT-016"], "constraints": ["Top kuleye göre sola, mutlak olarak sabit"],
  "time_range": {"start_frame": 1104, "end_frame": 1169, "start_s": 36.8, "end_s": 39.0}, "evidence": [E("tool", D + "phase_s19.json"), E("tool", M + "s19_maket.json")], "confidence": "measured"})

C.append({"id": "PHY-BAL-001", "type": "balance_analogy", "function": "Denge tahtası + insan karşı eğilmesi ile TMD ilkesinin anlatılması (SHOT-017/018)",
  "initial_state": {"board_deg": 0, "lean_deg": -1.3}, "final_state": {"board_deg": 3.3, "lean_deg": -4.2},
  "parameters": {**RP("İnsan dengesi aktif geri besleme kontrolüdür (algı + kas torku, ağırlık merkezi kaydırma). TMD pasiftir: eylemsizlik + yerçekimi geri getirmesi + viskoz sönüm, belirli bir frekansa ayarlı. PHY-REF-007",
                      f"Tek itme (temas k1032–1039, anticipation yok) → tahta tek tepe {bl['board_peak'][1]}° (k1061, ease-out) → patron −7.1° (k1071), {bl['best_anticorr_lag_frames']} kare en iyi ters korelasyon gecikmesi, kazanç {bl['gain_lean_per_board_deg']}; tahta karşı yöne geçmeden sönüyor, patron −4° ofsette kalıyor",
                      "Doğru: karşı yönde kütle hareketi eğimi azaltır. Kırılma: aktif vs pasif; periyodik zorlama ve ayar frekansı yok; gecikme tepki gecikmesi, faz değil; kalıcı ofset geri besleme izi. Ayrıntı PHY-INF-007.", conf_real="hypothesis"),
                 "lag_peak_to_peak": P(bl["lean_min"][0] - bl["board_peak"][0], "measured", "kare"),
                 "best_anticorr_lag": P(bl["best_anticorr_lag_frames"], "measured", "kare"),
                 "anticorr_r": P(bl["best_r"], "measured"),
                 "push_contact_frames": P([1032, 1039], "observed"),
                 "board_overshoot": P(False, "measured")},
  "trigger": "MOT-PUSH-001", "dependencies": ["MOT-BAL-001", "MOT-LEAN-001", "MOT-PUSH-001"], "constraints": ["Patron düşmüyor", "Eğilme tahta tepesinden sonra gelir"],
  "time_range": {"start_frame": 1030, "end_frame": 1103}, "evidence": [E("tool", D + "board_lean_lag.json"), E("tool", M + "s18_lean.json"), E("tool", M + "s17_lean.json")], "confidence": "measured"})

C.append({"id": "PHY-FLEX-001", "type": "flexible_structure_sway", "function": "Esnek maketin rüzgârda (vantilatör) büyüyen genlikle sallanması: 'gemi gibi sallanır'",
  "initial_state": {"tilt_deg": 0, "frame": 440}, "final_state": {"tilt_deg": 13.2, "frame": 502},
  "parameters": {**RP("Esnek yüksek yapı rüzgârda büyük öteleme/ivme yaşar; girdap kopması rezonansı genliği büyütebilir, sönüm genliği sınırlar. Maket ölçeğinde doğal periyot çok kısa olurdu (Froude/boyut ölçeklemesi). PHY-REF-008",
                      "P=1.583 s, genlik 10.3°→16.7° (λ=−0.009/kare), doyumsuz büyüme, 1.5 döngü; ikinci tepede patronun yüzü yeşile dönüyor (k474)",
                      "Periyot maket ölçeği için çok uzun (eşdeğer 0.62 m sarkaç); büyüme sınırsız ve hızlı; eğilme açıları (±16°) gerçek yapıların kat kat üstünde. Rüzgâr→sallanma→mide bulantısı zinciri nitel olarak doğru.", conf_real="hypothesis", conf_dev="inferred_low"),
                 "period_s": P(1.583, "measured", "s"), "growth_per_frame": P(0.009, "measured", "1/kare"), "peak_deg": P(16.7, "measured", "°")},
  "trigger": "ENV-PROP-008 vantilatör (rüzgâr kaynağı)", "dependencies": ["MOT-OSC-002", "EVT-EVENT-007"], "constraints": ["Kaide sabit, tepe salınır"],
  "time_range": {"start_frame": 432, "end_frame": 503}, "evidence": [E("tool", M + "s09_sway_fit.json"), E("tool", D + "pendulum_equiv.json")], "confidence": "measured"})

C.append({"id": "PHY-SHAKE-001", "type": "earthquake_camera_shake", "function": "Deprem sarsıntısının temsili (SHOT-007/008)",
  "initial_state": "sabit kadraj (k407)", "final_state": "sabit kadraj (k419+)",
  "parameters": {**RP("Deprem yer hareketi baskın olarak düşük frekanslı (≈0.5–10 Hz), saniyeler sürer; yapılar kendi periyotlarında tepki verir, en büyük gerilme en büyük tepki anındadır",
                      f"Global kamera ofseti: başlangıç k408, tepe {der['quake_shake']['peak_px']} px (≈%2.3 gen.), işaret her kare değişiyor (≈15 Hz), {der['quake_shake']['frames_until_below_0p3px']} karede (0.37 s) üstel sönüm",
                      "Tamamen stilize: yer hareketi değil kamera sarsıntısı; frekans Nyquist sınırında; süre çok kısa; nesneler arası ayrı atalet tepkisi yok", conf_real="hypothesis"),
                 "onset_frame": P(408, "measured"), "peak_px_180": P(der["quake_shake"]["peak_px"], "measured", "px@180"),
                 "decay_frames": P(der["quake_shake"]["frames_until_below_0p3px"], "measured", "kare"), "freq_hz": P(15.0, "measured", "Hz", note="kare başına işaret değişimi")},
  "trigger": "Anlatı 'deprem' (13.6 s civarı)", "dependencies": ["EVT-EVENT-006", "CAM-RULE-001"], "constraints": ["shots.json k409 sahte kesimi bu sarsıntıdan"],
  "time_range": {"start_frame": 408, "end_frame": 419}, "evidence": [E("tool", D + "shake_quake.json"), E("tool", D + "derived.json")], "confidence": "measured"})

C.append({"id": "PHY-FRAC-001", "type": "rigid_fracture_fall", "function": "Sert maketin depremde kırılıp üst parçasının düşmesi: 'sert yapsan deprem kırar'",
  "initial_state": "gri maket bütün (k381–425)", "final_state": "üst parça masada yatay (≈k438), alt gövde ayakta",
  "parameters": {**RP("Gevrek yapı en büyük sismik yük anında, gerilmenin en yüksek olduğu kesitte kırılır; kopan parça kırık kenar etrafında döner, sonra g=9.81 m/s² ile düşer. Gerçek mühendislikte çözüm 'esneklik' değil süneklik (PHY-REF-008)",
                      "Kırılma ≈k426 (sarsıntı bittikten ≈7 kare sonra), menteşe dönmesi k427–431, kesimden geçen düşüş k432–438 (≈11 kare toplam)",
                      "Neden-sonuç gecikmeli (yük bittikten sonra kırılma); efektif g ölçülemedi; esnek maket hasarsız (anlatı ikilemi için seçici hasar)", conf_real="hypothesis", conf_sty="observed", conf_dev="inferred_low"),
                 "fracture_frame": P(426, "observed", range=[425, 427]), "landing_frame": P(438, "observed", range=[437, 439]),
                 "fall_duration_frames": P(11, "observed", "kare", note="dönme + düşme, kesim boyunca")},
  "trigger": "PHY-SHAKE-001", "dependencies": ["PHY-SHAKE-001", "EVT-EVENT-006", "MOT-TRANS-001"], "constraints": ["Hareket SHOT-008→009 kesiminden sürekli geçer (match-on-action)"],
  "time_range": {"start_frame": 425, "end_frame": 439}, "evidence": [E("frame", "input/reference.mp4#f427"), E("frame", "input/reference.mp4#f438"), E("frame", D + "fall.jpg", "montaj")], "confidence": "observed"})

C.append({"id": "PHY-WIND-001", "type": "typhoon_wind_effects", "function": "Tayfunun aşağıdaki etkileri: ağaç kökünden devrilmesi, yağmur, şimşek (SHOT-011/012)",
  "initial_state": "ağaç dik (k655)", "final_state": "ağaç yatık, kök kümesi yerden kalkmış (k704+)",
  "parameters": {**RP("Rüzgâr sürükleme yükü tacı eğer; kök-zemin momenti aşılınca ağaç kök kümesiyle birlikte yerçekimiyle hızlanarak devrilir (θ̈∝sinθ); yağmur rüzgârla eğik ve türbülanslı",
                      f"Taç merkezi hızı {der['tree_cx_vel_k670_688']} → {der['tree_cx_vel_k688_695']} kare gen./kare (≈5× hızlanma, k688), ardından taç düşüşü k696–704; yağmur düz, tek yönlü, etkileşimsiz; k687–695 küçük kamera titremesi",
                      "Devrilme kinematiği nitel olarak fiziksel (yavaş eğilme → hızlanan düşüş); yağmur ve şimşek stilize parçacık/efekt; diğer ağaçların ve nesnelerin rüzgâr tepkisi ölçülmedi", conf_real="hypothesis", conf_dev="inferred_low"),
                 "accel_onset_frame": P(688, "measured"), "rain_frame_diff": P(16, "measured", "ortalama mutlak fark @180x320")},
  "trigger": "EVT-EVENT-009 'Derken tayfun bastırıyor'", "dependencies": ["EVT-EVENT-010", "EVT-EVENT-009"], "constraints": ["'Aşağıda' (yer) ↔ 'Yukarıda' (küre) kontrastı için kesimle PHY-TMD-001'e bağlanır"],
  "time_range": {"start_frame": 605, "end_frame": 709}, "evidence": [E("tool", D + "tree_fall.json"), E("tool", D + "shake_s12_typhoon.json")], "confidence": "measured"})

C.append({"id": "PHY-SWAY-001", "type": "seasickness_camera_sway", "function": "'Hepimizi deniz tutardı': bina salınımının kamera salınımıyla gösterilmesi (SHOT-022)",
  "initial_state": "turistler yeşil yüzlü, kese kâğıtlı", "final_state": "aynı",
  "parameters": {**RP("Ayarsız (TMD'siz) kule rüzgârda ≈6.7–7 s periyotla salınır; sakinler bunu düşük frekanslı ivme olarak hisseder (görsel kayma çok küçüktür)",
                      f"Tüm kare yatay sinüs: P={der['s22_camera_sway']['period_s']} s, genlik {der['s22_camera_sway']['amp_frame_w']} kare gen., r²={der['s22_camera_sway']['r2']}",
                      "Periyot ≈5× kısa (1.40 vs ≈6.7 s); kamera kayması olarak abartılmış; esnek maketin 1.58 s sallantısıyla görsel olarak eşleştirilmiş (motif tekrarı)", conf_real="inferred_low"),
                 "period_s": P(der["s22_camera_sway"]["period_s"], "measured", "s"), "amp_frame_w": P(der["s22_camera_sway"]["amp_frame_w"], "measured")},
  "trigger": "Anlatı 'Ama hepimizi deniz tutardı' (42.26 s)", "dependencies": ["EVT-EVENT-018", "PHY-FLEX-001"], "constraints": ["Karakterler kadrajla birlikte kayar (kamera hareketi)"],
  "time_range": {"start_frame": 1260, "end_frame": 1304}, "evidence": [E("tool", D + "shake_s22_tourists.json"), E("tool", D + "derived.json")], "confidence": "measured"})

C.append({"id": "PHY-COMF-001", "type": "physical_claim_check", "function": "'Kule yine dururdu ama hepimizi deniz tutardı' iddiasının fiziksel doğruluğu",
  "initial_state": "patron: 'o olmasa yıkılacaktık?'", "final_state": "mühendis: 'yine dururdu, deniz tutardı'",
  "parameters": {**RP("TMD'nin birincil işlevi rüzgâr salınımı ve ivmede konfor sağlamak; yapısal güvenliği ana taşıyıcı sistem verir (PHY-REF-005)",
                      "Önce yanlış çıkarım (yıkılma) kuruluyor, sonra konfor gerçeği ile düzeltiliyor; görsel karşılığı PHY-SWAY-001 ve PHY-FLEX-001",
                      "Sapma yok: iddia referans bilgiyle uyumlu. Yalnızca sayısal azaltma oranı verilmiyor.", conf_real="inferred_high", conf_sty="observed"),
                 "claim_correct": P(True, "inferred_high")},
  "trigger": "NARRATIVE ters köşe", "dependencies": ["EVT-EVENT-017", "EVT-EVENT-018", "PHY-SWAY-001"], "constraints": [],
  "time_range": {"start_frame": 1170, "end_frame": 1304}, "evidence": [E("audio", "analysis/transcript.json"), E("tool", "PHY-REF-005")], "confidence": "inferred_high"})

C.append({"id": "PHY-GRAV-001", "type": "gravity_summary", "function": "Videodaki yerçekimi ve düşme davranışlarının envanteri",
  "initial_state": "n/a", "final_state": "n/a",
  "parameters": {**RP("g=9.81 m/s²; asılı küre halat gerilimiyle dengede; serbest cisimler parabolik düşer",
                      "Yerçekimi yalnızca dolaylı (asılı küre, devrilen ağaç, düşen maket parçası); karakterlerde düşme/sıçrama yok; vinç diskleri kontrollü iniyor (SHOT-003); 'Ya düşerse?' korkusu hiçbir zaman gerçekleşmiyor",
                      "Efektif g ölçülemedi (tek-kadraj serbest düşüş yok); stilize ölçek oranları (ENV-INF-005) nedeniyle karakter ölçeğinde g karşılaştırması anlamsız", conf_sty="observed", conf_dev="inferred_high"),
                 "free_fall_events": P(["k427-438 maket parçası (kesim üstünden)", "k688-704 ağaç devrilmesi"], "observed"),
                 "effective_g": P(None, "hypothesis", "ekran_yüksekliği/s²", note="ölçülemedi, bkz. unknowns")},
  "trigger": None, "dependencies": ["PHY-FRAC-001", "PHY-WIND-001", "EVT-EVENT-002"], "constraints": ["Küre asla düşmez (anlatı invariantı)"],
  "time_range": None, "evidence": [E("component", "PHY-OBS-016"), E("frame", D + "fall.jpg", "montaj")], "confidence": "observed"})

C.append({"id": "PHY-SCALE-001", "type": "mass_scale_consistency", "function": "Kütle/ölçek bilgilerinin gerçekle tutarlılığı",
  "initial_state": "n/a", "final_state": "n/a",
  "parameters": {**RP("660 t, 5.5 m çap, ≈1 m en büyük salınım, ≈4 M$ (PHY-REF-001/003/009)",
                      "Etiketler '660 TON', '5,5 METRE', 'SAPMA 100 CM', 'FATURA $4.000.000'; karakter/küre ekran oranı 0.75–0.9 (gerçekçi olsa ≈0.3)",
                      "Sayısal etiketler gerçekle örtüşüyor; karakter–küre ölçeği stilize (karakterler ≈2.5–3× büyük)", conf_sty="observed", conf_dev="inferred_low"),
                 "steel_density_check": P("660 t / (4/3·π·2.75³ m³ = 87.1 m³) = 7.58 t/m³ ≈ çelik 7.85 t/m³ → dolu çelik küreyle tutarlı", "inferred_high")},
  "trigger": None, "dependencies": ["ENV-INF-005", "ENV-PROP-001"], "constraints": [],
  "time_range": None, "evidence": [E("component", "ENV-OBS-001"), E("component", "ENV-OBS-019"), E("frame", "analysis/frames/keyframes/mid_SHOT-023_001343.png")], "confidence": "inferred_low"})

C.append({"id": "PHY-CHAIN-001", "type": "cause_effect_chain", "function": "Fiziksel neden-sonuç zinciri (anlatı sırasıyla)",
  "initial_state": "2004: küre asılıyor", "final_state": "bugün: küre turistik nesne, kule ayakta",
  "parameters": {
    "chain": P([
      "1. Yapı ikilemi: sert maket + deprem (PHY-SHAKE-001) → gevrek kırılma (PHY-FRAC-001) | esnek maket + rüzgâr (PHY-FLEX-001) → büyüyen sallanma → mide bulantısı (k474)",
      "2. Çözüm: esnek kule + ayarlı kütle (PHY-TMD-001), 11 yıl bekleme (2004→2015)",
      "3. Tetik: tayfun (PHY-WIND-001) → yer seviyesinde ağaç devrilir [görsel] → kule salınır [gösterilmiyor, kesimle ima] → küre 1 m savrulur (PHY-TMD-001, PHY-CNT-001)",
      "4. Yanlış müdahale denemesi: 'Bağlayın' → mühendis engeller (kütle serbest kalmalı, bağlanırsa sönümleme çalışmaz: fiziksel olarak doğru ima)",
      "5. Sonuç: fırtına diner, kule ayakta (EVT-EVENT-014)",
      "6. İlke açıklaması: itme → karşı eğilme (PHY-BAL-001) ≙ kule sağa, top sola (PHY-PHASE-001)",
      "7. Düzeltme: kule TMD'siz de durur, TMD konfor içindir (PHY-COMF-001) → deniz tutması görseli (PHY-SWAY-001)"], "inferred_high"),
    "broken_links": P(["Rüzgâr→kule→küre aktarımı görselde yok (SHOT-012→013 kesimi)", "Deprem kırılması yükten sonra geliyor (PHY-INF-009)", "Denge analojisinde aktif kontrol ile pasif rezonans eşitleniyor (PHY-INF-007)"], "inferred_high"),
    **RP("Rüzgâr → kule salınımı (≈6.7–7 s) → TMD rezonansla ≈90° gecikmeli karşı salınım → enerji viskoz sönümleyicilerde ısıya dönüşür → kule ivmesi azalır (konfor)",
         "Rüzgâr → (kesim) → küre 2.95 s sönümsüz sinüs; kule hareketi yalnızca maket pozunda ve kamera sallantısında",
         "Enerji yutma (sönümleyiciler) ve kule–kütle eşleşmesi canlandırılmamış; zincir anlatıyla tamamlanıyor")},
  "trigger": None, "dependencies": ["PHY-SHAKE-001", "PHY-FRAC-001", "PHY-FLEX-001", "PHY-WIND-001", "PHY-TMD-001", "PHY-CNT-001", "PHY-BAL-001", "PHY-PHASE-001", "PHY-COMF-001", "PHY-SWAY-001"],
  "constraints": ["Zincir sırası anlatı sırasıyla aynı (EVT-EVENT-006…018)"],
  "time_range": {"start_frame": 381, "end_frame": 1304}, "evidence": [E("component", "EVT-EVENT-006"), E("component", "EVT-EVENT-018"), E("audio", "analysis/transcript.json")], "confidence": "inferred_high"})

C.append({"id": "PHY-PART-001", "type": "particle_fluid_fire", "function": "Parçacık, sıvı, duman/ateş envanteri",
  "initial_state": "n/a", "final_state": "n/a",
  "parameters": {**RP("Yağmur rüzgârla eğik ve türbülanslı; yüzeyde sıçrama ve birikinti oluşur",
                      "Yağmur: düz çapraz çizgiler, sabit yoğunluk (SHOT-011/012). Şimşek k627. Ter damlası (karakter efekti). Sıvı simülasyonu, duman ve ateş yok.",
                      "Yağmur etkileşimsiz stilize parçacık katmanı; sıvı, duman ve ateş videoda bulunmuyor", conf_sty="observed", conf_dev="inferred_high")},
  "trigger": "EVT-EVENT-009", "dependencies": ["EVT-EVENT-009", "EVT-EVENT-010"], "constraints": [],
  "time_range": {"start_frame": 605, "end_frame": 709}, "evidence": [E("tool", D + "shake_s12_typhoon.json"), E("frame", "analysis/frames/keyframes/mid_SHOT-011_000628.png")], "confidence": "observed"})

out = {
    "agent": "PHYSICS", "version": 1, "status": "complete", "source_video": "input/reference.mp4",
    "summary": {
        "component_count": len(C), "unknown_count": len(UNK), "reference_knowledge_count": len(REF),
        "key_finding": "Statik büyüklükler gerçek (660 t, 5.5 m, 1 m salınım, 4 M$), dinamik zaman sabitleri ≈2–5× hızlandırılmış (küre 2.95 s ↔ gerçek ≈6.7–7 s; deniz tutması sallantısı 1.40 s). 'Kule sağa, o sola' 180° göreli faz, gerçek TMD'nin ≈90° rezonans fazının sadeleştirilmesi. 'Deniz tutardı' iddiası fiziksel olarak doğru.",
        "stylization_rule": "Sayısal etiketler gerçek, periyotlar kısa, sönüm ve kuvvet aktarımı gösterilmiyor, efektler (deprem, yağmur) prosedürel",
        "reference_knowledge_note": "reference_knowledge videodan ÖLÇÜLMEDİ; kaynakları ve doğrulama durumu her kayıtta belirtildi. Birincil web kaynakları bu oturumda açılamadı (ağ izni), yalnızca arama özetleri kullanıldı.",
        "scripts": ["analysis/scripts/phy/phy_measure.py", "analysis/scripts/phy/gen_dna.py"],
    },
    "scope": ["Yerçekimi", "Kütle", "Kuvvet", "Momentum", "Sürtünme", "Çarpışma", "Temas noktaları", "Katı cisim davranışı",
              "Esnek cisim davranışı (squash & stretch)", "Sıvı davranışı", "Parçacık davranışı", "Kırılma", "Deformasyon",
              "Duman ve ateş", "Fiziksel neden-sonuç zinciri"],
    "scope_coverage": {
        "Yerçekimi": "PHY-GRAV-001 (efektif g ölçülemedi → unknowns)", "Kütle": "PHY-SCALE-001, PHY-TMD-001",
        "Kuvvet": "PHY-BAL-001 (itme), PHY-WIND-001 (rüzgâr), PHY-SHAKE-001", "Momentum": "PHY-BAL-001 itme aktarımı (nitel; sayısal momentum ölçülemez)",
        "Sürtünme": "Gözlenmedi: patron tahtada kaymıyor (statik sürtünme ima), ayrı ölçüm yok", "Çarpışma": "PHY-FRAC-001 parça masaya düşüyor (≈k438), sıçrama yok",
        "Temas noktaları": "PHY-BAL-001 el–gövde k1032–1039; ayak–tahta sürekli", "Katı cisim davranışı": "PHY-FRAC-001, PHY-PHASE-001",
        "Esnek cisim davranışı (squash & stretch)": "PHY-FLEX-001 eğilme; squash & stretch ölçülmedi → unknowns", "Sıvı davranışı": "Yok (PHY-PART-001)",
        "Parçacık davranışı": "PHY-PART-001", "Kırılma": "PHY-FRAC-001", "Deformasyon": "PHY-FLEX-001, MOT-BEND-001 (maket bükülmesi)",
        "Duman ve ateş": "Yok (PHY-PART-001)", "Fiziksel neden-sonuç zinciri": "PHY-CHAIN-001"},
    "reference_knowledge": REF,
    "observations": OBS, "inferences": INF, "unknowns": UNK, "components": C,
}
json.dump(out, open(os.path.join(ROOT, "dna/physics_dna.json"), "w"), indent=2, ensure_ascii=False)
print("yazıldı:", len(C), "bileşen,", len(UNK), "bilinmeyen,", len(REF), "referans")
