# Directing the "go inside it" shot

## Story shape of every reel (45-75 s)
`hook` (whole object, slow orbit) → steps **outside → inside → deepest** → `outro` (pull back, whole object again).
Each step reveals exactly ONE new thing and the camera goes to it. 5-8 steps. The viewer must be able to say
"that is a finger / camel / bird" from the hook frame alone: lead with the recognisable silhouette and surface.

## Layering recipe
Order layers outer→inner and give every layer a `show` range:
1. Outer surface (skin / fur / feathers / paint / facade) - visible in `hook` through its own step, then `ghost` 0.05-0.1
   so the silhouette stays as context ("glass shell").
2. Each inner system appears at its step (`fade` 0.6 s dissolve), stays through the next step if it relates to it,
   then ghosts to 0.12-0.35.
3. The deepest structure (bone / engine block / foundation) can use `sweep` (a scan line travelling along the axis).
4. `outro`: re-show the outer surface (full) as the closing hero.
Never show more than 3 systems at full opacity at once; ghost the rest.

## Camera language (set per segment id)
- hook: 18-22 units from subject, lens 50, `orbit` 20-30°.
- surface detail step: macro, lens 85-90, `fstop` 2.8-3.2 (shallow depth of field sells "real"), distance ≈ 10×subject detail.
- inside steps: lens 60-70 from 3/4 angle, `orbit` 15-30° so parallax shows depth (orbit is the cheapest depth cue).
- Switch sides between steps (front → back → side) so layers read from the angle where they are clearest.
- `move` 1.0-1.2 s; the camera starts travelling 0.15 s BEFORE the voice line (anticipation) and arrives while the
  noun is being spoken. Don't cut; always dolly.
- Keep the subject filling 55-75% of the frame height; vertical format favours tall subjects (finger, tower, giraffe).
  Wide subjects (car, camel): rotate the subject so its long axis follows the frame diagonal, or crop to the part
  being explained.
- Leave the top 520 px (HUD) and bottom 640 px (captions + Reels UI) free of key content: keep the subject's focus
  in the middle ~45% of the frame height.

## Making "inside" feel like an anatomy fly-through
- Reveal by dissolve + ghost, not by hard deletion.
- Use `pulse` on nerves / blood / electricity so the inside looks alive.
- Scale cue: one familiar object or a thin measurement tick in frame in the first inside shot.
- Colour code consistently: arteries red, veins blue, nerves yellow, tendons/ligaments white, bone ivory,
  cartilage pale blue, muscle deep red, fat yellow.
- Slow orbit continues inside the segment (`orbit` ≥ 15°) - a static inside shot looks like a diagram.

## Sync checklist
- Everything keyed from `timeline.json`; never edit times by hand. Change text → re-run `voice` → re-render.
- Reveal starts 0.05 s before segment start; HUD number pops exactly at segment start; outro card on first word.
- After `voice`, if a step is longer than ~10 s, split it (viewers leave).
