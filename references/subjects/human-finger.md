# Human body & the finger (worked example: templates/reel.example.json)

## Finger anatomy, outside → inside (use as steps)
1. **Skin & fingerprint** - epidermis (outer, dead keratin on top), dermis (nerves, vessels, sweat glands), hypodermis
   (fat). Friction ridges on the pad help grip and touch.
2. **Nail** - nail plate (dead keratinised cells) grows from the **matrix** under the cuticle; about 3 mm/month on
   fingers. The pale crescent is the lunula. Nail bed lies under the plate.
3. **Nerves & vessels** - two palmar digital nerves and two palmar digital arteries (one each side), dorsal veins.
   Pacinian corpuscles (pressure/vibration) and other receptors sit in the dermis/fat pad.
4. **Tendons** - NO muscle bellies inside the finger. Forearm/palm muscles pull long tendons: flexor digitorum
   profundus (to distal phalanx), flexor digitorum superficialis (splits, to middle phalanx), extensor on the back.
5. **Pulleys** - annular (A1-A5) and cruciate pulleys keep flexor tendons against the bone (prevents "bowstringing").
   A2 (proximal phalanx base) and A4 (middle phalanx) are the biggest.
6. **Bones** - 3 phalanges per finger (proximal, middle, distal); thumb has 2. Hand = 27 bones (8 carpals,
   5 metacarpals, 14 phalanges).
7. **Joints** - MCP, PIP, DIP (thumb: MCP, IP). Cartilage-covered ends, synovial fluid, collateral ligaments, volar plate.

## Index finger proportions (cm, adult): proximal ≈ 4.0, middle ≈ 2.4, distal ≈ 1.9, metacarpal ≈ 6.5; width ≈ 1.6-1.8
at the proximal phalanx, ≈ 1.4 at the tip. Fingertip pad is thick (fat pad) - keep it round, not conical.

## Other human subjects (same pattern: shell → systems → deepest)
- **Heart** (≈12 cm long, ≈300 g): pericardium → coronary arteries/veins on the surface → muscle (myocardium) →
  4 chambers, 4 valves → conduction (SA node → AV node → Purkinje; use `pulse` along it). Beats ~60-100/min at rest.
- **Eye**: eyelid/lashes → sclera/cornea → iris/pupil → lens (focus) → vitreous → retina (rods/cones) → optic nerve.
- **Brain** (≈1.3-1.4 kg): scalp → skull → meninges (dura, arachnoid, pia) → cortex lobes → deep structures
  (hippocampus, thalamus, brainstem).
- **Hand/arm**: skin → forearm flexor/extensor muscle bellies → tendons through the carpal tunnel → bones.
- **Skeleton**: 206 bones in an adult; femur ≈ 26% of body height; spine 33 vertebrae (7 cervical, 12 thoracic,
  5 lumbar, 5 fused sacral, 4 fused coccygeal).
- **Digestive**: mouth → oesophagus → stomach → small intestine (≈ 6 m in life) → large intestine (≈ 1.5 m).
Colour code: arteries red, veins blue, nerves yellow, tendons/ligaments white, bone ivory, cartilage pale blue,
muscle deep red, fat yellow. Skin thickness ≈ 1-2 mm average (fingertip epidermis thicker).

## Build notes
Skin & dermis: `tube` with per-point radii (rounded tip needs ~6 points in the first 1 cm) + `scale` for an oval section.
Bones: `bone` builder (waisted shaft + epiphyses). Vessels/nerves/tendons: `tube`. Pulleys: arch-shaped `tube`
over the tendon (an arc from one side of the bone to the other, not a full ring around the bone).
For the real thing use Z-Anatomy parts via `import` (see realism.md).
