---
name: three-cutaway-reels
description: Create vertical (1080x1920) 3D "go inside it" explainer reels in Egyptian Arabic - realistic procedural 3D subjects built with Three.js (a finger, human organs, animals like a camel, birds, buildings, cars, any object) shown from outside, then cut open/zoomed inside layer by layer while a Gemini voice (Algieba, Egyptian colloquial) explains. Includes header with reel title + topic, circular countdown ring, numbered step bar that grows number by number, synced captions, and a fixed outro voice + on-screen card "تابع صفحة mohamed hammad". Use whenever the user asks for a 3D anatomy/cutaway/inside-of-X reel, Egyptian Arabic educational reel with 3D visuals, Three.js 3D reel (no Blender), or voice-synced explainer video. Not for 2D cartoon story reels.
---

# 3D Explainer Reel (Egyptian Arabic, vertical)
_Developed and programmed by Eng. Mohamed Hammad — https://www.facebook.com/en.mohamed.nasr — MIT licensed. Works with any agent that can read SKILL.md/AGENTS.md and run shell commands (Instinct, Muse, Dot, Core and most AI coding agents)._

## The one rule that makes sync work
**Voice first, picture second.** Each narration segment is synthesized separately, its real duration is measured, and
`timeline.json` is built from those durations. Camera moves, layer reveals, HUD numbers, captions, countdown and the
outro card are all computed from that timeline - never from guesses. Never hand-time anything.

## Pipeline
```
reel.json ──voice──► audio/*.wav + narration.wav + timeline.json
                         │
        render3d (Three.js/WebGL) ──► base/f_XXXX.png   (camera + layers driven by timeline)
                         │
   export ──► GLB / glTF / OBJ+MTL / STL (+validate)     preview ──► preview.html (interactive 3D)
                         │
                 film  ──► final.mp4   (HUD drawn per frame from timeline + base + audio)
```
Commands (all via `python scripts/reel.py`; paths relative to this skill):

| Step | Command |
|---|---|
| New project | `init DIR` (copies the finger example) |
| Validate | `check DIR` |
| Audition voice line | `voicetest "نص" --out t.wav` |
| Voice + timeline | `voice DIR` (needs `GEMINI_API_KEY`; `--mock` = silent dry run) |
| Check environment | `doctor` (ffmpeg, Pillow raqm, Chromium + WebGL) |
| Quick 3D stills | `render3d DIR --scale 25 --frames 91 361 901` (frame 1 = t 0) |
| Check HUD at times | `hudstill DIR 5 30 68` (overlays on base frame if present) |
| Full 3D render | `render3d DIR [--scale 100] [--step 2] [--msaa 4] [--no-dof] [--no-shadows] [--fmt jpg]` |
| 3D assets | `export DIR [--formats glb gltf obj stl]` (validates GLB/glTF automatically) |
| Validate a file | `validate model.glb` |
| Interactive preview | `preview DIR` -> one self-contained HTML (orbit, layer toggles, timeline, downloads) |
| Final video | `film DIR [--music file.mp3]` |

**No Blender, ever.** Rendering uses Three.js (vendored r170 in `web/vendor`) inside headless Chromium via Playwright
(`pip install playwright && playwright install chromium`). Uses the GPU if present, SwiftShader software GL otherwise.
Needs `ffmpeg`, Python 3.9+, `Pillow` (with raqm for Arabic shaping). Fonts (Tajawal, OFL) are bundled. Run `doctor` first.

## Rules for any 3D asset work
- Real geometry only: never a 2D image standing in for a model, never a fake preview. An asset is "done" only after
  `export` produced the files and `validate` passed. Say which checks ran.
- Z-up reel space is converted to glTF Y-up on export; STL stays Z-up. FBX is not supported (no Three.js exporter) - say so.
- Exported GLB carries PBR materials, a baked normal-map PNG and a camera fly-through clip; the shader-only effects
  (reveal/sweep/pulse/SSS) exist in the render and preview, not in the GLB. Outer skin exports as a 22% see-through shell.
- Characters with skeletons, skinning, blend shapes and lip-sync are NOT implemented in this skill. Don't claim them.

## Workflow when the user asks for a reel
1. **Subject + facts.** Read the matching file in `references/subjects/` (finger/human, animals, birds, buildings,
   vehicles, or `generic.md`). Pick 5-8 facts, each is one numbered step, ordered **outside → inside → deepest**.
   Only state facts you are sure of; no invented statistics.
2. **Write the script** following `references/voice-egyptian.md` (Egyptian colloquial, ~80-110 chars per step, a hook
   first, no فصحى, no numbers as digits in the spoken text).
3. **Design the 3D scene** following `references/cutaway-direction.md` and `references/realism.md`:
   layers list (outer → inner), a camera pose per segment id, lights. Real proportions from the subject file.
4. `init` → edit `reel.json` → `check`.
5. `voice` (real) → note the total duration. >90s? cut steps.
6. `render3d --scale 25 --frames ...` on one frame per segment; **look at the stills** and fix framing/materials
   before any full render. Then `hudstill`.
7. Full `render3d`, then `film`. Deliver `final.mp4` (and `reel.json` so they can tweak).

## reel.json essentials (see `templates/reel.example.json`, a complete 7-step finger reel)
- `title`, `topic`, `page` ("mohamed hammad"), `page_spoken` (Arabic spelling for the voice), `signature`
- `hook.text`, `steps[]` {`label` (short chip), `text` (caption), optional `spoken` (voice-only variant), `gap`}
- `outro` is fixed by default: voice says **تابع صفحة محمد حماد علشان تشوف معلومات كتير** while the card (page name,
  follow button, signature) pops in on the first word of that line, with a chime. Don't remove it unless asked.
- `voice`: `Algieba`, model `gemini-2.5-flash-preview-tts` (default). Style prompt is built in; override with `voice.style`.
- `scene.camera[segment_id]`: `pos`, `look`, `lens`, `fstop`, `orbit` (deg during the segment), `move` (s). Segment ids:
  `hook`, `1`..`N`, `outro`.
- `scene.layers[]`: `builder` (ellipsoid | tube | bone | cylinder | torus | box | import), `material` preset,
  `show` = list of inclusive `[from_id, to_id]` ranges, `ghost` (alpha left when hidden, keeps context),
  `fade` seconds, optional `sweep` (reveal travels along an axis like a scan), optional `pulse` (light travelling
  along nerves/blood/current).

## What is on screen (all automatic)
Header (title + "المعلومة عن: …") with the **circular countdown** at its left (ring + seconds left); under it the
**step bar**: each number pops in exactly when its narration starts and the line keeps growing toward the next number;
chip with the step label; captions chunked and timed from the audio; outro card. Safe zones respect Reels UI.

## Honest limits - tell the user
- Procedural layers give a clean, accurate **anatomical-illustration look**, not photoreal. For true realism import
  real models (`builder: "import"`, glb/gltf/obj/stl) - see `references/realism.md` "asset sources" - and keep the same
  layer/camera/timeline system.
- Software GL is slow at full size (measured ~0.7 s/frame at 270x480, ~2 s at 432x768 with MSAA+DOF+shadows; 1080x1920 is far
  slower). Use a GPU machine, `--step 2` (15 fps 3D, HUD stays 30), `--no-dof`/`--msaa 0`, and iterate at `--scale 25`.
- Bash tools that kill background jobs: run `render3d`/`film` in the foreground and split with `--frames`/`--step` if needed.
- Gemini TTS is a preview model: rate limits (use `voice --delay 8`), occasional bad reads -> re-run that line
  (cache is by text, so edit the text slightly or delete its cache file) and audition with `voicetest`.
- The outro line is always the same sentence by design.
