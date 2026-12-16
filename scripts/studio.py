#!/usr/bin/env python3
"""Headless Three.js studio driver (no Blender anywhere).

Serves web/ + the project folder on localhost, opens web/render.html in headless Chromium (WebGL2, GPU if present,
SwiftShader software GL otherwise) through Playwright, and drives window.studio:
  render frames -> base/f_XXXX.png      export -> export/model.{glb,gltf,obj,mtl,stl} + textures
"""
import base64
import functools
import http.server
import json
import threading
import time
from pathlib import Path
from urllib.parse import unquote, urlparse

HERE = Path(__file__).resolve().parent
WEB = HERE.parent / "web"

CHROMIUM_ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
                 "--ignore-gpu-blocklist", "--enable-webgl", "--disable-dev-shm-usage"]


class _Handler(http.server.SimpleHTTPRequestHandler):
    project = None

    def translate_path(self, path):
        p = unquote(urlparse(path).path)
        if p.startswith("/project/"):
            return str((self.project / p[len("/project/"):]).resolve())
        return str((WEB / p.lstrip("/")).resolve())

    def log_message(self, *a):
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def serve(project_dir):
    h = type("H", (_Handler,), {"project": Path(project_dir).resolve()})
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


class Studio:
    def __init__(self, project_dir, reel, tl, scale=1.0, dof=True, shadows=True, msaa=4):
        from playwright.sync_api import sync_playwright
        self.srv, self.url = serve(project_dir)
        self._pw = sync_playwright().start()
        self.browser = self._pw.chromium.launch(args=CHROMIUM_ARGS)
        W, H = round(tl["w"] * scale), round(tl["h"] * scale)
        self.page = self.browser.new_page(viewport={"width": W, "height": H})
        self.errors = []
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        self.page.on("console", lambda m: self.errors.append(m.text) if m.type == "error" else None)
        self.page.goto(self.url + "/render.html")
        self.page.wait_for_function("window.__ready===true", timeout=60000)
        self.info = self.page.evaluate(
            "async ([r,t,o]) => await studio.init(r,t,o)",
            [reel, tl, dict(scale=scale, dof=dof, shadows=shadows, msaa=msaa)])
        if self.errors:
            raise RuntimeError("browser errors:\n" + "\n".join(self.errors[:8]))
        self.W, self.H = self.info["W"], self.info["H"]

    def frame_png(self, i, fmt="png"):
        self.page.evaluate("i => studio.frame(i)", i)
        if fmt == "jpg":
            return self.page.screenshot(type="jpeg", quality=95)
        return self.page.screenshot(type="png")

    def export(self, formats):
        return self.page.evaluate("async f => await studio.export(f)", formats)

    def close(self):
        try:
            self.browser.close()
            self._pw.stop()
        finally:
            self.srv.shutdown()


def render_frames(project_dir, reel, tl, out_dir, scale=1.0, step=1, frames=None, dof=True, shadows=True, msaa=4,
                  fmt="png", progress=True):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    n = int(round(tl["total"] * tl["fps"]))
    todo = list(frames) if frames else list(range(1, n + 1, max(1, step)))
    st = Studio(project_dir, reel, tl, scale, dof, shadows, msaa)
    t0 = time.time()
    try:
        for k, f in enumerate(todo):
            data = st.frame_png(f - 1, fmt)
            (out / f"f_{f:04d}.{fmt}").write_bytes(data)
            if progress and (k % 10 == 0 or k == len(todo) - 1):
                el = time.time() - t0
                eta = el / (k + 1) * (len(todo) - k - 1)
                print(f"\r  3D {k + 1}/{len(todo)}  {el:5.0f}s elapsed  ~{eta:5.0f}s left", end="", flush=True)
        if progress:
            print()
        if st.errors:
            print("! browser warnings:", *st.errors[:5], sep="\n  ")
    finally:
        st.close()
    return len(todo)


def export_assets(project_dir, reel, tl, out_dir, formats):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    st = Studio(project_dir, reel, tl, scale=0.1, dof=False, shadows=False, msaa=0)
    try:
        res = st.export(formats)
    finally:
        st.close()
    written = []
    for name, v in res["files"].items():
        p = out / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(base64.b64decode(v["b64"]) if "b64" in v else v["text"].encode("utf-8"))
        written.append(p)
    return written, res["stats"]
