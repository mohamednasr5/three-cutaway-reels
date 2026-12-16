# Vehicles (cars, motorbikes, planes, trains)

## Typical car dimensions
Length ≈ 4.5 m, width ≈ 1.8 m (without mirrors), height ≈ 1.45 m, wheelbase ≈ 2.7 m, wheel Ø ≈ 0.65 m, tyre
section 205/55 R16. Use real blueprints (front/side/top) as image planes and match them.

## Reveal order
Paint/body → glass & lights → wheels/tyres/brakes → interior → **powertrain** → chassis/suspension → electrical.
- Petrol engine (4-stroke): intake → compression → power → exhaust. Parts: block, pistons, connecting rods, crankshaft,
  camshaft(s), valves, spark plugs, intake & exhaust manifold, oil sump, timing belt/chain. Pulse (`pulse` on the
  fuel/air path) and animate pistons by driving Z with `sin` of frame.
- EV: floor battery pack (cells → modules → pack), inverter, motor(s), reducer, charge port, thermal loop.
- Brake: disc, caliper, pads, hydraulic line (pedal → master cylinder → caliper).
- Tyre: tread, belts (steel), carcass plies (textile), bead (steel wire), inner liner, sidewall.

## Modelling & look
Panel gaps 3-5 mm, bevelled edges, **car paint** = base + Coat 1 + flake bump; chrome = metallic 1 rough 0.05;
rubber = rough 0.7 with a fine bump; glass thin real thickness. Studio look: large soft box overhead + two strip
lights for reflections, dark glossy floor with reflection. Cutaway: ghost the body panels (`ghost` 0.06) and show
the mechanicals with metal/steel/aluminium variety (never one grey).
Vertical framing: 3/4 front view rotated so the car runs along the diagonal, or focus on one assembly (engine bay).
