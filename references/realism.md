# Making 3D look real (Three.js / WebGL)

## Realism comes from: correct proportions → correct materials → imperfection → lens → light → grade
1. **Proportions & scale**: use real dimensions from `subjects/*.md`. Work in consistent units (the example: 1 unit = 1 cm).
   Wrong proportions can't be saved by materials.
2. **Silhouette first**: block the form with few polygons, then dense procedural geometry (64x32 spheres) or tubes with per-point radius.
   Round every hard edge: bevel (0.02-0.05 × part size). Perfect CG edges are the #1 "fake" tell.
3. **Materials (MeshPhysicalMaterial + injected shader; presets in `web/materials.js`)**
   - Living tissue needs **subsurface scattering** (weight 0.2-0.5, radius R>G>B: red travels furthest) - skin, fat,
     nail, cartilage, organs. Without SSS everything looks like plastic.
   - **Two roughness scales**: base roughness 0.3-0.5 + noise bump for pores/grain. Never roughness 0 or 1.
   - Wet things (eyes, tendons, organs, cartilage): add **Coat** 0.4-1.0. Dry matte: Sheen for velvet/fur.
   - Metals: Metallic 1, roughness 0.2-0.4, and **always something to reflect** (area lights / HDRI).
   - Car paint: base + Coat 1.0 + flake noise in the normal. Glass: Transmission 1, IOR 1.45, thin real geometry.
   - Vary colour: multiply base colour by a low-contrast noise (scale 3-8) so no surface is a flat tone.
4. **Imperfection**: tiny bevel wear, slight asymmetry (±3%), fingerprints/dust on glossy parts, vein/blotch variation on skin, scratches on metal.
5. **Camera is the realism multiplier**: physical lens (35-85 mm), **depth of field** (BokehPass, f/2.8-5.6, auto-focused on the look target), slight handheld-free orbit. Macro for details.
6. **Light**: 3-4 area lights (key large & soft, rim cool for edge separation, fill warm/dim, plus a low accent).
   Large soft lights = soft realistic shadows. Add a dark gradient background; pure black reads as CG.
7. **Colour & finish**: AgX tone mapping (set; never plain sRGB for final), then film grain + vignette are built into the render's finish pass.
8. **Render**: 4x MSAA, soft PCF shadows, rect-area lights + room environment. Opaque layers switch to an opaque material at alpha 1 so depth sorting stays correct.

## Hair, fur, feathers, grass
Hair/fur: no strand system here - use many thin `tube` layers or imported hair-card meshes with the `fur` preset (sheen + fine bump). Feathers: model 3-5 feather types (rachis + vane with alpha texture or Geometry Nodes barbs),
place by region in code (small→large from head to tail). Never a single fur texture on a sculpt.

## Asset sources (when procedural is not enough) - check each licence
- **Z-Anatomy / BodyParts3D** (open human anatomy atlas models; CC-BY-SA) - full body, organs, muscles, bones.
- **Sketchfab** (filter: downloadable, CC-BY/CC0), **Fab/Quixel** (scans, materials), **Poly Haven**
  (CC0 HDRIs, textures, models), **ambientCG** (CC0 PBR textures).
- Import with `builder: "import"` (`path`, `pos`, `scale`); then give each imported part its own layer so the reveal/
  ghost system still works (split by part or use several imports). Retopo/cleanup is the user's call.
- Credit CC-BY assets in the caption/description.

## "Why does it look fake?" fixes
| Symptom | Fix |
|---|---|
| Plastic skin | add SSS + pore bump + colour variation + lower specular |
| Too clean / CG | bevels, asymmetry, dust, grain |
| Flat | rim light, DOF, background gradient, atmospheric depth |
| Overexposed pale | lower light intensity (reel.json `lights[].intensity`), AgX |
| Speckled bump | lower bump strength in the preset; raise `--scale`/`--msaa` |
| Layers z-fighting | offset surfaces ≥ 0.02 × scale or separate by radius |
| Floating objects | add contact shadow / floor plane with soft reflection |
