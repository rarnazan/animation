"""İterasyon 2 yardımcıları: DNA/mekanizma dosyalarını aynı biçimde (indent=2, ensure_ascii=False) oku/yaz."""
import json, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
def load(p): return json.load(open(os.path.join(ROOT, p), encoding="utf-8"))
def save(p, d, indent=2):
    open(os.path.join(ROOT, p), "w", encoding="utf-8").write(json.dumps(d, indent=indent, ensure_ascii=False) + "\n")
def comp(d, cid): return next(c for c in d["components"] if c["id"] == cid)
def bump(d): d["version"] = int(d.get("version", 1)) + 1; return d["version"]
