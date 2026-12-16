#!/usr/bin/env python3
"""3D explainer reel pipeline (vertical 1080x1920).

  reel.py init   DIR              new project from the finger example
  reel.py check  DIR              validate + estimate duration
  reel.py voice  DIR [--mock]     TTS per segment (Algieba) -> timeline.json + narration.wav
  reel.py render3d DIR [opts]     Three.js (WebGL, headless Chromium) render driven by timeline.json (base/f_XXXX.png)
  reel.py export DIR [--formats]  GLB / glTF / OBJ+MTL / STL + textures + camera clip -> DIR/export, then validate
  reel.py validate FILE.glb       structural check of a GLB/glTF (never claim an asset is done before this passes)
  reel.py preview DIR             self-contained interactive 3D preview page (orbit, layers, timeline, downloads)
  reel.py doctor                  check Python/ffmpeg/Chromium/WebGL
  reel.py hudstill DIR t1 t2 ..   PNG stills of HUD over the base frame (QA)
  reel.py film   DIR [opts]       HUD + base + audio -> final.mp4

The voice is generated FIRST; every on-screen event (camera, layers, HUD, card) is then
scheduled from the measured audio durations, which is what keeps sound and picture in sync.
"""
import argparse
import array
import glob
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
sys.path.insert(0, str(HERE))
import gemini_tts  # noqa: E402

RATE = gemini_tts.RATE


# ------------------------------------------------------------------ project io
def load(p):
    return json.loads((p / "reel.json").read_text(encoding="utf-8-sig"))


def segments(reel):
    segs = []
    if reel.get("hook"):
        h = reel["hook"]
        segs.append(dict(id="hook", kind="hook", n=0, label="", text=h["text"],
                         spoken=h.get("spoken", h["text"]), gap=h.get("gap")))
    for i, s in enumerate(reel["steps"], 1):
        segs.append(dict(id=str(i), kind="step", n=i, label=s["label"], text=s["text"],
                         spoken=s.get("spoken", s["text"]), gap=s.get("gap")))
    page = reel.get("page", "mohamed hammad")
    o = reel.get("outro", {})
    text = o.get("text") or f"تابع صفحة {page} علشان تشوف معلومات كتير"
    spoken = o.get("spoken") or f"تابع صفحة {reel.get('page_spoken', 'محمد حماد')} علشان تشوف معلومات كتير"
    segs.append(dict(id="outro", kind="outro", n=0, label="", text=text, spoken=spoken, gap=0))
    return segs


def chunks(text, max_len=46):
    parts = [p.strip() for p in re.split(r"(?<=[،,.؟?!…؛:])\s+", text) if p.strip()]
    out = []
    for p in parts:
        if out and len(out[-1]) < 16:
            out[-1] += " " + p
        else:
            out.append(p)
    final = []
    for p in out:
        while len(p) > max_len * 1.5:
            cut = p.rfind(" ", 0, max_len)
            if cut < 10:
                break
            final.append(p[:cut])
            p = p[cut + 1:]
        final.append(p)
    return final or [text]


def wav_dur(path):
    with wave.open(str(path), "rb") as w:
        return w.getnframes() / w.getframerate()


def estimate(reel):
    return sum(max(1.6, len(s["spoken"]) / 13.0) + 0.3 for s in segments(reel)) + 1.7


# ------------------------------------------------------------------ commands
def cmd_init(a):
    d = Path(a.dir)
    d.mkdir(parents=True, exist_ok=True)
    src = SKILL / "templates" / "reel.example.json"
    if (d / "reel.json").exists() and not a.force:
        sys.exit("reel.json exists (use --force)")
    shutil.copy(src, d / "reel.json")
    print(f"created {d}/reel.json  -> edit it, then: reel.py check {d}")


def cmd_check(a):
    d = Path(a.dir)
    r = load(d)
    probs = []
    for k in ("title", "topic", "steps"):
        if not r.get(k):
            probs.append(f"missing '{k}'")
    ids = ["hook"] + [str(i) for i in range(1, len(r.get("steps", [])) + 1)] + ["outro"]
    cams = r.get("scene", {}).get("camera", {})
    for k in cams:
        if k not in ids:
            probs.append(f"camera key '{k}' is not a segment id {ids}")
    for l in r.get("scene", {}).get("layers", []):
        for pair in l.get("show", []):
            for x in pair:
                if x not in ids:
                    probs.append(f"layer {l.get('id')} references unknown segment '{x}'")
    est = estimate(r)
    print(f"segments: {len(ids)}  estimated duration ~{est:.0f}s (real value comes after `voice`)")
    if est > 90:
        probs.append("longer than 90s: trim steps (Reels retention drops fast)")
    for s in segments(r):
        if len(s["spoken"]) > 230:
            probs.append(f"segment {s['id']} is long ({len(s['spoken'])} chars): split it")
    print("OK" if not probs else "\n".join("! " + p for p in probs))


def layout_timeline(r, segs, durs):
    """segments + measured durations -> timeline dict (also used for silent mock previews)."""
    gap = r.get("gap", 0.28)
    lead = r.get("lead_in", 0.4)
    tail = r.get("tail", 1.2)
    t = lead
    for s, dur in zip(segs, durs):
        s["start"], s["end"] = round(t, 3), round(t + dur, 3)
        cs = chunks(s["text"]) if s["kind"] != "outro" else [s["text"]]
        wts = [max(4, len(c)) for c in cs]
        tt, caps = s["start"], []
        for c, wgt in zip(cs, wts):
            seg_t = dur * wgt / sum(wts)
            caps.append([round(tt, 3), round(tt + seg_t, 3), c])
            tt += seg_t
        s["caps"] = caps
        t = s["end"] + (s["gap"] if s["gap"] is not None else gap)
    fps = r.get("format", {}).get("fps", 30)
    total = math.ceil((segs[-1]["end"] + tail) * fps) / fps
    fmt = r.get("format", {})
    return dict(fps=fps, w=fmt.get("w", 1080), h=fmt.get("h", 1920), total=total,
                ids=[s["id"] for s in segs], segments=segs)


def mock_timeline(r):
    segs = segments(r)
    durs = [len(gemini_tts.mock_pcm(s["spoken"])[0]) / 2 / RATE for s in segs]
    return layout_timeline(r, segs, durs)


def load_timeline(d, r=None):
    p = d / "timeline.json"
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8")), False
    print("! no timeline.json yet -> using a silent MOCK timeline (run `voice` for real timing)")
    return mock_timeline(r or load(d)), True


def cmd_voice(a):
    d = Path(a.dir)
    r = load(d)
    v = r.get("voice", {})
    voice = v.get("name", gemini_tts.DEFAULT_VOICE)
    model = v.get("model", gemini_tts.DEFAULT_MODEL)
    style = v.get("style")
    (d / "audio").mkdir(exist_ok=True)
    segs = segments(r)
    durs = []
    for i, s in enumerate(segs):
        wp = d / "audio" / f"{s['id']}.wav"
        if a.mock:
            pcm, _ = gemini_tts.mock_pcm(s["spoken"])
        else:
            if i and a.delay:
                import time
                time.sleep(a.delay)
            pcm, _ = gemini_tts.synth(s["spoken"], voice, model, style, d / "audio_cache")
        with wave.open(str(wp), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(RATE)
            w.writeframes(pcm)
        durs.append(wav_dur(wp))
    tl = layout_timeline(r, segs, durs)
    for s in segs:
        print(f"  {s['id']:>5}  {s['start']:7.2f}s -> {s['end']:7.2f}s  ({s['end'] - s['start']:.2f}s)")
    (d / "timeline.json").write_text(json.dumps(tl, ensure_ascii=False, indent=1), encoding="utf-8")
    build_narration(d, tl, sfx=not a.no_sfx)
    print(f"total {tl['total']:.2f}s  -> {d/'timeline.json'}, {d/'narration.wav'}")


def whoosh(dur=0.7, amp=0.22):
    n = int(dur * RATE)
    out = array.array("h", [0]) * n
    y = 0.0
    rnd = random.Random(7)
    for i in range(n):
        x = i / n
        env = math.sin(math.pi * x) ** 2
        coef = 0.03 + 0.5 * x
        y += coef * (rnd.uniform(-1, 1) - y)
        out[i] = int(32767 * amp * env * y * 2.2)
    return out


def ding(dur=0.9, amp=0.2):
    n = int(dur * RATE)
    out = array.array("h", [0]) * n
    for i in range(n):
        t = i / RATE
        env = math.exp(-t * 5.5) * min(1, t / 0.005)
        s = math.sin(2 * math.pi * 880 * t) + 0.5 * math.sin(2 * math.pi * 1318.5 * t)
        out[i] = int(32767 * amp * env * s / 1.5)
    return out


def build_narration(d, tl, sfx=True):
    total = int(math.ceil(tl["total"] * RATE)) + RATE
    buf = array.array("h", bytes(total * 2))

    def mix(samples, at):
        o = int(at * RATE)
        for i, v in enumerate(samples):
            j = o + i
            if 0 <= j < total:
                s = buf[j] + v
                buf[j] = 32767 if s > 32767 else -32768 if s < -32768 else s

    for s in tl["segments"]:
        with wave.open(str(d / "audio" / f"{s['id']}.wav"), "rb") as w:
            a = array.array("h")
            a.frombytes(w.readframes(w.getnframes()))
        mix(a, s["start"])
    if sfx:
        wh, dg = whoosh(), ding()
        for s in tl["segments"]:
            if s["kind"] == "step":
                mix(wh, max(0, s["start"] - 0.12))
            elif s["kind"] == "outro":
                mix(dg, s["start"])
    with wave.open(str(d / "narration.wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(buf[: int(math.ceil(tl["total"] * RATE))].tobytes())


def cmd_render3d(a):
    import studio
    d = Path(a.dir)
    r = load(d)
    tl, _ = load_timeline(d, r)
    out = d / "base"
    if not a.frames:
        for f in glob.glob(str(out / "f_*.*")):
            os.remove(f)
    (out).mkdir(exist_ok=True)
    (out / "meta.json").write_text(json.dumps({"step": a.step}))
    studio.render_frames(d, r, tl, out, scale=a.scale / 100.0, step=a.step, frames=a.frames,
                         dof=not a.no_dof, shadows=not a.no_shadows, msaa=a.msaa, fmt=a.fmt)
    print(f"frames -> {out}")


def cmd_export(a):
    import studio
    import validate_glb
    d = Path(a.dir)
    r = load(d)
    tl, _ = load_timeline(d, r)
    out = Path(a.out) if a.out else d / "export"
    files, stats = studio.export_assets(d, r, tl, out, a.formats)
    for p in files:
        print(f"  {p.relative_to(out)}  {p.stat().st_size / 1024:.0f} KB")
    print("stats:", stats)
    ok = True
    for p in files:
        if p.suffix in (".glb", ".gltf"):
            ok &= validate_glb.report(p)
    if not ok:
        sys.exit("validation FAILED - do not call this asset finished")
    print("validated OK")


def cmd_validate(a):
    import validate_glb
    sys.exit(0 if all([validate_glb.report(Path(p)) for p in a.files]) else 1)


def cmd_preview(a):
    import make_preview
    d = Path(a.dir)
    r = load(d)
    tl, mock = load_timeline(d, r)
    out = Path(a.out) if a.out else d / "preview.html"
    make_preview.build(r, tl, out, local=a.local)
    print(f"preview -> {out}" + ("  (mock timeline)" if mock else ""))


def cmd_doctor(a):
    import studio
    print("python", sys.version.split()[0])
    print("ffmpeg ", "ok" if shutil.which("ffmpeg") else "MISSING")
    try:
        from PIL import features
        print("Pillow raqm (Arabic shaping):", features.check("raqm"))
    except Exception as e:
        print("Pillow MISSING:", e)
    try:
        d = Path(__file__).resolve().parent.parent / "templates"
        reel = json.loads((d / "reel.example.json").read_text(encoding="utf-8-sig"))
        tl = mock_timeline(reel)
        st = studio.Studio(d, reel, tl, scale=0.05, dof=False, shadows=False, msaa=0)
        print("WebGL  ", st.info["gl"], "| layers:", len(st.info["layers"]))
        st.close()
    except Exception as e:
        print("WebGL/Chromium PROBLEM:", e)
        print("  fix: pip install playwright && playwright install chromium")


def make_hud(d):
    from hud import HUD
    return HUD(load(d), json.loads((d / "timeline.json").read_text(encoding="utf-8")), SKILL / "assets")


def placeholder(w, h):
    from PIL import Image
    im = Image.new("RGB", (w, h))
    px = im.load()
    for y in range(h):
        k = y / h
        c = (int(8 + 20 * k), int(14 + 40 * k), int(26 + 52 * k))
        for x in range(w):
            px[x, y] = c
    return im


def cmd_hudstill(a):
    from PIL import Image
    d = Path(a.dir)
    h = make_hud(d)
    tl = h.tl
    for t in a.times:
        i = int(round(t * tl["fps"]))
        base = None
        fs = sorted(glob.glob(str(d / "base" / "f_*.png")) + glob.glob(str(d / "base" / "f_*.jpg")))
        if fs:
            step = json.loads((d / "base" / "meta.json").read_text()).get("step", 1) if (d / "base" / "meta.json").exists() else 1
            idx = min(len(fs) - 1, i // step)
            base = Image.open(fs[idx]).convert("RGB").resize((tl["w"], tl["h"]))
        base = base or placeholder(tl["w"], tl["h"])
        base = base.convert("RGBA")
        base.alpha_composite(h.frame(t))
        out = d / f"still_{t:06.2f}.png"
        base.convert("RGB").save(out)
        print(out)


def has_filter(name):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True)
    return f" {name} " in r.stdout


def cmd_film(a):
    d = Path(a.dir)
    h = make_hud(d)
    tl = h.tl
    W, H, fps, total = tl["w"], tl["h"], tl["fps"], tl["total"]
    n = int(round(total * fps))
    out = Path(a.out) if a.out else d / "final.mp4"
    frames = sorted(glob.glob(str(d / "base" / "f_*.png")) + glob.glob(str(d / "base" / "f_*.jpg")))
    ext = "jpg" if frames and frames[0].endswith(".jpg") else "png"
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-"]
    if frames:
        step = 1
        mp = d / "base" / "meta.json"
        if mp.exists():
            step = json.loads(mp.read_text()).get("step", 1)
        cmd += ["-framerate", str(fps / step), "-pattern_type", "glob", "-i", str(d / "base" / f"f_*.{ext}")]
        vf = f"[1:v]scale={W}:{H}:flags=lanczos,fps={fps},format=rgba[bg];[bg][0:v]overlay=format=auto:shortest=1,format=yuv420p[v]"
    else:
        print("! no 3D frames in base/ -> using a plain placeholder background (sync/HUD test only)")
        src = (f"gradients=s={W}x{H}:c0=0x0a0f1c:c1=0x1b3a56:x0=0:y0=0:x1=0:y1={H}:r={fps}"
               if has_filter("gradients") else f"color=c=0x0f1a2c:s={W}x{H}:r={fps}")
        cmd += ["-f", "lavfi", "-i", src]
        vf = "[1:v][0:v]overlay=format=auto:shortest=1,format=yuv420p[v]"
    cmd += ["-i", str(d / "narration.wav")]
    if a.music:
        cmd += ["-stream_loop", "-1", "-i", a.music]
        af = ("[2:a]aresample=48000,aformat=channel_layouts=stereo,asplit=2[n1][n2];"
              f"[3:a]aresample=48000,aformat=channel_layouts=stereo,volume={a.music_db}dB[m];"
              "[m][n2]sidechaincompress=threshold=0.03:ratio=10:attack=15:release=350[dk];"
              "[n1][dk]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]")
    else:
        af = "[2:a]aresample=48000,aformat=channel_layouts=stereo,loudnorm=I=-14:TP=-1.5:LRA=11[a]"
    cmd += ["-filter_complex", vf + ";" + af, "-map", "[v]", "-map", "[a]",
            "-c:v", "libx264", "-crf", str(a.crf), "-preset", a.preset, "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.3f}", "-movflags", "+faststart", str(out)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for i in range(n):
            p.stdin.write(h.frame(i / fps).tobytes())
            if i % (fps * 5) == 0:
                print(f"\r  HUD {i}/{n}", end="", flush=True)
        p.stdin.close()
    except BrokenPipeError:
        pass
    rc = p.wait()
    print()
    if rc:
        sys.exit("ffmpeg failed")
    print(f"done -> {out}  ({total:.1f}s)")


def cmd_voicetest(a):
    pcm, _ = gemini_tts.synth(a.text, a.voice, gemini_tts.DEFAULT_MODEL, None, None)
    with wave.open(a.out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(pcm)
    print("wrote", a.out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="c", required=True)
    s = sp.add_parser("init"); s.add_argument("dir"); s.add_argument("--force", action="store_true"); s.set_defaults(f=cmd_init)
    s = sp.add_parser("check"); s.add_argument("dir"); s.set_defaults(f=cmd_check)
    s = sp.add_parser("voice"); s.add_argument("dir"); s.add_argument("--mock", action="store_true")
    s.add_argument("--no-sfx", action="store_true"); s.add_argument("--delay", type=float, default=0); s.set_defaults(f=cmd_voice)
    s = sp.add_parser("voicetest"); s.add_argument("text"); s.add_argument("--voice", default="Algieba")
    s.add_argument("--out", default="voicetest.wav"); s.set_defaults(f=cmd_voicetest)
    s = sp.add_parser("render3d"); s.add_argument("dir")
    s.add_argument("--scale", type=int, default=100, help="percent of 1080x1920 (use 25 for quick stills)")
    s.add_argument("--step", type=int, default=1, help="render every Nth frame (duplicated to full fps)")
    s.add_argument("--frames", type=int, nargs="*", help="1-based frame numbers (frame 1 = t 0)")
    s.add_argument("--no-dof", action="store_true"); s.add_argument("--no-shadows", action="store_true")
    s.add_argument("--msaa", type=int, default=4); s.add_argument("--fmt", default="png", choices=["png", "jpg"])
    s.set_defaults(f=cmd_render3d)
    s = sp.add_parser("export"); s.add_argument("dir"); s.add_argument("--out")
    s.add_argument("--formats", nargs="+", default=["glb", "gltf", "obj", "stl"], choices=["glb", "gltf", "obj", "stl"])
    s.set_defaults(f=cmd_export)
    s = sp.add_parser("validate"); s.add_argument("files", nargs="+"); s.set_defaults(f=cmd_validate)
    s = sp.add_parser("preview"); s.add_argument("dir"); s.add_argument("--out")
    s.add_argument("--local", action="store_true", help="reference vendored three.js (needs a local server) instead of the CDN")
    s.set_defaults(f=cmd_preview)
    s = sp.add_parser("doctor"); s.set_defaults(f=cmd_doctor)
    s = sp.add_parser("hudstill"); s.add_argument("dir"); s.add_argument("times", type=float, nargs="+"); s.set_defaults(f=cmd_hudstill)
    s = sp.add_parser("film"); s.add_argument("dir"); s.add_argument("--out"); s.add_argument("--music")
    s.add_argument("--music-db", type=float, default=-16); s.add_argument("--crf", type=int, default=18)
    s.add_argument("--preset", default="medium"); s.set_defaults(f=cmd_film)
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
