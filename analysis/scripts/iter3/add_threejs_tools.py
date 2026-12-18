#!/usr/bin/env python3
"""tools/detect_tools.py three.js'i ve Playwright'ın paketlediği Chromium'u görmüyor (PATH'te 'chromium' yok,
three yalnız reconstruction/threejs/node_modules altında). Bu betik detect_tools.py ÇALIŞTIKTAN SONRA
reconstruction/available_tools.json'a kanıtlı 'node_render_stack' bölümü ekler (O-6: yalnız doğrulanan araç)."""
import json, os, subprocess
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
p = os.path.join(ROOT, "reconstruction/available_tools.json")
tools = json.load(open(p))
tdir = os.path.join(ROOT, "reconstruction/threejs")
three_pkg = os.path.join(tdir, "node_modules/three/package.json")
three_v = json.load(open(three_pkg))["version"] if os.path.exists(three_pkg) else None
pw = subprocess.run(["node", "-e", "const p=require('playwright');const c=p.chromium.executablePath();console.log(JSON.stringify({pw:require('playwright/package.json').version,exe:c}))"],
                    capture_output=True, text=True, cwd=tdir)
pwj = json.loads(pw.stdout) if pw.returncode == 0 else {}
exe = pwj.get("exe")
cv = subprocess.run([exe, "--version"], capture_output=True, text=True).stdout.strip() if exe and os.path.exists(exe) else None
import glob
bp = os.environ.get("PLAYWRIGHT_BROWSERS_PATH", "/opt/pw-browsers")
hs = sorted(glob.glob(os.path.join(bp, "chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell")))
hs_exe = hs[-1] if hs else None
hs_v = subprocess.run([hs_exe, "--version"], capture_output=True, text=True).stdout.strip() if hs_exe else None
log_p = os.path.join(tdir, "render_log.json")
webgl = json.load(open(log_p)).get("webgl") if os.path.exists(log_p) else None
tools["node_render_stack"] = {
    "three": {"available": three_v is not None, "version": three_v, "path": os.path.relpath(three_pkg, ROOT) if three_v else None,
              "evidence": "reconstruction/threejs/package.json (sürüm sabit) + npm install (registry.npmjs.org)"},
    "playwright": {"available": bool(pwj), "version": pwj.get("pw"), "evidence": "node -e require('playwright') (önceden kurulu, global)"},
    "chromium_headless": {"available": bool(cv), "path": exe, "version": cv,
                          "evidence": "playwright chromium.executablePath() + --version; 'playwright install' çalıştırılmadı"},
    "chromium_headless_shell": {"available": bool(hs_v), "path": hs_exe, "version": hs_v,
                                "evidence": "chromium.launch() varsayılan headless modu bu ikiliyi başlatıyor (render.mjs sırasında süreç listesinde gözlendi)"},
    "webgl2_swiftshader": {"available": bool(webgl), "launch_args": ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"],
                           "context": webgl, "evidence": "reconstruction/threejs/render_log.json (WEBGL_debug_renderer_info)"},
    "note": "tools/detect_tools.py bu yığını tespit etmiyor (bins listesinde yalnız PATH 'chromium'); bu bölüm analysis/scripts/iter3/add_threejs_tools.py ile eklendi",
}
json.dump(tools, open(p, "w"), ensure_ascii=False, indent=2)
print(json.dumps(tools["node_render_stack"], ensure_ascii=False, indent=1))
