#!/usr/bin/env python3
"""VALIDATION AGENT iterasyon 1: scratchpad ölçüm çıktılarını + validation/metrics.json'u birleştirir ->
validation/val_measurements.json, validation/validation_report.json, validation/deviations.json.
Ön koşul: cache_frames.py, cam_compare.py, light_color.py, osc_compare.py, counter_compare.py, cap_compare.py, rea_compare.py,
shake_compare.py, obj_pos.py, me_compare.py, char_consistency.py, event_order.py çalıştırılmış olmalı (çıktılar scratchpad/val/)."""
import json, subprocess, re, numpy as np, os
R='/home/user/tersinem-hendislik/'; SP='/tmp/claude-0/s/029102691507/scratchpad/val/'
L=lambda n: json.load(open(SP+n))
M=json.load(open(R+'validation/metrics.json'))
cam=L('cam_compare.json'); light=L('light_color.json'); osc=L('osc_compare.json'); cnt=L('counter_compare.json'); cap=L('cap_compare.json')
rea=L('rea_compare.json'); shk=L('shake_compare.json'); obj=L('obj_pos.json'); me=L('me_compare.json'); chc=L('char_consistency.json'); ev=L('event_order.json')
chr_=L('char_ratio.json')

# ---------------- türetilmiş istatistikler ----------------
rel=[c for c in cam if c['ref']['min_peak']>=0.10]
cam_rows=[{'id':c['id'],'ref_rate':c['ref']['rate_pct_s'],'out_rate':c['out']['rate_pct_s'],'ref_min_peak':c['ref']['min_peak'],'out_min_peak':c['out']['min_peak'],
           'ref_direct_scale':c['ref']['direct_scale'],'out_direct_scale':c['out']['direct_scale']} for c in cam]
rel_err=[abs(c['ref']['rate_pct_s']-c['out']['rate_pct_s']) for c in rel]
cam_sum={'n_shots':len(cam),'n_reliable_ref(min_peak>=0.10)':len(rel),'reliable_ids':[c['id'] for c in rel],
         'mean_abs_rate_err_pct_s_reliable':round(float(np.mean(rel_err)),2),'median_abs_rate_err_pct_s_reliable':round(float(np.median(rel_err)),2),
         'n_unreliable_ref':len(cam)-len(rel),'out_min_peak_overall':min(c['out']['min_peak'] for c in cam)}
ps=M['per_shot']; ssims=[p['ssim_gray'] for p in ps]
shot_sum={'n_shots':len(ps),'n_below_0.10':sum(1 for s in ssims if s<0.10),'min':min(ps,key=lambda p:p['ssim_gray']),'max':max(ps,key=lambda p:p['ssim_gray']),
          'median':round(float(np.median(ssims)),4),'worst5':sorted(ps,key=lambda p:p['ssim_gray'])[:5]}
# kafa genişliği oranı (yüz blob, aynı yöntem, 4 kare)
hw=[]
for f in ('f40','f1190','f1340','f800'):
    o=chr_.get(f+'_out'); r=chr_.get(f+'_ref')
    if o and r: hw.append({'frame':int(f[1:]),'out_head_w_frac':o[0]['head_w_frac_W'],'ref_head_w_frac':r[0]['head_w_frac_W'],'ratio':round(o[0]['head_w_frac_W']/r[0]['head_w_frac_W'],2),
                           'out_face_aspect':o[0]['aspect_h_over_w'],'ref_face_aspect':r[0]['aspect_h_over_w']})
body_ref=[chr_[k][0]['body']['body_w_HU'] for k in ('f40_ref','f1190_ref','f1340_ref') if chr_.get(k) and chr_[k][0].get('body')]
body_out=[chr_[k][0]['body']['body_w_HU'] for k in ('f40_out','f460_out','f1190_out','f1340_out') if chr_.get(k) and chr_[k][0].get('body')]
chr_sum={'head_width_ratio_out_over_ref':hw,'head_width_ratio_range':[min(h['ratio'] for h in hw),max(h['ratio'] for h in hw)],
         'face_visible_aspect_out_mean':round(float(np.mean([h['out_face_aspect'] for h in hw])),3),'face_visible_aspect_ref_mean':round(float(np.mean([h['ref_face_aspect'] for h in hw])),3),
         'patron_body_w_HU_ref_mean':round(float(np.mean(body_ref)),3),'patron_body_w_HU_out_mean':round(float(np.mean(body_out)),3),'dna_patron_body_w_HU':0.96,'dna_patron_chin_to_feet_HU':2.33,
         'render_chin_to_feet_HU_unclipped':[chr_['f460_out'][0]['body']['chin_to_feet_HU'],chr_['f1340_out'][0]['body']['chin_to_feet_HU']]}
meas={'cam_dolly':{'summary':cam_sum,'per_shot':cam_rows},'light_color':light,'ball_oscillation':osc,'counter':{'summary':cnt['summary']},'captions':cap['summary'],'board_tilt':rea,
      'shake':{'summary':shk['summary']},'object_position_gold_sphere':obj,'motion_energy':me,'character_consistency':chc['summary'],'character_ratio':chr_sum,'event_order':ev,'per_shot_ssim':shot_sum}
json.dump(meas,open(R+'validation/val_measurements.json','w'),indent=1,ensure_ascii=False)

# ---------------- graph_check ----------------
def downstream(i):
    o=subprocess.run(['python3','tools/graph_check.py','--affected',i],capture_output=True,text=True,cwd=R).stdout
    m=re.search(r"etkilenen \(\d+\): (\[.*\])",o); return json.loads(m.group(1).replace("'",'"')) if m else []
def aff(seeds):
    s=set(seeds)
    for i in seeds: s|=set(downstream(i))
    return sorted(s)

V='validation/val_measurements.json'
S='analysis/scripts/val/'
cm=cnt['summary']; cs=cap['summary']; sh=shk['summary']; osm=osc
DEV=[]
def dev(**k): DEV.append(k)

dev(id='DEV-001',rank=1,area='görsel stil / ortam / materyal',
 deviation='3D PBR-benzeri ortam, doku, cast shadow, AO, atmosfer, parçacık (yağmur, yaprak, şimşek) ve prop detayları yok; ortam düz renk/gradyan + 2D silüet proxy.',
 measurement={'reference':{'ssim_gray_mean_shot_median':None,'ssim_ffmpeg_all':None},'output':None,'delta':None,'tool':None},
 root_cause='Araç sınırı: Blender/3D motor/PBR/parçacık aracı yok (reconstruction/available_tools.json; manifest not_reproduced[0,1,6]). DNA doğru (STY-STRUCT-001 env_3d + toon karakter kartı hibriti); hata DNA\'da değil.',
 affected_module='dna/style_dna.json',seeds=['STY-STRUCT-001'],
 fix='Mevcut araçlarla kapanamaz (3D sahne/PBR yok). Yalnız yan etkiler hafifletilebilir (bkz. DEV-008 doygunluk/kontrast, DEV-002 hareket). 3D motor (Blender) eklenirse yeniden üretim gerekir.',
 status='wont_fix',fixability='tool_limit',dna_root_cause='no',
 evidence=['validation/metrics.json: ssim_gray_mean 0.2171, ssim_ffmpeg_all 0.4514, PSNR 13.95 dB, palette_distance_rgb 29.07','shot başına SSIM medyan %.3f, 7/25 shot < 0.10 (SHOT-025 0.011, SHOT-011 0.039, SHOT-024 0.070)'%shot_sum['median'],'side_by_side/m1.jpg..m4.jpg (kare çiftleri)'])
DEV[-1]['measurement']={'reference':'3D render (referans)','output':'2D proxy','delta':{'ssim_ffmpeg_all':M['ssim_ffmpeg_all'],'ssim_gray_mean':M['ssim_gray_mean'],'psnr_db':M['psnr_ffmpeg_avg_db'],'palette_distance_rgb':M['palette_distance_rgb'],'per_shot_ssim_median':shot_sum['median'],'shots_ssim_below_0.10':shot_sum['n_below_0.10']},'tool':'python3 tools/compare.py (validation/metrics.json)'}

dev(id='DEV-002',rank=2,area='hareket zamanlaması / hareket enerjisi',
 deviation='Shot içi hareket enerjisi referansın ~%26\'sı; global korelasyon 0.765 büyük ölçüde kesim darbelerinden geliyor, kesim kareleri hariç 0.348, shot başına medyan korelasyon 0.217. Karakter jest/idle/dudak/parlaksı parallax hareketi yok.',
 measurement={'reference':{'mean_energy_excl_cuts':me['no_cut']['mean_energy_ref_excl_cuts']},'output':{'mean_energy_excl_cuts':me['no_cut']['mean_energy_out_excl_cuts']},
   'delta':{'energy_ratio_out_over_ref':me['no_cut']['energy_ratio_out_over_ref_excl_cuts'],'corr_all':me['no_cut']['corr_all'],'corr_excluding_cut_frames':me['no_cut']['corr_excluding_cut_frames'],'median_per_shot_corr':me['summary']['median_shot_corr'],'shots_with_ratio_lt_0.5':me['summary']['n_shots_ratio_lt_0.5'],'metrics_json_corr':M['motion_energy_correlation']},
   'tool':S+'me_compare.py (|Δgri| 180x320) ; tools/compare.py (corr 0.7783)'},
 root_cause='Yeniden üretim kapsamı: yalnız ölçülmüş sayısal eğrilere sahip hareketler uygulandı (salınım, tahta, tırmanış fazı); rig, jest, idle döngü (MOT-IDLE-001/MOT-CYC-001), dudak (MOT-LIP-001), 3D kamera parallaksı ve parçacıklar not_reproduced (manifest). compare.py korelasyonu kesim darbeleri nedeniyle iyimser.',
 affected_module='dna/motion_dna.json',seeds=['MOT-IDLE-001','MOT-CYC-001','MOT-LIP-001','MOT-POP-001'],
 fix='2D araçlarla kısmen düzeltilebilir: idle nefes/sallanma döngüsü (MOT-CYC-001), basit kol jestleri ve ağız flap\'i (MOT-LIP-001, ses RMS\'ine bağlı), ifade swap\'ları; yağmur/yaprak gibi parçacıklar. 3D parallaks ve gerçek rig düzeltilemez.',
 status='open',fixability='partially_fixable',dna_root_cause='no',
 evidence=[V+'#motion_energy','side_by_side/m2.jpg (f680-f1000)'])

dev(id='DEV-003',rank=3,area='karakter tutarlılığı / ifade / yüz',
 deviation='Tüm karakterler sabit nötr yüz (iki göz + bıyık); referanstaki ifade swap\'ları (korku, öfke, şaşkınlık, ter, yeşil/hasta yüz varyantları), kostüm detayları (düğme, cep, yaka, telsiz), el pozları yok.',
 measurement={'reference':'CHR-EXPR-001..009 ifade seti, kostüm detayı','output':'tek sabit yüz, düz renkli gövde','delta':{'patron_mor_gövde_RGB_ort_mesafe':chc['summary']['mean_dist_out_vs_ref_rgb'],'shotlar_arası_RGB_std_ref':chc['summary']['across_shot_std_ref_rgb'],'shotlar_arası_RGB_std_out':chc['summary']['across_shot_std_out_rgb'],'n_shot':chc['summary']['n_shots_with_patron_body']},'tool':S+'char_consistency.py + montaj gözlemi (side_by_side/m1-m4)'},
 root_cause='Çizim varlığı/rig yok (manifest not_reproduced[2,3]); yalnız CHR-TMPL-001 şablonu + CHR-CAST renkleri kullanıldı. Renk tutarlılığı iyi (shotlar arası sapma ref\'ten küçük = ışık varyasyonu yok), ifade ve detay eksik.',
 affected_module='dna/character_dna.json',seeds=['CHR-FACE-001','CHR-EXPR-001','CHR-EXPR-002','CHR-EXPR-003','CHR-EXPR-004','CHR-EXPR-005','CHR-EXPR-006','CHR-EXPR-007','CHR-EXPR-008','CHR-EXPR-009'],
 fix='2D araçlarla düzeltilebilir: CHR-EXPR-00x\'ten ifade swap\'ları (göz/ağız/kaş/ter/yeşil yüz) EVT-STATE zamanlarına bağlanır; kostüm detayları (düğme, cep, yaka) şablona eklenir. Karakter varyant tutarlılığı (renk) korunur.',
 status='open',fixability='fixable_with_current_tools',dna_root_cause='no',
 evidence=[V+'#character_consistency','side_by_side/m1.jpg f40/f250/f460','side_by_side/m3.jpg f1190/f1340/f1440'])

dev(id='DEV-004',rank=4,area='kadraj / anatomik oranlar (karakter ölçeği)',
 deviation='Render karakter kafası referanstan %%%d-%d daha geniş (yüz-blob genişliği/kare genişliği, 4 kare): karakterler kadrajı fazla dolduruyor.'%(round((chr_sum['head_width_ratio_range'][0]-1)*100),round((chr_sum['head_width_ratio_range'][1]-1)*100)),
 measurement={'reference':[{'frame':h['frame'],'head_w_frac':h['ref_head_w_frac']} for h in hw],'output':[{'frame':h['frame'],'head_w_frac':h['out_head_w_frac']} for h in hw],'delta':{'ratio_out_over_ref':[h['ratio'] for h in hw]},'tool':S+'char_ratio.py (renk segmentasyonu, aynı yöntem iki videoda; n=4 kare, düşük örnek)'},
 root_cause='DNA kaynaklı: karakter ölçeği render.py::place_cast içinde CAM-SHOT framing alanlarından (head_top_y_pct / bottom_y_pct: gözleme dayalı yüzde, "observed"; bottom_y\'nin ayak ucunu temsil ettiği varsayımı: kırpma/örtme varsa HU şişer - çıkarım, test edilmedi) türetiliyor; shot başına kafa genişliği (px/H) hiç ölçülmemiş (yalnız CHR-CAST-001 tek kare). Oran şablonu (gövde genişliği/HU) doğru (aşağı bak).',
 affected_module='dna/camera_dna.json',seeds=['CAM-RULE-002'],
 fix='camera_dna CAM-SHOT-001..026\'ya shot başına ölçülmüş kafa genişliği (head_w_frac_W, orta kare) ekle (char_ratio.py yöntemi tüm shotlara genişletilir); place_cast HU\'yu bu değerden türet, kırpılmış (feet_clipped) shotlarda tam-boy varsayımını kaldır. Mevcut araçlarla yapılabilir.',
 status='open',fixability='fixable_with_current_tools',dna_root_cause='yes',
 evidence=[V+'#character_ratio','side_by_side/m3.jpg f1190/f1340','body_w_HU: ref %.3f (n=3) vs DNA 0.96 vs render %.3f -> CHR-CAST-001 gövde genişliği doğrulandı (±3%%)'%(chr_sum['patron_body_w_HU_ref_mean'],chr_sum['patron_body_w_HU_out_mean'])])

dev(id='DEV-005',rank=5,area='nesne konumları / mekân içeriği',
 deviation='Bazı shotlarda mekân/prop kümesi yanlış: SHOT-022\'de referansta küre yok (gözlem katı lobisi, altın alan %3.9) ama render büyük küre çiziyor (%23.8); SHOT-025/011/012/016 prop ve mekân içeriği (kuyruk, pencere manzarası, bozuk kule/şehir, yağmur) eksik; küre merkezi çoğu shotta referanstan yukarıda (ort. |Δcy| 0.074).',
 measurement={'reference':{'SHOT-022_gold_area':obj['shots'][21]['ref']['area'],'SHOT-025_gold_area':obj['shots'][23]['ref']['area']},'output':{'SHOT-022_gold_area':obj['shots'][21]['out']['area'],'SHOT-025_gold_area':obj['shots'][23]['out']['area']},
   'delta':{'sphere_area_ratio_median':obj['summary']['area_ratio_out_over_ref_median'],'mean_abs_centroid_dx':obj['summary']['mean_abs_centroid_dx'],'mean_abs_centroid_dy':obj['summary']['mean_abs_centroid_dy'],'largest_cy_offsets':'SHOT-013 (0.486 vs 0.298), SHOT-002 (0.469 vs 0.326), SHOT-022'},'tool':S+'obj_pos.py (altın maske, 180x320, orta %40 kare; proxy)'},
 root_cause='Kısmen DNA eksikliği: manifest unknowns "küre shot başına konum/çap" hiç ölçülmedi, render sabit düzen varsayıyor; ayrıca LOC_KIND eşlemesi (ENV-LOC-002 -> interior_observatory = her zaman küre) SHOT-022 gibi küresiz alt setleri ayırt etmiyor (ENV-SET/sub_set tanımı yok).',
 affected_module='dna/environment_dna.json',seeds=['ENV-LOC-002','ENV-LOC-007','ENV-PROP-001'],
 fix='ENVIRONMENT agent: shot başına küre bbox/çap (segmentasyon), SHOT-022/025 için küresiz alt set tanımı; build_params.py\'da shot başına sphere_bbox kullan. Mevcut araçlarla yapılabilir (3D detay hariç).',
 status='open',fixability='fixable_with_current_tools',dna_root_cause='yes',
 evidence=[V+'#object_position_gold_sphere','side_by_side/m3.jpg f1280','side_by_side/m4.jpg f1510/f1532'])

dev(id='DEV-006',rank=6,area='altyazı (stil + metin)',
 deviation='Altyazı metni: rakamlar tek kart ("660", "2004.") — referans yazıyla ("altmış", "dört,"); noktalama farkı ("bağırıyor." vs "bağırıyor:"); yazı alanı referansın %%%d\'i (beyaz piksel alanı oranı, IQR %.2f-%.2f); koyu gölge yok.'%(round(cs['white_pixel_ratio_out_over_ref_median']*100),cs['white_pixel_ratio_p25_p75'][0],cs['white_pixel_ratio_p25_p75'][1]),
 measurement={'reference':{'caption_onsets_detected':cs['n_ref_onsets']},'output':{'caption_onsets_detected':cs['n_out_onsets']},'delta':{'white_pixel_ratio_out_over_ref_median':cs['white_pixel_ratio_out_over_ref_median'],'estimated_linear_size_ratio':round(cs['white_pixel_ratio_out_over_ref_median']**0.5,2),'ref_only_onsets':len(cs['ref_only_onsets']),'out_only_onsets':len(cs['out_only_onsets']),'note':'ref_only onsetlerin bir kısmı sayı kartlarının yazıyla bölünmesinden olabilir (tahmin); out_only onsetler (k411-509, k1390-1476) sahnedeki beyaz piksellerden yanlış pozitif olasılığı yüksek'},'tool':S+'cap_compare.py (capscan.py yöntemi: crop 60,800,600x160, beyaz maske)'},
 root_cause='(a) Metin kaynağı: params.json captions.track rakamları sayı olarak taşıyor; EDT-CAP-001.text_source "rakamlar yazıyla" diyor, alt-kelime zamanı olmadığı için uygulanmadı (manifest not_reproduced[7]). (b) Boyut: STY-TYPO-001 xheight_ratio_h=0.02 (aralık 0.017-0.028, medyan seçildi) + font ikamesi (Inter ExtraBold, referans fontu bilinmiyor) -> alan %27 küçük. DNA aralığı doğru değeri içeriyor; medyan seçimi/font farkı. (c) koyu gölge ofseti ölçülmedi.',
 affected_module='dna/style_dna.json',seeds=['STY-TYPO-001','EDT-CAP-001'],
 fix='Rakamları yazıyla aç ve kart sürelerini eşit bölerek (ses kelime sınırı için transkript zamanı gerekirse transcribe.py word-level) ayır; font boyutunu ~1.17x artır (x-height ~0.0234 H, DNA aralığında); kontur+gölge ofseti referans karelerinden ölç.',
 status='open',fixability='fixable_with_current_tools',dna_root_cause='partial',
 evidence=[V+'#captions','side_by_side/m1.jpg f40/f360','side_by_side/m2.jpg f800'])

dev(id='DEV-007',rank=7,area='kamera hareketleri (dolly)',
 deviation='Vurgu shotlarında (SHOT-001, SHOT-024) referans ölçek eğrisinin itildikten sonra geri döndüğü görülüyor (1.255->1.056 ve 1.206->0.982; faz korelasyonu peak 0.04-0.14: DÜŞÜK güven, ilk çeyrek/yarı güvenilir) fakat render son değerde kenetli (1.249 / 1.203). Taban hız 4.35 %/s varsayımı referansın sabit/yavaş olduğu shotlarda uygulandı (ör. SHOT-016: ref 0.4 vs render 4.33 %/s).',
 measurement={'reference':{'SHOT-001_curve':[c['scale'] for c in cam[0]['ref']['curve']],'SHOT-024_curve':[c['scale'] for c in cam[23]['ref']['curve']],'SHOT-016_rate':cam[15]['ref']['rate_pct_s']},'output':{'SHOT-001_curve':[c['scale'] for c in cam[0]['out']['curve']],'SHOT-024_curve':[c['scale'] for c in cam[23]['out']['curve']],'SHOT-016_rate':cam[15]['out']['rate_pct_s']},
   'delta':{'mean_abs_rate_err_pct_s_reliable_shots':cam_sum['mean_abs_rate_err_pct_s_reliable'],'median_abs_rate_err_pct_s_reliable_shots':cam_sum['median_abs_rate_err_pct_s_reliable'],'n_reliable_of_26':cam_sum['n_reliable_ref(min_peak>=0.10)'],'caveat':'referans tahmin peak\'i düşük (3D parallaks); 14/26 shotta (SHOT-007/008 ayrı sayıldı) referans ölçeği güvenilir değil'},'tool':S+'cam_compare.py (camagent/cam_motion.py yöntemi, merkez-ölçek ızgara + faz korelasyonu)'},
 root_cause='DNA eksikliği (yanlış değil): CAM-DOLLY-001/002 yalnız ilk yarım/çeyrek ölçülmüş (scale_at_half 1.255 doğrulandı: render 1.249), shot sonu eğrisi (geri dönüş) kaydedilmemiş; MEC-CAM-001 tek yönlü doğrusal varsayıyor. CAM-RULE-001 taban hızı (4.35 %/s medyan) güvenilir ölçümü olmayan shotlara kopyalandı ("measured(base)").',
 affected_module='dna/camera_dna.json',seeds=['CAM-DOLLY-001','CAM-DOLLY-002','CAM-RULE-001'],
 fix='SHOT-001/024 için push-then-return eğrisi (4 nokta) DNA\'ya yaz, MEC-CAM-001\'e parçalı doğrusal eğri desteği; güvenilir olmayan shotlarda faz korelasyonu yerine öznitelik takibi (arka plan prop\'ları) ile yeniden ölç, taban hızı yalnız ölçümü olmayanlarda ve işaretli kullan.',
 status='open',fixability='fixable_with_current_tools',dna_root_cause='partial',
 evidence=[V+'#cam_dolly','render ölçümü güvenilir (out min_peak>=%.2f)'%cam_sum['out_min_peak_overall']])

dev(id='DEV-008',rank=8,area='renk ve ışık',
 deviation='Shot başına ortalama parlaklık eşleşiyor (|ΔY| ort. %.3f) ama doygunluk ort. %.3f düşük (ref %.3f / render %.3f), kontrast (Y std) ort. %.3f düşük; SHOT-011 (fırtına gecesi) render +%.3f fazla parlak, SHOT-022 +%.3f fazla doygun, SHOT-003 %.3f az doygun.'%(light['summary']['d_luma_mean_abs'],light['summary']['d_sat_mean'],light['summary']['ref_sat_mean'],light['summary']['out_sat_mean'],light['summary']['d_contrast_mean'],[s for s in light['shots'] if s['id']=='SHOT-011'][0]['d_luma'],[s for s in light['shots'] if s['id']=='SHOT-022'][0]['d_sat'],[s for s in light['shots'] if s['id']=='SHOT-003'][0]['d_sat']),
 measurement={'reference':{'sat_mean':light['summary']['ref_sat_mean']},'output':{'sat_mean':light['summary']['out_sat_mean']},'delta':light['summary'],'tool':S+'light_color.py (180x320 RGB, shot başına ort., kesim ±2 kare hariç)'},
 root_cause='MEC-LGT-001/LGT-GRADE yalnız shot ortalama RGB\'sine derecelendirme yapıyor (hedef ölçülmüş; bu yüzden luma eşleşmesi kısmen tautolojik); ışık-gölge, vinyet, parlama, gradyan kontrastı yok; kazanç kıskacı [0.7,1.4] SHOT-011\'de yetersiz kalmış olabilir (çıkarım, test edilmedi).',
 affected_module='dna/lighting_dna.json',seeds=['LGT-GRADE-001','LGT-GRADE-002'],
 fix='Shot başına kontrast (S-eğrisi) ve doygunluk kazancını compare ölçümünden kalibre et (2D araçlarla yapılabilir); kazanç kıskacını SHOT-011/022 için gevşet. Gerçek ışık/gölge (3D) düzeltilemez (DEV-001).',
 status='open',fixability='partially_fixable',dna_root_cause='no',
 evidence=[V+'#light_color'])

dev(id='DEV-009',rank=9,area='hareket yörüngeleri (kamera sarsıntısı)',
 deviation='Deprem sarsıntısı: render genliği referansın ~2.3 katı, sönüm ~11 kare (referansta ~3 kare), yalnız yatay eksen; referansta dx ve dy birlikte.',
 measurement={'reference':{'dx_f408':-1.8,'dy_f408':1.9,'dx_f409':1.1,'dy_f409':-1.0,'settled_by_frame':411},'output':{'dx_f408':4.1,'dy_f408':-0.1,'dx_f409':-3.1,'settled_by_frame':'~418 (|dx|<0.4)'},
   'delta':{'amplitude_ratio_out_over_ref':round(4.1/1.8,2),'unit':'px @180 genişlik, kare 402 taban çizgisine göre öteleme'},'tool':S+'shake_compare.py (faz korelasyonu; ref pc peak 0.30-0.49 yani gürültülü)'},
 root_cause='DNA hatası: PHY-SHAKE-001 tepe 4.19 px kare-kare fark (işaret her karede değişiyor) üzerinden alınmış; taban çizgisine göre öteleme genliği ≈ yarısı (1.8-1.1 px). Sönüm süresi (11 kare) mutlak fark (absdiff/hareket bulanıklığı) eğrisinden; ofset eğrisinde ~3 kare. DNA parametresi yanlış ölçülmüş -> yeniden üretim 2.3x büyük.',
 affected_module='dna/physics_dna.json',seeds=['PHY-SHAKE-001'],
 fix='PHY-SHAKE-001: amp_frame_width ≈ 0.0100 (1.8/180), tau ≈ 1.2-1.5 kare (3 karede söner), iki eksen (dx,dy, benzer genlik) olarak güncelle; MEC-FXS-001 parametrelerini yeniden türet; yalnız kare 408-411 yeniden doğrulanır.',
 status='open',fixability='fixable_with_current_tools',dna_root_cause='yes',
 evidence=[V+'#shake','analysis/scripts/phy/data/shake_quake.json (DNA: 408: dx -1.69, 409: +2.94 = ardışık fark)'])

dev(id='DEV-010',rank=10,area='hareket zamanlaması (SAPMA sayacı)',
 deviation='SAPMA sayacı eğrisi referanstan gecikmeli: artış k724\'te başlıyor (ref k717), 91 eşiği k%d (ref k%d), 100 değerine k%d (ref k%d); ort. mutlak fark %.1f cm, maks. %d cm; k740\'ta render "69 CM", referans "79 CM".'%(cm['first_frame_ge_91_out'],cm['first_frame_ge_91_ref'],cm['first_frame_100_out'],cm['first_frame_100_ref'],cm['mean_abs_diff'],cm['max_abs_diff']),
 measurement={'reference':{'first_gt34':cm['first_frame_gt34_ref'],'ge91':cm['first_frame_ge_91_ref'],'reach100':cm['first_frame_100_ref']},'output':{'first_gt34':cm['first_frame_gt34_out'],'ge91':cm['first_frame_ge_91_out'],'reach100':cm['first_frame_100_out']},'delta':{'mean_abs_diff_cm':cm['mean_abs_diff'],'max_abs_diff_cm':cm['max_abs_diff'],'exact_match_frames':'%d/%d'%(cm['exact_match_frames'],cm['n'])},'tool':S+'counter_compare.py (render fontuyla şablon IoU %.2f; ref değerleri DNA counter_values.json)'%cm['mean_iou']},
 root_cause='Mekanizma formülü DNA ile çelişiyor: MEC-OSC-001.counter_from_x sayacı topun x(710)\'dan yer değiştirmesine bağlıyor (x_start=xs[0]); top k716\'da tepe yaptığı için u>0 ancak ~k722.6\'dan sonra (tepe simetrisi) başlıyor -> ~7 kare gecikme. DNA MOT-CNT-001 (ölçülmüş cubic-bezier(0.5,0.3,0.5,0.7), k716-754) doğru: k740 DNA=79 ve referans kare görsel olarak "79 CM".',
 affected_module='dna/motion_dna.json',seeds=['MOT-CNT-001'],
 fix='MEC-OSC-001.counter_from_x: x_start = tepe konumu (max(xs), k716.3) al veya sayacı doğrudan MOT-CNT-001 cubic-bezier\'iyle (hold 710-716, süre 38) sür; render.py counter_vals yeniden üret. Yalnız SHOT-013 etkilenir.',
 status='open',fixability='fixable_with_current_tools',dna_root_cause='no',
 evidence=[V+'#counter','side_by_side/m2.jpg f740'])

dev(id='DEV-011',rank=11,area='nesne konumları (prop yerleşimi)',
 deviation='Sabit-bbox propları dolly ölçeği altında kadraj dışına taşıyor: "BİLET" tabelası solda kırpık ("İLET", f1530/f1662), "MERAK ETMEYİN / TOP DÜŞMEZ" plakası alttan ve yanlardan kırpık (f1440/f1530/f1662); referansta tam görünür ve sahne içine perspektifle oturuyor.',
 measurement={'reference':'tabela/plaka tam görünür (f1420,f1530,f1662)','output':'kırpık','delta':'sayısal ölçülmedi (gözlem)','tool':'montaj gözlemi side_by_side/m3.jpg f1440, m4.jpg f1530/f1662'},
 root_cause='ENV-PROP-016/018 konumları shot başı normalleştirilmiş bbox olarak tek kez alınmış; render kamera ölçeğini sahneye uygularken bbox merkez pivotuyla büyüyor (sign_bbox_026 solda 0.05); DNA bbox\'ları dolly sonu durumunu temsil etmiyor.',
 affected_module='dna/environment_dna.json',seeds=['ENV-PROP-016','ENV-PROP-018'],
 fix='SHOT-024..026 için prop bbox\'larını shot ortası karede yeniden ölç ve dolly pivotuna göre ters ölçekle; ya da prop\'ları kamera katmanı dışında kadraj bbox\'ında tut.',
 status='open',fixability='fixable_with_current_tools',dna_root_cause='partial',
 evidence=['side_by_side/m3.jpg','side_by_side/m4.jpg'])

dev(id='DEV-012',rank=12,area='fiziksel etkileşimler / çarpışma / rig eylemleri',
 deviation='Rig gerektiren eylemler yok: patron itme kolu (MOT-PUSH-001), tahtaya adım (MOT-STEP-001), maket bükülmesi (MOT-BEND-001), kement; karşı eğilme (patron gövde eğimi, 9 kare gecikmeli) uyuşmuyor: gövde-PCA eğim eğrisi korelasyonu r=%.2f (tahta eğimi ise uyuyor, bkz. mekanizma önerileri). Maket kırılması gri blok proxy ile temsil.'%rea['body_tilt']['corr_detrended'],
 measurement={'reference':{'body_tilt_range_deg':rea['body_tilt']['ref_range_deg'],'max_frame':rea['body_tilt']['ref_max_frame'],'min_frame':rea['body_tilt']['ref_min_frame']},'output':{'body_tilt_range_deg':rea['body_tilt']['out_range_deg'],'max_frame':rea['body_tilt']['out_max_frame'],'min_frame':rea['body_tilt']['out_min_frame']},'delta':{'corr':rea['body_tilt']['corr_detrended'],'caveat':'mor-maske PCA eğimi kaba bir yöntem; ref mutlak açısı farklı poz nedeniyle 27-40° vs 9-19°'},'tool':S+'rea_compare.py (board.py yöntemi)'},
 root_cause='Rig yok (manifest not_reproduced[3]); karşı eğilme yalnız counter_lean formülü (MEC-REA-001, gain -0.292, lag 9) ile uygulanmış; ölçüm gövde eğiminin referansla örtüşmediğini gösteriyor (formül veya poz parametresi hatalı olabilir - kök neden doğrulanmadı).',
 affected_module='dna/motion_dna.json',seeds=['MOT-BEND-001','MOT-STEP-001','MOT-PUSH-001','MOT-LEAN-001'],
 fix='MOT-LEAN-001 eğrisini referans gövde eğiminden doğrudan ölç (başka yöntem: baş merkezi x kaydırması) ve formülü kalibre et; basit 2D itme/adım/bükülme proxy\'leri (kol açısı, gövde eğimi) eklenebilir. Gerçek rig/bükülen maket 3D gerektirir (wont_fix o kısım).',
 status='open',fixability='partially_fixable',dna_root_cause='possible',
 evidence=[V+'#board_tilt','side_by_side/m6.jpg f426'])

dev(id='DEV-013',rank=13,area='anatomik oranlar (saç/kafa geometrisi)',
 deviation='Görünen yüz oranı: render saç kapağı yüzü daha çok örtüyor (yüz-blob yükseklik/genişlik render %.2f vs ref %.2f, 4 kare); gövde genişliği/HU doğru (ref %.3f, render %.3f, DNA 0.96).'%(chr_sum['face_visible_aspect_out_mean'],chr_sum['face_visible_aspect_ref_mean'],chr_sum['patron_body_w_HU_ref_mean'],chr_sum['patron_body_w_HU_out_mean']),
 measurement={'reference':{'face_visible_aspect':chr_sum['face_visible_aspect_ref_mean']},'output':{'face_visible_aspect':chr_sum['face_visible_aspect_out_mean']},'delta':{'patron_body_w_HU_err_pct':round((chr_sum['patron_body_w_HU_out_mean']/chr_sum['patron_body_w_HU_ref_mean']-1)*100,1)},'tool':S+'char_ratio.py'},
 root_cause='DNA eksikliği: CHR-CAST-001 saç için yalnız renk (hair_young/old) veriyor, saç kapağı geometrisi/yüksekliği yok; render düz bir kapak çiziyor.',
 affected_module='dna/character_dna.json',seeds=['CHR-CAST-001'],
 fix='CHR-CAST-001\'e saç kapağı yüksekliği (HU) ekle (referans yüz-blob/baş oranından ölç), render draw_char güncelle.',
 status='open',fixability='fixable_with_current_tools',dna_root_cause='yes',
 evidence=[V+'#character_ratio','side_by_side/m3.jpg f1190'])

dev(id='DEV-014',rank=14,area='hareket yörüngeleri (top salınımı)',
 deviation='Top salınımı SHOT-013..015: periyot render %.1f vs ref %.2f kare (+%%%.1f, aynı tahmincide), tepe fazı farkı ≤2.7 kare; genlik proxy\'si render %.2f-%.2fx büyük (maske ağırlık merkezi).'%(osm['out_fit']['period_frames'],osm['ref_fit']['period_frames'],(osm['out_fit']['period_frames']/osm['ref_fit']['period_frames']-1)*100,min(osm['out_fit']['shots'][k]['amp_frame_w']/osm['ref_fit']['shots'][k]['amp_frame_w'] for k in osm['ref_fit']['shots']),max(osm['out_fit']['shots'][k]['amp_frame_w']/osm['ref_fit']['shots'][k]['amp_frame_w'] for k in osm['ref_fit']['shots'])),
 measurement={'reference':{'period_frames_fit':osm['ref_fit']['period_frames'],'amp_by_shot':{k:v['amp_frame_w'] for k,v in osm['ref_fit']['shots'].items()},'dna_period':88.4,'dna_amp':{'SHOT-013':0.1503,'SHOT-014':0.2539,'SHOT-015':0.2295}},'output':{'period_frames_fit':osm['out_fit']['period_frames'],'amp_by_shot':{k:v['amp_frame_w'] for k,v in osm['out_fit']['shots'].items()},'param_period':88.4},
   'delta':{'detrended_corr_per_shot':osm['detrended_corr_ref_vs_out'],'estimator_bias':'aynı tahminci render\'ın bilinen 88.4 parametresine 90.5 verdi (+2.4%) -> ref gerçek periyodu ≈84 olabilir (DNA aralığı 84.4-92.8 alt ucu)','amp_caveat':'maske merkezi kadraj kırpması ve örtme nedeniyle genliği küçük gösterir; DNA genlikleri (0.25/0.23) bu ölçümle doğrulanamadı'},'tool':S+'osc_compare.py'},
 root_cause='Periyot/faz DNA ile tutarlı (extrema 716.3/800.7 vs bağımsız ref uyumu 715.7/801.9) ama periyot aralığın üst yarısından seçilmiş (88.4; bağımsız tahmin ≈86); genlik: DNA\'daki SHOT-014/015 genlikleri (0.254/0.230) ayrı bir özellikle ölçülmüş (zemine göreli), maske ölçümünde shotlar arası yaklaşık eşit çıktı -> DNA genlik ölçeği yeniden doğrulanmalı.',
 affected_module='dna/motion_dna.json',seeds=['MOT-OSC-001'],
 fix='MOT-OSC-001 periyodunu tüm shotlardaki tepe konumlarına (ref) birlikte uydur, genliği render\'la aynı maske yöntemiyle kalibre et (render yönteminin ref ile eşitlendiği genlik).',
 status='open',fixability='fixable_with_current_tools',dna_root_cause='possible',
 evidence=[V+'#ball_oscillation'])

# ---------------- affected_components, JSON yaz ----------------
out=[]
for d in DEV:
    comps=aff(d['seeds'])
    o={'id':d['id'],'area':d['area'],'deviation':d['deviation'],'measurement':d['measurement'],'root_cause':d['root_cause'],'affected_module':d['affected_module'],
       'affected_components':comps,'fix':d['fix'],'status':d['status'],'severity_rank':d['rank'],'fixability':d['fixability'],'dna_root_cause':d['dna_root_cause'],
       'graph_check_seeds':d['seeds'],'evidence':d['evidence']}
    out.append(o)
json.dump({'iteration':1,'deviations':out,'note':'Sırama: önem sırası (severity_rank). fixability: fixable_with_current_tools | partially_fixable | tool_limit. dna_root_cause: yes (DNA parametresi yanlış/eksik ölçülmüş) | partial | possible | no. affected_components = graph_check --affected çıktısı (tohum bileşenler dahil).'},
          open(R+'validation/deviations.json','w'),ensure_ascii=False,indent=1)
print('deviations',len(out))
json.dump({k:v for k,v in {'cam_sum':cam_sum,'shot_sum':shot_sum,'chr_sum':chr_sum}.items()},open(SP+'builder_sums.json','w'),indent=1)
