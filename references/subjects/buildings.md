# Buildings & structures (houses, towers, mosques, bridges)

## Real dimensions
Storey height ≈ 3.0 m (floor-to-floor), slab 15-25 cm, RC columns 30-60 cm (taller buildings bigger), beams ≈
depth span/12, walls 12-25 cm (brick), rebar cover 25-40 mm, door 2.1 × 0.9 m, stair riser ≈ 17 cm.

## Reveal order (build sequence = the story)
site/soil → excavation → **foundation** (isolated footings, raft or piles) → columns → beams & slabs (RC frame) →
masonry walls → stairs & **core** (lift shaft) → **MEP** (water, drainage, electrical, HVAC; colour pipes: blue cold
water, red hot, yellow gas/electric, grey drainage) → facade, windows → finishes → lit exterior (night hero shot).
Cutaway alternative: exterior → section plane slicing through → floors → structure → foundation.

## Modelling
- Modular: build one bay/floor, repeat with **Array** modifier / Geometry Nodes (floors, windows, balustrades).
- Bevel every edge (0.5-2 cm); real buildings have no razor edges.
- Rebar visible inside concrete: `tube` grid ghosted inside a translucent concrete box.
- Materials: concrete (rough 0.9 + noise bump + stains), brick (image or procedural brick node, mortar depth), glass
  (transmission + slight tint + reflections), plaster, steel, timber.
- Lighting: sun + sky (Nishita), golden-hour angle; interior spot lights for the night shot.
- Islamic architecture elements (when asked): dome on pendentives/squinches, drum, muqarnas, minaret (square base →
  octagon → cylinder), iwan, mashrabiya (lattice, repeat with Geometry Nodes), pointed/horseshoe arches. Get the
  proportion rules right rather than decorating.
Vertical reels: towers and minarets are ideal subjects; for wide buildings do a section "slice" moving upward.
