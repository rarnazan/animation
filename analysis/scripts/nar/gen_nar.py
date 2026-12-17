import json
ROOT="/home/user/tersinem-hendislik"
D=55.5; FPS=30
def pct(s): return round(100*s/D,2)
t=json.load(open(f"{ROOT}/analysis/transcript.json"))
segs=t["segments"]
def words_in(a,b): return sum(len(s["text"].split()) for s in segs if s["start_s"]>=a-0.01 and s["start_s"]<b-0.01)
dialogue_idx=[3,5,15,17,24,25,26,27,30,32]  # 0-based segment indices quoted as character lines
dlg_words=sum(len(segs[i]["text"].split()) for i in dialogue_idx)
TR="analysis/transcript.json"
def ev(src,ref,note=None):
    e={"source":src,"ref":ref}
    if note: e["note"]=note
    return e
def fr(n,note=None): return ev("frame",f"analysis/frames/all/f_{n:06d}.png",note)

# beat: id, beat, function, start, end, technique, topic_bound, mechanism, template, evidence, deps, conf, extra params
B=[
("HOOK","Açılış kancası: tehlike + soru","Konuyu ilk kareden tehdit olarak çerçeveleyip izleyiciye cevapsız bir evet/hayır sorusu bırakmak",0.0,3.1,
 "ikinci tekil şahıs ('Tepende') + büyük sayı (660 ton) + kısa felaket sorusu; korkan vekil karakter devasa nesnenin altında; cevap vermeden cümle sonunda hard cut",
 "Patron 660 TON yazılı altın kürenin altında kolları başında; 'Tepende 660 ton sallanıyor. Ya düşerse?'",
 "Tehlike nesnesi + ölçek sayısı + izleyiciyi tehlikenin içine koyan hitap + 'Ya ... olursa?' sorusu; soru 3 sn içinde biter, cevap ertelenir",
 "Senin [yakınında/üstünde] [ölçek sayısı] [tehlikeli nesne] var. Ya [en kötü sonuç] olursa?",
 [ev("tool",TR,"0.0-3.1 sn; 'Ya' 2.56 sn"),fr(75,"dehşet yüzü, altyazı 'Ya'"),ev("shot","analysis/shots.json#SHOT-001","tek sahne 0-3.1 sn")],["EVT-EVENT-001"],"observed",
 {"question_onset_s":(2.56,"s","measured"),"hook_word_count":(words_in(0,3.2),"count","measured")}),
("AUTH","Otorite tanıtımı","Bilgi taşıyıcı karakteri tek bir cüretkâr eylemle tanıtmak; tehlike kaynağını o karakterin bilinçli seçimi yapmak",3.1,7.0,
 "'Bu [rol]...' sunum kalıbı + üstünlük sıfatı (dünyanın en yüksek) + eylem; görsel: nesne parça parça kuruluyor",
 "Mühendis Taipei 101 tepesine dev topu asıyor; vinç disk plakaları üst üste indiriyor",
 "Uzman karakteri problem yaratıcı gibi görünen alışılmadık bir eylemle tanıt; eylemin gerekçesini sakla",
 "Bu [uzman], [en uç yer]e [akıl dışı görünen şey]i yapıyor.",
 [ev("tool",TR,"3.38-7.0 sn"),fr(150,"ayrık diskler"),fr(207,"tam küre")],["EVT-EVENT-002"],"observed",{}),
("SKEP","Şüpheci itirazı (izleyici vekili)","İzleyicinin içinden geçen itirazı abartılı biçimde bir karaktere söyletmek",7.0,9.5,
 "anlatıcı duygu etiketi ('deliye dönüyor') + karakter replikasının doğrudan alıntısı (hiperbolik soru); öfke pozu",
 "Patron rulo kâğıt sallayarak 'Binayı başımıza mı yıkacaksın?'",
 "Şüpheci karakter, izleyicinin naif korkusunu abartılı bir soru olarak sesli söyler (mizah atımı #1)",
 "[Şüpheci] çıldırıyor: '[Felaket abartısı] mı yapacaksın?'",
 [ev("tool",TR,"7.2-9.44 sn"),fr(243,"rulo başın üstünde, bağırma")],["EVT-EVENT-003","EVT-STATE-002"],"observed",{}),
("TRUST1","Güven vaadi (ekim / plant #1)","Otoritenin sakinliğini sabitlemek ve kapanışta geri çağrılacak imza repliği ekmek",9.5,11.2,
 "duygu kontrastı (öfke → 'Mühendis sakin.') + 2 kelimelik imza replik 'Güvenin bana.'; açık avuç jesti",
 "Mühendis kaskına dokunup 'Güvenin bana' diyor",
 "Kısa, tekrarlanabilir bir imza cümlesi otoriteye ait olarak ekilir; kanıt verilmez (güven borcu)",
 "[Uzman] sakin: '[2-3 kelimelik güven cümlesi].'",
 [ev("tool",TR,"10.58-11.2 sn"),fr(315,"açık avuç güven jesti")],["EVT-EVENT-004"],"observed",{}),
("CTX","Zaman/yer çerçevesi","Hikâyeyi gerçek bir tarihe ve yere sabitleyip geri dönüş başlatmak",11.2,12.7,
 "2 kelimelik başlık cümleleri ('Yıl 2004. Taiwan.') + sahne içi 3D yazı (TAYVAN 2004) dış kurulum çekimi",
 "Tayvan 2004 panoraması",
 "Kanca sahnesinden sonra kısa zaman/yer etiketiyle geçmişe atla",
 "Yıl [YYYY]. [Yer].",
 [ev("tool",TR,"11.54-12.74 sn"),ev("shot","analysis/shots.json#SHOT-006")],["EVT-EVENT-005"],"observed",{}),
("DILEMMA","Problem tanımı: iki yanlış seçenek (ekim / plant #2)","Mühendislik problemini 'A yaparsan X, B yaparsan Y' ikilemine indirgemek; B'nin yan etkisini ileride ters köşe için ekmek",12.7,16.8,
 "paralel koşul cümleleri ('sert yapsan... / esnek yapsan...'); masa üstü maket görsel açıklaması (sert maket kırılır, esnek maket sallanır); 'gemi' kelimesinde patron yeşerir",
 "Sert kule depremde kırılır, esnek kule rüzgârda gemi gibi sallanır",
 "Problemi iki uç çözümün başarısızlığıyla anlat; ikinci başarısızlığın bedeni-duyusal yan etkisini (mide bulantısı) karakterin yüzünde göster ki sonda geri dönsün (mizah atımı #2)",
 "[Seçenek A] yaparsan [felaket A]; [Seçenek B] yaparsan [rahatsızlık B].",
 [ev("tool",TR,"12.94-16.72 sn"),fr(474,"'gemi' kelimesinde yeşil yüz, esnek maket")],["EVT-EVENT-006","EVT-EVENT-007","EVT-SYNC-005"],"observed",{}),
("DREAD","Süreğen korku + zaman sıkıştırma","Yılları tek gag sahnesine sıkıştırıp şüphecinin korkusunu süreğen kılmak",16.8,20.17,
 "süre sayısı ('11 yıl') + tekrar eden komik davranış (parmak ucunda yürüme) + akan yıl tabelaları ve saçın ağarması",
 "Patron 2004-2015 boyunca topun yanından parmak ucunda geçiyor, saçı ağarıyor",
 "Zaman atlamasını karakterin tekrar eden komik korku davranışı ve görsel yaşlanmayla ver (mizah atımı #3)",
 "[Şüpheci] [N] yıl boyunca [nesne]nin yanından [komik korku davranışı] ile geçiyor.",
 [ev("tool",TR,"17.02-20.16 sn"),fr(530,"siyah saç"),fr(560,"gri saç")],["EVT-EVENT-008","EVT-STATE-004"],"observed",{}),
("CRISIS","Kriz tırmanışı","Korkuyu sınayan dış olayı getirmek ve ölçeği aşağı/yukarı kontrastıyla büyütmek",20.17,25.9,
 "'Derken' geçiş kelimesi + aşağıda/yukarıda paralel cümle + sayan gösterge (SAPMA 34→100 CM, sarıdan kırmızıya); ışık doygunluğu en düşük",
 "Tayfun; ağaçlar kökünden sökülüyor; top 1 metre savruluyor",
 "Kriz, önce çevrede (referans ölçek) sonra ana nesnede gösterilir; sayısal gösterge cümleyle eşzamanlı tepe yapar",
 "Derken [kriz] geliyor. Aşağıda [çevresel hasar]. Yukarıda [ana nesne] [ölçülü uç değer].",
 [ev("tool",TR,"20.48-25.88 sn"),ev("frame","input/reference.mp4#frame=754","SAPMA 100 CM 'savruluyor' ile"),ev("tool","dna/lighting_dna.json","SHOT-011/012 doygunluk 0.144/0.152 (en düşük)")],["EVT-EVENT-009","EVT-EVENT-010","EVT-EVENT-011","EVT-SYNC-006"],"observed",{}),
("WRONGACT","Yanlış müdahale ve engelleme (gerilim tepesi)","Şüphecinin sezgisel ama yanlış çözümünü otoritenin fiziksel olarak engellemesi",25.9,29.97,
 "iki karşıt ünlem replik ('Bağlayın şunu!' / 'Sakın dokunmayın!'), anlatıcı köprü cümleleri; aralarında 0.0 sn boşluk (videodaki tek sıfır boşluk); kement patronun kendine dolanır",
 "Patron topu bağlatmak istiyor, mühendis önüne atlıyor",
 "Sezgi ile uzmanlık çatışmasını iki emir cümlesiyle sahnele; sezgisel çözümün saçmalığını görsel gag ile göster (mizah atımı #4)",
 "[Şüpheci]: '[Sezgisel çözüm emri]!' [Uzman] araya girer: '[Yasak emri]!'",
 [ev("tool",TR,"26.96-29.8 sn; 28.82 sn boşluk 0.0"),fr(897,"kement patronun gövdesine dolanmış"),ev("tool","dna/timing_dna.json","sentence_gap min 0.0")],["EVT-EVENT-012","EVT-EVENT-013"],"observed",{}),
("PROOF","Kanıt önce, açıklama sonra","Kriz sonucunu açıklamadan önce göstermek; merakı 'neden?'e dönüştürmek",29.97,32.07,
 "iki kısa durum cümlesi ('Fırtına diniyor. Kule yerli yerinde.') + sakin dış çekim",
 "Fırtına diner, kule ayakta",
 "Sonuç (başarı) kanıtla verilir ama mekanizma hâlâ saklıdır; merak sorusu 'ne olacak?'tan 'nasıl?'a kayar",
 "[Kriz] bitiyor. [Sistem] sağlam.",
 [ev("tool",TR,"30.18-32.02 sn"),fr(909,"kule dik")],["EVT-EVENT-014"],"observed",{}),
("ANALOGY","Bedensel analoji (açıklama gömme 1)","Soyut fiziği şüphecinin kendi bedeninde yaşatmak",32.07,36.8,
 "uzman şüpheciyi gündelik bir düzeneğe (denge tahtası) koyup iter; şüpheci refleksle ters yöne yatar; terim kullanılmaz",
 "Mühendis patronu denge tahtasında itiyor, patron öbür yana yatıyor",
 "Açıklama ders olarak değil, izleyici vekilinin başına gelen fiziksel olay olarak verilir; vekil şaşırır (mizah atımı #5) ve sezgisel olarak doğru tepkiyi verir",
 "[Uzman], [şüpheci]yi [gündelik düzenek]e koyup [kuvvet] uyguluyor; [şüpheci] refleksle [telafi hareketi] yapıyor.",
 [ev("tool",TR,"32.3-36.84 sn"),ev("frame","input/reference.mp4#frame=1041","itmede şok yüzü"),ev("frame","input/reference.mp4#frame=1077","ters yöne yatma")],["EVT-EVENT-015","EVT-SYNC-008"],"observed",{}),
("TRANSFER","Analojiden mekanizmaya köprü (açıklama gömme 2)","Bedensel deneyimi tek cümleyle nesneye aktarmak",36.8,39.0,
 "'Top da bunu yapıyor.' köprü cümlesi + 4 kelimelik karşıtlık formülü ('Kule sağa, o sola.') + kesitli maket görseli",
 "Ayarlı kütle sönümleyici kule salınımının tersine hareket eder",
 "Analoji → 'X de bunu yapıyor' → iki parçalı yön karşıtlığı; teknik terim hiç söylenmez",
 "[Nesne] de bunu yapıyor: [sistem] [yön A], o [yön B].",
 [ev("tool",TR,"37.02-38.96 sn"),ev("frame","input/reference.mp4#frame=1143","maket sağa eğik, top sola")],["EVT-EVENT-016","EVT-SYNC-009"],"observed",{}),
("BAIT","Tahmin tuzağı","İzleyicinin varacağı doğal sonucu vekil karaktere söyletip onaylanacakmış gibi sunmak",39.0,40.67,
 "şüpheci rahatlamış gülümsemeyle yanlış genellemeyi söyler; altyazı soru işaretli ('yıkılacaktık?')",
 "Patron: 'Yani o olmasa yıkılacaktık.'",
 "Açıklama sonrası izleyicinin kafasındaki sonuç vekil tarafından seslendirilir; böylece ters köşe izleyicinin kendi tahminini de düzeltir",
 "Yani [nesne] olmasa [en kötü sonuç] olacaktı?",
 [ev("tool",TR,"39.24-40.66 sn"),fr(1215,"altyazı 'yıkılacaktık?', gülümseme")],["EVT-EVENT-017"],"observed",{}),
("TWIST","Ters köşe: amaç güvenlik değil konfor (ekimin hasadı)","Tahmini reddedip gerçek amacı açığa çıkarmak; DILEMMA'daki 'gemi gibi sallanır' ekimini hasat etmek",40.67,43.5,
 "'Yok,' ile başlayan ret + 'Ama' ile gelen beklenmedik küçük gerçek; görsel: yeşil yüzlü, kese kâğıtlı turistler",
 "Kule yine dururdu ama herkesi deniz tutardı",
 "Büyük beklentiyi (hayat kurtarma) reddet, gerçek amacı sıradan/bedensel bir rahatsızlıkla değiştir; aynı görsel kodla (yeşil yüz) ekime bağla (mizah atımı #6)",
 "Yok, [sistem] yine [dayanırdı]. Ama [herkes] [sıradan rahatsızlık] olurdu.",
 [ev("tool",TR,"40.88-43.46 sn; 'Yok,' 40.88"),fr(1290,"yeşil yüzlü turistler, kese kâğıtları")],["EVT-EVENT-017","EVT-EVENT-018","NAR-BEAT-006"],"observed",
 {"plant_to_payoff_gap_s":(round(42.26-15.74,2),"s","measured")}),
("DEFLATE","Komik söndürme: maliyet şakası","Ters köşenin absürtlüğünü şüphecinin para tepkisiyle mizaha çevirmek",43.5,46.1,
 "şüpheci retorik soru ('4 milyon doları midemiz bulanmasın diye mi verdim?') + sahne içi fatura objesi",
 "Patron $4.000.000 faturasıyla bıkkın",
 "Gerçek amaç ile maliyet arasındaki orantısızlık şüphecinin ağzından retorik soruyla vurgulanır (mizah atımı #7) ve bir sayısal bilgi daha taşır",
 "[Büyük maliyet]i [önemsiz görünen amaç] için mi verdim?",
 [ev("tool",TR,"43.8-46.06 sn"),fr(1350,"FATURA $4.000.000, altyazı 'bulanmasın'")],["EVT-EVENT-019"],"observed",{}),
("VALUE","Değer dönüşümü: tehlike → cazibe","Zamanı bugüne atlatıp tehdit nesnesinin artık değer kaynağı olduğunu göstermek; şüphecinin konumunu değiştirmek",46.1,49.6,
 "'Bugün' zaman sıçraması + sonuç cümlesi; turistler gişeye geliyor; patron gişe arkasında",
 "İnsanlar topu görmek için Taipei 101'e bilet alıyor",
 "Korkulan şey ödüle dönüşür; şüpheci artık o şeyden kazanç sağlayan taraftadır (rol değişimine hazırlık)",
 "Bugün insanlar o [korkulan nesne]yi görmek için [para/emek] harcıyor.",
 [ev("tool",TR,"46.4-49.64 sn"),ev("shot","analysis/shots.json#SHOT-024")],["EVT-EVENT-020"],"observed",{}),
("CALLBACK","Geri çağırma + rol değişimi","Açılış sorusunu yeni bir şüpheciye, imza güven repliğini eski şüpheciye vererek döngüyü kapatmak",49.6,53.42,
 "kanca sorusu birebir tekrar ('Ya düşerse?') yeni karakterden (turist); 'Güvenin bana' bu kez patrondan; ekranda 'MERAK ETMEYİN TOP DÜŞMEZ' levhası (sorunun görsel cevabı)",
 "Turist 'Ya düşerse?' diye soruyor, patron bileti uzatıp 'Güvenin bana' diyor",
 "Aynı soru + aynı cevap, karakter rolleri kaydırılmış olarak tekrarlanır: eski şüpheci artık otoritenin repliğini kullanır (karakter arkının tek cümlelik kanıtı)",
 "Biri soruyor: '[Açılış sorusu]?' Eski [şüpheci]: '[Uzmanın imza cümlesi].'",
 [ev("tool",TR,"50.56-51.24 'Ya düşerse?', 52.96-53.42 'Güvenin bana'"),fr(1491,"turist soru yüzü, altyazı 'Biri'"),fr(1539,"levha 'MERAK ETMEYİN TOP DÜŞMEZ', altyazı 'düşerse?'")],["EVT-EVENT-021","EVT-TRIG-008","NAR-BEAT-001","NAR-BEAT-004"],"observed",
 {"hook_to_callback_gap_s":(round(50.56-2.56,2),"s","measured"),"trust_line_gap_s":(round(52.96-10.58,2),"s","measured")}),
("SILENT","Sözsüz kapanış twist'i","Söz bittikten sonra görüntüyle replik ile duygu arasındaki çelişkiyi göstererek döngüyü ironik biçimde yeniden açmak",53.42,55.5,
 "anlatı susar (2.08 sn konuşmasız kuyruk); gülümseme ~0.6 sn tutulur, sonra gözler büyür, ter damlası, yukarı (küreye) bakan korku yüzü; kamera geri/yukarı çekilir",
 "Patron 'Güvenin bana' dedikten sonra topa korkuyla bakıyor",
 "Son söz cesaretli/güven verici olur; hemen ardından sözsüz bir yüz ifadesi karakterin içten değişmediğini söyler (mizah atımı #8, son vuruş). Merak boşluğu kapanmaz, ironik açık kalır",
 "[Karakter] '[güven cümlesi]' der; söz biter, [korkulan nesne]ye bakıp gizlice yine korkar.",
 [ev("tool","dna/timing_dna.json","tail_without_speech_s 2.08"),fr(1650,"ter damlası, yukarı bakan korku yüzü"),ev("frame","input/reference.mp4#frame=1617","gözler büyür")],["EVT-EVENT-021","EVT-TRIG-009","EVT-STATE-012"],"observed",
 {"smile_hold_after_speech_s":(round(1614/FPS-53.42,2),"s","observed"),"speech_end_to_fear_s":(round(1617/FPS-53.42,2),"s","observed")}),
]

comps=[];beats_summary=[]
for i,(key,beat,func,s,e,tech,tb,mech,tpl,evid,deps,conf,extra) in enumerate(B,1):
    bid=f"NAR-BEAT-{i:03d}"
    p={"start_pct":{"value":pct(s),"unit":"%","confidence":"measured"},
       "end_pct":{"value":pct(e),"unit":"%","confidence":"measured"},
       "duration_s":{"value":round(e-s,2),"unit":"s","confidence":"measured"},
       "share_pct":{"value":round(pct(e)-pct(s),2),"unit":"%","confidence":"measured"},
       "word_count":{"value":words_in(s,e),"unit":"count","confidence":"measured"},
       "technique":{"value":tech,"confidence":conf},
       "topic_bound":{"value":tb,"confidence":"observed"},
       "mechanism":{"value":mech,"confidence":"inferred_high"},
       "portable_template":{"value":tpl,"confidence":"inferred_high"}}
    for k,(v,u,c) in extra.items(): p[k]={"value":v,"unit":u,"confidence":c}
    comps.append({"id":bid,"type":"narrative_beat","function":func,
      "initial_state":None if i==1 else f"NAR-BEAT-{i-1:03d} sonu","final_state":beat,
      "parameters":p,"trigger":None if i==1 else f"NAR-BEAT-{i-1:03d}",
      "dependencies":deps,"constraints":["beat sınırları transkript cümle sınırı ve analysis/shots.json kesimleriyle hizalı (editing: 23/24 kesim cümle sonunda)"],
      "time_range":{"start_s":s,"end_s":e,"start_frame":int(round(s*FPS)),"end_frame":int(round(e*FPS))-1},
      "evidence":evid,"confidence":conf})
    beats_summary.append({"id":bid,"beat":beat,"function":func,"start_s":s,"end_s":e,"start_pct":pct(s),"end_pct":pct(e),
      "technique":tech,"topic_bound":tb,"mechanism":mech,"portable_template":tpl})

# --- yapısal bileşenler
def C(id_,type_,func,ini,fin,params,trig,deps,cons,tr,evid,conf):
    comps.append({"id":id_,"type":type_,"function":func,"initial_state":ini,"final_state":fin,"parameters":params,
      "trigger":trig,"dependencies":deps,"constraints":cons,"time_range":tr,"evidence":evid,"confidence":conf})
def P(v,c,u=None):
    d={"value":v,"confidence":c}
    if u: d["unit"]=u
    return d

C("NAR-GAP-001","curiosity_gap","Ana merak sorusu 'Ya düşerse?': açılır, kısmen kapanır, görsel+sözlü cevaplanır, sözsüz olarak ironik yeniden açılır",
  "soru açık (2.56 sn)","ironik açık uç (55.5 sn)",
  {"open_s":P(2.56,"measured","s"),"open_pct":P(pct(2.56),"measured","%"),
   "partial_close_1_s":P(31.12,"measured","s"),"partial_close_1":P("'Kule yerli yerinde' — top düşmedi, kule ayakta (sonuç verilir, mekanizma saklı)","observed"),
   "mechanism_reveal_s":P(32.3,"measured","s"),
   "explicit_close_visual_s":P(round(1539/FPS,2),"observed","s"),"explicit_close_visual":P("Gişe levhası 'MERAK ETMEYİN TOP DÜŞMEZ' (k1539, shot 026 başı k1535)","observed"),
   "explicit_close_verbal_s":P(52.96,"measured","s"),
   "ironic_reopen_s":P(round(1617/FPS,2),"observed","s"),
   "gap_held_s":P(round(52.96-2.56,2),"measured","s"),"gap_held_pct":P(round(100*(52.96-2.56)/D,2),"measured","%")},
  None,["NAR-BEAT-001","NAR-BEAT-010","NAR-BEAT-017","NAR-BEAT-018"],
  ["Kanca sorusu ilk 3.1 sn içinde sorulmalı","Cevap kanıtı (kule ayakta) mekanizmadan önce gelir"],
  {"start_s":2.56,"end_s":55.5},[ev("tool",TR),fr(1539),fr(1650)],"observed")

C("NAR-GAP-002","curiosity_gap","İkincil merak: 'Top neden orada?' (amaç sorusu) — 3.38'de açılır, 39.24'te yanlış cevaplanır, 40.88-43.46'da gerçek cevapla kapanır",
  "amaç bilinmiyor","amaç = konfor (deniz tutmasını önlemek)",
  {"open_s":P(3.38,"measured","s"),"false_answer_s":P(39.24,"measured","s"),"true_answer_s":P(42.26,"measured","s"),
   "held_s":P(round(42.26-3.38,2),"measured","s")},
  "NAR-BEAT-002",["NAR-BEAT-002","NAR-BEAT-013","NAR-BEAT-014"],[],{"start_s":3.38,"end_s":43.46},[ev("tool",TR)],"inferred_high")

C("NAR-CHAR-001","character_pair","Otorite/şüpheci çifti: mühendis = bilgi ve sakinlik (sabit), patron = izleyici vekili (korku, itiraz, yanlış sezgi, yanlış sonuç; 12 fazlı ark)",
  {"muhendis":"sakin otorite","patron":"korkan şüpheci"},{"muhendis":"sahneden çıkmış (son görülme ~42 sn)","patron":"otoritenin repliğini kullanan ama içten korkan sahip"},
  {"authority_role":P("bilgiyi taşır, eylemle (asma, araya girme, itme) açıklar; duygu durumu tüm sahnelerde sabit (EVT-STATE-013)","observed"),
   "proxy_role":P("izleyicinin sezgisel tepkilerini sırasıyla seslendirir: korku → öfke → bulantı → süreğen korku → panik → yanlış eylem → ikna → yanlış sonuç → bıkkınlık → sahiplenme → gizli korku","observed"),
   "proxy_state_changes":P(12,"measured","count"),
   "authority_lines":P(["Güvenin bana.","Sakın dokunmayın!","Yok, kule yine dururdu. Ama hepimizi deniz tutardı. (atıf: mühendis k1227 düzeltme jesti)"],"observed"),
   "proxy_lines":P(["Binayı başımıza mı yıkacaksın?","Bağlayın şunu!","Yani o olmasa yıkılacaktık.","4 milyon doları midemiz bulanmasın diye mi verdim?","Güvenin bana."],"observed")},
  None,["EVT-STATE-001","EVT-STATE-012","EVT-STATE-013"],["Otorite hiç duygu değiştirmez; tüm duygu genliği vekil karakterde"],
  {"start_s":0.0,"end_s":55.5},[ev("component","dna/event_dna.json#boss_arc"),fr(897,"üçlü kadraj: patron korku, mühendis kararlı")],"inferred_high")

C("NAR-EXPL-001","embedded_explanation","Bilimsel açıklamanın gömülme yöntemi: problem ikilemi → kriz kanıtı → bedensel analoji → köprü cümlesi → yön karşıtlığı formülü; teknik terim (ayarlı kütle sönümleyici) hiç söylenmiyor",
  "fizik bilinmiyor","izleyici sezgisel olarak karşı-ağırlık ilkesini kavradı",
  {"explanation_start_s":P(32.3,"measured","s"),"explanation_end_s":P(38.96,"measured","s"),
   "explanation_share_pct":P(round(100*(39.0-32.07)/D,2),"measured","%"),
   "explanation_words":P(words_in(32.07,39.0),"measured","count"),
   "jargon_terms_spoken":P(0,"measured","count"),
   "steps":P(["ikilem (12.94)","kanıt: kule ayakta (31.12)","bedensel analoji (32.3)","köprü 'Top da bunu yapıyor' (37.02)","formül 'Kule sağa, o sola' (37.98)"],"measured")},
  "NAR-BEAT-010",["NAR-BEAT-006","NAR-BEAT-010","NAR-BEAT-011","NAR-BEAT-012"],
  ["Açıklama kriz çözüldükten sonra gelir (kanıt önce)","Açıklamayı alan kişi şüpheci vekildir, izleyici değil"],
  {"start_s":12.7,"end_s":39.0},[ev("tool",TR)],"inferred_high")

humor=[(8.28,"hiperbolik itiraz 'Binayı başımıza mı yıkacaksın?'","verbal",[fr(243)]),
       (15.74,"'gemi' kelimesinde patron yüzü yeşile döner","visual",[fr(474)]),
       (17.02,"11 yıl parmak ucu yürüyüş + saç ağarması","visual",[fr(530),fr(560)]),
       (27.9,"kement patronun kendine dolanıyor, mühendis önüne atlıyor","visual",[fr(897)]),
       (34.6,"itmede şok yüzü","visual",[ev("frame","input/reference.mp4#frame=1041")]),
       (42.26,"'hepimizi deniz tutardı' + kese kâğıtlı yeşil turistler","verbal+visual",[fr(1290)]),
       (43.8,"'4 milyon doları midemiz bulanmasın diye mi verdim?' + fatura","verbal+visual",[fr(1350)]),
       (53.9,"'Güvenin bana' sonrası gizli korku yüzü","visual",[ev("frame","input/reference.mp4#frame=1617"),fr(1650)])]
hs=[h[0] for h in humor]; gaps=[round(b-a,2) for a,b in zip(hs,hs[1:])]
C("NAR-HUM-001","humor_beat_map","Mizah atımlarının yerleşimi ve aralıkları; mizah her zaman vekil karakterin bedenine/yüzüne bağlı",
  None,None,
  {"count":P(len(humor),"observed","count"),
   "beats":P([{"t_s":h[0],"pct":pct(h[0]),"gag":h[1],"channel":h[2]} for h in humor],"observed"),
   "intervals_s":P(gaps,"measured","s"),
   "mean_interval_s":P(round(sum(gaps)/len(gaps),2),"measured","s"),
   "max_interval_s":P(max(gaps),"measured","s"),
   "humor_free_zone":P("17.02-27.9 sn arası (kriz/tayfun bölümü) en uzun mizahsız aralık 10.88 sn — gerilim mizahla kesilmiyor","measured"),
   "visual_only_share":P(round(sum(1 for h in humor if h[2]=='visual')/len(humor),3),"measured","ratio")},
  None,["NAR-CHAR-001"],["Gag'ların tamamı izleyici vekiline (patron) veya onun temsilcilerine (turistler) yüklenir"],
  {"start_s":8.28,"end_s":55.5},[e for h in humor for e in h[3]],"observed")

C("NAR-CALL-001","callback_structure","Geri çağırma yapısı: 2 ekim → 2 hasat; ikisinde de rol değişimi veya bağlam değişimi",
  None,None,
  {"callbacks":P([
     {"plant":"'Ya düşerse?' (2.56 sn, patron korkusu / anlatıcı hitabı)","payoff":"'Ya düşerse?' (50.56 sn, turist)","gap_s":round(50.56-2.56,2),"role_shift":"soru soran: patron → yabancı turist"},
     {"plant":"'Güvenin bana.' (10.58 sn, mühendis)","payoff":"'Güvenin bana.' (52.96 sn, patron)","gap_s":round(52.96-10.58,2),"role_shift":"güven veren: mühendis → patron"},
     {"plant":"'gemi gibi sallanır' + yeşil yüz (15.74 sn)","payoff":"'deniz tutardı' + yeşil yüzlü turistler (42.26 sn)","gap_s":round(42.26-15.74,2),"role_shift":"bulantı: patron (tahmin) → turistler (karşı-olgusal)"},
     {"plant":"patron korkusu (0-3.1 sn, k75)","payoff":"patron korkusu (k1617-1662)","gap_s":round(1617/FPS-2.56,2),"role_shift":"yok — rol değişiminin yüzeysel kaldığını gösterir"}],"measured"),
   "loop_type":P("halka kompozisyon (ring): açılış sorusu ve son replik aynı kelimeler; son sözsüz kare açılış duygusuna döner","inferred_high")},
  None,["NAR-BEAT-001","NAR-BEAT-004","NAR-BEAT-006","NAR-BEAT-014","NAR-BEAT-017","NAR-BEAT-018"],
  ["Geri çağrılan replik birebir aynı kelimelerle tekrarlanır"],{"start_s":0.0,"end_s":55.5},[ev("tool",TR),ev("tool","analysis/observations.json#OBS-010")],"measured")

C("NAR-INFO-001","information_distribution","Bilgi dağıtımı: sayısal/olgusal bilgiler her biri tek cümlede, mekanizma ve amaç sonda",
  None,None,
  {"facts":P([{"t_s":0.0,"fact":"660 ton"},{"t_s":3.38,"fact":"dünyanın en yüksek binası"},{"t_s":11.54,"fact":"2004, Tayvan"},
     {"t_s":12.94,"fact":"sert/esnek ikilemi"},{"t_s":17.02,"fact":"11 yıl"},{"t_s":23.92,"fact":"1 metre salınım"},
     {"t_s":32.3,"fact":"karşı-ağırlık ilkesi"},{"t_s":40.88,"fact":"amaç konfor, yapısal değil"},{"t_s":43.8,"fact":"4 milyon dolar"},{"t_s":46.4,"fact":"turistik cazibe, Taipei 101"}],"measured"),
   "fact_count":P(10,"measured","count"),
   "key_reveal_pct":P(pct(40.88),"measured","%"),
   "dialogue_word_share":P(round(dlg_words/t["word_count"],3),"measured","ratio"),
   "dialogue_lines":P(len(dialogue_idx),"measured","count")},
  None,["NAR-GAP-001","NAR-GAP-002"],["Asıl ters köşe bilgisi süre %70-80 bandında"],{"start_s":0.0,"end_s":49.64},[ev("tool",TR)],"measured")

C("NAR-TENS-001","tension_curve","Gerilim eğrisi (anlatı tarafı): ışık doygunluğu ve patron duygu fazlarıyla birlikte okunur",
  None,None,
  {"curve":P([{"pct":0,"level":"yüksek (kanca)"},{"pct":pct(7.0),"level":"orta (çatışma)"},{"pct":pct(16.8),"level":"düşük-süreğen (gag)"},
     {"pct":pct(23.92),"level":"tepe (100 CM)"},{"pct":pct(28.82),"level":"tepe (engelleme)"},{"pct":pct(30.18),"level":"çözülme"},
     {"pct":pct(40.88),"level":"bilişsel sürpriz (ters köşe)"},{"pct":pct(53.9),"level":"küçük ironik yükseliş"}],"inferred_low"),
   "peak_window_s":P([23.92,29.8],"measured","s"),"peak_window_pct":P([pct(23.92),pct(29.8)],"measured","%")},
  None,["NAR-BEAT-008","NAR-BEAT-009","EVT-STATE-005"],[],{"start_s":0.0,"end_s":55.5},
  [ev("tool","dna/lighting_dna.json","tayfun shotlarında en düşük doygunluk"),ev("tool",TR)],"inferred_low")

acts=[("KURULUM: kanca + karakter çifti + bağlam + ikilem + süreğen korku",0.0,20.17),
      ("KRİZ: tırmanış + yanlış müdahale + kanıt",20.17,32.07),
      ("AÇIKLAMA: bedensel analoji + köprü",32.07,39.0),
      ("TERS KÖŞE: tahmin tuzağı + ret + komik söndürme",39.0,46.1),
      ("KODA: değer dönüşümü + geri çağırma + sözsüz twist",46.1,55.5)]
narrative_os={"name":"Kanca-Soru → Şüpheci/Uzman → Kriz → Bedensel Analoji → Yanlış Tahmin Ret → Halka Kapanış + Sözsüz İroni",
  "acts":[{"act":a,"start_pct":pct(s),"end_pct":pct(e),"share_pct":round(pct(e)-pct(s),2)} for a,s,e in acts],
  "template":("[%0-5.6] Senin üstünde/yanında [ölçekli tehlikeli nesne] var. Ya [en kötü sonuç]? → "
   "[%5.6-20.2] Bu [uzman] [akıl dışı eylem] yapıyor. [Şüpheci] çıldırıyor: '[abartılı itiraz]?' [Uzman] sakin: '[imza güven cümlesi].' → "
   "[%20.2-36.3] Yıl [X]. [Seçenek A] yaparsan [felaket], [Seçenek B] yaparsan [bedensel rahatsızlık — EKİM]. [Şüpheci] [N] yıl [komik korku davranışı]yla yaşıyor. → "
   "[%36.3-57.8] Derken [kriz]. Aşağıda [çevre hasarı], yukarıda [nesne] [ölçülü uç değer]. [Şüpheci]: '[sezgisel yanlış çözüm]!' [Uzman]: '[yasak]!' [Kriz] biter, [sistem] sağlam. → "
   "[%57.8-70.3] [Uzman] [şüpheci]yi [gündelik düzenek]e koyup iter; o refleksle [telafi] yapar. [Nesne] de bunu yapıyor: [yön A], o [yön B]. → "
   "[%70.3-83.1] [Şüpheci]: 'Yani o olmasa [felaket]?' [Uzman]: 'Yok, [yine dayanırdı]. Ama [EKİMİN HASADI: bedensel rahatsızlık].' [Şüpheci]: '[maliyet] bunun için mi?' → "
   "[%83.1-100] Bugün insanlar [nesne] için [para] ödüyor. Biri soruyor: '[açılış sorusu]?' [Eski şüpheci]: '[uzmanın imza cümlesi].' [Söz biter; ~0.5 sn sonra sözsüz: eski şüpheci nesneye bakıp gizlice korkar.]"),
  "invariants":["Kanca sorusu ≤3.1 sn (%5.6) içinde ve cevapsız kesimle","Uzman duygusal olarak sabit, tüm duygu genliği vekil karakterde",
     "Açıklama krizin çözümünden sonra ve vekilin bedeninde","Teknik terim söylenmez","Ters köşe %70-80 bandında ve bir ekimin hasadı",
     "Açılış sorusu ve imza replik birebir tekrar, roller kaydırılmış","Son ~2 sn konuşmasız ironik görsel"]}

obs=[
 {"id":"OBS-NAR-001","statement":"Transkript 33 segment, 139 kelime, ilk kelime 0.0 sn, son kelime bitişi 53.42 sn; 53.42-55.5 sn (2.08 sn, %3.75) konuşmasız.","evidence":[ev("tool",TR),ev("tool","dna/timing_dna.json")],"confidence":"measured"},
 {"id":"OBS-NAR-002","statement":"Açılış sorusu 'Ya düşerse?' 2.56-3.1 sn, aynı kelimeler 50.56-51.24 sn; aralık 48.0 sn.","evidence":[ev("tool",TR)],"confidence":"measured"},
 {"id":"OBS-NAR-003","statement":"'Güvenin bana.' 10.58 sn (mühendis sahnesi SHOT-005) ve 52.96 sn (patron gişede, SHOT-026); aralık 42.38 sn.","evidence":[ev("tool",TR),fr(315),fr(1539)],"confidence":"observed"},
 {"id":"OBS-NAR-004","statement":"Gişe levhasında 'MERAK ETMEYİN TOP DÜŞMEZ' yazısı, turistin 'düşerse?' altyazısıyla aynı karede (k1539, 51.3 sn).","evidence":[fr(1539)],"confidence":"observed"},
 {"id":"OBS-NAR-005","statement":"'gemi' kelimesi 15.74 sn'de patron yüzü yeşil (k474); 'tutardı' 42.26-43.46 sn'de yeşil yüzlü, kese kâğıtlı 4 turist (k1290).","evidence":[fr(474),fr(1290),ev("tool",TR)],"confidence":"observed"},
 {"id":"OBS-NAR-006","statement":"39.24 sn 'Yani o olmasa yıkılacaktık.' altyazıda soru işaretiyle ('yıkılacaktık?') ve patron gülümseyerek; 40.88 sn 'Yok,' ile ret.","evidence":[fr(1215),ev("tool",TR)],"confidence":"observed"},
 {"id":"OBS-NAR-007","statement":"Patron 'Güvenin bana' sonrası: gülümseme k1614'e kadar, k1617-1620 gözler büyür, k1650 ter damlası ve yukarı bakan korku yüzü.","evidence":[fr(1650),ev("component","dna/event_dna.json#EVT-STATE-012")],"confidence":"observed"},
 {"id":"OBS-NAR-008","statement":f"Doğrudan alıntı karakter replikleri {len(dialogue_idx)} segment / {dlg_words} kelime (139 kelimenin %{round(100*dlg_words/139,1)}); geri kalan anlatıcı üçüncü şahıs betimlemesi.","evidence":[ev("tool",TR)],"confidence":"measured"},
 {"id":"OBS-NAR-009","statement":"Transkriptte 'ayarlı kütle sönümleyici', 'damper', 'rezonans' gibi teknik terim yok; açıklama 32.3-38.96 sn arası 4 cümle.","evidence":[ev("tool",TR)],"confidence":"measured"},
 {"id":"OBS-NAR-010","statement":"Kement patronun kendi gövdesine dolanmış, mühendis aradaki konumda kararlı yüzle (k897).","evidence":[fr(897)],"confidence":"observed"},
 {"id":"OBS-NAR-011","statement":"Fatura objesi '1 ADET TOP $4.000.000', altyazı 'bulanmasın', patron çatık kaşlı (k1350).","evidence":[fr(1350)],"confidence":"observed"},
 {"id":"OBS-NAR-012","statement":"Cümle arası tek sıfır boşluk 28.82 sn ('Mühendis önüne atlıyor.' → 'Sakın dokunmayın!'); ortalama boşluk 0.225 sn.","evidence":[ev("tool","dna/timing_dna.json"),ev("tool",TR)],"confidence":"measured"},
]
inf=[
 {"id":"INF-NAR-001","statement":"Anlatı halka (ring) yapısıdır: açılış sorusu ve imza güven repliği sonda birebir tekrar edilir, roller kaydırılır (soran: patron→turist, güven veren: mühendis→patron).","based_on":["OBS-NAR-002","OBS-NAR-003"],"confidence":"inferred_high"},
 {"id":"INF-NAR-002","statement":"Ters köşe (amaç güvenlik değil konfor) bir ekim-hasat çiftidir: 15.74 sn 'gemi gibi sallanır'+yeşil yüz ekimi, 42.26 sn 'deniz tutardı'+yeşil turistlerle 26.52 sn sonra hasat edilir; aynı görsel kod (yeşil yüz) bağlantıyı taşır.","based_on":["OBS-NAR-005","OBS-NAR-006"],"confidence":"inferred_high"},
 {"id":"INF-NAR-003","statement":"Patron izleyici vekilidir: izleyicinin sezgisel itirazını, yanlış çözümünü ve yanlış sonucunu sırasıyla seslendirir; ters köşe vekilin tahminini düzelterek izleyicininkini de düzeltir.","based_on":["OBS-NAR-006","OBS-NAR-008","OBS-NAR-010"],"confidence":"inferred_high"},
 {"id":"INF-NAR-004","statement":"Ana merak boşluğu tam kapanmaz: sözlü+görsel cevap (levha, 'Güvenin bana') sonrası sözsüz korku yüzü soruyu ironik olarak yeniden açar; final vuruşu sözsüz mizahtır.","based_on":["OBS-NAR-004","OBS-NAR-007","OBS-NAR-001"],"confidence":"inferred_high"},
 {"id":"INF-NAR-005","statement":"Bilimsel açıklama jargon olmadan, krizin çözümünden sonra ve vekilin bedeninde (denge tahtası) yaşatılarak verilir; köprü cümlesi 'Top da bunu yapıyor' analojiyi nesneye aktarır.","based_on":["OBS-NAR-009"],"confidence":"inferred_high"},
 {"id":"INF-NAR-006","statement":"Mizah tümüyle vekil karakter (patron) ve onun uzantıları (turistler) üzerinden kurulur; uzman mizah taşımaz, bu da otoritenin güvenilirliğini korur.","based_on":["OBS-NAR-005","OBS-NAR-010","OBS-NAR-011","OBS-NAR-007"],"confidence":"inferred_low","alternatives":["Uzmanın sabit sakinliği kendisi de deadpan mizah unsuru olabilir"]},
 {"id":"INF-NAR-007","statement":"Gerilim tepesi (23.92-29.8 sn, %43-54) videonun ortasına yerleştirilmiş; ardından gelen açıklama ve ters köşe ikinci yarıyı bilişsel merakla taşır.","based_on":["OBS-NAR-012","OBS-NAR-001"],"confidence":"inferred_low"},
]
unk=[
 {"parameter":"Açılış repliğinin konuşmacısı ('Tepende 660 ton sallanıyor. Ya düşerse?')","reason":"Anlatıcı hitabı mı yoksa patronun iç sesi mi ayırt edilemiyor; audio_dna konuşmacı kimliğini çözmedi.","how_to_resolve":"Demucs vokal ayrıştırma + speaker embedding ile 0-3.1 sn ile diğer anlatıcı segmentlerini karşılaştır."},
 {"parameter":"Karakter replikleri için ayrı ses/ton (karakter seslendirmesi) var mı","reason":"Tek anlatıcı sesi doğrulanmadı (audio_dna unknowns); alıntı replik ataması yalnızca bağlam ve kareye dayanıyor.","how_to_resolve":"Diarization (pyannote) ile alıntı segmentlerin konuşmacı kümelerini ölç."},
 {"parameter":"'Yok, kule yine dururdu. Ama hepimizi deniz tutardı.' repliğinin kesin konuşmacısı","reason":"k1227 mühendis düzeltme jesti görülüyor, ancak 42.0 sn'den sonra turist sahnesi; mühendis replik sonuna dek görünmüyor.","how_to_resolve":"Diarization + 40.88-43.46 sn ağız hareketi (lip-sync) kare incelemesi."},
 {"parameter":"Gerilim eğrisinin sayısal seviyesi","reason":"Gerilim doğrudan ölçülebilir bir büyüklük değil; mevcut eğri duygu fazı ve doygunluktan nitel olarak türetildi.","how_to_resolve":"Hareket enerjisi, ses RMS, konuşma hızı ve doygunluğun normalize bileşik indeksini shot bazında hesapla ve izleyici tutma verisiyle (varsa) karşılaştır."},
 {"parameter":"İzleyici tutma / kanca etkinliği","reason":"Platform retention verisi yok.","how_to_resolve":"YouTube Analytics retention eğrisi veya A/B kanca testi."},
 {"parameter":"Anlatının gerçeklik doğruluğu (4 milyon $, 11 yıl, 1 metre, 'kule yine dururdu')","reason":"Bu ajanın kapsamı anlatı mekanizması; olgusal doğrulama yapılmadı.","how_to_resolve":"Taipei 101 TMD kaynaklarıyla (yapım raporu, Wikipedia kaynakları) karşılaştır."},
]

doc={"agent":"NARRATIVE","version":1,"status":"complete","source_video":"input/reference.mp4",
 "summary":{"duration_s":D,"beat_count":len(B),"component_count":len(comps),"unknown_count":len(unk),
  "key_finding":"Halka anlatı: 'Ya düşerse?' (2.56 sn) ve 'Güvenin bana' (10.58 sn) sonda birebir geri çağrılıyor, roller kaydırılmış (patron mühendisin repliğini kullanıyor); ters köşe (%73.3-78.4) 15.74 sn'deki 'gemi gibi sallanır'+yeşil yüz ekiminin 26.5 sn sonraki hasadı; final sözsüz korku yüzüyle merak boşluğu ironik olarak yeniden açılıyor.",
  "beats":beats_summary,"narrative_os":narrative_os,
  "scope_coverage":{"Açılış mekanizması":"NAR-BEAT-001","Merak boşluğu":"NAR-GAP-001, NAR-GAP-002","Beklenti oluşturma":"NAR-BEAT-004, NAR-BEAT-007","Bilgi dağıtımı":"NAR-INFO-001",
   "Tahmin ettirme":"NAR-BEAT-013","Belirsizlik":"NAR-BEAT-007, NAR-BEAT-009","Gerilim":"NAR-TENS-001, NAR-BEAT-008/009","Görsel açıklama":"NAR-BEAT-006, NAR-BEAT-011, NAR-BEAT-012",
   "Ters köşe":"NAR-BEAT-014, NAR-BEAT-018","Neden-sonuç zinciri":"EVT-CAUSE-001 (22 halka) → NAR-EXPL-001","Çözüm":"NAR-BEAT-010, NAR-BEAT-014","Kapanış":"NAR-BEAT-017, NAR-BEAT-018, NAR-CALL-001"}},
 "scope":["Açılış mekanizması","Merak boşluğu","Beklenti oluşturma","Bilgi dağıtımı","Tahmin ettirme","Belirsizlik","Gerilim","Görsel açıklama","Ters köşe","Neden-sonuç zinciri","Çözüm","Kapanış"],
 "observations":obs,"inferences":inf,"unknowns":unk,"components":comps}
json.dump(doc,open(f"{ROOT}/dna/narrative_dna.json","w"),ensure_ascii=False,indent=2)
print(len(comps),len(unk),dlg_words,gaps)
