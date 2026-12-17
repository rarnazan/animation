#!/usr/bin/env python3
"""mechanism_library.json formül testleri.
- Her mekanizmanın python 'code'u derlenir, 'entry' fonksiyonu test_args ile çağrılır.
- 'expression' Python ifadesi/ataması olarak ast ile ayrıştırılır.
- 'js' ifadesi node varsa `new Function` ile sözdizimi kontrolünden geçirilir.
Çalıştırma: python3 analysis/scripts/mec/test_formulas.py
"""
import ast
import json
import math
import os
import shutil
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
lib = json.load(open(os.path.join(ROOT, "intelligence", "mechanism_library.json"), encoding="utf-8"))
fails = 0
js_exprs = []
for m in lib["mechanisms"]:
    f = m["formula"]
    try:
        ns = {"math": math}
        exec(compile(f["code"], m["id"], "exec"), ns)
        res = ns[f["entry"]](**f["test_args"])
        assert res is not None
        ast.parse(f["expression"])
        assert m["status"] in ("supported", "possible_mechanism")
        print(f"✓ {m['id']:12s} {f['entry']}(...) -> {json.dumps(res, ensure_ascii=False)[:90]}")
    except Exception as e:  # noqa
        fails += 1
        print(f"✗ {m['id']}: {type(e).__name__}: {e}")
    js_exprs.append((m["id"], f.get("js", "")))

node = shutil.which("node")
if node:
    script = "const xs=" + json.dumps(js_exprs) + ";let bad=0;for(const [id,e] of xs){try{const fn=new Function('return ('+e+')')();if(typeof fn!=='function')throw new Error('fonksiyon değil');}catch(err){bad++;console.log('✗ JS '+id+': '+err.message);}}console.log('JS: '+(xs.length-bad)+'/'+xs.length+' geçerli');process.exit(bad?1:0);"
    r = subprocess.run([node, "-e", script], capture_output=True, text=True)
    print(r.stdout.strip())
    fails += r.returncode != 0
else:
    print("node yok: JS kontrolü atlandı")
print(f"{len(lib['mechanisms'])} mekanizma, {fails} hata")
sys.exit(1 if fails else 0)
