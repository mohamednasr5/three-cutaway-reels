<div align="center">

# three-cutaway-reels

**Procedural 3D “go inside it” cutaway reels with Egyptian Arabic voice-over — built on Three.js, no Blender.**

Real 3D geometry · PBR materials · GLB / glTF / OBJ / STL export · interactive 3D preview · agent-ready skill

![demo](docs/demo.gif)

⭐ **If you find this project useful, please give it a star — it helps more people discover it!** ⭐

Developed and programmed by **Eng. Mohamed Hammad** · [Facebook](https://www.facebook.com/en.mohamed.nasr)

</div>

---

## What is it?

`three-cutaway-reels` turns a short JSON description into a vertical (1080×1920) educational reel in which a 3D subject
(a finger, an organ, an animal, a car, a building…) is shown from the outside and then cut open layer by layer while a
Gemini voice explains it in Egyptian Arabic. Everything is generated from code: **no Blender, no manual modelling.**

It is also a small **procedural 3D asset studio**: the same scene definition is exported as real, validated 3D files.

## Highlights

- **Blender-free.** Procedural `BufferGeometry` (ellipsoid, box, cylinder, torus, variable-radius tube, bone, model import) rendered with Three.js in headless Chromium (WebGL2). Uses your GPU when present, software GL otherwise.
- **Voice first, picture second.** Each narration line is synthesised, its real duration measured, and every camera move, layer reveal, caption, countdown and HUD number is derived from that timeline.
- **Cutaway reveal system.** Per-layer show ranges, ghosting, scan-style sweeps and travelling light pulses (nerves, blood, current).
- **Realism toolkit.** PBR (`MeshPhysicalMaterial`), SSS-style shading, procedural bump and fingerprint ridges, colour variation, depth of field, soft shadows, AgX tone mapping, film grain and vignette.
- **Exports real 3D files.** GLB, glTF, OBJ + MTL, STL, a baked normal-map PNG and a camera fly-through animation clip — with a built-in validator.
- **Interactive preview.** One self-contained `preview.html`: orbit, zoom, toggle layers, play the cinematic timeline, download models.
- **Reel HUD.** Title header, circular countdown ring, growing numbered step bar, synced Arabic captions, outro card.

## Compatibility with AI agents

Designed to be driven by AI agents. It follows the `SKILL.md` / `AGENTS.md` convention and only needs shell access, so it is
intended for use with **Instinct, Muse, Dot, Core** and most AI coding and automation agents (for example Claude, Claude Code and
similar tools). Point your agent at `SKILL.md` (full workflow) or `AGENTS.md` (quick rules).

> Compatibility means “any agent that can read these files and run shell commands”. Behaviour depends on the agent platform you use.

## Quick start

Requirements: Python 3.9+, `ffmpeg`, Chromium via Playwright.

```bash
git clone https://github.com/<your-username>/three-cutaway-reels.git
cd three-cutaway-reels
pip install -r requirements.txt
playwright install chromium

python scripts/reel.py doctor                       # checks ffmpeg, Arabic text shaping, WebGL
python scripts/reel.py init projects/finger         # copies the finger example
python scripts/reel.py voice projects/finger --mock # silent dry run (no API key needed)
python scripts/reel.py render3d projects/finger --scale 25 --frames 250 850   # quick stills
python scripts/reel.py preview projects/finger      # interactive 3D page
python scripts/reel.py export projects/finger       # GLB/glTF/OBJ/STL + validation
```

For a real voice: `export GEMINI_API_KEY=...` then `python scripts/reel.py voice projects/finger`.
Full video: `render3d` → `film`.

## Commands

| Command | Purpose |
|---|---|
| `init DIR` | New project from the finger example |
| `check DIR` | Validate `reel.json` |
| `voicetest "text"` | Audition the voice |
| `voice DIR [--mock]` | Synthesize audio and build `timeline.json` |
| `render3d DIR` | Render frames (`--scale`, `--step`, `--frames`, `--msaa`, `--no-dof`, `--no-shadows`, `--fmt`) |
| `hudstill DIR t…` | Preview the HUD at given seconds |
| `film DIR` | Compose `final.mp4` |
| `export DIR` | Export GLB, glTF, OBJ+MTL, STL and validate |
| `validate FILE` | Structural check of a GLB/glTF |
| `preview DIR` | Build the interactive 3D page |
| `doctor` | Environment check |

## Preview

![preview](docs/preview-ui.png)

## Project structure

```
SKILL.md        full agent workflow         AGENTS.md   short agent rules
scripts/        reel.py, studio.py, make_preview.py, validate_glb.py, gemini_tts.py
web/            Three.js engine: geometry, materials, scene, exporters, render page, vendored three.js r170
references/     realism guide, voice style, subject notes
templates/      reel.example.json (a complete 7-step finger reel)
assets/fonts/   Tajawal (OFL)
```

## Honest limitations

- Not supported yet: skeletal rigging, skinning, facial blend shapes, lip-sync, **FBX export**.
- Reveal / sweep / pulse / SSS effects exist in the render and preview; the exported GLB carries PBR materials, a baked normal map and a camera clip (outer skin is exported as a see-through shell).
- Without a GPU, rendering is slow (about 0.7 s/frame at 270×480; full 1080×1920 is much slower). Use `--scale`, `--step` and `--no-dof` while iterating.
- Procedural layers give a clean anatomical-illustration look. Import real models with `builder: "import"` for more realism and respect their licenses.
- Gemini TTS is a preview model and can rate-limit or misread a line; re-run that line.

## Contributing

Pull requests are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md). Good first topics: rigging and skinning, FBX export, new subject presets, more languages.

## License

MIT © 2026 Eng. Mohamed Hammad. Third-party components are listed in [NOTICE.md](NOTICE.md).

---

<div align="center">

**Developed and programmed by Eng. Mohamed Hammad** — [facebook.com/en.mohamed.nasr](https://www.facebook.com/en.mohamed.nasr)

⭐ Enjoyed it? **Star the repo** and share it with someone who makes educational content. ⭐

</div>
