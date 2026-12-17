import json
R='/home/user/tersinem-hendislik/'
shots={x['id']:x for x in json.load(open(R+'analysis/shots.json'))['shots']}
cm={x['id']:x for x in json.load(open('cam_motion.json'))['shots']}
KF={}
import glob,os
for f in glob.glob(R+'analysis/frames/keyframes/mid_SHOT-*.png'):
    b=os.path.basename(f); KF[b[4:12]]='analysis/frames/keyframes/'+b
# framing table (observed on mid keyframe, % of frame, +-5)
# id: scale, subject, head_top, bottom, x, angle, move, move_conf, note
T={
'SHOT-001':('MFS','Patron',47,97,45,'low_angle_strong','dolly_in_fast','inferred_high','Top alt yüzü üstte; karakter hızla büyüyor, paralaks var'),
'SHOT-002':('FS','Mühendis',45,97,63,'eye_level_slight_low','dolly_in_slow','inferred_high',''),
'SHOT-003':('WS_object',None,None,None,50,'high_angle','push_in_with_vertical','inferred_low','Top katmanları montaj animasyonu; içerik hareketi ölçümü bozuyor'),
'SHOT-004':('FS_two_shot','Patron+Mühendis',37,95,30,'eye_level_slight_low','dolly_in_slow','inferred_high','Mühendis x≈75, kafa üstü≈30'),
'SHOT-005':('FS','Mühendis',30,92,50,'eye_level_slight_low','dolly_in_slow','inferred_high',''),
'SHOT-006':('EWS',None,None,None,55,'eye_level','push_in_slow','inferred_low','Taipei 101 kulesi y 20-55'),
'SHOT-007':('MS','Mühendis',25,62,40,'eye_level','push_in_very_slow','inferred_low','Masa alt gövdeyi kesiyor'),
'SHOT-008':('MS','Mühendis',25,62,50,'eye_level','push_in_slow','inferred_low',''),
'SHOT-009':('MS','Patron',33,70,40,'eye_level','lateral_content_right','inferred_low','Karakter/fan hareketi ölçümü baskılıyor'),
'SHOT-010':('FS','Patron',37,80,45,'eye_level','static_or_slight_lateral','inferred_low','Yıl kartları (grafik) sola kayıyor; ölçümü bozuyor'),
'SHOT-011':('EWS',None,None,None,47,'low_angle_mild','push_in_slow','inferred_high','Fırtınada kule y 30-65'),
'SHOT-012':('WS',None,None,None,50,'eye_level','push_in_very_slow','inferred_low','Sokak, ağaç devriliyor'),
'SHOT-013':('FS','Patron',48,85,40,'eye_level_slight_low','push_in','inferred_low','SAPMA tabelası; bantlar arası ölçek eşit -> zoom/dolly ayırt edilemedi'),
'SHOT-014':('FS_group','Patron+2 işçi',37,78,45,'eye_level_slight_low','push_in_slow','inferred_low',''),
'SHOT-015':('FS_group','Patron+Mühendis+işçi',30,80,50,'eye_level_slight_low','unknown','hypothesis','Kare içi karakter girişi; global ölçüm güvenilmez'),
'SHOT-016':('WS','2 küçük karakter',50,72,65,'eye_level','tilt_up_or_crane','inferred_low','Kule arka plan merkezde'),
'SHOT-017':('FS_two_shot','Patron+Mühendis',30,75,50,'eye_level_slight_low','push_in_slow','inferred_low','Patron x≈32, Mühendis x≈70'),
'SHOT-018':('FS','Patron',33,80,55,'eye_level_slight_low','unknown','hypothesis','Denge tahtasında sallanma ölçümü baskılıyor'),
'SHOT-019':('FS','Mühendis',30,95,30,'eye_level_slight_low','push_in_very_slow','inferred_low','Kule maketi x≈65'),
'SHOT-020':('FS','Patron',38,97,50,'eye_level_slight_low','dolly_in_slow','inferred_high',''),
'SHOT-021':('FS','Mühendis',30,95,40,'eye_level_slight_low','dolly_in_slow','inferred_high','Kule maketi sağda'),
'SHOT-022':('FS_group','4 turist',35,75,50,'eye_level_slight_high','push_in_very_slow','inferred_low',''),
'SHOT-023':('MFS','Patron',38,90,45,'eye_level_slight_low','dolly_in_slow','inferred_high','Fatura x≈75'),
'SHOT-024':('WS_group','Bilet gişesi+turistler',45,90,50,'eye_level_slight_high','dolly_in_fast','inferred_high','Güçlü paralaks: ön plan karakterleri toptan çok daha hızlı büyüyor'),
'SHOT-025':('MCU_group','Turistler',35,70,55,'eye_level','push_in_slow','inferred_low',''),
'SHOT-026':('MS','Patron (gişe arkası)',44,60,45,'eye_level','push_in_then_tilt_up','inferred_low','Son ~2 sn içerik 70px@240w aşağı kayıyor, tavan görünüyor'),
}
rates={'SHOT-002':6.15,'SHOT-004':4.5,'SHOT-005':4.35,'SHOT-006':3.69,'SHOT-008':3.85,'SHOT-011':5.87,'SHOT-013':5.48,'SHOT-014':5.04,'SHOT-017':4.25,'SHOT-020':4.26,'SHOT-021':4.8,'SHOT-023':3.85,'SHOT-025':3.65,
       'SHOT-001':15.14,'SHOT-024':22.04,'SHOT-007':1.67,'SHOT-012':1.65,'SHOT-019':2.54,'SHOT-022':2.53,'SHOT-026':2.31,'SHOT-003':12.27}
par={'SHOT-002':(1.024,1.116,1.048),'SHOT-004':(1.0,1.08,1.142),'SHOT-005':(1.014,1.066,1.086),'SHOT-011':(1.17,1.094,1.188),'SHOT-020':(1.01,1.068,1.076),'SHOT-023':(1.022,1.11,1.114),'SHOT-013':(1.156,1.126,1.132),'SHOT-021':(1.0,1.06,1.074)}
TOOLEV={'source':'tool','ref':'scratchpad/camagent/cam_motion.py -> cam_motion.json','note':'merkez-ölçek ızgara araması + faz korelasyonu tepe değeri, 240x427 gri'}
comps=[];obs=[];inf=[];unk=[]
def P(v,c,unit=None,**k):
    d={'value':v,'confidence':c}
    if unit:d['unit']=unit
    d.update(k);return d
for i,(sid,t) in enumerate(T.items(),1):
    sh=shots[sid];m=cm[sid]
    scale,subj,ht,bt,x,ang,mv,conf,note=t
    curve=m['curve']
    good=[c for c in curve if c['peak']>=0.1]
    params={
      'shot_scale':P(scale,'observed'),
      'subject':P(subj,'observed'),
      'camera_angle':P(ang,'observed'),
      'subject_x_center':P(x,'observed','% kare genişliği',range=[x-5,x+5]),
      'move_type':P(mv,conf),
      'scale_curve_quarters':P([[c['frac'],c['scale'],c['peak']] for c in curve],'measured','[kesir, ölçek, faz-tepe]'),
      'reliable_points':P(len(good),'measured','adet (tepe>=0.1)'),
    }
    if ht is not None:
        params['subject_head_top_y']=P(ht,'observed','% kare yüksekliği',range=[ht-5,ht+5])
        params['subject_bottom_y']=P(bt,'observed','% kare yüksekliği (ayak ya da kesen nesne)')
        params['subject_height_ratio']=P(round((bt-ht)/100,2),'observed','kare yüksekliği oranı',range=[round((bt-ht-8)/100,2),round((bt-ht+8)/100,2)])
    if sid in rates:
        params['scale_rate']=P(rates[sid],'measured' if len(good)>=3 else 'inferred_low','%/s (ln ölçek)',curve='linear')
    if good:
        c=good[-1]
        params['translation_at_last_reliable']=P({'frac':c['frac'],'dx_pct_w':round(c['dx']/240*100,1),'dy_pct_h':round(c['dy']/427*100,1)},'measured','% kare (+x sağ, +y aşağı = içerik kayması)')
    if sid in par:
        params['band_scale_top_mid_low']=P(list(par[sid]),'measured','y 0-30% / 35-70% / 75-100% bantları')
    ev=[{'source':'shot','ref':sid},{'source':'frame','ref':KF[sid],'note':'kadraj ölçüsü (ızgara ile, ±%5)'},dict(TOOLEV,note=TOOLEV['note']+f'; {sid}')]
    if note: ev[1]['note']+='; '+note
    comps.append({'id':f'CAM-SHOT-{i:03d}','type':'camera_setup','function':f'{sid} kamera kurulumu ve hareketi','initial_state':{'scale':1.0},
        'final_state':{'scale':curve[-1]['scale'] if curve[-1]['peak']>=0.1 else None},'parameters':params,'trigger':f'cut:{sid}',
        'dependencies':['CAM-RULE-001','CAM-RULE-002'] if mv.startswith(('dolly_in_slow','push_in')) else ['CAM-RULE-002'],
        'constraints':['Kesimde kamera kurulumu tamamen değişir'],'time_range':{'start_frame':sh['start_frame'],'end_frame':sh['end_frame'],'start_s':sh['start_s'],'end_s':sh['end_s']},
        'evidence':ev,'confidence':'measured' if len(good)>=3 else ('observed' if good else 'hypothesis')})
# observations
obs=[
 {'id':'CAM-OBS-001','statement':'motion_energy global_shift_px (tamsayı, 192 px genişlik) shot toplamları: 17/26 shot\'ta toplam kayma 0 veya |≤2| px; belirgin yönlü kayma yalnız SHOT-009 (+11 x, 40 sıfırdışı kare), SHOT-010 (+9 x, 57), SHOT-015 (-7 x,+11 y), SHOT-018 (-9 x,-4 y), SHOT-026 (+62 y, 62 kare). Tamsayı çözünürlük yavaş push-in\'i göremez.','evidence':[{'source':'tool','ref':'analysis/motion_energy.json','note':'global_shift_px shot bazında toplandı'}],'confidence':'measured'},
 {'id':'CAM-OBS-002','statement':'Alt-piksel ölçek+öteleme ölçümünde (ilk→son kare, çeyrek noktalar) 13 shot\'ta ≥3 güvenilir nokta ile monoton ölçek artışı: SHOT-002 1.117, 004 1.114, 005 1.072, 006 1.053, 008 1.026, 011 1.092, 013 1.124, 014 1.065@0.75, 017 1.091@0.75, 020 1.069, 021 1.061, 023 1.101, 025 1.055. Hiçbir shot\'ta güvenilir ölçek azalması (zoom-out/dolly-out) yok.','evidence':[TOOLEV],'confidence':'measured'},
 {'id':'CAM-OBS-003','statement':'Bu 13 shot\'ta ölçek hızı medyan 4.35 %/s, ort. 4.60, std 0.79 (aralık 3.65–6.15 %/s); shot başına toplam büyüme %5–12.','evidence':[TOOLEV],'confidence':'measured'},
 {'id':'CAM-OBS-004','statement':'Push-in sırasında yatay/dikey öteleme çok küçük: SHOT-002/004/005/011/020/021/023/025 için |dx|≤0.5% genişlik, |dy|≤0.3% yükseklik → hareket kare merkezine doğru.','evidence':[TOOLEV],'confidence':'measured'},
 {'id':'CAM-OBS-005','statement':'Çeyrek-nokta ln(ölçek) kesirleri doğrusal: SHOT-002 [0.23,0.43,0.67,1], SHOT-011 [0.24,0.46,0.74,1], SHOT-020 [0.16,0.38,0.75,1], SHOT-023 [0.22,0.60,0.74,1]; istisna SHOT-004 ease-in [0.12,0.35,0.59,1], SHOT-005 ease-out [0.30,0.61,0.88,1].','evidence':[TOOLEV],'confidence':'measured'},
 {'id':'CAM-OBS-006','statement':'Derinlik bantlarına göre ölçek (üst 0-30% / orta 35-70% / alt 75-100%): SHOT-002 1.024/1.116/1.048, 004 1.000/1.080/1.142, 005 1.014/1.066/1.086, 020 1.010/1.068/1.076, 021 1.000/1.060/1.074, 023 1.022/1.110/1.114 → uzak üst bant neredeyse sabit, yakın bantlar büyüyor (paralaks). SHOT-013 1.156/1.126/1.132 ve SHOT-011 bantları eşit/gürültülü.','evidence':[{'source':'tool','ref':'scratchpad/camagent/parallax.py','note':'bant bazlı ölçek araması ilk→son kare'}],'confidence':'measured'},
 {'id':'CAM-OBS-007','statement':'SHOT-024\'te ön plan karakterleri ve BİLET tabelası arka plandaki toptan çok daha hızlı büyüyor, tabela topun "660" yazısını örtmeye başlıyor; ilk çeyrekte ölçek 1.206 (≈22 %/s).','evidence':[{'source':'frame','ref':'analysis/frames/all/f_001386.png'},{'source':'frame','ref':'analysis/frames/all/f_001485.png'},TOOLEV],'confidence':'observed'},
 {'id':'CAM-OBS-008','statement':'SHOT-001: karakter kadraj yüksekliğinin ≈%45\'inden ≈%60+\'ına büyüyor, top alt yüzü kadrajın üst %40\'ında; kamera aşağıdan yukarı bakıyor; yarı-shot ölçek 1.255.','evidence':[{'source':'frame','ref':'analysis/frames/all/f_000003.png'},{'source':'frame','ref':'analysis/frames/all/f_000090.png'},TOOLEV],'confidence':'observed'},
 {'id':'CAM-OBS-009','statement':'SHOT-026: ilk yarıda yavaş push-in (1.05@0.5), son yarıda içerik 70 px/427 (≈%16 yükseklik) aşağı kayıyor ve tavan kadraja giriyor; top BİLET tabelasına göre sağa kayıyor (paralaks).','evidence':[{'source':'frame','ref':'analysis/frames/all/f_001599.png'},{'source':'frame','ref':'analysis/frames/all/f_001662.png'},{'source':'tool','ref':'analysis/motion_energy.json','note':'global_shift y toplam +62 px@192w'},TOOLEV],'confidence':'measured'},
 {'id':'CAM-OBS-010','statement':'SHOT-016: ölçek ≈1.0, içerik doğrusal olarak aşağı kayıyor (dy +4.9/+10.1/+14.2/+18.7 px@427h çeyreklerde ≈%4.4 toplam).','evidence':[TOOLEV,{'source':'frame','ref':KF['SHOT-016']}],'confidence':'measured'},
 {'id':'CAM-OBS-011','statement':'SHOT-009: içerik sağa kayıyor (son kare dx +18 px@240w ≈%7.5; global_shift toplam +11 px@192w, 40 sıfırdışı kare); "660 TON" yazısı kadrajda sağa ilerliyor.','evidence':[{'source':'tool','ref':'analysis/motion_energy.json'},{'source':'frame','ref':'analysis/frames/all/f_000435.png'},{'source':'frame','ref':'analysis/frames/all/f_000498.png'}],'confidence':'measured'},
 {'id':'CAM-OBS-012','statement':'Karakterli 22 shot\'ta ana karakter kafa üstü y medyan %36 (aralık 25–50), tek-özneli shot\'larda yatay merkez medyan x %45 (aralık 30–63); karakterler genelde ayaktan/dizden kadrajlı (FS/MFS 15 shot, MS/MCU 5, WS 2). Altyazı bandı y≈%69.','evidence':[{'source':'frame','ref':'analysis/frames/keyframes/','note':'mid_SHOT-XXX ızgara ölçümü, ±%5'}],'confidence':'observed'},
 {'id':'CAM-OBS-013','statement':'Karaktersiz shot\'lar: SHOT-003 (top montajı, yüksek açı), SHOT-006 ve SHOT-011 (Taipei 101 kulesi, EWS), SHOT-012 (yağmurlu sokak, WS).','evidence':[{'source':'frame','ref':KF['SHOT-003']},{'source':'frame','ref':KF['SHOT-006']},{'source':'frame','ref':KF['SHOT-011']},{'source':'frame','ref':KF['SHOT-012']}],'confidence':'observed'},
 {'id':'CAM-OBS-014','statement':'Top odası shot\'larında (19/26) zemin üst yüzü ve korkuluk görünüyor, korkuluk/ufuk y≈%55–62; top "660 TON" yazısı y %20–35 bandında, karakterin arkasında.','evidence':[{'source':'frame','ref':KF['SHOT-020']},{'source':'frame','ref':KF['SHOT-005']},{'source':'frame','ref':KF['SHOT-023']}],'confidence':'observed'},
 {'id':'CAM-OBS-015','statement':'Hareket enerjisi tepeleri shot kesim karelerinde (93,150,210,285,336,...); global_shift\'te kesim dışında ani sıçrama yok → whip-pan/kamera hareketiyle geçiş yok, geçişler düz kesme.','evidence':[{'source':'tool','ref':'analysis/motion_energy.json','note':'peaks'},{'source':'tool','ref':'analysis/shots.json'}],'confidence':'measured'},
 {'id':'CAM-OBS-016','statement':'Perspektif projeksiyon: zemin çizgileri, dairesel korkuluk ve platform halkası derinlikte daralıyor (SHOT-003, SHOT-022, SHOT-024).','evidence':[{'source':'frame','ref':KF['SHOT-003']},{'source':'frame','ref':KF['SHOT-022']},{'source':'frame','ref':KF['SHOT-024']}],'confidence':'observed'},
]
inf=[
 {'id':'CAM-INF-001','statement':'Baskın kamera kuralı: her diyalog/anlatım shot\'ında kesintisiz, sabit hızlı (≈4.35 %/s ölçek, doğrusal) merkezî push-in uygulanıyor; statik kamera yok.','based_on':['CAM-OBS-002','CAM-OBS-003','CAM-OBS-004','CAM-OBS-005'],'confidence':'inferred_high'},
 {'id':'CAM-INF-002','statement':'Yavaş push-in\'ler optik zoom değil dolly-in (kamera ileri öteleme): uzak arka plan bandı ~1.00–1.02, yakın bantlar 1.06–1.14 ölçekleniyor.','based_on':['CAM-OBS-006'],'alternatives':['Zoom + karakterin kameraya yaklaşması (karakter animasyonu orta bandı büyütebilir; ancak alt zemin bandı da büyüyor)','SHOT-013/011 için zoom ya da dolly ayırt edilemedi (bantlar eşit)'],'confidence':'inferred_high'},
 {'id':'CAM-INF-003','statement':'Hareketler doğrusal ve shot boyunca başlangıç/bitiş yumuşatması görünmüyor → kamera hareketi kesimden önce başlayıp sonra bitiyor olabilir (kesim hareket ortasında).','based_on':['CAM-OBS-005'],'alternatives':['Her shot için ayrı lineer keyframe (ease yok)'],'confidence':'hypothesis'},
 {'id':'CAM-INF-004','statement':'Vurgu anlarında hızlı dolly-in (15–22 %/s, normalin 3.5–5 katı): açılış (SHOT-001, "660 ton düşerse?") ve SHOT-024 (bilet gişesi ifşası).','based_on':['CAM-OBS-007','CAM-OBS-008'],'confidence':'inferred_high'},
 {'id':'CAM-INF-005','statement':'Kompozisyon kuralı: tek özne yatayda merkeze yakın (x≈%45), yüz kadrajın üst yarısında (kafa üstü y≈%36) ve altyazı bandının (y≈%69) üstünde; arka planda top "660 TON" yazısı yüz üstünde görünür tutuluyor. Üçler kuralı yalnız iki-özneli/prop\'lu shot\'larda (x≈30/70).','based_on':['CAM-OBS-012','CAM-OBS-014'],'confidence':'inferred_high'},
 {'id':'CAM-INF-006','statement':'Kamera yüksekliği top odasında yaklaşık karakter gövde/korkuluk hizasında (göz hizası-hafif alt açı): ufuk/korkuluk y≈%55–62 ve zemin üstten görülebiliyor.','based_on':['CAM-OBS-014'],'alternatives':['Kamera hafif yüksekte ve aşağı eğik; kaybolma noktası ölçümü yapılmadı'],'confidence':'inferred_low'},
 {'id':'CAM-INF-007','statement':'SHOT-026 sonunda kamera yukarı tilt (+ paralaks nedeniyle eşzamanlı crane/orbit) ile topu Patron\'un üstünde tehdit edici şekilde gösteriyor; kapanış vurgusu.','based_on':['CAM-OBS-009'],'alternatives':['Crane-down + tilt-up','Saf tilt-up (paralaks ölçüm hatası)'],'confidence':'inferred_low'},
 {'id':'CAM-INF-008','statement':'SHOT-009 yatay kamera hareketi: içerik sağa → kamera sola pan veya truck.','based_on':['CAM-OBS-011'],'alternatives':['Sola pan','Sola truck (paralaks testi yapılmadı)'],'confidence':'inferred_low'},
 {'id':'CAM-INF-009','statement':'SHOT-016: yavaş tilt-up veya crane-down (içerik aşağı, ölçek sabit).','based_on':['CAM-OBS-010'],'alternatives':['Tilt-up','Pedestal/crane-down'],'confidence':'inferred_low'},
 {'id':'CAM-INF-010','statement':'Kamera geçişleri yalnız düz kesme; takip edilen nesne çoğunlukla konuşan karakter, kamera özneyi pan ile izlemiyor, push-in merkezine yerleştiriyor.','based_on':['CAM-OBS-015','CAM-OBS-004','CAM-OBS-012'],'confidence':'inferred_high'},
]
unk=[
 {'parameter':'FOV / odak uzaklığı','reason':'Bilinen ölçekli nesne ve güvenilir kaybolma noktası ölçümü yok; stilize karakter ölçeği gerçekçi değil.','how_to_resolve':'SHOT-022/024 zemin çizgilerinden ve dairesel korkuluktan kaybolma noktası/elips analizi; Blender\'da sahne eşleştirme.'},
 {'parameter':'Mutlak kamera yüksekliği ve özneye mesafe (m)','reason':'Sahne ölçeği bilinmiyor.','how_to_resolve':'Top çapı (gerçek 5.5 m, SHOT-022 ekranında "5,5 METRE") referans alınarak perspektif çözümü.'},
 {'parameter':'SHOT-009/010/015/018/022 kamera hareketi','reason':'Karakter/grafik hareketi global ölçümü baskılıyor (faz-tepe <0.1).','how_to_resolve':'Karakter maskeleyip yalnız arka plan üzerinde öznitelik takibi (optik akış) yapmak.'},
 {'parameter':'SHOT-003 kamera hareketi','reason':'Top montaj animasyonu sahne içeriğini değiştiriyor.','how_to_resolve':'Sabit zemin/kent arka planında maskeli takip.'},
 {'parameter':'Zoom vs dolly (SHOT-011, SHOT-013)','reason':'Derinlik bantları eşit ölçeklendi; paralaks belirsiz.','how_to_resolve':'Arka plan maskeli bant analizi veya yakın/uzak nesne nokta takibi.'},
 {'parameter':'Alan derinliği / bulanıklık','reason':'Arka plan yumuşaklığı render DOF mu sıkıştırma mı ayırt edilmedi.','how_to_resolve':'Ön/arka plan Laplacian varyans karşılaştırması.'},
 {'parameter':'Kamera roll','reason':'Ölçüm modeli döndürmeyi içermiyor.','how_to_resolve':'Benzerlik dönüşümüne açı parametresi ekleyip tekrar ölçmek.'},
 {'parameter':'Kesim öncesi/sonrası hareket devamı','reason':'Shot dışı görüntü yok.','how_to_resolve':'Doğrulanamaz; reconstruction\'da varsayılan lineer hareket olarak işaretle.'},
]
rule_ev=[TOOLEV,{'source':'tool','ref':'analysis/shots.json'}]
comps+= [
 {'id':'CAM-RULE-001','type':'dolly_in_rule','function':'Varsayılan kamera hareketi: her shot\'ta merkeze doğru yavaş doğrusal dolly-in','initial_state':{'scale':1.0},'final_state':{'scale':'1+0.0435*duration_s (yaklaşık)'},
  'parameters':{'rate':P(4.35,'measured','%/s ölçek (medyan, n=13)',range=[3.65,6.15],curve='linear'),'rate_mean':P(4.6,'measured','%/s'),'rate_std':P(0.79,'measured','%/s'),
   'total_growth_per_shot':P([5,12],'measured','%'),'drift':P(0,'measured','% kare, |dx|<=0.5, |dy|<=0.3'),'coverage':P('21/26 shot ölçek artışı ≥1.014; 0 shot zoom-out','measured'),'mechanism':P('dolly (paralaks)','inferred_high')},
  'trigger':'her kesim','dependencies':[],'constraints':['Hız kesim boyunca sabit','Merkez: kare merkezi'],'time_range':None,'evidence':rule_ev,'confidence':'measured'},
 {'id':'CAM-RULE-002','type':'composition_rule','function':'Özne yerleşimi: yatay merkez, yüz üst yarıda, altyazı bandı üstünde','initial_state':None,'final_state':None,
  'parameters':{'subject_x':P(45,'observed','% genişlik (medyan)',range=[30,63]),'head_top_y':P(36,'observed','% yükseklik (medyan)',range=[25,50]),'subtitle_y':P(69,'observed','% yükseklik'),
   'dominant_scale':P('FS/MFS (15/22 karakterli shot)','observed'),'two_subject_x':P([30,70],'observed','% genişlik'),'background_anchor':P('Top "660 TON" yazısı y %20-35, 19/26 shot','observed')},
  'trigger':None,'dependencies':[],'constraints':['Yüz altyazıyla çakışmaz'],'time_range':None,'evidence':[{'source':'frame','ref':'analysis/frames/keyframes/'}],'confidence':'observed'},
 {'id':'CAM-RULE-003','type':'camera_height_rule','function':'Top odası kamera yüksekliği/açısı: göz hizası-hafif alt açı','initial_state':None,'final_state':None,
  'parameters':{'horizon_y':P([55,62],'observed','% yükseklik'),'angle':P('eye_level_slight_low','inferred_low'),'exceptions':P({'SHOT-001':'güçlü alt açı','SHOT-003':'yüksek açı','SHOT-022/024':'hafif üst açı'},'observed')},
  'trigger':None,'dependencies':[],'constraints':[],'time_range':None,'evidence':[{'source':'frame','ref':KF['SHOT-020']},{'source':'frame','ref':KF['SHOT-001']},{'source':'frame','ref':KF['SHOT-003']}],'confidence':'observed'},
 {'id':'CAM-DOLLY-001','type':'dolly_in_fast','function':'Vurgu dolly-in: açılış kancası','initial_state':{'subject_height_ratio':0.45},'final_state':{'subject_height_ratio':'>0.6'},
  'parameters':{'rate':P(15.14,'inferred_low','%/s (yarı-shot)'),'scale_at_half':P(1.255,'measured'),'angle':P('low_angle_strong','observed')},
  'trigger':'video başlangıcı','dependencies':['CAM-SHOT-001'],'constraints':[],'time_range':{'start_frame':0,'end_frame':92,'start_s':0.0,'end_s':3.1},'evidence':[{'source':'frame','ref':'analysis/frames/all/f_000003.png'},{'source':'frame','ref':'analysis/frames/all/f_000090.png'},TOOLEV],'confidence':'observed'},
 {'id':'CAM-DOLLY-002','type':'dolly_in_fast','function':'Vurgu dolly-in: bilet gişesi ifşası, belirgin paralaks','initial_state':'WS grup + gişe + top','final_state':'MFS turist + gişe, tabela topu örtüyor',
  'parameters':{'scale_q1':P(1.206,'measured'),'rate':P(22.04,'inferred_low','%/s (ilk çeyrek)'),'lateral':P(7.5,'inferred_low','% genişlik içerik sağa')},
  'trigger':'cut:SHOT-024','dependencies':['CAM-SHOT-024'],'constraints':[],'time_range':{'start_frame':1383,'end_frame':1487,'start_s':46.1,'end_s':49.6},'evidence':[{'source':'frame','ref':'analysis/frames/all/f_001386.png'},{'source':'frame','ref':'analysis/frames/all/f_001485.png'},TOOLEV],'confidence':'observed'},
 {'id':'CAM-TILT-001','type':'tilt_up','function':'Kapanışta topu karakterin üstünde gösteren yukarı tilt','initial_state':'MS Patron gişe arkası','final_state':'top + tavan, Patron alt kadrajda',
  'parameters':{'content_shift_y':P(16.4,'measured','% yükseklik (70.3/427)'),'start_frac':P(0.5,'measured','shot kesri'),'parallax':P(True,'observed')},
  'trigger':'SHOT-026 orta','dependencies':['CAM-SHOT-026'],'constraints':[],'time_range':{'start_frame':1600,'end_frame':1664,'start_s':53.33,'end_s':55.5},'evidence':[{'source':'tool','ref':'analysis/motion_energy.json'},TOOLEV,{'source':'frame','ref':'analysis/frames/all/f_001662.png'}],'confidence':'measured'},
 {'id':'CAM-TILT-002','type':'tilt_up_or_crane','function':'Sokak shot\'ında yavaş dikey hareket','initial_state':None,'final_state':None,
  'parameters':{'content_shift_y':P(4.4,'measured','% yükseklik'),'scale':P(1.01,'measured'),'curve':P('linear','measured')},
  'trigger':'cut:SHOT-016','dependencies':['CAM-SHOT-016'],'constraints':[],'time_range':{'start_frame':899,'end_frame':961,'start_s':29.97,'end_s':32.07},'evidence':[TOOLEV],'confidence':'measured'},
 {'id':'CAM-PAN-001','type':'pan_or_truck_left','function':'SHOT-009 yatay hareket','initial_state':None,'final_state':None,
  'parameters':{'content_shift_x':P(7.5,'inferred_low','% genişlik sağa'),'global_shift_sum':P(11,'measured','px@192w')},
  'trigger':'cut:SHOT-009','dependencies':['CAM-SHOT-009'],'constraints':[],'time_range':{'start_frame':432,'end_frame':503,'start_s':14.4,'end_s':16.8},'evidence':[{'source':'tool','ref':'analysis/motion_energy.json'},{'source':'frame','ref':'analysis/frames/all/f_000435.png'},{'source':'frame','ref':'analysis/frames/all/f_000498.png'}],'confidence':'inferred_low'},
 {'id':'CAM-TRANS-001','type':'transition','function':'Kamera geçişleri: düz kesme, her kesimde yeni kurulum','initial_state':None,'final_state':None,
  'parameters':{'type':P('hard_cut','measured'),'count':P(25,'measured','kesim')},'trigger':None,'dependencies':[],'constraints':['Hareketli geçiş/whip pan yok'],'time_range':None,'evidence':[{'source':'tool','ref':'analysis/shots.json'},{'source':'tool','ref':'analysis/motion_energy.json'}],'confidence':'measured'},
 {'id':'CAM-PERSP-001','type':'projection','function':'3D perspektif kamera; FOV bilinmiyor','initial_state':None,'final_state':None,
  'parameters':{'projection':P('perspective','observed'),'fov_deg':P(None,'hypothesis')},'trigger':None,'dependencies':[],'constraints':[],'time_range':None,'evidence':[{'source':'frame','ref':KF['SHOT-022']},{'source':'frame','ref':KF['SHOT-003']}],'confidence':'observed'},
]
old=json.load(open(R+'dna/camera_dna.json'))
out={'agent':'CAMERA','version':old.get('version',0)+1,'status':'in_progress','source_video':'input/reference.mp4',
 'summary':{'shots':26,'dominant_move':'merkezî doğrusal dolly-in, medyan 4.35 %/s ölçek','push_in_shots':21,'fast_dolly_shots':['SHOT-001','SHOT-024'],'tilt_shots':['SHOT-016','SHOT-026'],'unreliable_motion_shots':['SHOT-003','SHOT-009','SHOT-010','SHOT-015','SHOT-018','SHOT-022'],
  'composition':'özne x≈%45, kafa üstü y≈%36, altyazı y≈%69','measurement_note':'Ölçüm betikleri scratchpad\'de (camagent/cam_motion.py, parallax.py); kalıcı araç olarak tools/ altına alınması önerilir.'},
 'scope':old['scope'],'observations':obs,'inferences':inf,'unknowns':unk,'components':comps}
json.dump(out,open(R+'dna/camera_dna.json','w'),ensure_ascii=False,indent=2)
print(len(comps),len(unk))
