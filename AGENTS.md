# AGENTS.md — instructions for AI agents

This repository is an agent skill. Read `SKILL.md` first; it is the single source of truth.

## Quick start (shell access required)
```bash
pip install -r requirements.txt && playwright install chromium
python scripts/reel.py doctor              # must show WebGL 2.0 and ffmpeg ok
python scripts/reel.py init projects/demo  # copy the finger example
python scripts/reel.py voice projects/demo --mock
python scripts/reel.py render3d projects/demo --scale 25 --frames 250 850
python scripts/reel.py export projects/demo   # GLB/glTF/OBJ/STL + validation
python scripts/reel.py preview projects/demo  # interactive 3D HTML
```

## Rules
1. Never use Blender. All geometry is procedural Three.js (`web/geometry.js`).
2. Never substitute a 2D image for a model. Call an asset finished only after `export` produced files **and** `validate` passed.
3. Look at rendered stills before a full render.
4. Run long commands (`render3d`, `film`) in the foreground; split with `--frames` / `--step` if the host has a time limit.
5. Do not claim features that are not implemented: skeletal rigging, skinning, blend shapes, lip-sync and FBX export are **not** supported.
