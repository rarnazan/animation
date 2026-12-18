"""DEV-010: MEC-OSC-001 sayacını MOT-CNT-001 cubic-bezier'ine bağla (counter_bezier ekle; counter_from_x emekli) — bir kez çalıştır."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _dna import *
m = load("intelligence/mechanism_library.json")
mm = next(x for x in m["mechanisms"] if x["id"] == "MEC-OSC-001")
mm["formula"]["code"] += '''


def counter_bezier(f, start=716, duration=38, v0=34, v1=100, bez=(0.5, 0.3, 0.5, 0.7)):
    """Sayaç (MOT-CNT-001): hold (f<=start) sonra cubic-bezier(0.5,0.3,0.5,0.7) ile v0->v1, `duration` karede.
    Sürücü top konumu DEĞİL, referansta ölçülen bezier'dir (iterasyon 2, DEV-010)."""
    x1, y1, x2, y2 = bez
    t = min(1.0, max(0.0, (f - start) / float(duration)))
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        X = 3 * (1 - mid) ** 2 * mid * x1 + 3 * (1 - mid) * mid * mid * x2 + mid ** 3
        lo, hi = (mid, hi) if X < t else (lo, mid)
    mid = (lo + hi) / 2
    y = 3 * (1 - mid) ** 2 * mid * y1 + 3 * (1 - mid) * mid * mid * y2 + mid ** 3
    return int(round(v0 + (v1 - v0) * y))'''
mm["operation"] = mm["operation"].replace("SAPMA sayacı topun ilk yarım salınımdaki yer değiştirmesinin doğrusal fonksiyonudur: v = 34 + 66·u, u = (x_start − x)/(x_start − x_end), tepe-tutmalı, 100'de kenetli; 91 eşiğinde sarı→kırmızı.",
    "SAPMA sayacı (iterasyon 2 düzeltmesi) top konumundan DEĞİL, MOT-CNT-001 cubic-bezier(0.5,0.3,0.5,0.7) tween'inden sürülür: k710-716 hold (34), k716-754 34→100 (38 kare), 100'de kenetli; 91 eşiğinde sarı→kırmızı. [eski: v=34+66·u, u=(x_start−x)/(x_start−x_end) top yer değiştirmesi; k716 tepe simetrisi nedeniyle ~7 kare gecikme verirdi]")
mm["rules"] = [r if not r.startswith("Sayaç tepe tutar") else "Sayaç tepe tutar (bezier monoton artan); top geri dönünce sayaç düşmez. Sayaç eğrisi top fazından bağımsız ölçülmüş bezier'dir (iterasyon 2: eski top-türevli formül referanstan ort. 4.3 cm / 7 kare geç)." for r in mm["rules"]]
mm["formula"]["expression"] += "   # sayaç: counter_bezier(f) = v0 + (v1-v0)*cubic_bezier(0.5,0.3,0.5,0.7)((f-716)/38)"
mm["unknowns"] = [u for u in mm["unknowns"] if not u.startswith("Sayacın top konumuna")] + [
    "Sayaç sürücüsü: iterasyon 2'de referans sayaç değerleri (k710-776, 67 kare) bezier(0.5,0.3,0.5,0.7) hold 716/38 kare ile ort. mutlak fark 0.21 cm, maks. 1 cm ile örtüştü; top-x türevli model 3.5-4.3 cm (maks. 8-10). Bezier sürücü olarak benimsendi; sayaç-top r=0.993 korelasyonu (PHY-CNT-001) ortak zamanlamadan kaynaklanıyor olabilir (hipotez)."]
dr = mm.get("data_replay", {})
dr["iteration2_note"] = "counter_bezier vs analysis/scripts/mot/data/counter_values.json: n=67, mean_abs 0.209, max 1, exact 53/67 (iterasyon 2). counter_from_x: mean_abs 4.28 (x_start=xs[0]) / 3.54 (x_start=tepe), max 10/8."
dr["counter_reaches_100_frame_model"] = 754
mm["data_replay"] = dr
mm["evidence"].append({"source": "tool", "ref": "analysis/scripts/iter2/counter_fit.py", "note": "iterasyon 2: sayaç sürücüsü top-x(t) -> MOT-CNT-001 bezier; eski ~7 kare gecikme (k724 vs ref k717) giderildi"})
save("intelligence/mechanism_library.json", m); print("ok")
