#!/usr/bin/env python3
"""Bundle web/*.js + reel.json + timeline.json into ONE self-contained preview.html (interactive 3D, real geometry).

three.js is loaded through an import map from a pinned CDN build (default) or from the vendored copy (--local).
"""
import json
import re
from pathlib import Path

WEB = Path(__file__).resolve().parent.parent / "web"
ORDER = ["materials.js", "geometry.js", "scene.js", "exporters.js", "preview.js"]
THREE_VER = "0.170.0"

HTML = """<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>__TITLE__ — 3D</title>
<meta name="claude:search" content="Interactive 3D model viewer for __TITLE__. Orbit, zoom, toggle anatomical or structural layers, play the cinematic camera timeline and download GLB, glTF, OBJ or STL. Dark studio look, procedural geometry rendered with Three.js.">
<script type="importmap">__IMPORTMAP__</script>
<style>
:root{--bg:#0b141d;--panel:rgba(16,26,38,.82);--fg:#e8eef5;--mut:#93a4b6;--ac:#ffc857;--bd:rgba(255,255,255,.12);box-sizing:border-box;
 padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}
@media (prefers-color-scheme: light){:root:not([data-theme="dark"]){--bg:#dfe6ee;--panel:rgba(255,255,255,.86);--fg:#14202c;--mut:#4d5e70;--ac:#b86e00;--bd:rgba(0,0,0,.14)}}
:root[data-theme="light"]{--bg:#dfe6ee;--panel:rgba(255,255,255,.86);--fg:#14202c;--mut:#4d5e70;--ac:#b86e00;--bd:rgba(0,0,0,.14)}
:root[data-theme="dark"]{--bg:#0b141d;--panel:rgba(16,26,38,.82);--fg:#e8eef5;--mut:#93a4b6;--ac:#ffc857;--bd:rgba(255,255,255,.12)}
html,body{margin:0;height:100%;background:var(--bg);color:var(--fg);font:14px/1.4 Tajawal,system-ui,"Segoe UI",Arial,sans-serif;overflow:hidden}
canvas{position:fixed;inset:0;width:100%;height:100%;display:block;touch-action:none}
.panel{position:fixed;background:var(--panel);border:1px solid var(--bd);border-radius:14px;backdrop-filter:blur(8px);padding:10px}
#hud{position:fixed;top:calc(10px + env(safe-area-inset-top,0px));left:10px;right:10px;display:flex;flex-direction:column;gap:8px;pointer-events:none}#hud>*{pointer-events:auto}
#top{position:static;display:flex;gap:8px;align-items:center;flex-wrap:wrap}
#top b{font-size:15px;margin-inline-end:auto}
button{font:inherit;color:var(--fg);background:transparent;border:1px solid var(--bd);border-radius:9px;padding:5px 10px;cursor:pointer}
button.on{background:var(--ac);color:#111;border-color:var(--ac)}button:disabled{opacity:.5}
#side{position:static;align-self:flex-end;width:170px;max-height:34vh;overflow:auto}
.row{display:flex;gap:7px;align-items:center;padding:2px 0;font-size:12px;cursor:pointer}.row i{width:11px;height:11px;border-radius:50%;border:1px solid var(--bd);flex:none}
#cine{left:10px;right:10px;bottom:calc(10px + env(safe-area-inset-bottom,0px));display:none;flex-wrap:wrap;gap:8px;align-items:center}
#time{flex:1;min-width:140px;accent-color:var(--ac)}#steps{display:flex;gap:4px;flex-wrap:wrap}
#cap{position:fixed;left:0;right:0;bottom:calc(150px + env(safe-area-inset-bottom,0px));text-align:center;font-size:18px;font-weight:700;padding:0 18px;text-shadow:0 2px 8px #000;color:#fff;pointer-events:none}
#stats{position:fixed;left:12px;bottom:calc(8px + env(safe-area-inset-bottom,0px));font-size:11px;color:var(--mut)}
#load{position:fixed;inset:0;display:grid;place-items:center;font-size:16px;color:var(--mut)}
</style></head><body>
<canvas id="c"></canvas><div id="load">جاري بناء المجسّم ثلاثي الأبعاد…</div>
<div id="hud"><div id="top" class="panel"><b>__TITLE__</b><span id="dl" style="display:flex;gap:6px;flex-wrap:wrap"></span>
 <button id="modeFree" class="on">استكشاف حر</button><button id="modeCine">اللقطة السينمائية</button></div>
<div id="side" class="panel"><button id="ghostAll" style="width:100%;margin-bottom:6px">إظهار الكل</button><div id="layers"></div></div></div>
<div id="cap"></div>
<div id="cine" class="panel"><button id="play">▶</button><input id="time" type="range" min="0" max="1" value="0"><div id="steps"></div></div>
<div id="stats">اسحب للدوران · تكبير بالعجلة أو القرص</div>
<script>window.__REEL__=@@REEL@@;window.__TL__=@@TL@@;</script>
<script type="module">
__CODE__
</script></body></html>"""


def bundle():
    keep, body = [], []
    for name in ORDER:
        src = (WEB / name).read_text(encoding="utf-8")
        out = []
        for line in src.splitlines():
            m = re.match(r"^import\s+.*?from\s+'([^']+)';\s*$", line)
            if m:
                if not m.group(1).startswith("."):
                    if line not in keep:
                        keep.append(line)
                continue
            out.append(re.sub(r"^export\s+(async\s+)?(function|const|let|class)", r"\1\2", line))
        body.append(f"// ---- {name}\n" + "\n".join(out))
    return "\n".join(keep) + "\n" + "\n".join(body)


def build(reel, tl, out, local=False):
    if local:
        im = {"imports": {"three": "./vendor/three/build/three.module.js", "three/addons/": "./vendor/three/examples/jsm/"}}
    else:
        base = f"https://cdn.jsdelivr.net/npm/three@{THREE_VER}"
        im = {"imports": {"three": f"{base}/build/three.module.js", "three/addons/": f"{base}/examples/jsm/"}}
    html = (HTML.replace("__IMPORTMAP__", json.dumps(im)).replace("__TITLE__", reel.get("title", "3D"))
            .replace("@@REEL@@", json.dumps(reel, ensure_ascii=False).replace("</", "<\\/"))
            .replace("@@TL@@", json.dumps({k: tl[k] for k in ("fps", "w", "h", "total", "ids", "segments")}, ensure_ascii=False).replace("</", "<\\/"))
            .replace("__CODE__", bundle()))
    Path(out).write_text(html, encoding="utf-8")
    return Path(out)
