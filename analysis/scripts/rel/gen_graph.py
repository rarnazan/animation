#!/usr/bin/env python3
"""BAĞINTI MOTORU — intelligence/dependency_graph.json üretici.

Yön kuralı (tüm kenarlar): source DEĞİŞİRSE target ETKİLENİR (graph_check --affected
bu yönde yürür). DNA 'dependencies' alanı (c.dependencies = [d]) d → c olarak yazılır;
yalnızca üretim sırasına aykırı olan NAR↔EVT kayıtları NAR → EVT olarak normalize edilir
(anlatı beat'i senaryo katmanıdır; olay onu sahneler).

Kenar aileleri:
  1  declared     — DNA dependencies alanı
  2  temporal     — time_range'den otomatik: shot üyeliği + ardışıklık (±3 kare)
  3  causal       — EVENT/PHYSICS/PROCESS kanıtlı zincirler
  4  hierarchical — üretim hattı, şablon→örnek
  5  visual       — stil kuralları → karakter/ışık/prop
  6  narrative    — NAR → EVT → EDT, callback çiftleri
  7  physical     — salınım → sayaç, itme → karşı eğilme
  8  conditional/functional/spatial/geometric — prop↔bilgi, ışık↔gerilim, mekân↔shot

Döngü: üretim sonrası DFS ile aranır; döngüdeki en düşük öncelikli (otomatik temporal >
inferred) kenar düşürülür ve cycles_resolved'a yazılır.
"""
import glob, json, os
from collections import defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
OUT = os.path.join(ROOT, "intelligence/dependency_graph.json")
TOL = 3          # ±3 kare ardışıklık toleransı
LOCAL_MAX = 400  # bundan uzun bileşenler "global" sayılır, shot üyeliğine girmez

# ---------------------------------------------------------------- bileşenler
comps, src_file = {}, {}
for f in sorted(glob.glob(os.path.join(ROOT, "dna/*.json"))):
    rel = os.path.relpath(f, ROOT)
    for c in json.load(open(f, encoding="utf-8")).get("components", []):
        comps[c["id"]] = c
        src_file[c["id"]] = rel
nodes = sorted(comps)
CONF_RANK = ["hypothesis", "inferred_low", "inferred_high", "observed", "measured"]


def weakest(*cs):
    return min(cs, key=CONF_RANK.index)


def conf(i):
    return comps[i].get("confidence", "inferred_low")


def ev(i, note=None):
    e = {"source": "component", "ref": f"{src_file[i]}#{i}"}
    if note: e["note"] = note
    return e


def frame_ev(i):
    """bileşenin ilk kare/araç/shot kanıtı (varsa)"""
    for e in comps[i].get("evidence", []):
        if isinstance(e, dict) and e.get("source") in ("frame", "tool", "shot", "audio"):
            return {k: e[k] for k in ("source", "ref", "note") if k in e}
    return None


def tr(i):
    t = comps[i].get("time_range") or {}
    if "start_frame" in t and "end_frame" in t:
        return t["start_frame"], t["end_frame"]
    return None


def fam(i):
    p = i.split("-")
    return p[0] + "-" + p[1]


edges, keyset, unresolved, log = [], {}, [], []
PRIO = {"declared": 5, "explicit": 4, "temporal_auto": 1}


def add(s, t, typ, relation, validity, evidence=None, confidence=None, origin="explicit"):
    for x in (s, t):
        if x not in comps:
            unresolved.append({"ref": x, "edge": f"{s}->{t}", "note": "DNA bileşeni değil; kenar yazılmadı"})
            return False
    if s == t or (s, t) in keyset:
        return False
    if origin == "temporal_auto" and (t, s) in keyset:
        return False
    evl = list(evidence or [ev(s), ev(t)])
    fe = frame_ev(t) or frame_ev(s)
    if fe and fe not in evl: evl.append(fe)
    e = {"source": s, "target": t, "type": typ, "relation": relation,
         "validity_condition": validity, "evidence": evl,
         "confidence": confidence or weakest(conf(s), conf(t)), "_origin": origin}
    keyset[(s, t)] = e
    edges.append(e)
    return True


def frm(i):
    r = tr(i)
    return f"k{r[0]}–{r[1]}" if r else "zaman bağımsız"


# ---------------------------------------------------------------- 1) DNA dependencies
def declared_type(d, c):
    fd, fc = d.split("-")[0], c.split("-")[0]
    if fd == "EVT" and fc == "EVT": return "causal"
    if fd in ("MOT", "PHY") and fc in ("MOT", "PHY"): return "physical"
    if fd == "EVT" and fc == "PHY": return "causal"
    if fd == "PRC" and fc == "PRC": return "hierarchical"
    if fd in ("CHR", "STY") and fc == "CHR": return "hierarchical" if "TMPL" in d or "FACE" in d else "visual"
    if fd == "STY": return "visual"
    if fc == "NAR" or fd == "NAR": return "narrative"
    if fd == "ENV" and fc == "ENV": return "spatial"
    if fd == "ENV" and fc == "EVT": return "functional"
    if fd == "CAM" and fc == "CAM": return "hierarchical"
    if fc == "PRC": return "functional"
    return "functional"


for c in nodes:
    for d in comps[c].get("dependencies") or []:
        if d not in comps:
            unresolved.append({"ref": d, "edge": f"{d}->{c}", "note": f"{c}.dependencies içinde; DNA bileşeni değil (gözlem/çıkarım ID'si)"})
            continue
        s, t = d, c
        if d.startswith("EVT-") and c.startswith("NAR-"):
            s, t = c, d   # normalize: anlatı beat'i → onu sahneleyen olay
            rel = f"{c} anlatı işlevi {d} ile sahnelenir (DNA'da {c}.dependencies; üretim yönüne normalize edildi)"
        else:
            rel = f"{c}, {d} üzerine kuruludur (DNA dependencies)"
        add(s, t, declared_type(s, t), rel,
            f"{c} tanımı {d}'ye başvurduğu sürece",
            [ev(c, f"dependencies ∋ {d}"), ev(d)], weakest(conf(s), conf(t)), "declared")

# ---------------------------------------------------------------- 4) hiyerarşik: üretim hattı
H = "hierarchical"
pipe = [
    ("PRC-PROD-001", "AUD-NARR-001", "senaryo metni seslendirme olarak kaydedilir"),
    ("PRC-PROD-001", "AUD-DLG-001", "alıntı replikleri aynı seslendirme seansında"),
    ("AUD-PAUSE-001", "TIM-GAP-001", "aynı nefes boşlukları; ses → zaman ölçümü"),
    ("AUD-NARR-001", "TIM-WORD-001", "kelime zamanları seslendirmeden ölçülür"),
    ("AUD-NARR-001", "TIM-SPD-001", "konuşma hızı eğrisi seslendirmeden türer"),
    ("TIM-CUT-001", "EDT-CUTSYNC-001", "kesim-cümle kilidi kurgu kuralına aktarılır"),
    ("AUD-SYNC-001", "EDT-CUTSYNC-001", "cut-on-pause ses kuralı kurgu kuralının sesteki karşılığı"),
    ("TIM-SYNC-001", "EDT-CUTSYNC-001", "kesim→konuşma onset gecikmesi J-lead parametresini verir"),
    ("PRC-PROD-002", "EDT-CUTSYNC-001", "seslendirmeye kilitli kurgu adımı"),
    ("PRC-PROD-002", "TIM-CUT-001", "seslendirmeye kilitli kurgu adımı"),
    ("PRC-PROD-002", "AUD-SYNC-001", "seslendirmeye kilitli kurgu adımı"),
    ("EDT-CUTSYNC-001", "EDT-CUT-001", "kesim noktası cümle sınırına kilitlenir (EDT-CUT-001.trigger)"),
    ("EDT-CUT-001", "TIM-SHOT-001", "shot süre dağılımı kesim noktalarından hesaplanır"),
    ("EDT-CUT-001", "EDT-RHYTHM-001", "kurgu ritmi kesim noktalarından hesaplanır"),
    ("EDT-CUT-001", "CAM-TRANS-001", "düz kesme → her kesimde yeni kamera kurulumu"),
    ("EDT-CUT-001", "TIM-TRANS-001", "geçiş türü/süresi = tek karelik düz kesme"),
    ("PRC-PROD-003", "CAM-RULE-001", "shot başına sabit hızlı dolly-in kuralı"),
    ("PRC-PROD-003", "CAM-PERSP-001", "3D perspektif kamera kurulumu"),
    ("PRC-PROD-003", "PRC-PROD-006", "altyazı katmanı shot render'ının üstüne kompozit edilir (EDT-LAYER-001)"),
    ("PRC-PROD-004", "CHR-TMPL-001", "karakter katmanı tek parametrik şablondan türetilir"),
    ("PRC-PROD-004", "CHR-FACE-001", "ifade swap'ları yüz geometrisinden"),
    ("PRC-PROD-005", "EDT-GFX-001", "sahne içi grafik prop: yıl çipleri"),
    ("PRC-PROD-005", "EDT-GFX-002", "sahne içi grafik prop: TAYVAN 2004"),
    ("PRC-PROD-005", "EDT-GFX-003", "sahne içi grafik prop: SAPMA sayacı"),
    ("PRC-PROD-005", "ENV-PROP-016", "sahne içi grafik prop: bilet/TOP DÜŞMEZ tabelaları"),
    ("PRC-PROD-006", "EDT-CAP-001", "tek kelimelik altyazı katmanı"),
    ("PRC-PROD-006", "EDT-CAPTIME-001", "altyazı kelime zamanlaması"),
    ("TIM-WORD-001", "EDT-CAPTIME-001", "altyazı kartı süresi = kelime süresi"),
    ("PRC-PROD-007", "AUD-BED-001", "müzik altlığı adımı"),
    ("PRC-PROD-008", "AUD-LVL-001", "çıktı miks/mastering seviyesi"),
    ("TIM-FPS-001", "PRC-PROD-008", "30 fps zaman tabanı çıktı kodlamasını belirler"),
    ("TIM-ANIM-001", "MOT-RULE-001", "aynı ölçüm: on-ones örnekleme"),
    ("EDT-SEQ-001", "CAM-SHOT-001", "açılış shot'ı (kesimsiz, kare 0)"),
    ("AUD-NARR-001", "TIM-END-001", "son kelime sonu (53.42 sn) sözsüz kuyruğu başlatır"),
    ("AUD-NARR-001", "EDT-END-001", "son kelime sonu outro kuyruğunu tetikler"),
    ("TIM-FPS-001", "MOT-RULE-001", "örnekleme kuralı 30 fps tabanına göredir"),
]
for s, t, r in pipe:
    add(s, t, H, f"{s} → {t}: {r}", "üretim hattı sırası (PRC-DAG-001) korunduğu sürece",
        [ev(s), ev(t), ev("PRC-DAG-001", "üretim DAG'ı")])

# kurgu kesimi → kamera shot'ları
for i in range(2, 27):
    sid = f"CAM-SHOT-{i:03d}"
    if i == 8:
        add("EDT-FX-001", sid, "temporal",
            "SHOT-007/008 sınırı gerçek kesim değil; EDT-FX-001 deprem sarsıntısının detect_shots yanlış pozitifi (gerçekte 25 sahne)",
            "sarsıntı k408–420 olduğu sürece; SHOT-008 ayrı kamera kurulumu sayılmamalı",
            [ev("EDT-FX-001"), ev(sid), {"source": "tool", "ref": "analysis/shots.json#SHOT-008", "note": "cut_score 0.21 (düşük)"}],
            "observed")
        continue
    add("EDT-CUT-001", sid, H, f"kurgu kesimi {sid} başlangıcını belirler (k{tr(sid)[0]})",
        "kesimler cümle sonuna kilitli kaldığı sürece (EDT-CUTSYNC-001)",
        [ev("EDT-CUT-001"), ev(sid), {"source": "tool", "ref": f"analysis/shots.json#{sid[4:]}"}], "measured")

# ENV mekân haritası → shot (mekânsal)
for i in range(1, 27):
    sid = f"CAM-SHOT-{i:03d}"
    add("ENV-MAP-001", sid, "spatial", f"{sid} mekânı ENV-MAP-001 tablosundan atanır",
        "shot↔mekân eşlemesi değişmediği sürece", [ev("ENV-MAP-001"), ev(sid)], "observed")

# şablon → örnek
for t in ["CHR-RIG-001"]:
    pass  # zaten declared
add("ENV-MAP-001", "EDT-LOC-001", "spatial", "ana mekân + dış insert dönüş yapısı mekân haritasından okunur",
    "mekân haritası sabitse")

# ---------------------------------------------------------------- 5) görsel/stil
V = "visual"
vis = [
    ("STY-SHADE-001", "LGT-CHAR-001", "R2: karakter dolgusu sahne ışığından bağımsız sabit beyaz"),
    ("LGT-CHAR-001", "CHR-RENDER-001", "ışıktan bağımsız dolgu 2D/unlit karakter kanıtıdır"),
    ("LGT-CHAR-001", "CHR-CONS-002", "sabit dolgu sahneler arası renk tutarlılığını sağlar"),
    ("STY-SHADE-002", "LGT-KEY-001", "R1: PBR benzeri ortam, yönlü güneş ışığı"),
    ("STY-SHADE-002", "LGT-AMB-001", "R1: ortam materyali mavi ambiyans + emisif ekranlar"),
    ("STY-SHADE-002", "LGT-PRAC-001", "R1: emisif pencere/neon + ıslak zemin yansıması"),
    ("STY-PAL-001", "LGT-GRADE-001", "R6/R9: tayfun ton kayması global paletin soğuk ucunda"),
    ("STY-PAL-001", "LGT-GRADE-002", "R6/R9: kapanış ton kayması paletin sıcak/doygun ucunda"),
    ("STY-PAL-001", "ENV-PROP-001", "R6: ana odak küre doygun altın #e0a522/#bb6e1c"),
    ("STY-PAL-001", "LGT-CHAR-001", "R4: karakter yüzü #FEFAEA civarı açık nötr"),
    ("STY-STRUCT-001", "ENV-LAYER-001", "3D ortam katmanı (iç mekân)"),
    ("STY-STRUCT-001", "ENV-LAYER-002", "3D ortam katmanı (varyant A)"),
    ("STY-STRUCT-001", "ENV-LAYER-003", "3D ortam katmanı (dış)"),
    ("STY-STRUCT-001", "EDT-LAYER-001", "3D ortam + 2D karakter + 2D altyazı katman sırası"),
    ("STY-TYPO-001", "EDT-CAP-001", "R8: altyazı tipografisi"),
    ("STY-CONS-001", "CHR-CONS-002", "stil tutarlılığı karakter tutarlılığını kapsar"),
    ("STY-CHAR-001", "CHR-FACE-001", "R4: yüz = daire kafa, beyaz daire göz + siyah nokta"),
    ("STY-LINE-001", "CHR-FACE-001", "R3: kontur kalınlığı yüz öğelerine de uygulanır"),
]
for p in ["ENV-PROP-006", "ENV-PROP-009", "ENV-PROP-010", "ENV-PROP-015", "ENV-PROP-017", "ENV-PROP-018", "ENV-PROP-019"]:
    vis.append(("STY-TYPO-002", p, "R7: bilgi metni sahne içi 3D nesne + condensed tipografi"))
for s, t, r in vis:
    add(s, t, V, f"{s} → {t}: {r}", "stil kuralı (style_dna.rules) invariant kaldığı sürece",
        [ev(s), ev(t), {"source": "component", "ref": "dna/style_dna.json#rules"}])

# ---------------------------------------------------------------- 3) nedensel (EVENT/PHYSICS/PROCESS)
C = "causal"
causal = [
    ("PHY-CNT-001", "EVT-EVENT-011", "SAPMA 100 CM okuması patron korkusunu tavana taşır", "PRC-SM-003"),
    ("PHY-CNT-001", "EVT-TRIG-005", "sayaç 100 CM'ye ulaşınca 'Bağlayın' tetiklenir", "EVT-TRIG-005"),
    ("EVT-STATE-005", "EVT-EVENT-012", "panik → topu bağlatma kararı", "PRC-SM-003"),
    ("PHY-FRAC-001", "EVT-TRIG-002", "sarsıntı → sert maketin üstü kopar", "EVT-TRIG-002"),
    ("ENV-PROP-008", "PHY-FLEX-001", "vantilatör rüzgârı esnek maketi eğer", "PHY-FLEX-001"),
    ("PHY-FLEX-001", "EVT-TRIG-003", "esnek maket eğilmesi → patron yüzü yeşil", "EVT-TRIG-003"),
    ("EVT-TRIG-003", "EVT-STATE-003", "yeşil yüz = mide bulantısı durumu", "EVT-TRIG-003"),
    ("EVT-TRIG-001", "EVT-STATE-002", "top tamamlanır → patron öfkeyle girer", "EVT-TRIG-001"),
    ("EVT-TRIG-006", "EVT-STATE-007", "mühendis kadraja girer → patron şaşkınlık/korku", "EVT-TRIG-006"),
    ("MOT-PUSH-001", "EVT-TRIG-007", "itme teması → patron şok yüzü", "EVT-TRIG-007"),
    ("EVT-TRIG-007", "EVT-STATE-009", "şok → kavrayış durumu", "EVT-TRIG-007"),
    ("EVT-TRIG-008", "EVT-STATE-011", "'Ya düşerse?' → patron güven veren gişeci", "EVT-TRIG-008"),
    ("EVT-TRIG-009", "EVT-STATE-012", "konuşma biter → gizli korkuya dönüş", "EVT-TRIG-009"),
    ("EVT-EVENT-014", "LGT-EXP-005", "kule ayakta → rahatlama: mavi gökli aydınlık", "EVT-EVENT-014"),
]
for s, t, r, k in causal:
    add(s, t, C, f"{s} → {t}: {r}", "olay sırası (EVT-CAUSE-001 / PHY-CHAIN-001) korunduğu sürece",
        [ev(s), ev(t), ev(k, "zincir kanıtı")])

# ---------------------------------------------------------------- 7) fiziksel
P = "physical"
phys = [
    ("ENV-PROP-008", "MOT-OSC-002", "rüzgâr kaynağı → büyüyen genlikli maket salınımı"),
    ("PHY-BAL-001", "PHY-PHASE-001", "denge tahtası analojisi = kule-top ters faz ilkesi"),
    ("MOT-CNT-001", "EVT-TRIG-004", "sayma eğrisi 34→100 CM tetik-sonuç aralığını belirler"),
    ("ENV-PROP-002", "PHY-TMD-001", "askı halatları sarkaç boyunu/askı noktasını tanımlar"),
    ("ENV-PROP-003", "PHY-TMD-001", "amortisör pistonları sönümleme elemanı"),
    ("ENV-PROP-012", "MOT-BAL-001", "denge tahtası geometrisi eğilme eksenini verir"),
    ("ENV-PROP-013", "MOT-BEND-001", "kaide maket bükülen kuleyi taşır"),
    ("ENV-PROP-007", "PHY-FRAC-001", "gri sert maket kırılan cisimdir"),
    ("EDT-FX-001", "PHY-SHAKE-001", "kadraj sarsıntısı deprem temsilidir"),
    ("ENV-PROP-001", "ENV-PROP-010", "küre yer değiştirmesi SAPMA ekranında okunur"),
]
for s, t, r in phys:
    add(s, t, P, f"{s} → {t}: {r}", "stilize fizik (physics_dna) geçerli olduğu sürece",
        [ev(s), ev(t), ev("PHY-CHAIN-001", "fiziksel zincir")])

# ---------------------------------------------------------------- 6) anlatısal: NAR → EVT → EDT, callback
N = "narrative"
nar = [
    ("EVT-EVENT-005", "EDT-GFX-002", "flashback çerçevesi 'TAYVAN 2004' başlığıyla verilir"),
    ("EVT-EVENT-006", "EDT-FX-001", "'deprem kırar' olayı kadraj sarsıntısıyla vurgulanır"),
    ("EVT-EVENT-008", "EDT-GFX-001", "11 yıllık süreğen korku yıl çipleriyle sıkıştırılır"),
    ("EVT-EVENT-008", "CHR-VAR-001", "zaman atlaması patron yaşlanma varyantını gerektirir"),
    ("EVT-EVENT-003", "EDT-CONT-001", "patron↔mühendis çatışması iki-kişilik ekran yönü devamlılığını kurar"),
    ("EVT-EVENT-015", "EDT-COVER-001", "açıklama/diyalog bölümü iki çekim→tek→dönüş kapsama kalıbını başlatır"),
    ("EVT-EVENT-021", "EDT-END-001", "ironik son altyazısız en uzun kuyruğu gerektirir"),
    ("EVT-EVENT-004", "EVT-EVENT-021", "callback: 'Güvenin bana' mühendisten patrona geçer"),
    ("NAR-CALL-001", "EVT-EVENT-021", "callback yapısı kapanış olayında hasat edilir"),
    ("NAR-CALL-001", "EVT-EVENT-018", "callback yapısı: 'gemi gibi sallanır' ekimi hasat edilir"),
    ("NAR-INFO-001", "PRC-PROD-001", "bilgi dağıtım planı senaryo metnini belirler"),
    ("NAR-TENS-001", "PRC-SM-006", "gerilim eğrisi patron duygu durum makinesiyle okunur"),
    ("NAR-CHAR-001", "EVT-STATE-013", "otorite karakteri sabit sakin duygu durumunda kalır"),
    ("NAR-HUM-001", "CHR-EXPR-007", "mizah vekil karakterin yüzüne bağlı (bulantı gag'i)"),
    ("NAR-HUM-001", "EVT-EVENT-019", "mizah atımı: fatura tepkisi"),
    ("AUD-DLG-001", "EVT-EVENT-004", "'Güvenin bana' ilk kez mühendis repliği olarak"),
    ("AUD-DLG-001", "EVT-TRIG-008", "'Ya düşerse?' / 'Güvenin bana' replik çifti"),
    ("AUD-DLG-001", "MOT-LIP-001", "alıntı repliği aktifken ağız flap'i"),
]
for k in range(1, 18):
    nar.append((f"NAR-BEAT-{k:03d}", f"NAR-BEAT-{k+1:03d}", "beat sırası (trigger = önceki beat)"))
for s, t, r in nar:
    add(s, t, N, f"{s} → {t}: {r}", "anlatım mekanizması (narrative_dna) invariant kaldığı sürece",
        [ev(s), ev(t)])

# ---------------------------------------------------------------- 8) koşulsal / fonksiyonel
CO, F = "conditional", "functional"
cond = [
    # ışık tonu ↔ gerilim
    ("NAR-TENS-001", "LGT-GRADE-001", CO, "gerilim yükselişi → desatüre/soğuk ton"),
    ("NAR-TENS-001", "LGT-EXP-004", CO, "gerilim zirvesi → karanlık iç mekân"),
    ("NAR-TENS-001", "LGT-EXP-005", CO, "gerilim çözülmesi → aydınlık mavi gök"),
    ("NAR-TENS-001", "LGT-EXP-007", CO, "gag düşüşü → karanlık-soğuk dip"),
    ("NAR-TENS-001", "LGT-GRADE-002", CO, "kapanış → en sıcak/doygun"),
    ("EVT-EVENT-009", "LGT-GRADE-001", CO, "tayfun aktifken ton desatüre/soğuk"),
    ("EVT-EVENT-011", "LGT-EXP-004", CO, "salınım krizi süresince karanlık pozlama"),
    ("EVT-EVENT-018", "LGT-EXP-007", CO, "deniz tutması gag'i karanlık-soğuk düşüş"),
    ("EVT-EVENT-001", "LGT-EXP-001", CO, "kanca tehdidi orta-karanlık iç mekânda"),
    ("EVT-EVENT-020", "LGT-EXP-008", CO, "günümüz/turizm → pencere gün ışığı"),
    ("EVT-EVENT-021", "LGT-GRADE-002", CO, "kapanış en sıcak ton"),
    # mekân ↔ ışık
    ("ENV-LOC-001", "LGT-KEY-001", CO, "açık hava şantiye → güneş tipi key"),
    ("ENV-LOC-001", "LGT-EXP-002", CO, "çatı gündüz → parlak sıcak pozlama"),
    ("ENV-LOC-002", "LGT-AMB-001", CO, "gözlem katı → mavi ambiyans + emisif ekranlar"),
    ("ENV-LOC-002", "LGT-EXP-003", CO, "iç mekâna dönüş → orta pozlama"),
    ("ENV-LOC-002", "LGT-EXP-006", CO, "standart iç mekân pozlaması"),
    ("ENV-LOC-004", "LGT-GRADE-001", CO, "gece tayfun şehri"),
    ("ENV-LOC-005", "LGT-PRAC-001", CO, "yağmurlu sokak pratik ışıkları"),
    ("ENV-LOC-007", "LGT-EXP-008", CO, "gişe seti pencere gün ışığı"),
    # prop ↔ bilgi
    ("ENV-PROP-009", "EDT-GFX-001", F, "yıl tabelaları = kayan yıl çipi grafiği"),
    ("ENV-PROP-019", "EDT-GFX-002", F, "'TAYVAN 2004' tepe yazısı = yer/zaman başlığı"),
    ("ENV-PROP-010", "EDT-GFX-003", F, "SAPMA ekranı = sayaç vurgusu"),
    ("ENV-PROP-017", "PHY-SCALE-001", F, "'660 TON / 5,5 METRE' kütle/ölçek bilgisinin kaynağı (ENV-INF-005 yerine bileşen)"),
    ("NAR-INFO-001", "ENV-PROP-010", F, "sayısal bilgi tek cümlede + prop'ta (1 metre)"),
    ("NAR-INFO-001", "ENV-PROP-015", F, "maliyet bilgisi FATURA prop'unda"),
    ("NAR-INFO-001", "ENV-PROP-017", F, "660 ton bilgisi duvar ekranında kalıcı"),
    ("NAR-INFO-001", "ENV-PROP-009", F, "11 yıl bilgisi yıl tabelalarında"),
    ("NAR-INFO-001", "ENV-PROP-019", F, "yer/zaman bilgisi tepe yazısında"),
    ("NAR-INFO-001", "ENV-PROP-016", F, "günümüz turizm bilgisi gişe öğelerinde"),
    ("NAR-INFO-001", "ENV-PROP-018", F, "yer kimliği zemin yazısında"),
    # aktör ↔ olay
    ("CHR-CAST-001", "PRC-SM-006", F, "patron duygu durum makinesinin taşıyıcısı"),
    ("CHR-CAST-002", "EVT-STATE-013", F, "mühendis duygu durumunun taşıyıcısı"),
    ("CHR-CAST-003", "PRC-SM-003", F, "işçiler kriz zincirinde 'bağlayın' emrinin muhatabı"),
    ("CHR-CAST-004", "PRC-SM-005", F, "turistler bilet gişesi kapanış sürecinin aktörü"),
    ("CHR-CAST-004", "CHR-EXPR-007", F, "bulantı ifadesi turistlerde"),
    # rig / hareket
    ("CHR-RIG-001", "MOT-IDLE-001", F, "konuşma idle'ı rig kemiklerini kullanır"),
    ("CHR-RIG-001", "MOT-CYC-001", F, "parmak ucu yürüyüşü bacak kemikleri"),
    ("CHR-RIG-001", "MOT-STEP-001", F, "tahtaya çıkış"),
    ("CHR-RIG-001", "MOT-PUSH-001", F, "kol itme"),
    ("CHR-RIG-001", "MOT-LIP-001", F, "ağız swap kanalı"),
    ("CHR-CONS-001", "MOT-LEAN-001", F, "karşı eğilme hareket kısıtları içinde"),
    ("MOT-RULE-001", "MOT-IDLE-001", F, "on-ones örnekleme"),
    # mekânsal / geometrik
    ("CAM-RULE-002", "EDT-CAP-001", "spatial", "özne yüzü altyazı bandının üstünde; altyazı %69.5 dikeyde"),
    ("CAM-RULE-002", "ENV-REL-001", "spatial", "yatay merkez kompozisyonu karakter–prop yan yerleşimini belirler"),
    ("ENV-LAYER-001", "CAM-RULE-003", "spatial", "top odası katman şablonu göz hizası/alt açı kamerayı belirler"),
    ("CAM-RULE-003", "ENV-SCALE-001", "geometric", "alt açı kürenin ekran ölçeğini büyütür"),
    ("CAM-PERSP-001", "CAM-RULE-001", "geometric", "dolly-in perspektif projeksiyonla paralaks üretir"),
    ("CAM-PERSP-001", "CAM-DOLLY-002", "geometric", "belirgin paralaks perspektif kameraya bağlı"),
    ("CAM-RULE-001", "CAM-DOLLY-001", "hierarchical", "vurgu dolly-in varsayılan dolly kuralının hızlı varyantı"),
    ("CAM-RULE-001", "CAM-DOLLY-002", "hierarchical", "vurgu dolly-in varsayılan dolly kuralının hızlı varyantı"),
    ("ENV-COLL-001", "ENV-REL-001", "spatial", "korkuluk halkası karakter yürüme alanını sınırlar"),
    ("ENV-PROP-001", "ENV-COLL-001", "spatial", "korkuluk küre çevresinde"),
    # ses
    ("TIM-ACT-001", "AUD-SYNC-002", "temporal", "hareket tepeleri ses onsetleriyle ±2 kare çakışma tablosunda"),
    ("PRC-PROD-007", "AUD-LVL-001", F, "müzik altlığı miks seviyesine girer"),
]
for s, t, typ, r in cond:
    add(s, t, typ, f"{s} → {t}: {r}", "ilgili bileşenler aynı sahne/anlam rolünü koruduğu sürece", [ev(s), ev(t)])

# EVT-STATE → CHR-EXPR (duygu durumu ifade swap'ıyla gerçekleşir)
state_expr = {"EVT-STATE-001": ["CHR-EXPR-001"], "EVT-STATE-002": ["CHR-EXPR-003"], "EVT-STATE-003": ["CHR-EXPR-007"],
              "EVT-STATE-004": ["CHR-EXPR-009"], "EVT-STATE-005": ["CHR-EXPR-001", "CHR-EXPR-002"], "EVT-STATE-006": ["CHR-EXPR-003"],
              "EVT-STATE-007": ["CHR-EXPR-001"], "EVT-STATE-008": ["CHR-EXPR-006"], "EVT-STATE-009": ["CHR-EXPR-001"],
              "EVT-STATE-010": ["CHR-EXPR-008"], "EVT-STATE-011": ["CHR-EXPR-008"], "EVT-STATE-012": ["CHR-EXPR-001"],
              "EVT-STATE-013": ["CHR-EXPR-004", "CHR-EXPR-005"]}
for s, ts in state_expr.items():
    for t in ts:
        add(s, t, F, f"{s} duygu durumu {t} ifade swap'ıyla çizilir",
            "ifade kütüphanesi (CHR-FACE-001) değişmediği sürece; eşleme ifade tanımına göre",
            [ev(s), ev(t)], weakest(conf(s), conf(t), "inferred_high"))

# EVT-SYNC (kelime ↔ görsel olay) → ilgili bileşen
sync = {"EVT-SYNC-001": "EVT-TRIG-001", "EVT-SYNC-002": "EVT-STATE-002", "EVT-SYNC-003": "EDT-FX-001",
        "EVT-SYNC-004": "MOT-OSC-002", "EVT-SYNC-005": "EVT-TRIG-003", "EVT-SYNC-006": "MOT-CNT-001",
        "EVT-SYNC-007": "EVT-TRIG-006", "EVT-SYNC-008": "MOT-PUSH-001", "EVT-SYNC-009": "MOT-BEND-001",
        "EVT-SYNC-010": "EVT-TRIG-008"}
for s, t in sync.items():
    add("AUD-NARR-001", s, "temporal", f"seslendirme kelime zamanı {s} ofsetinin referansıdır ({frm(s)})",
        "seslendirme zamanlaması değişmediği sürece", [ev("AUD-NARR-001"), ev(s)], conf(s))
    add(s, t, "temporal", f"{s} ofseti {t} görsel olay zamanını kelimeye kilitler",
        "A/V ofseti ±3 kare içinde kaldığı sürece", [ev(s), ev(t)])

# ---------------------------------------------------------------- 2) zamansal (otomatik)
shots = [i for i in nodes if i.startswith("CAM-SHOT-")]
shot_rng = {s: tr(s) for s in shots}
# shot'ın ÜST AKIŞINDAKİ aileler üyelik kenarı almaz (anlatı beat'i, mekân, kelime-ofseti
# shot'tan önce belirlenir; ters yön sahte üretim döngüsü yaratır)
EXCL_MEMBER = ("CAM-SHOT", "EDT-CUT", "NAR-BEAT", "NAR-GAP", "ENV-LOC", "EVT-SYNC")
member_count = 0
for c in nodes:
    if fam(c) in EXCL_MEMBER: continue
    r = tr(c)
    if not r or r[1] - r[0] > LOCAL_MAX: continue
    best = None
    for s, (a, b) in shot_rng.items():
        starts_at_cut = abs(r[0] - a) <= TOL
        contained = r[0] >= a - TOL and r[1] <= b + TOL
        if starts_at_cut or contained:
            d = abs(r[0] - a)
            if best is None or d < best[0]: best = (d, s)
    if best:
        s = best[1]
        a, b = shot_rng[s]
        how = "shot başında başlar" if best[0] <= TOL else "shot penceresi içinde"
        if add(s, c, "temporal",
               f"{c} ({frm(c)}) {s} (k{a}–{b}) içinde birlikte çalışır; {how}",
               f"{s} sınırları ±{TOL} kare içinde kaldığı sürece",
               [ev(s), ev(c), {"source": "tool", "ref": f"analysis/shots.json#{s[4:]}"}],
               weakest(conf(s), conf(c), "measured"), "temporal_auto"):
            member_count += 1

# ardışıklık: aynı aile içinde a biter → b başlar (±3 kare)
# CAM-SHOT ardışıklığı EDT-CUT-001 → shot kenarlarıyla zaten taşınır
SEQ_FAM = {"EVT-EVENT", "EVT-STATE", "LGT-EXP", "LGT-GRADE", "ENV-LOC"}
MICRO = ("MOT-", "PHY-", "EVT-TRIG", "CAM-TILT", "EDT-FX")
succ_count = 0
def shot_at(f):
    for s_, (a, b) in shot_rng.items():
        if a <= f <= b: return s_
    return None


timed = [(i, tr(i)) for i in nodes if tr(i)]
for i, ri in timed:
    for j, rj in timed:
        if i == j or rj[0] <= ri[0]: continue
        gap = rj[0] - ri[1]
        if not (1 - TOL <= gap <= 1 + TOL): continue
        lgt = lambda x: x.startswith("LGT-EXP") or x.startswith("LGT-GRADE")
        same = fam(i) == fam(j) and fam(i) in SEQ_FAM
        light = lgt(i) and lgt(j)
        micro = (i.startswith(MICRO) and j.startswith(MICRO) and ri[1] - ri[0] <= 120 and rj[1] - rj[0] <= 120
                 and shot_at(ri[0]) == shot_at(rj[0]))  # mikro eylem zinciri yalnızca aynı shot içinde
        if not (same or light or micro): continue
        if add(i, j, "temporal", f"{i} bittiğinde (k{ri[1]}) {j} başlar (k{rj[0]}, fark {gap - 1:+d} kare)",
               f"ardışıklık ±{TOL} kare içinde kaldığı sürece", [ev(i), ev(j)],
               weakest(conf(i), conf(j), "measured"), "temporal_auto"):
            succ_count += 1

# ---------------------------------------------------------------- döngü tespiti / çözümü
def find_cycle():
    adj = defaultdict(list)
    for e in edges: adj[e["source"]].append(e)
    color, stack = {}, []
    import sys; sys.setrecursionlimit(10000)
    def dfs(u):
        color[u] = 1
        for e in adj[u]:
            v = e["target"]
            if color.get(v) == 1:
                idx = [x["source"] for x in stack].index(v) if v != u else len(stack)
                return stack[idx:] + [e]
            if not color.get(v):
                stack.append(e)
                r = dfs(v)
                if r: return r
                stack.pop()
        color[u] = 2
        return None
    for n in list(adj):
        if not color.get(n):
            r = dfs(n)
            if r: return r
    return None


cycles_found, cycles_resolved = [], []
while True:
    cyc = find_cycle()
    if not cyc: break
    path = [e["source"] for e in cyc] + [cyc[-1]["target"]]
    cycles_found.append(path)
    victim = min(cyc, key=lambda e: (PRIO[e["_origin"]], CONF_RANK.index(e["confidence"])))
    edges.remove(victim); keyset.pop((victim["source"], victim["target"]), None)
    cycles_resolved.append({"cycle": path, "removed_edge": f"{victim['source']} -> {victim['target']}",
                            "removed_type": victim["type"], "reason":
                            "gerçek üretim döngüsü değil: zaman/anlatı yönü çakışması; en düşük öncelikli kenar düşürüldü"})

# ---------------------------------------------------------------- yetimler
used = {e["source"] for e in edges} | {e["target"] for e in edges}
orphans = [{"id": n, "reason": "bağ bulunamadı"} for n in nodes if n not in used]

for e in edges: e.pop("_origin")
by_type = defaultdict(int)
for e in edges: by_type[e["type"]] += 1

graph = {
    "agent": "RELATION_ENGINE",
    "version": 1,
    "status": "complete",
    "source_video": "input/reference.mp4",
    "direction_convention": "source değişirse target etkilenir (upstream → downstream); DNA dependencies d∈c.dependencies → d→c; NAR↔EVT kayıtları NAR→EVT normalize",
    "generator": "analysis/scripts/rel/gen_graph.py",
    "nodes": nodes,
    "edges": edges,
    "cycles": [],
    "cycles_resolved": cycles_resolved,
    "orphans": orphans,
    "unresolved_refs": unresolved,
    "unknowns": [
        {"id": "REL-UNK-001", "statement": "Mekânsal/geometrik bağıntılar sayısal 3D ölçümle doğrulanamadı (FOV ve kamera konumu bilinmiyor, CAM-PERSP-001).",
         "resolution": "Kamera çözümü (vanishing point / bilinen 5.5 m küre çapı) ile fx/fy kestirimi"},
        {"id": "REL-UNK-002", "statement": "Shot kesimi ile olay geçişinin nedensellik yönü (kesim mi olayı, olay mı kesimi belirler) görüntüden kesin ayırt edilemez; seslendirme-öncelikli hat (PRC-PROD-002) varsayıldı.",
         "resolution": "Başka bir referans videoda sözsüz bölümlerde kesim konumlarının olaylara göre dağılımını ölç"},
        {"id": "REL-UNK-003", "statement": "AUD-SFX-001 efekt adayları doğrulanmadı; olay-ses nedensel kenarları yazılmadı.",
         "resolution": "Konuşma bastırılmış (source separation) kanalda onset analizi"},
    ],
    "summary": {
        "node_count": len(nodes),
        "edge_count": len(edges),
        "edges_by_type": dict(sorted(by_type.items())),
        "auto_temporal": {"shot_membership": member_count, "succession_pm3": succ_count},
        "orphan_count": len(orphans),
        "orphan_ratio": round(len(orphans) / len(nodes), 4),
        "unresolved_ref_count": len(unresolved),
        "cycles_found_before_resolution": len(cycles_found),
        "impact_examples": [],
    },
}
# ---------------------------------------------------------------- etki alanı (graph_check --affected ile aynı BFS)
adj2 = defaultdict(list)
for e in edges: adj2[e["source"]].append(e["target"])


def affected(x):
    seen, todo = set(), [x]
    while todo:
        for v in adj2[todo.pop()]:
            if v not in seen: seen.add(v); todo.append(v)
    return sorted(seen)


for cid, why in [("AUD-NARR-001", "seslendirme zamanlaması (ana zaman çizelgesi referansı)"),
                 ("CAM-RULE-001", "kamera dolly-in kuralı"),
                 ("CHR-TMPL-001", "karakter şablonu")]:
    aff = affected(cid)
    byp = defaultdict(int)
    for a in aff: byp[a.split("-")[0]] += 1
    graph["summary"]["impact_examples"].append({
        "component": cid, "role": why, "affected_count": len(aff),
        "affected_ratio": round(len(aff) / len(nodes), 3),
        "affected_by_module": dict(sorted(byp.items())), "affected": aff,
        "command": f"python3 tools/graph_check.py --affected {cid}"})
    print(f"etki {cid}: {len(aff)} bileşen {dict(byp)}")

os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(graph, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"düğüm {len(nodes)}  kenar {len(edges)}  türler {dict(by_type)}")
print(f"shot üyeliği {member_count}  ardışıklık {succ_count}  döngü çözüldü {len(cycles_resolved)}  yetim {len(orphans)}  çözülemeyen ref {len(unresolved)}")
for c in cycles_resolved: print("  döngü:", " → ".join(c["cycle"]), "| düşürülen:", c["removed_edge"])
for o in orphans: print("  yetim:", o["id"])
