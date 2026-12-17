import json
KF="analysis/frames/keyframes/"
AF="analysis/frames/all/"
def fr(p,n=None): 
    e={"source":"frame","ref":p}
    if n: e["note"]=n
    return e
def sh(s,n=None):
    e={"source":"shot","ref":"analysis/shots.json#"+s}
    if n:e["note"]=n
    return e
def au(t,n): return {"source":"audio","ref":"analysis/transcript.json@"+t,"note":n}
def P(v,c="observed",unit=None,rng=None):
    d={"value":v,"confidence":c}
    if unit:d["unit"]=unit
    if rng:d["range"]=rng
    return d
shots=json.load(open("analysis/shots.json"))["shots"]
S={s["id"]:s for s in shots}
def tr(a,b=None):
    b=b or a
    return {"start_frame":S[a]["start_frame"],"end_frame":S[b]["end_frame"],"start_s":S[a]["start_s"],"end_s":S[b]["end_s"]}
mid={s:None for s in S}
import glob,os
for f in glob.glob(KF+"mid_SHOT-*.png"):
    b=os.path.basename(f); mid[b[4:12]]=KF+b

BOXNOTE="bbox=[x0,y0,x1,y1] normalize (0-1), 360x640 keyframe üzerinde gözle okundu, ±0.03"

shot_map={
 "SHOT-001":"ENV-LOC-001","SHOT-002":"ENV-LOC-001","SHOT-003":"ENV-LOC-001","SHOT-004":"ENV-LOC-001","SHOT-005":"ENV-LOC-001",
 "SHOT-006":"ENV-LOC-003","SHOT-007":"ENV-LOC-001","SHOT-008":"ENV-LOC-001","SHOT-009":"ENV-LOC-001",
 "SHOT-010":"ENV-LOC-002","SHOT-011":"ENV-LOC-004","SHOT-012":"ENV-LOC-005","SHOT-013":"ENV-LOC-002","SHOT-014":"ENV-LOC-002",
 "SHOT-015":"ENV-LOC-002","SHOT-016":"ENV-LOC-006","SHOT-017":"ENV-LOC-002","SHOT-018":"ENV-LOC-002","SHOT-019":"ENV-LOC-002",
 "SHOT-020":"ENV-LOC-002","SHOT-021":"ENV-LOC-002","SHOT-022":"ENV-LOC-002","SHOT-023":"ENV-LOC-002","SHOT-024":"ENV-LOC-007",
 "SHOT-025":"ENV-LOC-007","SHOT-026":"ENV-LOC-007"}
sub_set={"SHOT-007":"masa-ustu maket seti (ENV-SET-001)","SHOT-008":"masa-ustu maket seti (ENV-SET-001)","SHOT-009":"masa-ustu maket seti (ENV-SET-001)",
 "SHOT-019":"kaide maket + KULE/TOP panosu (ENV-SET-002)","SHOT-021":"kaide maket + KULE/TOP panosu (ENV-SET-002)"}

obs=[]
def O(i,st,ev,c="observed"): obs.append({"id":"ENV-OBS-%03d"%i,"statement":st,"evidence":ev,"confidence":c})
O(1,"Küre mekânının iki görsel varyantı var. Varyant A (açık hava/şantiye): gri beton zemin, kırmızı çelik kafes, gökyüzü ve şehir arka planı, mavi dairesel çukur + sarı korkuluk, zeminde sarı 'DİKKAT ASKIDA YÜK' yazısı (SHOT-002..005, 007..009). Varyant B (bitmiş iç mekân): koyu mavi karo zemin + altın derz çizgileri, zeminde altın 'TAIPEI 101' yazısı, duvarda '660 TON / 5,5 METRE' bilgi ekranları, cam korkuluk, mavi tavan halkası (SHOT-010, 013-015, 017-024, 026).",
  [fr(mid["SHOT-004"],"varyant A, DİKKAT ASKIDA YÜK zemin yazısı"),fr(mid["SHOT-003"],"varyant A, kafes+şehir"),fr(mid["SHOT-014"],"varyant B, TAIPEI 101 zemin yazısı"),fr(mid["SHOT-022"],"varyant B, duvar ekranları 660 TON 5,5 METRE")])
O(2,"SHOT-001 (f0-92): küre alttan görülüyor (alt yüzeyde '660 TON'), gri zemin, sarı-siyah şeritli bant, beyaz amortisör direkleri (kırmızı bantlı), mavi panelli cam korkuluk; ne kırmızı kafes ne TAIPEI 101 zemin yazısı görünüyor.",
  [fr(mid["SHOT-001"]),fr(AF+"f_000003.png"),fr(AF+"f_000090.png")])
O(3,"Altın küre (yatay altın plaka katmanlarından oluşan, '660 TON' yazılı) içeren keyframe'lerde altın-renk maskesi kare alanının 0.167-0.393'ünü kaplıyor; küresiz dış mekân karelerinde 0.000-0.007.",
  [{"source":"tool","ref":"scratchpad HSV maske (h18-40,s>150,v>150) mid_SHOT-*.png","note":"SHOT-009 0.393 max; SHOT-013 0.167 min; SHOT-006 0.004, SHOT-011 0.000, SHOT-012 0.007, SHOT-016 0.002; maske halat/braket/sarı nesneleri de içerir"}],"measured")
O(4,"Montaj (SHOT-002..003): vinç kancası altın disk plakayı indiriyor, plakalar üst üste diziliyor; f156'da ayrık plakalar havada, f201'de kubbe tamamlanmak üzere. Arka planda şehir dokusu ve kırmızı kafes direkleri.",
  [fr(mid["SHOT-002"],"kanca + sarı vinç makarası + disk"),fr(AF+"f_000156.png","ayrık diskler"),fr(AF+"f_000201.png","kubbe oluşmuş, kanca üstte")])
O(5,"Masa-üstü maket seti (SHOT-007..009, varyant A önünde): ahşap sehpa-masa, üzerinde mavi plan kağıdı ('660 TON' yazılı, kule çizimi), solda gri sert kule maketi, sağda yeşil esnek kule maketi; SHOT-009'da yeşil maket eğilmiş, sağda beyaz masa vantilatörü, solda büzülmüş gri nesne.",
  [fr(mid["SHOT-007"]),fr(mid["SHOT-008"]),fr(mid["SHOT-009"],"vantilatör + eğilmiş yeşil maket")])
O(6,"Yıl tabelaları (SHOT-010, f504-604): altın direkli renkli panolar 2004 (kırmızı), 2007 (mor), 2010 (yeşil), 2013 (kırmızı-turuncu), 2015 (mavi) kare boyunca sağdan sola kayarak geçiyor; karakter (patron) sabit kadrajda yürüyor.",
  [fr(AF+"f_000510.png","2004,2007"),fr(AF+"f_000561.png","2010,2013"),fr(AF+"f_000600.png","2013,2015"),fr(mid["SHOT-010"])])
O(7,"SAPMA ekranı (SHOT-013, f710-776): siyah direkli dijital pano 'SAPMA xx CM'; değer artıyor: f711=34, f723=42, f741=81, f743=85, f759=100, f774=100. 100'de rakamlar sarıdan kırmızıya dönüyor.",
  [fr(AF+"f_000711.png","34 CM"),fr(AF+"f_000723.png","42 CM"),fr(AF+"f_000741.png","81 CM"),fr(mid["SHOT-013"],"85 CM"),fr(AF+"f_000759.png","100 CM kırmızı"),fr(AF+"f_000774.png","100 CM kırmızı")])
O(8,"KULE/TOP panosu (SHOT-019, 021): mavi ızgaralı pano, üstte 'KULE →' (beyaz ok sağa), altta 'TOP ←' (sarı ok sola); önünde mavi-altın kaide üzerinde yeşil Taipei 101 maketi, maketin üst kısmında altın top görünür.",
  [fr(mid["SHOT-019"]),fr(mid["SHOT-021"])])
O(9,"FATURA (SHOT-023): beyaz kâğıt, kırmızı başlık 'FATURA', '1 ADET TOP', kırmızı kutuda '$4.000.000'; patronun sağında, küre önünde.",[fr(mid["SHOT-023"])])
O(10,"Bilet gişesi (SHOT-024..026): kırmızı dikey çıtalı tezgâh, önünde 'MERAK ETMEYİN / TOP DÜŞMEZ' levhası, üstte ampullü kırmızı 'BİLET' tabelası, tezgâhta '101' yazılı monitör, zil, bilet destesi, mavi tabakta bozuk para, rulo bant/makara; patron tezgâh arkasında, küre gişenin arkasında. Gişe gökdelen iç mekânında (zeminde TAIPEI 101).",
  [fr(mid["SHOT-024"]),fr(mid["SHOT-025"]),fr(mid["SHOT-026"]),fr(AF+"f_001581.png","patron 'BİLET TAIPEI 101' bileti uzatıyor")])
O(11,"SHOT-025 ters açı: turistlerin arkasında büyük pencereler, gökyüzü + uzak dağ silueti; tezgâhta bilet destesi ('BİLET TAIPEI 101'), para tabağı, zil, makara.",[fr(mid["SHOT-025"]),fr(AF+"f_001488.png")])
O(12,"SHOT-006: Taipei 101 inşa hâlinde (tepede kırmızı iskele + vinç), arkada yeşil dağlar ve gökyüzü, sol-orta 'TAYVAN' (beyaz harf) + '2004' (sarı) tepe yazısı, alt yarıda kamerayı kapatan yeşil ağaç kümesi.",[fr(mid["SHOT-006"])])
O(13,"SHOT-011: gece/fırtına şehir görünümü — ışıklı pencereli gökdelenler, ortada kule, şimşek, yoğun çizgi yağmur, gri bulut/sis.",[fr(mid["SHOT-011"])])
O(14,"SHOT-012: yağmurlu sokak — apartmanlar, Çince neon tabelalar (美髮, 牛肉麵, 咖啡), park hâlinde araçlar, ağaçlar; f705'te ağaç kök kümesiyle birlikte kameraya doğru devriliyor.",
  [fr(AF+"f_000657.png"),fr(AF+"f_000684.png"),fr(AF+"f_000705.png","ağaç kök kümesiyle devriliyor")])
O(15,"SHOT-016: gündüz, fırtına sonrası sokak — arka planda ayakta Taipei 101, devrik yeşil/kırmızı posta kutuları, ters dönmüş renkli şemsiye, yerde yapraklar, '眼鏡' tabelası, iki vatandaş karakter.",[fr(mid["SHOT-016"]),fr(AF+"f_000906.png"),fr(AF+"f_000957.png")])
O(16,"İç mekânda (varyant B) karakterler küre ile kamera arasında duruyor ve küreyi örtüyor (occlusion); zemin yazısı 'TAIPEI 101' karakterlerin önünde kadrajın alt %10-20'sinde kalıyor.",
  [fr(mid["SHOT-014"]),fr(mid["SHOT-017"]),fr(mid["SHOT-023"])])
O(17,"Küre 8 civarı sarı örgülü halatla yukarıdan asılı; ekvator hizasında sarı braketler; altında beyaz gövdeli/siyah başlıklı amortisör pistonları; küre ile karakterler arasında cam/ince metal korkuluk.",[fr(mid["SHOT-005"]),fr(mid["SHOT-017"]),fr(mid["SHOT-020"])])
O(18,"Sahne-içi prop: kement halat (SHOT-014 patron elinde, SHOT-015 halat elde, mühendis önde), denge tahtası (ahşap tahta + silindir, SHOT-017..018), mide bulantısı kese kâğıtları (SHOT-022 turistler), rulo kâğıt (SHOT-004 patron elinde).",
  [fr(mid["SHOT-014"]),fr(mid["SHOT-015"]),fr(mid["SHOT-017"]),fr(mid["SHOT-018"]),fr(mid["SHOT-022"]),fr(mid["SHOT-004"])])
O(19,"Keyframe ölçümü (360x640): SHOT-017'de patron figürü yaklaşık y 0.34-0.77 (≈0.43 H, ≈275 px dikey ölçek 640) iken küre yatayda x 0.0-0.93 (sol kenarda kırpık) kaplıyor; SHOT-004'te patron ≈ y 0.37-0.78, küre ≈ x 0.07-0.92.",
  [fr(mid["SHOT-017"],BOXNOTE),fr(mid["SHOT-004"],BOXNOTE),{"source":"tool","ref":"scratchpad HSV maske widest-row","note":"SHOT-017 x0-333/360, SHOT-004 x0-357/360 (halat/braket dahil)"}])
O(20,"Kapı görünmüyor; pencere yalnızca SHOT-025 (gişe ters açısı) ve iç mekân arka duvarındaki (SHOT-022) cam yüzeylerde görülüyor; dış mekânda bina cepheleri pencereli (SHOT-011, 012, 016).",[fr(mid["SHOT-025"]),fr(mid["SHOT-022"]),fr(mid["SHOT-012"])])

inf=[]
def I(i,st,b,c,alt=None):
    d={"id":"ENV-INF-%03d"%i,"statement":st,"based_on":b,"confidence":c}
    if alt:d["alternatives"]=alt
    inf.append(d)
I(1,"Küre mekânının iki varyantı anlatı zamanını kodluyor: varyant A = 2004 inşaat/kurulum dönemi (asılma, patron itirazı, sert/esnek maket açıklaması), varyant B = bitmiş gözlem katı (11 yıl, tayfun, denge, fatura, bilet). Geçiş SHOT-010 'yıl tabelaları' ile yapılıyor.",["ENV-OBS-001","ENV-OBS-004","ENV-OBS-006","ENV-OBS-012"],"inferred_high")
I(2,"SHOT-001 açılış kancası büyük olasılıkla varyant A'nın alt-açı görüntüsü (gri zemin, sarı-siyah şerit) — anlatı zamanı dışı bir 'tehdit' çerçevesi.",["ENV-OBS-002","ENV-OBS-001"],"inferred_low",["Ayrı bir üçüncü varyant (alt kat amortisör odası) olabilir"])
I(3,"OBS-009'daki '69 CM ↔ 1 metre' tutarsızlığı geçersiz: SAPMA sayacı animasyonlu sayıyor ve 'savruluyor' (f759) anında 100 CM'ye ulaşıp kırmızıya dönüyor; '1 metre' ile uyumlu. 69 CM ara değer.",["ENV-OBS-007"],"inferred_high")
I(4,"Yıl tabelaları 2004→2015 (11 yıl) anlatıdaki 'Patron 11 yıl boyunca' ifadesini görselleştiriyor; tabelaların sağdan sola akışı zaman geçişi metaforu.",["ENV-OBS-006"],"inferred_high")
I(5,"Ekran-uzayı karakter yüksekliği / küre çapı oranı ≈0.75-0.9. Duvar ekranı küreyi '5,5 METRE' olarak etiketliyor; karakter gerçek ölçekte olsaydı (~1.7 m) oran ≈0.3 olurdu. Karakterler küreden kameraya yakın durduğu için perspektif büyütmesi var, ama fark muhtemelen bilinçli ölçek hilesi (küre okunabilir kalsın, karakter kadrajı doldursun).",["ENV-OBS-019","ENV-OBS-001","ENV-OBS-016"],"inferred_low",["Kamera-karakter mesafesi çok kısa ve geniş açılı lens ise oran gerçek ölçekle de elde edilebilir"])
I(6,"Katman düzeni sabit bir şablon: FG = zemin yazısı / masa / tezgâh, MG = karakterler + bilgi prop'u, BG-mid = altın küre (kadrajın %17-39'u), BG = halatlar, duvar ekranları/kafes, gökyüzü. Kanıt örtüşme (karakter küreyi örtüyor) ve kamera hareketinde küre-zemin yazısı göreli kayması.",["ENV-OBS-016","ENV-OBS-003","ENV-OBS-001"],"inferred_high")
I(7,"Bilgi grafikleri ekran üstü 2D overlay değil, 3D sahneye yerleştirilmiş fiziksel prop'lar (tabela, pano, kâğıt) — perspektifle birlikte kayıyor, karakterlerle örtüşüyor, direkle zemine basıyor.",["ENV-OBS-006","ENV-OBS-007","ENV-OBS-008","ENV-OBS-009","ENV-OBS-010"],"inferred_high")
I(8,"Dış mekân ara çekimleri (SHOT-006, 011, 012, 016) karaktersiz ya da figüran karakterli kurulum çekimleri; her biri anlatıdaki tek bir cümleye 1:1 eşleniyor (yıl/yer, tayfun, ağaç sökülmesi, fırtına dinmesi).",["ENV-OBS-012","ENV-OBS-013","ENV-OBS-014","ENV-OBS-015"],"inferred_high")
I(9,"Bilet gişesi varyant B içinde, kürenin önüne kurulmuş bir set; SHOT-024 geniş, SHOT-025 ters açı (pencere tarafı), SHOT-026 tezgâh arkası patron yakın planı.",["ENV-OBS-010","ENV-OBS-011"],"inferred_high")
I(10,"Çarpışma sınırı: korkuluk halkası karakterlerle küre arasında yürünebilir alanı sınırlıyor; hiçbir karede karakter korkuluğu geçip küreye temas etmiyor (SHOT-015 'Sakın dokunmayın' anlatısı ile uyumlu).",["ENV-OBS-017","ENV-OBS-016"],"inferred_low")

unk=[
 {"parameter":"Mekân mutlak ölçüleri (oda çapı, tavan yüksekliği, küre-korkuluk mesafesi)","reason":"Kamera parametreleri ve referans uzunluk yok; tek ölçek ipucu duvar ekranındaki '5,5 METRE' ve tutarsız karakter ölçeği.","how_to_resolve":"CAMERA DNA'dan FOV elde edip küre 5.5 m varsayımıyla tek-görüntü metrolojisi (zemin derz ızgarası kaçış noktası)."},
 {"parameter":"Nesnelerin 3D konumları (x,y,z)","reason":"Sadece ekran-uzayı bbox gözle okundu; derinlik haritası yok.","how_to_resolve":"Monoküler derinlik tahmini (ör. MiDaS/DepthAnything) veya zemin-düzlemi homografisi; araç mevcut değil (O-6)."},
 {"parameter":"Bbox'ların piksel kesinliği","reason":"Nesne algılama aracı yok; değerler 360x640 keyframe üzerinde gözle ±0.03 okunmuş.","how_to_resolve":"tools/ altına segmentasyon/bbox aracı eklemek veya renk maskesiyle prop bazlı ölçüm."},
 {"parameter":"Küre halat sayısı (tam)","reason":"Halatlar birbirini örtüyor; her açıdan 6-8 arası görünüyor.","how_to_resolve":"Kamera orbit içeren karelerde sayım."},
 {"parameter":"Varyant A ve B'nin aynı 3D sahnenin farklı durumu mu yoksa ayrı sahneler mi olduğu","reason":"Küre geometrisi benzer ama zemin/duvar/ışık tamamen farklı; üretim dosyası yok.","how_to_resolve":"Küre plaka sayısı ve braket geometrisi karşılaştırması (kare çakıştırma)."},
 {"parameter":"SAPMA sayacının ara değerleri ve eğrisi","reason":"frames/all her 3 karede bir; 34→100 arası tam seri yok.","how_to_resolve":"f710-760 arası her kareyi çıkarıp OCR ile değer-zaman eğrisi (TIMING/MOTION ile)."},
 {"parameter":"SHOT-001 mekân kimliği","reason":"Varyant A ile ortak öğeler var ama kafes görünmüyor.","how_to_resolve":"SHOT-001'in tüm karelerinde arka plan öğelerini varyant A kareleriyle karşılaştırmak."},
 {"parameter":"Kapılar","reason":"Hiçbir karede kapı görünmüyor.","how_to_resolve":"Çözülemez; reconstruction'da gerekmez."},
 {"parameter":"Gerçek karakter-küre ölçek oranı (dünya uzayı)","reason":"Ekran-uzayı oran perspektif içeriyor; kamera mesafesi bilinmiyor.","how_to_resolve":"CAMERA DNA FOV + zemin temas noktaları ile ters projeksiyon."}
]

comps=[]
def C(id,type,func,params,ev,conf,time=None,deps=None,cons=None,init=None,fin=None,trig=None):
    comps.append({"id":id,"type":type,"function":func,"initial_state":init,"final_state":fin,"parameters":params,
      "trigger":trig,"dependencies":deps or [],"constraints":cons or [],"time_range":time,"evidence":ev,"confidence":conf})
def shots_of(loc): return [s for s,l in shot_map.items() if l==loc]

# Locations
C("ENV-LOC-001","location","Küre mekânı varyant A: açık hava/şantiye kurulum alanı (2004 dönemi)",
  {"shots":P(shots_of("ENV-LOC-001")),"floor":P("gri beton, sarı 'DİKKAT ASKIDA YÜK' yazısı, turuncu hortum/kablo"),
   "walls":P("duvar yok; kırmızı çelik kafes direkleri + çatı makasları"),"background":P("gökyüzü + bulut; SHOT-003'te yüksek açıdan şehir dokusu"),
   "center_object":P("ENV-PROP-001 mavi dairesel çukurda, sarı korkuluk halkası"),"windows_doors":P("yok")},
  [fr(mid["SHOT-002"]),fr(mid["SHOT-003"]),fr(mid["SHOT-004"]),fr(mid["SHOT-005"])],"observed",tr("SHOT-001","SHOT-009"),
  cons=["SHOT-001 ataması inferred_low (ENV-INF-002)","SHOT-006 aradaki dış mekân"])
C("ENV-LOC-002","location","Küre mekânı varyant B: Taipei 101 bitmiş gözlem katı (2004 sonrası, ana mekân)",
  {"shots":P(shots_of("ENV-LOC-002")),"floor":P("koyu mavi karo + altın derz ızgarası, altın 'TAIPEI 101' yazısı (kadraj altı)"),
   "walls":P("koyu mavi, üstte '660 TON / 5,5 METRE' bilgi ekranları (≥2), mavi tavan halkası, gömme spot ışıklar"),
   "railing":P("cam paneller + ince metal korkuluk, küre etrafında halka"),"windows":P("arka duvarda cam yüzeyler (SHOT-022)"),
   "center_object":P("ENV-PROP-001")},
  [fr(mid["SHOT-014"]),fr(mid["SHOT-017"]),fr(mid["SHOT-022"]),fr(mid["SHOT-023"])],"observed",tr("SHOT-010","SHOT-023"),
  cons=["SHOT-011, 012, 016 araya giren dış mekânlar"])
C("ENV-LOC-003","location","Dış kurulum: Tayvan 2004 şehir/dağ panoraması, inşa hâlindeki kule",
  {"shots":P(["SHOT-006"]),"fg":P("yeşil ağaç kümesi, bbox≈[0,0.66,1,1]"),"mg":P("Taipei 101 inşaatta (tepe iskele+vinç), bbox≈[0.40,0.22,0.62,0.66]; 'TAYVAN 2004' tepe yazısı bbox≈[0.08,0.57,0.40,0.68]"),
   "bg":P("yeşil dağlar + mavi gökyüzü/bulutlar")},[fr(mid["SHOT-006"],BOXNOTE)],"observed",tr("SHOT-006"))
C("ENV-LOC-004","location","Dış: tayfun altında gece şehir",
  {"shots":P(["SHOT-011"]),"elements":P(["ışıklı gökdelenler","kule (merkez)","şimşek (sol)","çizgi yağmur","gri bulut/sis"]),
   "tower_bbox":P("≈[0.42,0.25,0.62,0.68]")},[fr(mid["SHOT-011"],BOXNOTE)],"observed",tr("SHOT-011"))
C("ENV-LOC-005","location","Dış: yağmurlu sokak (ağaç sökülmesi)",
  {"shots":P(["SHOT-012"]),"elements":P(["apartman cepheleri","Çince neon tabelalar","park araçlar","sokak ağaçları","yağmur"]),
   "event_prop":P("f705'te ağaç kök kümesiyle devriliyor")},[fr(AF+"f_000657.png"),fr(AF+"f_000705.png")],"observed",tr("SHOT-012"))
C("ENV-LOC-006","location","Dış: fırtına sonrası gündüz sokak, kule ayakta",
  {"shots":P(["SHOT-016"]),"bg":P("Taipei 101 ayakta bbox≈[0.58,0.05,0.75,0.55] + gökdelenler"),"mg":P("iki vatandaş karakter, kaldırım"),
   "fg_debris":P(["devrik posta kutuları (yeşil/kırmızı) bbox≈[0,0.5,0.35,0.75]","ters şemsiye bbox≈[0.75,0.68,1,0.82]","dağılmış yapraklar"])},
  [fr(mid["SHOT-016"],BOXNOTE)],"observed",tr("SHOT-016"))
C("ENV-LOC-007","location","Bilet gişesi seti (varyant B içinde, küre önünde)",
  {"shots":P(["SHOT-024","SHOT-025","SHOT-026"]),"booth":P("kırmızı çıtalı tezgâh; SHOT-026'da kadraj alt yarısı (y≈0.66-1.0)"),
   "reverse_bg":P("SHOT-025: büyük pencereler, gökyüzü + dağ silueti"),"parent":P("ENV-LOC-002","inferred_high")},
  [fr(mid["SHOT-024"]),fr(mid["SHOT-025"]),fr(mid["SHOT-026"])],"observed",tr("SHOT-024","SHOT-026"),deps=["ENV-LOC-002"])
C("ENV-SET-001","sub_set","Masa-üstü maket seti: sert/esnek kule karşılaştırması",
  {"shots":P(["SHOT-007","SHOT-008","SHOT-009"]),"table":P("ahşap sehpa ayaklı masa, kadraj alt %35'i (FG)"),
   "parent":P("ENV-LOC-001")},[fr(mid["SHOT-007"]),fr(mid["SHOT-009"])],"observed",tr("SHOT-007","SHOT-009"),deps=["ENV-LOC-001"])
C("ENV-SET-002","sub_set","Kaide maket + KULE/TOP panosu: karşı-salınım açıklaması",
  {"shots":P(["SHOT-019","SHOT-021"]),"parent":P("ENV-LOC-002")},[fr(mid["SHOT-019"]),fr(mid["SHOT-021"])],"observed",tr("SHOT-019","SHOT-021"),deps=["ENV-LOC-002"])

# shot map
C("ENV-MAP-001","shot_location_map","Her shot'ı bir mekâna atar",
  {s:P({"location":shot_map[s],**({"sub_set":sub_set[s]} if s in sub_set else {})},"inferred_low" if s=="SHOT-001" else "observed") for s in sorted(shot_map)},
  [fr(mid[s]) for s in sorted(shot_map)],"observed",tr("SHOT-001","SHOT-026"),
  deps=["ENV-LOC-%03d"%i for i in range(1,8)],
  cons=["Sayım: LOC-001=8 (SHOT-001 dahil), LOC-002=11, LOC-007=3, dış mekân=4 (LOC-003..006); SHOT-024 LOC-007'ye atandı"])

# props
def PR(n,name,func,params,ev,time,narr=None,deps=None,conf="observed",init=None,fin=None):
    if narr: params["narrative_link"]=P(narr,"inferred_high")
    C("ENV-PROP-%03d"%n,"prop",name+" — "+func,params,ev,conf,time,deps=deps,init=init,fin=fin)
PR(1,"Altın küre (ayarlı kütle sönümleyici)","ana kahraman nesne / ölçek referansı",
  {"label":P("'660 TON' koyu harf, küre önü; SHOT-001'de alt yüz"),"geometry":P("yatay altın plaka katmanları, küre/kubbe; SHOT-002-003'te disk yığını"),
   "screen_coverage":P([0.167,0.393],"measured","frame_area_fraction"),"world_diameter_label":P(5.5,"observed","m (duvar ekranı)")},
  [fr(mid["SHOT-004"]),fr(mid["SHOT-020"]),{"source":"tool","ref":"scratchpad HSV maske"}],tr("SHOT-001","SHOT-026"),
  "0.0s 'Tepende 660 ton sallanıyor' / 3.38s 'dev bir top'")
PR(2,"Askı halatları + braketler","kürenin asılı olduğunu gösterir",{"count_visible":P("6-8","observed"),"color":P("sarı örgü halat, sarı braket")},
  [fr(mid["SHOT-005"]),fr(mid["SHOT-017"])],tr("SHOT-002","SHOT-026"),"3.38s 'tepesine dev bir top asıyor'",deps=["ENV-PROP-001"])
PR(3,"Amortisör pistonları","küre altı hidrolik sönümleyiciler",{"look":P("beyaz gövde, siyah başlık, kırmızı bant")},
  [fr(mid["SHOT-001"]),fr(mid["SHOT-005"])],tr("SHOT-001","SHOT-026"),deps=["ENV-PROP-001"])
PR(4,"Vinç kancası + disk plakalar","kürenin montajı",{"bbox_hook":P("SHOT-002 ≈[0.60,0.05,0.70,0.15]")},
  [fr(mid["SHOT-002"],BOXNOTE),fr(AF+"f_000156.png"),fr(AF+"f_000201.png")],tr("SHOT-002","SHOT-003"),"3.38-7.0s 'tepesine dev bir top asıyor'",
  init="ayrık diskler havada",fin="kubbe tamam")
PR(5,"Rulo kâğıt/plan","patron öfke jesti",{"bbox":P("SHOT-004 ≈[0.0,0.27,0.28,0.42]")},[fr(mid["SHOT-004"],BOXNOTE)],tr("SHOT-004"),"8.28s 'Binayı başımıza mı yıkacaksın?'")
PR(6,"Zemin uyarı yazısı 'DİKKAT ASKIDA YÜK'","varyant A zemin etiketi / tehlike vurgusu",{"bbox":P("SHOT-004 ≈[0.05,0.82,1,1]")},[fr(mid["SHOT-004"],BOXNOTE),fr(mid["SHOT-003"])],tr("SHOT-003","SHOT-009"))
PR(7,"Kule maketleri (gri sert / yeşil esnek) + plan kâğıdı","sert vs esnek tasarım karşılaştırması",
  {"grey_bbox":P("SHOT-007 ≈[0.14,0.47,0.28,0.75]"),"green_bbox":P("SHOT-007 ≈[0.68,0.47,0.80,0.75]"),"blueprint":P("mavi, '660 TON' yazılı")},
  [fr(mid["SHOT-007"],BOXNOTE),fr(mid["SHOT-008"])],tr("SHOT-007","SHOT-009"),"12.94s 'Kuleyi sert yapsan deprem kırar' / 14.64s 'Esnek yapsan...sallanır'",deps=["ENV-SET-001"])
PR(8,"Masa vantilatörü","rüzgâr kaynağı; esnek maketi eğer",{"bbox":P("SHOT-009 ≈[0.72,0.55,0.90,0.75]")},[fr(mid["SHOT-009"],BOXNOTE)],tr("SHOT-009"),"14.64s 'rüzgarda gemi gibi sallanır'",deps=["ENV-SET-001","ENV-PROP-007"])
PR(9,"Yıl tabelaları 2004/2007/2010/2013/2015","zaman geçişi göstergesi",
  {"values":P([2004,2007,2010,2013,2015]),"colors":P(["kırmızı","mor","yeşil","kırmızı-turuncu","mavi"]),"y_band":P("≈0.12-0.25 H (ekran üst bandı), altın direk zemine","observed"),
   "motion":P("sağdan sola ekran akışı (kamera truck veya nesne kayması — CAMERA DNA'ya bağlı)","inferred_low")},
  [fr(AF+"f_000510.png"),fr(AF+"f_000561.png"),fr(AF+"f_000600.png")],tr("SHOT-010"),"17.02s 'Patron 11 yıl boyunca topun yanından parmak ucunda geçiyor' (2015-2004=11)")
PR(10,"SAPMA dijital ekranı","salınım genliği göstergesi",
  {"readings":P({"711":34,"723":42,"741":81,"743":85,"759":100,"774":100},"observed","cm (frame:değer)"),"color_change":P("sarı → kırmızı @100"),
   "bbox":P("SHOT-013 ≈[0.37,0.25,0.85,0.39] + direk zemine")},
  [fr(AF+"f_000711.png"),fr(AF+"f_000741.png"),fr(AF+"f_000759.png"),fr(mid["SHOT-013"],BOXNOTE)],tr("SHOT-013"),"23.92s 'Yukarıda top tam 1 metre savruluyor' (100 CM)",
  init="34 CM sarı",fin="100 CM kırmızı")
PR(11,"Kement halat","patronun 'bağlama' girişimi",{"bbox":P("SHOT-014 ≈[0.20,0.20,0.65,0.80]")},[fr(mid["SHOT-014"],BOXNOTE),fr(mid["SHOT-015"])],tr("SHOT-014","SHOT-015"),"26.96s 'Bağlayın şunu!'")
PR(12,"Denge tahtası","insan bedeniyle karşı-ağırlık analojisi",{"bbox":P("SHOT-017 ≈[0.08,0.74,0.55,0.84]"),"geometry":P("ahşap tahta + silindir merdane")},
  [fr(mid["SHOT-017"],BOXNOTE),fr(mid["SHOT-018"])],tr("SHOT-017","SHOT-018"),"32.3s 'denge tahtasına çıkarıp hafifçe itiyor' / 35.12s 'öbür yana yatıyor'")
PR(13,"KULE/TOP oklu pano + kaide maket","kule ve topun ters yönlü hareketi",
  {"board_bbox":P("SHOT-019 ≈[0.62,0.31,0.95,0.70]"),"pedestal_bbox":P("SHOT-019 ≈[0.62,0.62,0.80,0.92]"),"arrows":P({"KULE":"→ beyaz","TOP":"← sarı"})},
  [fr(mid["SHOT-019"],BOXNOTE),fr(mid["SHOT-021"])],tr("SHOT-019","SHOT-021"),"37.02s 'Top da bunu yapıyor' / 37.98s 'Kule sağa, o sola'",deps=["ENV-SET-002"])
PR(14,"Kese kâğıtları (turistler)","deniz tutması",{"note":P("SHOT-022 dört turistte kahverengi kese")},[fr(mid["SHOT-022"])],tr("SHOT-022"),"42.26s 'Ama hepimizi deniz tutardı'")
PR(15,"FATURA '1 ADET TOP $4.000.000'","maliyet bilgisi",{"bbox":P("SHOT-023 ≈[0.70,0.47,0.92,0.65]")},[fr(mid["SHOT-023"],BOXNOTE)],tr("SHOT-023"),"43.8s '4 milyon doları midemiz bulanmasın diye mi verdim?'")
PR(16,"Bilet gişesi öğeleri","günümüz turizm bilgisi + kapanış cevabı",
  {"items":P(["ampullü 'BİLET' tabelası","'MERAK ETMEYİN TOP DÜŞMEZ' levhası","'101' monitör","zil","bilet destesi","bozuk para tabağı","rulo makara","el bileti 'BİLET TAIPEI 101'"]),
   "sign_bbox_026":P("BİLET ≈[0,0.17,0.32,0.32]; TOP DÜŞMEZ ≈[0.20,0.82,0.62,0.97] (SHOT-026)")},
  [fr(mid["SHOT-024"]),fr(mid["SHOT-026"],BOXNOTE),fr(AF+"f_001581.png")],tr("SHOT-024","SHOT-026"),
  "46.4s 'Taipei 101'e bilet alıyor' / 50.56s 'Ya düşerse?' (levha cevabı: TOP DÜŞMEZ) / 51.42s 'Patron bileti uzatıyor'",deps=["ENV-LOC-007"])
PR(17,"Duvar bilgi ekranları '660 TON / 5,5 METRE'","kalıcı bilgi tekrarı (çap 5.5 m)",{"count_visible":P(">=2")},[fr(mid["SHOT-022"]),fr(mid["SHOT-024"])],tr("SHOT-010","SHOT-026"),
  "Transkriptte '5,5 metre' yok; yalnız görsel bilgi",deps=["ENV-LOC-002"])
PR(18,"Zemin yazısı 'TAIPEI 101'","yer kimliği; FG ankraj",{"y_band":P("≈0.85-1.0 H")},[fr(mid["SHOT-014"]),fr(mid["SHOT-017"])],tr("SHOT-013","SHOT-024"),"46.4s 'Taipei 101'",deps=["ENV-LOC-002"])
PR(19,"'TAYVAN 2004' tepe yazısı","yer/zaman başlığı",{"bbox":P("≈[0.08,0.57,0.40,0.68]")},[fr(mid["SHOT-006"],BOXNOTE)],tr("SHOT-006"),"11.54s 'Yıl 2004.' / 12.52s 'Taiwan.' (ekranda 'TAYVAN')",deps=["ENV-LOC-003"])
PR(20,"Devrilen ağaç (kök kümesiyle)","tayfun şiddeti",{"frame":P(705)},[fr(AF+"f_000705.png")],tr("SHOT-012"),"21.98s 'Aşağıda ağaçlar kökünden sökülüyor'",deps=["ENV-LOC-005"])
PR(21,"Fırtına enkazı (posta kutuları, şemsiye, yapraklar) + ayakta kule","fırtınanın bittiğini ve kulenin sağlam olduğunu gösterir",{},[fr(mid["SHOT-016"])],tr("SHOT-016"),"30.18s 'Fırtına diniyor' / 31.12s 'Kule yerli yerinde'",deps=["ENV-LOC-006"])

# layers
C("ENV-LAYER-001","depth_layers","Varyant B (iç mekân) katman şablonu",
  {"foreground":P("zemin yazısı TAIPEI 101 (y≈0.85-1.0) / gişe tezgâhı / kaide"),"midground":P("karakterler (y≈0.30-0.90) + bilgi prop'ları"),
   "background_mid":P("ENV-PROP-001 küre, kadrajın %17-39'u, karakterlerin arkasında","measured"),"background":P("halatlar, duvar ekranları, tavan halkası, cam korkuluk")},
  [fr(mid["SHOT-014"]),fr(mid["SHOT-017"]),fr(mid["SHOT-023"])],"inferred_high",tr("SHOT-010","SHOT-026"),deps=["ENV-LOC-002","ENV-PROP-001"],
  cons=["Kanıt: örtüşme (karakter küreyi örtüyor); paralaks ölçümü yapılmadı"])
C("ENV-LAYER-002","depth_layers","Varyant A katman şablonu",
  {"foreground":P("ahşap masa + maketler (SHOT-007..009) / zemin yazısı DİKKAT"),"midground":P("karakterler"),
   "background_mid":P("küre + sarı korkuluk"),"background":P("kırmızı kafes, gökyüzü, şehir")},
  [fr(mid["SHOT-004"]),fr(mid["SHOT-007"]),fr(mid["SHOT-009"])],"inferred_high",tr("SHOT-001","SHOT-009"),deps=["ENV-LOC-001"])
C("ENV-LAYER-003","depth_layers","Dış mekân katmanları",
  {"SHOT-006":P("FG ağaç kümesi / MG kule + yazı / BG dağ-gök"),"SHOT-011":P("FG sağ-sol gökdelenler / MG kule / BG bulut, şimşek; yağmur tam-kare overlay"),
   "SHOT-012":P("FG yağmur + devrilen ağaç / MG sokak, araçlar / BG cepheler"),"SHOT-016":P("FG yapraklar, şemsiye / MG karakterler, posta kutuları / BG kule, gökdelenler")},
  [fr(mid["SHOT-006"]),fr(mid["SHOT-011"]),fr(mid["SHOT-012"]),fr(mid["SHOT-016"])],"observed",None,deps=["ENV-LOC-003","ENV-LOC-004","ENV-LOC-005","ENV-LOC-006"])

# scale
C("ENV-SCALE-001","scale_relation","Karakter-küre ekran ölçek oranı",
  {"char_height_over_sphere_width_screen":P([0.75,0.9],"inferred_low","ratio",[0.75,0.9]),
   "char_height_frac_of_frame":P(0.42,"observed","H",[0.40,0.45]),
   "sphere_world_diameter_label":P(5.5,"observed","m"),
   "implied_char_height_if_realistic":P("~1.7 m → oran ~0.3; gözlenen oran ~0.8 → stilize ölçek","inferred_low")},
  [fr(mid["SHOT-017"],BOXNOTE),fr(mid["SHOT-004"],BOXNOTE),fr(mid["SHOT-022"],"5,5 METRE")],"inferred_low",None,deps=["ENV-PROP-001","ENV-PROP-017"],
  cons=["Perspektif ayrıştırılmadı; CAMERA DNA FOV gerekli"])
C("ENV-COLL-001","collision_boundary","Küre çevresi korkuluk halkası: karakter yürüme alanını küreden ayırır",
  {"type":P("dairesel korkuluk (A: sarı metal; B: cam+metal)"),"character_contact":P("hiçbir karede küreye temas yok","inferred_low")},
  [fr(mid["SHOT-005"]),fr(mid["SHOT-015"]),fr(mid["SHOT-017"])],"inferred_low",None,deps=["ENV-LOC-001","ENV-LOC-002"])
C("ENV-REL-001","character_environment","Karakterler zemin düzleminde, kürenin önünde; bilgi prop'u karakterin yanında (sağ/sol) ve aynı derinlikte",
  {"placement_rule":P("karakter MG merkez/sol, prop MG sağ (SHOT-013,019,021,023)","inferred_high"),"contact":P("prop'lar direk/kaide/masa ile zemine basar")},
  [fr(mid["SHOT-013"]),fr(mid["SHOT-019"]),fr(mid["SHOT-023"])],"inferred_high",None,deps=["ENV-LAYER-001"])

prop_map=[{"prop":c["id"],"narrative":c["parameters"]["narrative_link"]["value"]} for c in comps if c["id"].startswith("ENV-PROP") and "narrative_link" in c["parameters"]]
d={"agent":"ENVIRONMENT","version":1,"status":"in_progress","source_video":"input/reference.mp4",
 "summary":{"locations":7,"sub_sets":2,"props":21,"component_count":len(comps),
   "shot_counts":{"LOC-001 küre varyant A":8,"LOC-002 küre varyant B":11,"LOC-007 gişe":3,"dış (LOC-003..006)":4},
   "key_finding":"Küre mekânı iki varyant (A şantiye 2004 / B bitmiş gözlem katı); SAPMA sayacı 100 CM'ye ulaşıyor → OBS-009 tutarsızlığı geçersiz.",
   "prop_to_narrative":prop_map,
   "keyframe_resolution_note":"Keyframe'ler 360x640; bbox'lar normalize"},
 "scope":["Mekân geometrisi","Zemin","Duvarlar","Kapılar","Pencereler","Nesne konumları","Ölçek ilişkileri","Derinlik katmanları","Ön plan","Orta plan","Arka plan","Çarpışma sınırları","Karakter-ortam ilişkileri"],
 "observations":obs,"inferences":inf,"unknowns":unk,"components":comps}
json.dump(d,open("dna/environment_dna.json","w"),ensure_ascii=False,indent=2)
print(len(comps),len(obs),len(inf),len(unk))
