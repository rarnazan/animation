#!/usr/bin/env python3
"""validation/validation_report.json üretir (build_validation.py sonrası)."""
import json, numpy as np
R='/home/user/tersinem-hendislik/'
M=json.load(open(R+'validation/metrics.json')); V=json.load(open(R+'validation/val_measurements.json')); D=json.load(open(R+'validation/deviations.json'))['deviations']
cam=V['cam_dolly']; lc=V['light_color']['summary']; osc=V['ball_oscillation']; cnt=V['counter']['summary']; cap=V['captions']; rea=V['board_tilt']; shk=V['shake']['summary']
obj=V['object_position_gold_sphere']['summary']; me=V['motion_energy']; ch=V['character_ratio']; cc=V['character_consistency']; ev=V['event_order']; ss=V['per_shot_ssim']
T=lambda tool,path,value: {'tool':tool,'path':path,'value':value}
VM='validation/val_measurements.json'; SC='analysis/scripts/val/'
cm=lambda k: VM+'#'+k
ids={d['id'] for d in D}

areas={}
areas['gorsel_stil']={'name':'Görsel stil','measurement_status':'measured',
 'measurements':[T('python3 tools/compare.py','validation/metrics.json',{'ssim_ffmpeg_all':M['ssim_ffmpeg_all'],'ssim_gray_mean':M['ssim_gray_mean'],'psnr_db':M['psnr_ffmpeg_avg_db'],'palette_distance_rgb':M['palette_distance_rgb']}),
   T('tools/compare.py per_shot','validation/metrics.json#per_shot',{'median':ss['median'],'min':ss['min'],'max':ss['max'],'shots_below_0.10':ss['n_below_0.10'],'worst5':ss['worst5']}),
   T(SC+'light_color.py',cm('light_color'),{'d_sat_mean':lc['d_sat_mean'],'d_contrast_mean':lc['d_contrast_mean']})],
 'observations':[{'text':'Referans 3D PBR-benzeri ortam + ışıksız toon karakter; render düz gradyan/silüet ortam + aynı toon karakter kartı. Karakter çizgi stili (siyah kontur, çubuk uzuvlar, top eller) eşleşiyor; ortam dokusu, ışık-gölge, parçacıklar yok.','evidence':['validation/side_by_side/m1.jpg','validation/side_by_side/m2.jpg','validation/side_by_side/m3.jpg','validation/side_by_side/m4.jpg']}],
 'inferences':[{'text':'SSIM düşüklüğünün ana kaynağı ortam geometrisi/dokusu (3D), karakter şablonu değil.','based_on':['metrics.json per_shot: ortam ağırlıklı shotlar SHOT-025 0.011, SHOT-011 0.039, SHOT-024 0.070','m4.jpg']}],
 'unknowns':[],'deviations':['DEV-001','DEV-008']}
areas['anatomik_oranlar']={'name':'Anatomik oranlar','measurement_status':'measured',
 'measurements':[T(SC+'char_ratio.py',cm('character_ratio'),{'patron_body_w_HU':{'ref_mean(n=3)':ch['patron_body_w_HU_ref_mean'],'render_mean(n=4)':ch['patron_body_w_HU_out_mean'],'DNA':0.96},'render_chin_to_feet_HU(tam görünen 2 kare)':ch['render_chin_to_feet_HU_unclipped'],'DNA_chin_to_feet_HU':2.33,'visible_face_aspect':{'ref':ch['face_visible_aspect_ref_mean'],'render':ch['face_visible_aspect_out_mean']}})],
 'observations':[{'text':'Render gövde genişliği/HU 0.915, referans yeniden ölçümü 0.94 (±3%), DNA 0.96 -> DNA doğrulandı. Render çene->ayak 2.32-2.34 HU = DNA 2.33 (şablon uygulanıyor; referansta renk-segmentasyonla ayak ölçümü güvenilir değil: zemin koyu pikselleri).','evidence':['validation/val_measurements.json#character_ratio']},{'text':'Render saç kapağı yüzü daha çok örtüyor (görünen yüz en-boy oranı 0.55 vs 0.71-0.75).','evidence':['side_by_side/m3.jpg f1190']}],
 'inferences':[],'unknowns':['Referans karakter çene->ayak oranı bağımsız doğrulanamadı (segmentasyon güvenilmez); DNA değerine güveniliyor.'],'deviations':['DEV-013']}
areas['karakter_tutarliligi']={'name':'Karakter tutarlılığı','measurement_status':'measured',
 'measurements':[T(SC+'char_consistency.py',cm('character_consistency'),{'patron_mor_gövde_RGB_mesafe_ort':cc['mean_dist_out_vs_ref_rgb'],'n_shot':cc['n_shots_with_patron_body'],'shotlar_arası_std_ref':cc['across_shot_std_ref_rgb'],'shotlar_arası_std_render':cc['across_shot_std_out_rgb']})],
 'observations':[{'text':'Render karakter rengi shotlar arasında sabit (std ≤1.7), referansta shot ışığına göre değişiyor (std 3.9-5.8); renk ortalama mesafesi 17.7 RGB. İfade/yüz değişimi yok.','evidence':['side_by_side/m1.jpg','side_by_side/m3.jpg']}],
 'inferences':[],'unknowns':['Karakter kimliği tutarlılığı (yüz/kostüm detayı) için sayısal metrik yok; yalnız gövde rengi ölçüldü.'],'deviations':['DEV-003']}
areas['nesne_konumlari']={'name':'Nesne konumları','measurement_status':'measured',
 'measurements':[T(SC+'obj_pos.py',cm('object_position_gold_sphere'),obj),T(SC+'counter_compare.py',cm('counter'),{'counter_bbox':'ölçülmedi, yalnız değer eğrisi'})],
 'observations':[{'text':'Küre ekran alanı medyan oran 1.05 (çoğu shotta iyi); fakat merkez dikey olarak ort. 0.074 yukarıda, SHOT-022/025/013/002 belirgin sapma. Tabela/plakalar kırpık.','evidence':['side_by_side/m3.jpg f1280','side_by_side/m4.jpg f1530']}],
 'inferences':[],'unknowns':['Diğer prop\'ların (halat, piston, bilgi ekranları, tahta) konumu ölçülmedi.'],'deviations':['DEV-005','DEV-011']}
areas['kadraj']={'name':'Kadraj','measurement_status':'measured',
 'measurements':[T(SC+'char_ratio.py',cm('character_ratio'),{'head_width_ratio_out_over_ref':ch['head_width_ratio_out_over_ref'],'range':ch['head_width_ratio_range']})],
 'observations':[{'text':'Karakter başı ref\'ten %17-32 geniş (4 kare, düşük örnek); geniş çekimlerde (f1440) karakterler çok büyük.','evidence':['side_by_side/m3.jpg f1190/f1340/f1440']}],
 'inferences':[{'text':'HU\'nun CAM-SHOT head_top/bottom yüzdelerinden türetilmesi ölçeği şişiriyor (test edilmedi).','based_on':['render.py::place_cast','params.json shots[].framing']}],
 'unknowns':['Shot başına kafa genişliği referansta yalnız 4 karede ölçüldü.'],'deviations':['DEV-004']}
areas['perspektif']={'name':'Perspektif','measurement_status':'not_measured','measurements':[],
 'observations':[{'text':'Render zemin ızgarası perspektifli, binalar/kule yaklaşık ortografik düz silüet; referansta güçlü perspektif ve derinlik katmanları.','evidence':['side_by_side/m2.jpg f940','side_by_side/m1.jpg f360']}],
 'inferences':[],'unknowns':['FOV/ufuk çizgisi ölçülmedi (CAM-PERSP-001 fov_deg null/hypothesis); referans 3D perspektif geometrisi sayısal çıkarılmadı.'],'deviations':['DEV-001']}
areas['kamera_hareketleri']={'name':'Kamera hareketleri','measurement_status':'measured',
 'measurements':[T(SC+'cam_compare.py',cm('cam_dolly'),cam['summary']),T(SC+'shake_compare.py',cm('shake'),{'ref_dx_f408':-1.8,'out_dx_f408':4.1,'amplitude_ratio':2.28})],
 'observations':[{'text':'Güvenilir ölçülebilen 12 shotta dolly oranı ort. mutlak hata 0.90 %/s (SHOT-016 hariç 0.62); SHOT-001/024\'te referans geri dönüşü render\'da yok; render ölçümü güvenilir (peak ≥0.10), referans 14/26 shotta (SHOT-007/008 ayrı sayıldı) güvenilmez (parallaks).','evidence':[cm('cam_dolly')]}],
 'inferences':[{'text':'MEC-CAM-001 doğrusal merkezî dolly tahmini, ref ölçeğinin güvenilir olduğu shotlarda tutuyor.','based_on':['cam_compare: 12 güvenilir shot, medyan hata %.2f %%/s'%cam['summary']['median_abs_rate_err_pct_s_reliable']]}],
 'unknowns':['14 shotta referans dolly oranı doğrulanamadı (faz korelasyonu peak<0.10): özellik takibi gerekir.','Tilt/pan (CAM-TILT-001/002, CAM-PAN-001) ölçülmedi, render\'da yok.'],'deviations':['DEV-007','DEV-009']}
areas['hareket_yorungeleri']={'name':'Hareket yörüngeleri','measurement_status':'measured',
 'measurements':[T(SC+'osc_compare.py',cm('ball_oscillation'),{'period_ref_fit':osc['ref_fit']['period_frames'],'period_out_fit':osc['out_fit']['period_frames'],'peak_ref':{k:v['peaks_in_shot'] for k,v in osc['ref_fit']['shots'].items()},'peak_out':{k:v['peaks_in_shot'] for k,v in osc['out_fit']['shots'].items()},'detrended_corr':osc['detrended_corr_ref_vs_out']}),
   T(SC+'rea_compare.py',cm('board_tilt'),{'board_angle_rmse_deg_1047_1103':rea['rmse_deg_lag0'],'rmse_at_lag_-2':rea['rmse_at_best_lag'],'peak':{'ref':rea['ref_peak'],'out':rea['out_peak']}}),
   T(SC+'counter_compare.py',cm('counter'),cnt)],
 'observations':[{'text':'Top x(t): tepe fazı ≤2.7 kare, korelasyon 0.93-0.99. Denge tahtası eğimi: RMSE 1.3° (peak 24.26° k1061 vs 23.98° k1063). SAPMA sayacı ~7 kare gecikmeli.','evidence':['side_by_side/m5.jpg f1042/f1051/f1059','side_by_side/m2.jpg f740']}],
 'inferences':[],'unknowns':['Yeşil maket sallanması (MOT-OSC-002), yıl çipleri (MOT-TRANS), tırmanış fazı ölçülmedi.','Tahta eğimi k1036-1046 (yükselişin başı) render\'da güvenilir maskelenemedi.'],'deviations':['DEV-010','DEV-014','DEV-012']}
areas['hareket_zamanlamasi']={'name':'Hareket zamanlaması','measurement_status':'measured',
 'measurements':[T('python3 tools/compare.py','validation/metrics.json',{'cuts_matched':'24/24','cut_offsets_frames':'tümü 0 (tolerans ±2)','motion_energy_corr':M['motion_energy_correlation'],'best_lag':0,'duration_diff_s':M['format']['duration_diff_s']}),
   T(SC+'me_compare.py',cm('motion_energy'),{'corr_excluding_cut_frames':me['no_cut']['corr_excluding_cut_frames'],'energy_ratio_out_over_ref':me['no_cut']['energy_ratio_out_over_ref_excl_cuts'],'median_per_shot_corr':me['summary']['median_shot_corr']}),
   T(SC+'cap_compare.py',cm('captions'),{'median_offset_frames':cap['offset_frames_out_minus_ref']['median'],'matched':'%d/%d (±4 kare)'%(cap['n_matched_pm4'],cap['n_ref_onsets']),'p90_abs_offset':cap['offset_frames_out_minus_ref']['p90_abs']})],
 'observations':[{'text':'Kesim zamanı birebir (24/24, ofset 0) AMA render kesimleri referans shots.json\'dan alındı (manifest editing.used_for_render=reference_measured): bu mekanizmanın değil girdinin eşleşmesi. Türetilmiş kesimler 22/24 eşleşti. Altyazı kelime başlangıçları ref ile medyan 0 kare, 102/125 onset ±4 içinde. Shot içi hareket enerjisi referansın 0.26\'sı; compare.py korelasyonu 0.78 kesim darbeleri nedeniyle iyimser (0.35 kesimsiz).','evidence':['validation/metrics.json','reconstruction/reconstruction_manifest.json#editing']}],
 'inferences':[],'unknowns':[],'deviations':['DEV-002','DEV-006']}
areas['olay_sirasi']={'name':'Olay sırası','measurement_status':'measured',
 'measurements':[T(SC+'event_order.py',cm('event_order'),ev),T(SC+'cap_compare.py',cm('captions'),{'render_onset_equals_track_start':'118/139 kelime tam 0 kare'})],
 'observations':[{'text':'Yeşil yüz olayı SHOT-009: ref eşik geçişi k478, render k474 (-4 kare); SHOT-022 yeşil yüz k1260 ikisinde de. Kesim sırası ve kelime sırası aynı. Maket kırılması (k426) gri blok proxy olarak render\'da var (görsel), sayısal doğrulanmadı.','evidence':['side_by_side/m6.jpg f426/f474']}],
 'inferences':[],'unknowns':['Diğer EVT-EVENT-001..021 olaylarının kare zamanları sayısal karşılaştırılmadı (yalnız yeşil yüz, tahta, sayaç).'],'deviations':[]}
areas['surec_sirasi']={'name':'Süreç sırası','measurement_status':'partially_measured',
 'measurements':[T(SC+'rea_compare.py',cm('board_tilt'),{'tahta_yukselis_ve_sonum_RMSE_deg':rea['rmse_deg_lag0']}),T(SC+'counter_compare.py',cm('counter'),{'sayac_100e_ulaşma_kare':{'ref':cnt['first_frame_100_ref'],'out':cnt['first_frame_100_out']}})],
 'observations':[{'text':'Tahta süreci (yükseliş-sönüm) eşleşiyor, sayaç süreci gecikmeli; maket bükülme-kırılma-sönüm zinciri ve zaman atlama (yıl çipleri) süreç adımları ölçülmedi.','evidence':[cm('board_tilt')]}],
 'inferences':[],'unknowns':['PRC-SM-001..006 durum makinelerinin render\'daki geçiş kareleri ölçülmedi.'],'deviations':['DEV-010']}
areas['fiziksel_etkilesimler']={'name':'Fiziksel etkileşimler','measurement_status':'partially_measured',
 'measurements':[T(SC+'rea_compare.py',cm('board_tilt'),{'tahta_acisi_rmse_deg':rea['rmse_deg_lag0'],'karşı_eğilme_corr':rea['body_tilt']['corr_detrended']}),T(SC+'shake_compare.py',cm('shake'),{'sarsıntı_genlik_orani':2.28})],
 'observations':[{'text':'Tahta eğimi ve top salınımı uyuyor; sarsıntı genliği/sönümü yanlış (DNA hatası), karşı eğilme uyuşmuyor, itme/adım/bükülme eylemleri yok.','evidence':['side_by_side/m5.jpg','side_by_side/m6.jpg']}],
 'inferences':[],'unknowns':['Esnek maketin rüzgârla sallanması (MEC-OSC-002) sayısal doğrulanmadı.'],'deviations':['DEV-009','DEV-012']}
areas['carpismalar']={'name':'Çarpışmalar','measurement_status':'not_measured','measurements':[],
 'observations':[{'text':'Referanstaki temas/çarpışma olayları (ENV-COLL-001, PHY-FRAC-001 kırılma k426) render\'da yalnız proxy çizim; fizik çarpışma motoru yok.','evidence':['side_by_side/m6.jpg f426']}],
 'inferences':[],'unknowns':['Temas anı karelerinin render\'da sayısal eşleştirmesi yapılmadı; ölçülebilir bir temas/çarpışma izi çıkaran araç yok (compare.py kapsamı dışı).'],'deviations':['DEV-012']}
areas['nesne_penetrasyonu']={'name':'Nesne penetrasyonu','measurement_status':'not_measured','measurements':[],
 'observations':[{'text':'Render 2D katmanlı olduğu için nesneler gerçek anlamda kesişmez; ancak katman sırası hataları görülüyor (karakter bacakları "TAIPEI 101" zemin yazısı ve gişe önü üstünde, f1190/f1440).','evidence':['side_by_side/m3.jpg f1190/f1440']}],
 'inferences':[],'unknowns':['Derinlik/geometri verisi yok (3D yok); penetrasyon ölçülemez.'],'deviations':[]}
areas['renk_isik']={'name':'Renk ve ışık','measurement_status':'measured',
 'measurements':[T(SC+'light_color.py',cm('light_color'),lc),T('python3 tools/compare.py','validation/metrics.json',{'palette_distance_rgb':M['palette_distance_rgb']})],
 'observations':[{'text':'Shot ortalama RGB eşleşiyor (ort. |ΔRGB| 3.8) ama bu hedef ölçülmüş değer olduğu için kısmen tautolojik; kontrast ve doygunluk düşük.','evidence':[cm('light_color')]}],
 'inferences':[],'unknowns':['Işık yönü/gölge sertliği/AO ölçülemedi (render\'da yok).'],'deviations':['DEV-008']}
areas['sahne_devamliligi']={'name':'Sahne devamlılığı','measurement_status':'partially_measured',
 'measurements':[T('python3 tools/compare.py','validation/metrics.json#cuts',{'matched':'24/24','render_cut_count':25,'note':'render kesim listesindeki fazla k409, referansın kendi shots.json\'ında da SHOT-008 olarak bulunan sarsıntı kaynaklı yanlış pozitif (SHOTFIX-001); gerçek kesim değil'}),T(SC+'char_consistency.py',cm('character_consistency'),{'renk_sürekliliği':'render shotlar arası std ≤1.7'})],
 'observations':[{'text':'Kesim konumları doğru; altyazı kesimlerden bağımsız tutuluyor (EDT-CAPTIME). Karakter saç grileşmesi (SHOT-010) var (gözlem).','evidence':['side_by_side/m1.jpg f460 vs f560']}],
 'inferences':[],'unknowns':['Shotlar arası prop/karakter pozisyon devamlılığı sayısal ölçülmedi.'],'deviations':[]}
areas['ses_senkronu']={'name':'Ses senkronizasyonu','measurement_status':'not_measured','measurements':[],
 'observations':[{'text':'output/render.mp4 sesi referanstan stream-copy kopyalandı (manifest audio.reproduced=false); ses karşılaştırması anlamsız (ses özdeş).','evidence':['reconstruction/reconstruction_manifest.json#audio']}],
 'inferences':[{'text':'Ses birebir olduğu için altyazı onset\'inin ref ile eşleşmesi (medyan 0 kare) dolaylı olarak altyazı-ses senkronunu temsil eder; ses-görüntü olay senkronu (MEC-SYN-001, görsel kelimeden ~0.13 s önce) bağımsız doğrulanmadı.','based_on':['cap_compare']}],
 'unknowns':['Seslendirme/müzik/SFX üretilmediği için ses senkron ölçümü uygulanamaz.'],'deviations':[]}

assert len(areas)==17
not_measured=[{'area':a['name'],'reason':(a['unknowns'] or [a['observations'][0]['text']])[0]} for a in areas.values() if a['measurement_status']=='not_measured']
not_measured+= [{'area':'Süreç sırası (kapsam)','reason':'yalnız tahta ve sayaç süreçleri ölçüldü; PRC-SM durum makineleri ölçülmedi'}]

mech=[
 ('MEC-EDT-001','supported','Kurgu kesimleri referanstan alındı; türetilmiş kesimler 22/24 (kapsam dışı eşleşme), mekanizma girdisi doğrulanamaz.','not_verified',[]),
 ('MEC-CAP-001','verified','Altyazı onset: render track başlangıcıyla 118/139 kelime tam 0 kare; ref onset\'leriyle medyan fark 0 kare, 102/125 ±4 kare içinde, p90 3 kare.','verified',['cap_compare: -2 kare öncü kuralı ref onset ile tutarlı']),
 ('MEC-CAM-001','supported','Doğrusal merkezî dolly oranı güvenilir ölçülen 12 shotta medyan hata %.2f %%/s; ancak vurgu shotlarında geri dönüş ve 14 shotta doğrulama yok.'%cam['summary']['median_abs_rate_err_pct_s_reliable'],'verified_partial',['yalnız oran/doğrusallık; vurgu push-return doğrulanmadı']),
 ('MEC-STY-001','supported','3D ortam katmanı üretilemedi; yalnız toon karakter kartı katmanı eşleşiyor.','not_verified',[]),
 ('MEC-OSC-001','supported','Top x(t): tepe fazı ≤2.7 kare, korelasyon 0.93-0.99; periyot render fit 90.5 vs ref fit 86.25 (+4.9%). Sayaç alt kuralı reddedildi (7 kare gecikme).','verified_partial',['sayaç=f(x) kuralı DNA MOT-CNT-001 ile çelişiyor (DEV-010)']),
 ('MEC-REA-001','supported','Tahta eğimi: RMSE 1.3° (k1047-1103), tepe 24.26° k1061 vs 23.98° k1063. Karşı gövde eğilmesi doğrulanamadı (r=0.25).','verified_partial',['karşı eğilme (gain -0.292, lag 9) ölçümle desteklenmedi']),
 ('MEC-TLP-001','supported','Ölçülmedi.','not_measured',[]),
 ('MEC-SYN-001','supported','Ses özdeş kopya olduğu için bağımsız ölçülemez.','not_measured',[]),
 ('MEC-PRP-001','supported','Prop yerleşimi kısmen kırpık (DEV-011); sayaç prop\'u gecikmeli.','not_verified',[]),
 ('MEC-NAR-001','supported','Anlatı mekanizması ölçülebilir görsel metrik değil.','not_measured',[]),
 ('MEC-LGT-001','possible_mechanism','Shot ortalama derecelendirme eşleşiyor ama hedef ölçülmüş değer (tautolojik); doygunluk/kontrast tutmuyor.','not_verified',[]),
 ('MEC-HUM-001','possible_mechanism','Ölçülmedi.','not_measured',[]),
 ('MEC-PHY-001','supported','Zaman sıkıştırma oranı (≈2.3) ölçülmedi.','not_measured',[]),
 ('MEC-FXS-001','supported','Sarsıntı genliği 2.28x, sönüm 11 vs ~3 kare: parametreler yanlış (DEV-009); mekanizma yapısı (kelimeden önce başlama) doğrulanmadı.','contradicted_parameters',['PHY-SHAKE-001 genliği/sönümü yeniden ölç']),
 ('MEC-OSC-002','supported','Ölçülmedi.','not_measured',[]),
]
mech_out=[{'id':i,'current_status':cs,'proposed_status':('verified' if p=='verified' else ('verified (kısmi kapsam)' if p=='verified_partial' else 'no_change')),'result':p,'evidence':e,'unverified_parts':u} for i,cs,e,p,u in mech]
for m in mech_out:
    if m['result']=='contradicted_parameters': m['proposed_status']='no_change (parametre düzeltmesi gerekli)'
    if m['result']=='not_measured': m['proposed_status']='no_change'
    if m['result']=='not_verified': m['proposed_status']='no_change'

dna_val={
 'verified_by_independent_measurement':[
  {'component':'CHR-CAST-001.body_width','dna':0.96,'measured':ch['patron_body_w_HU_ref_mean'],'note':'referans karelerinde bağımsız yeniden ölçüm n=3, ±3%'},
  {'component':'MOT-OSC-001.extrema_frames','dna':[716.3,800.7,893.1],'measured':'ref uyumundan tepe 715.7, 801.9, ~891','note':'≤2.4 kare'},
  {'component':'MOT-CNT-001.samples','dna':'k740=79 cm','measured':'referans k740 karesinde "79 CM" (görsel, side_by_side/m2.jpg)','note':'1 örnek'},
  {'component':'CAM-DOLLY-001.scale_at_half','dna':1.255,'measured':'render 1.249 (render ölçümü); ref aynı yöntem (cam_motion.json) 1.255','note':'ref ölçümü bağımsız değil (aynı yöntem)'},
  {'component':'EDT-CAPTIME-001.change_vs_word_start','dna':-2,'measured':'ref onset - kelime başı: medyan 0 (track zaten -2 kaydırmalı)','note':'tutarlı'}],
 'dna_errors_found':[
  {'component':'PHY-SHAKE-001 (amp 4.19 px, decay 11 kare)','finding':'kare-kare fark alınmış; taban çizgisine göre genlik ≈1.8 px, sönüm ≈3 kare','deviation':'DEV-009'},
  {'component':'CAM-RULE-002 / CAM-SHOT head_top_y,bottom_y','finding':'karakter ölçeğini doğrudan tanımlamıyor; render karakterleri %17-32 büyük','deviation':'DEV-004'},
  {'component':'CHR-CAST-001 (saç geometrisi yok)','finding':'eksik parametre','deviation':'DEV-013'},
  {'component':'ENV (küre shot başına bbox, SHOT-022 küresiz alt set)','finding':'eksik parametre','deviation':'DEV-005'}],
 'dna_suspect':[
  {'component':'MOT-OSC-001 amplitude_shot014/015 (0.254/0.230)','finding':'maske ölçümü shotlar arası ≈eşit genlik veriyor; DNA ölçeği yeniden doğrulanmalı','deviation':'DEV-014'},
  {'component':'MOT-LEAN-001 / MEC-REA-001 karşı eğilme','finding':'gövde eğimi r=0.25; formül/yöntem şüpheli','deviation':'DEV-012'},
  {'component':'STY-TYPO-001.xheight_ratio_h 0.02','finding':'aralık içinde (0.017-0.028) ama medyan küçük kalmış görünüyor (alan oranı 0.73)','deviation':'DEV-006'}]}

total=len(D)
summary={'overall':'Mekanizma düzeyinde yeniden üretim: zamanlama/kurgu/altyazı/sayısal hareket eğrileri referansa yakın; görsel benzerlik düşük (3D ortam yok).',
 'measured_scores':{'ssim_ffmpeg_all':M['ssim_ffmpeg_all'],'ssim_gray_mean':M['ssim_gray_mean'],'psnr_db':M['psnr_ffmpeg_avg_db'],'palette_distance_rgb':M['palette_distance_rgb'],'cuts_matched':'24/24 (render kesimleri referanstan alındığı için girdi eşleşmesi)','motion_energy_corr':M['motion_energy_correlation'],'motion_energy_corr_excluding_cuts':me['no_cut']['corr_excluding_cut_frames']},
 'note':'Bileşik/ağırlıklı benzerlik puanı üretilmedi (O-7); yalnız araç çıktıları yukarıda.','deviation_count':total,
 'by_status':{s:sum(1 for d in D if d['status']==s) for s in ('open','wont_fix','fixed','regressed')},
 'by_fixability':{f:sum(1 for d in D if d['fixability']==f) for f in ('fixable_with_current_tools','partially_fixable','tool_limit')},
 'dna_root_cause_yes':[d['id'] for d in D if d['dna_root_cause']=='yes'],'dna_root_cause_partial_or_possible':[d['id'] for d in D if d['dna_root_cause'] in ('partial','possible')],
 'top5':[d['id'] for d in sorted(D,key=lambda d:d['severity_rank'])[:5]]}
rep={'version':1,'status':'complete','iteration':1,'metrics_file':'validation/metrics.json','measurements_file':'validation/val_measurements.json','deviations_file':'validation/deviations.json',
 'summary':summary,'areas':areas,'not_measured':not_measured,
 'mechanism_status_proposals':{'note':'intelligence/mechanism_library.json DEĞİŞTİRİLMEDİ; yalnız öneri. "verified (kısmi kapsam)" yalnız ölçümle desteklenen alt davranışı kapsar.','proposals':mech_out},
 'dna_validation':dna_val,
 'caveats':['Ses referanstan kopyalandı; ses senkron/ses metrikleri anlamsız.','Render kesimleri referanstan alındı: kesim eşleşmesi girdi eşleşmesidir, mekanizma kanıtı değildir.','Referansta kamera ölçeği 14/26 shotta (SHOT-007/008 ayrı sayıldı) güvenilir ölçülemedi (faz korelasyonu peak<0.10).','Altın-küre maske metrikleri (genlik, alan, merkez) proxy\'dir; kırpma/örtme nedeniyle mutlak değer değil iki video arası oran anlamlıdır.','Karakter oranı ölçümü yalnız 4 kare; yüz-blob (saç dışı) tabanlı.','Render kesim listesindeki k409 fazlalığı referansın SHOTFIX-001\'iyle aynı yanlış pozitif (sarsıntı); gerçek sapma değil.'],
 'unknowns':[{'param':'Referans kamera dolly (14 shot)','how_to_resolve':'arka plan özellik takibi (prop köşeleri) ile ölçek tahmini'},{'param':'Karakter çene->ayak oranı bağımsız doğrulama','how_to_resolve':'zemin kontaktı maskeleme ile ayak tespiti'},{'param':'Perspektif/FOV','how_to_resolve':'ufuk ve zemin ızgara kaçış noktası ölçümü (3D sahne yeniden kurulumu gerekir)'}],
 'tools_used':['python3 tools/compare.py','tools/graph_check.py --affected','ffmpeg','analysis/scripts/val/*.py'],
 'artifacts':{'scripts':'analysis/scripts/val/','side_by_side':['validation/side_by_side/m1.jpg (f40,120,250,360,460,560)','m2.jpg (f680,740,800,880,940,1000)','m3.jpg (f1080,1190,1280,1340,1440,1600)','m4.jpg (f620,1420,1510,1532,1630,1662)','m5.jpg (f1042,1051,1059)','m6.jpg (f426,474,1100)']},
 'history':[{'iteration':1,'ssim_ffmpeg_all':M['ssim_ffmpeg_all'],'ssim_gray_mean':M['ssim_gray_mean'],'psnr_db':M['psnr_ffmpeg_avg_db'],'motion_energy_correlation':M['motion_energy_correlation'],'palette_distance_rgb':M['palette_distance_rgb'],'cuts_matched':'24/24','improvement_ssim_pct':None,'note':'ilk iterasyon; önceki metrik yok'}],
 'stop_recommended':False,'stop_reason':'Önceki iterasyon yok; iyileşme hesaplanamaz.'}
json.dump(rep,open(R+'validation/validation_report.json','w'),ensure_ascii=False,indent=1)
print('ok',summary['by_status'],summary['by_fixability'])
