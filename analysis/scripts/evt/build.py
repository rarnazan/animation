import json,statistics
R='/home/user/tersinem-hendislik/'
FPS=30.0
s=lambda f: round(f/FPS,3)
V='input/reference.mp4#frame='
A='analysis/frames/all/f_%06d.png'
def fr(f,note): return {"source":"frame","ref":(A%f) if f%3==0 else V+str(f),"note":note}
def tr(t,note): return {"source":"audio","ref":"analysis/transcript.json@%.2fs"%t,"note":note}
def sh(i,note=""): return {"source":"shot","ref":"analysis/shots.json#%s"%i,"note":note}
P=lambda v,c,u=None: dict(value=v,confidence=c,**({"unit":u} if u else {}))

# id, shots, f0,f1, sentences, initial, trigger, interaction, result, actors, objects, key frames(list of (f,note)), conf, deps
E=[
("001",["SHOT-001"],0,92,[(0.0,"Tepende 660 ton sallanıyor. Ya düşerse?")],
 "Patron (siyah saçlı, mor takım) dev altın kürenin (660 TON) tam altında duruyor; kollar aşağıda.",
 "Kürenin başının üstünde asılı/sallanıyor olması (anlatı 'sallanıyor' 1.76 sn).",
 "Patron kollarını başının üstüne kaldırıyor (k18), ağzı açık şaşkınlık (k57), 'Ya' kelimesinde dehşet yüzü (k75).",
 "Kanca sorusu 'Ya düşerse?' açılıyor; cevap verilmeden kesim (3.1 sn, cümle sonu).",
 ["Patron"],["ENV-PROP-001","ENV-PROP-003"],
 [(0,"patron nötr, kollar aşağı"),(18,"kollar yukarı"),(75,"dehşet ifadesi, altyazı 'Ya'")],"observed",[]),
("002",["SHOT-002","SHOT-003"],93,209,[(3.38,"Bu mühendis dünyanın en yüksek binasının tepesine dev bir top asıyor.")],
 "Küre montaj alanı: halatlar ve kule iskelesi; mühendis (beyaz kask, mavi tulum) kürenin önünde.",
 "Anlatı 'Bu mühendis...' (3.38 sn) — mühendis tanıtımı; kesim 5.0 sn 'binasının' kelimesi içinde.",
 "Vinç kancası disk plakaları üst üste indiriyor; küre katman katman tamamlanıyor (k150 ayrık diskler → k207 tam küre, kanca üstte).",
 "Küre asılı ve tamamlanmış durumda; tehlike kaynağı sahnede kuruldu.",
 ["Mühendis"],["ENV-PROP-001","ENV-PROP-002","ENV-PROP-004","ENV-PROP-006"],
 [(114,"mühendis küre önünde"),(150,"disk plakalar ayrık, kanca"),(207,"küre tamamlandı, 'asıyor.'")],"observed",[]),
("003",["SHOT-004"],210,284,[(7.2,"Patron deliye dönüyor."),(8.28,"Binayı başımıza mı yıkacaksın?")],
 "Mühendis tek başına kürenin önünde sakin duruyor (k210).",
 "Topun asılması (EVT-EVENT-002) → patron çerçeveye soldan giriyor: rulo kâğıt ucu k219, kafa k222.",
 "Patron kaşları çatık, rulo kâğıdı mühendise doğrultuyor (k228-234), sonra başının üstüne kaldırıp sallıyor (k243-270), ağız açık bağırma.",
 "İtiraz kuruldu: patron↔mühendis çatışması; mühendis ifadesi değişmiyor.",
 ["Patron","Mühendis"],["ENV-PROP-005","ENV-PROP-001","ENV-PROP-006"],
 [(219,"rulo ucu kadraja giriyor"),(222,"patron kafası görünür"),(243,"rulo başın üstünde"),(270,"'yıkacaksın?'")],"observed",["EVT-EVENT-002"]),
("004",["SHOT-005"],285,335,[(9.66,"Mühendis sakin."),(10.58,"Güvenin bana.")],
 "Mühendis yalnız, kürenin önünde, nötr yüz.",
 "Patronun itirazı (EVT-EVENT-003).",
 "Mühendis eliyle kaskına dokunuyor (k294-303), ardından açık avuçla güven jesti yapıyor (k315-333).",
 "Mühendisin sakin/kendinden emin karakteri sabitlendi; 'Güvenin bana' ilk kez mühendisin ağzından.",
 ["Mühendis"],["ENV-PROP-001"],
 [(303,"el kaskta, 'sakin.'"),(315,"açık avuç, 'Güvenin'")],"observed",["EVT-EVENT-003"]),
("005",["SHOT-006"],336,380,[(11.54,"Yıl 2004."),(12.52,"Taiwan.")],
 "Önceki sahne: küre seti.",
 "Anlatı zaman/yer başlığı 'Yıl 2004.'",
 "Dış panorama: yeşil tepe üzerinde 'TAYVAN 2004' yazısı, arkada kule.",
 "Geri dönüş zaman çerçevesi kuruldu (flashback bağlamı).",
 [],["ENV-PROP-019","ENV-LOC-003"],
 [(342,"TAYVAN 2004, 'Yıl'"),(369,"'Tayvan.'")],"observed",[]),
("006",["SHOT-007","SHOT-008"],381,431,[(12.94,"Kuleyi sert yapsan deprem kırar.")],
 "Mühendis masa başında; solda gri (sert) kule maketi, sağda yeşil (esnek) kule maketi dik duruyor (k381).",
 "Anlatı 'sert' kelimesinde mühendis sert makete işaret ediyor (k399); deprem sarsıntısı başlangıcı k407 (kare farkı 1.5→15.4).",
 "Kamera/sahne sarsıntısı (k407-420, kare farkı tepe 25.7 @k408); gri maketin üst bölümü yerinden çıkıyor (k429).",
 "Sert tasarım reddedildi: 'deprem kırar'. (analysis/shots.json kare 409 kesimi bu sarsıntının yanlış pozitifidir.)",
 ["Mühendis"],["ENV-PROP-007","ENV-SET-001"],
 [(399,"sert makete işaret"),(408,"sarsıntı tepe, Δ=25.7"),(429,"gri maket üstü kopmuş, 'kırar,'")],"observed",["EVT-EVENT-005"]),
("007",["SHOT-009"],432,503,[(14.64,"Esnek yapsan rüzgarda gemi gibi sallanır.")],
 "Patron masada yeşil esnek maketin arkasında; sağda masa vantilatörü; patron yüzü normal beyaz (k432).",
 "Vantilatör rüzgârı (ENV-PROP-008) → esnek maket eğilmeye başlıyor (~k450, 'yapsan').",
 "Esnek maket sağa-sola sallanıyor (k450-498); patron yüzü 'gemi' kelimesinde yeşile dönüyor (k474), yanaklar şişmiş mide bulantısı (k486-498).",
 "Esnek tasarımın yan etkisi gösterildi: sallanma → insanların midesi bulanır (EVT-EVENT-018 ve 019 için kurulum).",
 ["Patron"],["ENV-PROP-007","ENV-PROP-008"],
 [(450,"esnek maket eğik"),(468,"patron yüzü henüz beyaz"),(474,"patron yüzü yeşil, 'gemi'"),(486,"maksimum eğilme, 'sallanır.'")],"observed",["EVT-EVENT-006"]),
("008",["SHOT-010"],504,604,[(17.02,"Patron 11 yıl boyunca topun yanından parmak ucunda geçiyor.")],
 "Bitmiş gözlem katı (varyant B); patron kürenin yanında, saç siyah (k506).",
 "Topun kalıcı varlığı + anlatı '11 yıl' (2015-2004).",
 "Patron eli ağzında, parmak ucu yürüyüşle yan yan ilerliyor; üstte yıl tabelaları 2004→2007→2010→2013→2015 kayıyor; saç siyahtan griye dönüyor (k530 siyah, k560 gri).",
 "Süreğen korku durumu + yaşlanma; patron gri saçlı hâle geçti (sonraki tüm iç sahnelerde gri).",
 ["Patron"],["ENV-PROP-009","ENV-PROP-001","ENV-PROP-017"],
 [(506,"saç siyah, 2004 tabelası"),(530,"saç siyah, 2007/2010"),(560,"saç gri, 2010/2013"),(600,"2015, 'geçiyor.'")],"observed",["EVT-EVENT-002"]),
("009",["SHOT-011"],605,652,[(20.48,"Derken tayfun bastırıyor.")],
 "Gece şehir, kule silueti.",
 "Anlatı 'Derken' — dış tetikleyici: tayfun.",
 "Şimşek (k627), yoğun yağmur, kararmış gökyüzü.",
 "Kriz başlatıldı: kuleye rüzgâr yükü.",
 [],["ENV-LOC-004"],
 [(627,"şimşek, 'tayfun'"),(651,"yağmur, 'bastırıyor.'")],"observed",["EVT-EVENT-008"]),
("010",["SHOT-012"],653,709,[(21.98,"Aşağıda ağaçlar kökünden sökülüyor.")],
 "Yağmurlu sokak, ağaçlar dik.",
 "Tayfun rüzgârı (EVT-EVENT-009).",
 "Ağaç kök kümesiyle birlikte devriliyor (k675→k699).",
 "Tayfunun şiddeti ölçeklendi ('aşağıda'); 'yukarıda' kontrastı için kurulum.",
 [],["ENV-PROP-020","ENV-LOC-005"],
 [(675,"ağaçlar, 'ağaçlar'"),(699,"ağaç devrilmiş, 'sökülüyor,'")],"observed",["EVT-EVENT-009"]),
("011",["SHOT-013"],710,776,[(23.92,"Yukarıda top tam 1 metre savruluyor.")],
 "Patron (gri saç) SAPMA ekranının yanında; sayaç 34 CM sarı (k711).",
 "Tayfun rüzgârı → küre salınımı.",
 "SAPMA sayacı sayarak artıyor: 34 (k711) → 47 (k726) → 87 sarı (k744) → 91 kırmızı (k746, renk eşiği) → 99 (k753) → 100 (k754) ve 100'de kalıyor; patron dehşet yüzü, ter damlası.",
 "Salınım genliği 100 CM'de doruk; patronun korkusu tavan yaptı.",
 ["Patron"],["ENV-PROP-010","ENV-PROP-001"],
 [(711,"34 CM sarı"),(744,"87 CM sarı"),(746,"91 CM kırmızı"),(754,"100 CM"),(759,"'savruluyor.' 100 CM")],"measured",["EVT-EVENT-009"]),
("012",["SHOT-014"],777,829,[(26.06,"Patron bağırıyor."),(26.96,"Bağlayın şunu!")],
 "Patron iki işçi (sarı kask, turuncu yelek) arasında; elinde kement halat.",
 "Salınımın 100 CM'ye ulaşması (EVT-EVENT-011).",
 "Patron kementi başının üstünde çeviriyor (k777-825), kaşlar çatık, ağız açık bağırma; işçiler korkmuş yüz.",
 "Patronun eylem kararı: topu bağlatmak (yanlış müdahale girişimi).",
 ["Patron","İşçi-1","İşçi-2"],["ENV-PROP-011","ENV-PROP-001"],
 [(777,"kement havada"),(807,"'Bağlayın', ağız açık"),(825,"'şunu!'")],"observed",["EVT-EVENT-011"]),
("013",["SHOT-015"],830,898,[(27.74,"Mühendis önüne atlıyor."),(28.82,"Sakın dokunmayın!")],
 "Patron kementle öfkeli, işçi yanında (k831).",
 "Patronun 'Bağlayın' emri (EVT-EVENT-012) → mühendis sağdan kadraja giriyor (k837 kenarda, k840 yerinde).",
 "Mühendis patron ile küre arasına giriyor; patron ifadesi öfke (k831-840) → şaşkınlık (k843) → irkilme (k849) → korku (k852+); kement patronun kendi gövdesine dolanmış (k897).",
 "Bağlama girişimi engellendi; top serbest kaldı.",
 ["Mühendis","Patron","İşçi-2"],["ENV-PROP-011","ENV-PROP-001"],
 [(831,"patron öfkeli"),(837,"mühendis kadraj kenarında"),(843,"patron şaşkın, 'önüne'"),(852,"patron korkulu"),(897,"kement patrona dolanmış")],"observed",["EVT-EVENT-012"]),
("014",["SHOT-016"],899,961,[(30.18,"Fırtına diniyor."),(31.12,"Kule yerli yerinde.")],
 "Gündüz sokak; yerde yapraklar, devrik posta kutuları, ters şemsiye; iki sivil karakter.",
 "Tayfunun sona ermesi (anlatı 'diniyor').",
 "Kule arka planda dik; sahnede yeni hasar yok, kamera hafif hareket (kare farkı ~3.0-3.4 sabit, tepe yok).",
 "Kriz bitiş koşulu: kule ayakta → topun serbest bırakılmasının doğru olduğu kanıtlandı.",
 ["Sivil-1","Sivil-2"],["ENV-PROP-021","ENV-LOC-006"],
 [(909,"'Fırtına'"),(957,"kule ayakta, 'yerinde.'")],"observed",["EVT-EVENT-013"]),
("015",["SHOT-017","SHOT-018"],962,1103,[(32.3,"Mühendis patronu denge tahtasına çıkarıp hafifçe itiyor."),(35.12,"Adam düşmemek için öbür yana yatıyor.")],
 "Patron denge tahtasının üstünde, gülümseyen/sakin; mühendis yanında (k972).",
 "Mühendisin itişi: el teması ~k1035-1038 ('itiyor' 34.56 sn = k1036.8).",
 "Patron şok yüzü (k1038-1041), tahta eğiliyor; kesim sonrası patron kollarını açıp gövdesini itme yönünün tersine yatırarak dengeleniyor (k1047-1077).",
 "İnsan bedeniyle karşı-ağırlık analojisi kuruldu: itme → ters yöne yatma.",
 ["Mühendis","Patron"],["ENV-PROP-012"],
 [(972,"patron tahtada gülümsüyor"),(1035,"el teması"),(1041,"patron şok"),(1077,"karşı yöne yatma, 'için'")],"observed",["EVT-EVENT-014"]),
("016",["SHOT-019"],1104,1169,[(37.02,"Top da bunu yapıyor."),(37.98,"Kule sağa, o sola.")],
 "Mühendis kaide üstündeki kule maketinin yanında; maket dik; pano 'KULE →' / 'TOP ←' (k1104-1140).",
 "Anlatı 'Kule sağa' — maket eğilmesi k1141-1143 arası başlıyor.",
 "Maket kulesi sağa eğiliyor, içindeki turuncu top görece sola kalıyor (k1146-1164); mühendis ağzı açık, açıklayıcı jest.",
 "Analoji mekanizmaya bağlandı: top kuleyi ters yönde dengeler (ayarlı kütle sönümleyici).",
 ["Mühendis"],["ENV-PROP-013","ENV-SET-002"],
 [(1140,"maket dik, 'Kule'"),(1143,"eğilme başladı, 'sağa,'"),(1164,"eğik, 'sola.'")],"observed",["EVT-EVENT-015"]),
("017",["SHOT-020","SHOT-021"],1170,1259,[(39.24,"Yani o olmasa yıkılacaktık."),(40.88,"Yok, kule yine dururdu.")],
 "Patron (gri saç) küre önünde, gözler büyük (k1170).",
 "Analoji açıklaması (EVT-EVENT-016).",
 "Patron sonucu çıkarıyor (altyazıda 'yıkılacaktık?' soru işaretli; k1200-1215 rahatlamış gülümseme); mühendis maket yanında itiraz/düzeltme ('Yok,' k1227).",
 "Yanlış çıkarım düzeltildi: top kuleyi ayakta tutmak için değil, konfor için (ters köşe kurulumu).",
 ["Patron","Mühendis"],["ENV-PROP-013","ENV-PROP-001"],
 [(1197,"patron, 'yıkılacaktık?'"),(1215,"patron gülümseme"),(1227,"mühendis 'Yok,'")],"observed",["EVT-EVENT-016"]),
("018",["SHOT-022"],1260,1304,[(42.26,"Ama hepimizi deniz tutardı.")],
 "Dört turist (yeşil yüzlü) küre katında.",
 "Mühendisin düzeltmesi (EVT-EVENT-017) — topun gerçek işlevinin açıklanması.",
 "Turistler yeşil yüzlü, ellerinde kese kâğıtları; sallanma (kare farkı k1273-1283 ve k1295-1303 arası 4-6.8 dalgalı) — deniz tutması.",
 "Topun gerçek işlevi: salınım konforu (EVT-EVENT-007 kurulumunun karşılığı).",
 ["Turist-1..4"],["ENV-PROP-014"],
 [(1260,"yeşil yüzlü turistler"),(1290,"'tutardı.'")],"observed",["EVT-EVENT-017","EVT-EVENT-007"]),
("019",["SHOT-023"],1305,1382,[(43.8,"4 milyon doları midemiz bulanmasın diye mi verdim?")],
 "Patron küre önünde; yanında FATURA '1 ADET TOP $4.000.000'.",
 "Topun işlevinin 'konfor' olduğunun öğrenilmesi (EVT-EVENT-018).",
 "Patron kaşları çatık, yarı kapalı gözlerle bıkkın/şaşkın şaka tepkisi (k1320-1380).",
 "Komik çözülme; maliyet bilgisi verildi; patron artık topun sahibi/ödeyicisi olarak konumlandı.",
 ["Patron"],["ENV-PROP-015"],
 [(1320,"fatura, 'milyon'"),(1380,"'verdim?'")],"observed",["EVT-EVENT-018"]),
("020",["SHOT-024"],1383,1487,[(46.4,"Bugün insanlar o topu görmek için Taipei 101'e bilet alıyor.")],
 "Günümüz: küre önünde kırmızı 'BİLET' gişesi, 'MERAK ETMEYİN TOP DÜŞMEZ' levhası; gişede gri saçlı patron; önde turist kuyruğu.",
 "Zaman sıçraması 'Bugün'.",
 "Turistler (şapkalı, fotoğraf makineli) gişeye yaklaşıyor (k1383-1485).",
 "Top tehlike kaynağından turistik cazibeye dönüştü; patron gişede bilet satıyor (sahiplenme).",
 ["Turistler","Patron"],["ENV-PROP-016","ENV-PROP-018","ENV-LOC-007"],
 [(1407,"kuyruk, 'insanlar'"),(1434,"patron gişe arkasında"),(1485,"'alıyor.'")],"observed",["EVT-EVENT-019"]),
("021",["SHOT-025","SHOT-026"],1488,1664,[(49.82,"Biri soruyor."),(50.56,"Ya düşerse?"),(51.42,"Patron bileti uzatıyor."),(52.96,"Güvenin bana.")],
 "Turist (sarı tişört, şapka, fotoğraf makinesi) gişe tezgâhında, eli kalkık (k1500).",
 "Turistin 'Ya düşerse?' sorusu (açılış kancasının tekrarı) — turist ter damlalı (k1524).",
 "Patron bileti uzatmış hâlde (k1539'dan itibaren) geniş gülümsemeyle 'Güvenin bana' (k1587-1605); konuşma bitince (53.42 sn) gülümseme k1614'e kadar sürüyor, k1617-1620'de gözler büyüyor, k1626'da ter damlası, k1629-1662 yukarı (küreye) bakan korku yüzü; kamera geri/yukarı çekiliyor.",
 "Döngü kapanışı: 'Güvenin bana' mühendisten patrona geçti; ancak sözsüz son kareler patronun korkusunun bitmediğini gösteren ironik ters köşe.",
 ["Turist","Patron"],["ENV-PROP-016","ENV-PROP-001"],
 [(1500,"turist soruyor"),(1524,"turist ter, 'düşerse?'"),(1539,"bilet uzatılmış"),(1593,"gülümseme, 'Güvenin'"),(1614,"gülümseme son"),(1620,"gözler büyüdü"),(1626,"ter damlası"),(1662,"korku yüzü, son kare")],"observed",["EVT-EVENT-020","EVT-EVENT-001"]),
]

events=[];comps=[]
for (n,shots,f0,f1,sents,ini,trig,inter,res,act,objs,kf,conf,deps) in E:
    cid="EVT-EVENT-"+n
    events.append({"id":cid,"shots":shots,"initial_state":ini,"trigger":trig,"interaction":inter,"result":res,
      "actors":act,"affected_objects":objs,"frames":{"start_frame":f0,"end_frame":f1,"start_s":s(f0),"end_s":s(f1+1),"key_frames":[k for k,_ in kf]},
      "narration":[{"start_s":t,"text":x} for t,x in sents]})
    ev=[sh(x) for x in shots]+[fr(k,nt) for k,nt in kf]+[tr(t,x) for t,x in sents]
    comps.append({"id":cid,"type":"event","function":res,"initial_state":ini,"final_state":res,
      "parameters":{"duration_frames":P(f1-f0+1,"measured","frame"),"sentence_count":P(len(sents),"measured"),
                    "actor_count":P(len(act),"observed")},
      "trigger":deps[0] if deps else trig,"dependencies":deps+objs,"constraints":["Olay sınırları shot sınırlarına, shot sınırları cümle sonlarına kilitli (timing_dna)"],
      "time_range":{"start_frame":f0,"end_frame":f1,"start_s":s(f0),"end_s":s(f1+1)},"evidence":ev,"confidence":conf})

# trigger→result gaps
gaps=[
 ("EVT-TRIG-001","Topun tamamlanması → patron girişi","EVT-EVENT-002",207,"EVT-EVENT-003",219),
 ("EVT-TRIG-002","Deprem sarsıntısı başlangıcı → sert maket üstü kopuk","EVT-EVENT-006",407,"EVT-EVENT-006",429),
 ("EVT-TRIG-003","Esnek maket eğilmesi → patron yüzü yeşil","EVT-EVENT-007",450,"EVT-EVENT-007",474),
 ("EVT-TRIG-004","SAPMA sayacı 34 CM → 100 CM","EVT-EVENT-011",711,"EVT-EVENT-011",754),
 ("EVT-TRIG-005","SAPMA 100 CM → patron 'Bağlayın' (kement)","EVT-EVENT-011",754,"EVT-EVENT-012",807),
 ("EVT-TRIG-006","Mühendis kadraja girişi → patron korku yüzü","EVT-EVENT-013",837,"EVT-EVENT-013",852),
 ("EVT-TRIG-007","İtme teması → patron şok yüzü","EVT-EVENT-015",1035,"EVT-EVENT-015",1041),
 ("EVT-TRIG-008","Turist 'Ya düşerse?' → patron 'Güvenin bana'","EVT-EVENT-021",int(50.56*30),"EVT-EVENT-021",int(round(52.96*30))),
 ("EVT-TRIG-009","Konuşma bitişi ('bana.' sonu 53.42 sn) → patron korku yüzü","EVT-EVENT-021",int(round(53.42*30)),"EVT-EVENT-021",1620),
]
gap_summary=[]
for cid,desc,a,fa,b,fb in gaps:
    gap_summary.append({"id":cid,"desc":desc,"trigger_frame":fa,"result_frame":fb,"delta_frames":fb-fa,"delta_s":round((fb-fa)/FPS,3)})
    comps.append({"id":cid,"type":"trigger_result_gap","function":desc,"initial_state":"kare %d"%fa,"final_state":"kare %d"%fb,
      "parameters":{"delta_frames":P(fb-fa,"measured","frame"),"delta_s":P(round((fb-fa)/FPS,3),"measured","s"),
                    "frame_precision":P(3 if cid in("EVT-TRIG-003",) else 1,"measured","frame")},
      "trigger":a,"dependencies":[a,b],"constraints":[],"time_range":{"start_frame":fa,"end_frame":fb,"start_s":s(fa),"end_s":s(fb)},
      "evidence":[fr(fa,"tetikleyici"),fr(fb,"sonuç")],"confidence":"observed"})

# AV sync offsets: visual frame - word frame
sync=[
 ("EVT-SYNC-001","Patron","patron kadraja girişi (rulo ucu)",7.20,219),
 ("EVT-SYNC-002","Binayı","rulo başın üstünde (öfke pozu)",8.28,243),
 ("EVT-SYNC-003","deprem","sarsıntı başlangıcı (kare farkı 1.5→15.4)",13.78,407),
 ("EVT-SYNC-004","yapsan (esnek)","esnek maket eğilmesi ilk görünür (±3 kare)",14.90,450),
 ("EVT-SYNC-005","gemi","patron yüzü yeşile döner (k468 beyaz, k474 yeşil)",15.74,474),
 ("EVT-SYNC-006","savruluyor","SAPMA sayacı 100 CM'ye ulaşır",25.30,754),
 ("EVT-SYNC-007","önüne","mühendis kadraja girer",28.16,837),
 ("EVT-SYNC-008","itiyor","el teması (k1035-1038)",34.56,1036),
 ("EVT-SYNC-009","sağa","maket eğilme başlangıcı (k1140 dik, k1143 eğik)",38.16,1142),
 ("EVT-SYNC-010","uzatıyor","bilet shot başında zaten uzatılmış (k1535)",52.10,1535),
]
offs=[]
for cid,w,vis,t,f in sync:
    d=round(f/FPS-t,3); offs.append(d)
    rel="önce" if d<-0.05 else ("sonra" if d>0.05 else "aynı anda")
    comps.append({"id":cid,"type":"av_sync_offset","function":"Görsel olay ile anlatı kelimesi arasındaki ofset: '%s' ↔ %s"%(w,vis),
      "initial_state":None,"final_state":None,
      "parameters":{"word_start_s":P(t,"measured","s"),"visual_frame":P(f,"observed","frame"),
                    "offset_s":P(d,"measured","s"),"visual_relative_to_word":P(rel,"observed")},
      "trigger":None,"dependencies":[],"constraints":["offset = visual_frame/30 - word_start_s; negatif = görsel önde"],
      "time_range":{"start_frame":min(f,int(t*30)),"end_frame":max(f,int(t*30))},
      "evidence":[fr(f,vis),tr(t,w)],"confidence":"measured"})
sync_summary=[{"id":c,"word":w,"visual":v,"word_start_s":t,"visual_frame":f,"offset_s":round(f/FPS-t,3)} for c,w,v,t,f in sync]
med=statistics.median(offs)

# boss arc
arc=[
 ("EVT-STATE-001","korku (genç, siyah saç)",0,92,"kollar yukarı, ağız açık, dehşet gözleri (k18,k75)","EVT-EVENT-001",[(75,"dehşet")]),
 ("EVT-STATE-002","öfke",219,284,"kaşlar çatık, rulo sallama, bağırma (k228-270)","EVT-EVENT-003",[(243,"rulo yukarı")]),
 ("EVT-STATE-003","mide bulantısı (öngörü)",474,503,"yüz yeşil, yanaklar şişkin (k474-498)","EVT-EVENT-007",[(474,"yeşil yüz")]),
 ("EVT-STATE-004","süreğen korku + yaşlanma",504,604,"el ağızda, parmak ucu yürüyüş; saç siyah→gri (k530→k560)","EVT-EVENT-008",[(530,"siyah saç"),(560,"gri saç")]),
 ("EVT-STATE-005","panik",710,776,"dehşet yüz, ter damlası, sayaç yükselirken (k711-774)","EVT-EVENT-011",[(759,"dehşet")]),
 ("EVT-STATE-006","öfke (eylem)",777,840,"kaşlar çatık, bağırma, kement çevirme (k777-840)","EVT-EVENT-012",[(807,"bağırma")]),
 ("EVT-STATE-007","şaşkınlık→korku",843,898,"k843 şaşkın, k849 irkilme, k852+ korku; kement kendine dolanmış","EVT-EVENT-013",[(843,"şaşkın"),(852,"korku")]),
 ("EVT-STATE-008","rahat/ikna öncesi güven",962,1034,"tahtada gülümseme (k972-1029)","EVT-EVENT-015",[(972,"gülümseme")]),
 ("EVT-STATE-009","şok → kavrayış (ikna)",1038,1219,"itmede şok yüzü (k1041), dengelenme (k1047-1077), 'yıkılacaktık?' sonrası rahatlamış gülümseme (k1215)","EVT-EVENT-017",[(1041,"şok"),(1215,"rahat gülümseme")]),
 ("EVT-STATE-010","bıkkın şaka / sahip",1305,1382,"fatura yanında çatık kaş, yarı kapalı göz (k1320-1380)","EVT-EVENT-019",[(1350,"bıkkın")]),
 ("EVT-STATE-011","sahiplenme (gişeci, güven veren)",1434,1614,"gişe arkasında; bilet uzatarak geniş gülümseme 'Güvenin bana' (k1587-1614)","EVT-EVENT-021",[(1593,"gülümseme")]),
 ("EVT-STATE-012","gizli korkuya dönüş (ironik son)",1617,1664,"gözler büyür (k1620), ter damlası (k1626), yukarı küreye bakan korku yüzü (k1629-1662)","EVT-EVENT-021",[(1620,"gözler büyük"),(1662,"korku")]),
]
arc_summary=[]
prev=None
for cid,st,f0,f1,mim,ev,kf in arc:
    arc_summary.append({"id":cid,"state":st,"start_frame":f0,"end_frame":f1,"mimic":mim,"event":ev})
    comps.append({"id":cid,"type":"character_state","function":"Patron duygu durumu: "+st,
      "initial_state":prev,"final_state":st,"parameters":{"duration_frames":P(f1-f0+1,"observed","frame"),"mimic":P(mim,"observed")},
      "trigger":ev,"dependencies":[ev]+([arc_summary[-2]["id"]] if len(arc_summary)>1 else []),"constraints":["Karakter: Patron (mor takım, kırmızı yaka rozeti)"],
      "time_range":{"start_frame":f0,"end_frame":f1,"start_s":s(f0),"end_s":s(f1+1)},
      "evidence":[fr(k,n) for k,n in kf],"confidence":"observed"})
    prev=st

# engineer state (constant)
comps.append({"id":"EVT-STATE-013","type":"character_state","function":"Mühendis duygu durumu: tüm sahnelerde sabit sakin/kendinden emin; tek istisna kararlı-sert yüz (k840-897 'Sakın dokunmayın')",
  "initial_state":"sakin","final_state":"sakin (son shot'ta yok)","parameters":{"state_changes":P(1,"observed","count")},
  "trigger":None,"dependencies":["EVT-EVENT-004","EVT-EVENT-013","EVT-EVENT-016"],"constraints":["Karakter: Mühendis (beyaz kask, gözlük, mavi tulum)"],
  "time_range":{"start_frame":93,"end_frame":1259},
  "evidence":[fr(315,"açık avuç sakin"),fr(873,"kararlı yüz"),fr(1140,"açıklayıcı gülümseme")],"confidence":"observed"})

chain=[
 ("EVT-EVENT-002","Top asılıyor"),("EVT-EVENT-003","Patron itiraz ediyor"),("EVT-EVENT-004","Mühendis güvence veriyor"),
 ("EVT-EVENT-006","Sert kule → deprem kırar"),("EVT-EVENT-007","Esnek kule → sallanır/mide bulanır"),
 ("EVT-EVENT-008","Patron 11 yıl korkuyla yaşıyor"),("EVT-EVENT-009","Tayfun"),("EVT-EVENT-010","Ağaçlar sökülüyor"),
 ("EVT-EVENT-011","Top 1 m savruluyor"),("EVT-EVENT-012","Patron 'Bağlayın'"),("EVT-EVENT-013","Mühendis engelliyor"),
 ("EVT-EVENT-014","Fırtına diniyor, kule ayakta"),("EVT-EVENT-015","Denge tahtası gösterimi"),("EVT-EVENT-016","Kule sağa, top sola"),
 ("EVT-EVENT-017","Yanlış çıkarım düzeltiliyor"),("EVT-EVENT-018","Gerçek işlev: deniz tutmasını önlemek"),
 ("EVT-EVENT-019","4 milyon dolar şakası"),("EVT-EVENT-020","Bugün bilet satılıyor"),("EVT-EVENT-021","'Ya düşerse?' → 'Güvenin bana' → sözsüz korku"),
]
causal=[]
for i in range(len(chain)-1):
    causal.append({"source":chain[i][0],"target":chain[i+1][0],"link":chain[i][1]+" → "+chain[i+1][1],"type":"causal" if i not in (2,3) else "narrative"})
causal+= [{"source":"EVT-EVENT-007","target":"EVT-EVENT-018","link":"Esnek kule sallanır kurulumu → deniz tutması ödemesi (setup/payoff)","type":"narrative"},
          {"source":"EVT-EVENT-001","target":"EVT-EVENT-021","link":"Açılış 'Ya düşerse?' → kapanışta aynı soru (döngü)","type":"narrative"},
          {"source":"EVT-EVENT-004","target":"EVT-EVENT-021","link":"'Güvenin bana' mühendis → patron (rol devri)","type":"narrative"},
          {"source":"EVT-EVENT-005","target":"EVT-EVENT-006","link":"2004 Tayvan bağlamı → tasarım ikilemi","type":"temporal"}]
comps.append({"id":"EVT-CAUSE-001","type":"causal_chain","function":"Olaylar arası neden-sonuç zinciri; her halka bir EVT-EVENT bileşenine bağlı",
  "initial_state":"EVT-EVENT-002","final_state":"EVT-EVENT-021","parameters":{"link_count":P(len(causal),"measured","count")},
  "trigger":"EVT-EVENT-002","dependencies":[c for c,_ in chain]+["EVT-EVENT-001","EVT-EVENT-005"],"constraints":["Fiziksel neden-sonuç (tayfun→savrulma) ile anlatısal (setup/payoff) bağlar 'type' alanında ayrıldı"],
  "time_range":{"start_frame":0,"end_frame":1664,"start_s":0.0,"end_s":55.5},
  "evidence":[{"source":"component","ref":c} for c,_ in chain],"confidence":"inferred_high"})

obs=[
 {"id":"EVT-OBS-001","statement":"Videoda 21 ayrık olay var; her olay 1-2 shot'a ve 1-4 transkript cümlesine karşılık geliyor; olay sınırları shot sınırlarıyla çakışıyor.","evidence":[{"source":"tool","ref":"analysis/shots.json"},{"source":"tool","ref":"analysis/transcript.json"}],"confidence":"observed"},
 {"id":"EVT-OBS-002","statement":"SAPMA sayacı k711'de 34 CM → k746'da sarı→kırmızı (91 CM) → k754'te 100 CM; 'savruluyor' kelimesi 25.30 sn (k759).","evidence":[fr(711,"34 CM"),fr(746,"91 kırmızı"),fr(754,"100 CM"),tr(25.30,"savruluyor")],"confidence":"observed"},
 {"id":"EVT-OBS-003","statement":"Kare 407-408'de kare farkı 1.5'ten 15.4/25.7'ye sıçrıyor; sert maketin üstü k429'da yerinden çıkmış — deprem sarsıntısı (shots.json kare 409 sahte kesimi).","evidence":[{"source":"tool","ref":"scratchpad diff (90x160 gri, ortalama mutlak fark)","note":"k407:15.4, k408:25.7"},fr(429,"maket üstü kopuk")],"confidence":"measured"},
 {"id":"EVT-OBS-004","statement":"Patronun saçı 11 yıl montajında siyahtan griye dönüyor (k530 siyah, k560 gri); SHOT-001'de siyah saçlı (2004 dönemi).","evidence":[fr(30,"siyah saç"),V and {"source":"frame","ref":V+"530","note":"siyah"},{"source":"frame","ref":V+"560","note":"gri"}],"confidence":"observed"},
 {"id":"EVT-OBS-005","statement":"Son shot'ta patron 'Güvenin bana' (52.96-53.42 sn) sırasında gülümsüyor; konuşma bittikten sonra k1617-1620'de gözler büyüyor, k1626 ter damlası, k1662'ye kadar yukarı bakan korku yüzü.","evidence":[fr(1593,"gülümseme"),fr(1614,"gülümseme son"),fr(1620,"gözler büyük"),fr(1626,"ter"),fr(1662,"korku")],"confidence":"observed"},
 {"id":"EVT-OBS-006","statement":"Görsel olay ↔ kelime ofsetleri (10 örnek): medyan %.3f sn; aralık %.2f..%.2f sn."%(med,min(offs),max(offs)),"evidence":[{"source":"component","ref":c} for c,*_ in sync],"confidence":"measured"},
 {"id":"EVT-OBS-007","statement":"Mühendis k837'de sağdan kadraja giriyor; patron ifadesi k843 şaşkın, k852 korku; k897'de kement patronun gövdesine dolanmış.","evidence":[fr(837,"giriş"),fr(843,"şaşkın"),fr(852,"korku"),fr(897,"kement dolanmış")],"confidence":"observed"},
 {"id":"EVT-OBS-008","statement":"Altyazı k1197'de 'yıkılacaktık?' (soru işareti) gösteriyor, transkript 'yıkılacaktık.' — cümle patron ekrandayken söyleniyor.","evidence":[fr(1197,"altyazı ?"),tr(39.24,"Yani o olmasa yıkılacaktık.")],"confidence":"observed"},
 {"id":"EVT-OBS-009","statement":"'Patron bileti uzatıyor' (51.42 sn) anlatılmadan önce bilet zaten uzatılmış: SHOT-026 başından (k1535-1539) itibaren patronun elinde kameraya doğru.","evidence":[fr(1539,"bilet uzatılmış"),tr(51.42,"Patron bileti uzatıyor.")],"confidence":"observed"},
 {"id":"EVT-OBS-010","statement":"Fırtına sonrası sahnesinde (SHOT-016) kare farkı 1.8-4.1 arasında sabit; yeni bir görsel olay yok, yalnız durum gösterimi.","evidence":[{"source":"tool","ref":"scratchpad diff k899-961"}],"confidence":"measured"},
]
infs=[
 {"id":"EVT-INF-001","statement":"Görsel olaylar anlatı kelimesinden genellikle hafifçe ÖNCE ya da aynı anda geliyor (medyan %.2f sn); animatör kelimeyi 'görselin yakalanması' için kullanıyor, kelime görseli onaylıyor. Kelimeden belirgin sonra gelen görsel yok (maks +%.2f sn)."%(med,max(offs)),"based_on":["EVT-OBS-006"],"confidence":"inferred_high","alternatives":["Ofsetler kelime zaman damgası hatası (Whisper ±0.1 sn) içinde kalıyor olabilir; gerçek kural 'aynı anda'"]},
 {"id":"EVT-INF-002","statement":"Durum anlatan cümlelerde ('bileti uzatıyor') görsel durum shot başında hazır verilir; eylem anlatan cümlelerde ('itiyor','savruluyor') görsel doruk kelimeye ±0.2 sn içinde kilitlenir.","based_on":["EVT-OBS-009","EVT-OBS-002","EVT-OBS-006"],"confidence":"inferred_low"},
 {"id":"EVT-INF-003","statement":"Patron arkı: korku → öfke → (11 yıl) korku → panik → öfke → korku → şok → ikna → sahiplenme → gizli korku. Ark tamamen kapanmıyor; son sözsüz 1.5-1.6 sn ironik ters köşe (söz 'güvenin bana', yüz 'korkuyorum').","based_on":["EVT-OBS-004","EVT-OBS-005","EVT-OBS-007"],"confidence":"inferred_high"},
 {"id":"EVT-INF-004","statement":"Sallanma/mide bulantısı EVT-EVENT-007'de (k474 yeşil yüz) kurulup EVT-EVENT-018'de (yeşil yüzlü turistler) ödeniyor; aynı renk kodu (yeşil yüz) setup/payoff taşıyıcısı.","based_on":["EVT-OBS-001"],"confidence":"inferred_high"},
 {"id":"EVT-INF-005","statement":"Her eylem olayında tetikleyici→sonuç gecikmesi 6-53 kare (0.2-1.8 sn); kısa reaksiyonlar (şok yüzü) 6-15 kare, sayaç tırmanışı 43 kare.","based_on":["EVT-OBS-002","EVT-OBS-007"],"confidence":"inferred_high"},
 {"id":"EVT-INF-006","statement":"Kanca sahnesindeki (SHOT-001) patron siyah saçlı olduğundan kanca 2004 dönemine ait bir 'in medias res' anıdır; kapanıştaki gri saçlı patronla aynı soru zaman aşırı simetri kurar.","based_on":["EVT-OBS-004"],"confidence":"inferred_low"},
]
unk=[
 {"parameter":"Diyalog cümlelerinin seslendiricisi (anlatıcı mı karakter sesi mi)","reason":"Ses tek kanal; 'Binayı başımıza mı yıkacaksın?', 'Bağlayın şunu!', 'Güvenin bana' karakter replikleri olabilir ama ses kimliği ayrıştırılmadı.","how_to_resolve":"audio-agent: konuşmacı ayrıştırma (pitch/timbre kümeleme) ve dudak senkron kontrolü."},
 {"parameter":"Esnek maket eğilme ve patron yeşil yüz geçişinin tam karesi","reason":"Kare ızgarası 3-6 kare adımlı incelendi (±3 kare).","how_to_resolve":"k444-456 ve k468-474 kare kare tam çözünürlükte incele."},
 {"parameter":"Saç rengi siyah→gri geçişinin tam karesi ve geçiş tipi (ani/kademeli)","reason":"Yalnız k530 ve k560 tam çözünürlükte karşılaştırıldı.","how_to_resolve":"k530-560 arası kafa bölgesi kırpılıp ortalama parlaklık ölçülsün."},
 {"parameter":"İtme anındaki tahtanın açısal değeri ve patronun yatma açısı","reason":"Olay katmanı dışında; açı ölçümü yapılmadı.","how_to_resolve":"motion-agent / physics-agent: k1035-1103 poz ölçümü."},
 {"parameter":"SHOT-016'daki sivil karakterlerin kimliği (yeniden görünen karakter mi)","reason":"Yalnız bu shot'ta görülüyorlar; isim/anlatı referansı yok.","how_to_resolve":"character-agent: karakter tasarım eşlemesi."},
 {"parameter":"'4 milyon dolar' ve '11 yıl' bilgisinin gerçekliği","reason":"Video dışı doğrulama kapsam dışı; yalnız anlatıdaki değer kaydedildi.","how_to_resolve":"Gerekmez (yalnız videodan çıkan sonuçlar)."},
 {"parameter":"Son sahnedeki korku yüzünün nedeni (kürenin sallanması mı, yalnız bakış mı)","reason":"Son karelerde küre hareketi ayrıca ölçülmedi; kamera da hareket ediyor.","how_to_resolve":"motion_energy ile kamera hareketi çıkarılıp küre bölgesinde artık hareket ölçülsün (k1605-1664)."},
]

old=json.load(open(R+'dna/event_dna.json'))
out={"agent":"EVENT","version":old.get("version",0)+1,"status":"complete","source_video":"input/reference.mp4",
 "summary":{"event_count":len(events),"key_finding":"Son 1.5 sn sözsüz ironik ters köşe: patron 'Güvenin bana' dedikten 0.5 sn sonra (k1617-1620) korku yüzüne dönüyor; görsel olaylar kelimeden medyan %.2f sn önce/aynı anda."%med,
   "events":events,"causal_chain":causal,"trigger_result_gaps":gap_summary,"boss_arc":arc_summary,
   "av_sync":{"method":"offset_s = visual_frame/30 - word_start_s (negatif = görsel önde)","samples":sync_summary,"median_offset_s":med,"min_s":min(offs),"max_s":max(offs),
              "cut_alignment":"Kesimler cümle sonlarına kilitli (timing_dna: medyan ofset 0.007 sn)"},
   "unresolved_notes":["SHOT-007/008 tek olay (EVT-EVENT-006): kare 409 sahte kesim = deprem sarsıntısı"]},
 "scope":old.get("scope"),"observations":obs,"inferences":infs,"unknowns":unk,"components":comps}
json.dump(out,open(R+'dna/event_dna.json','w'),ensure_ascii=False,indent=2)
print(len(comps),len(unk),med,offs)
