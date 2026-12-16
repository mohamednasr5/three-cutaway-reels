# Contributing

Pull requests are welcome.

1. Fork, create a branch, keep changes focused.
2. Run `python scripts/reel.py doctor` and render at least one still (`render3d --scale 25 --frames 250`).
3. If you touch geometry or export code, run `python scripts/reel.py export <project>` and make sure validation passes.
4. Describe what you changed and attach a before/after image when visuals change.

Ideas: skeletal rigging & skinning, facial blend shapes, FBX export, more subject presets, more voices/languages.
