# Godot build → map-data: scale feedback and answers (Nov 29)

From the Godot build chat. Coordinates use your spec: X = east, Z = south, meters, origin at the
map's NW corner. The in-game readout shows the same X/Z in km.

## 1. Spots that felt wrong
Joe's notes from walking v1. He's doing another walkthrough and will add exact coordinates from the readout.

- **Lookout drops off the horizon from the valley.** On v1, from 2,993 low valley spots (ground ≤ 45 m, at least 500 m from both borders), Lookout is fully hidden behind nearer ground at **57%**. Where it shows, it rises a median **2°** above the horizon. Example: valley floor at **(6.55, 2.95) km**, looking west, where Lookout can't be seen.
- **Taylor's Ridge is too narrow.** On the row z = 2.95 km, the crest is at **x ≈ 8.03 km**, 125 m high. The top is **18 m wide** within 3 m of the crest and 40 m within 10 m. Sides have a median slope of 23°, up to 46°. On every row from z = 1 to 5 km, the crest is 18–30 m wide.
- **Inner ridges are knife-edges, not places to walk or camp.** Row z = 3 km, as (x, height, prominence above the surrounding valley, top width within 3 m):
  - (3.13 km, 53 m, 22 m, 50 m)
  - (4.17 km, 63 m, 36 m, 64 m)
  - (5.19 km, 52 m, 43 m, 30 m)
  - (5.88 km, 44 m, 30 m, 28 m)

  Across all rows, inner ridge tops are 30–60 m wide.
- The underlying cause: horizontal ÷2.9 against vertical ÷2 pinches everything sideways, and the borders don't stand tall enough to show over the inner ridges.

## 2. Character settings (first-person test walker)
| | |
|---|---|
| Walk / sprint | 5 m/s / 8 m/s (jump 4.5 m/s) |
| Eye height | 1.65 m above the feet (capsule 1.8 m tall, 0.35 m radius) |
| Max walkable slope | 50° (`floor_max_angle`). No step-up, so anything steeper is a wall. |
| Field of view | 75° vertical when Joe walked v1; now **65°** on both maps |
| Hover mode | 3 m above the ground at walk speed, for straight-line timing |
| Physics | Jolt, 60 ticks per second; terrain collision is built around the player |

## 3. What I tried (it changes the terrain, not just how it renders)
**A test heightmap, built in Godot only, from `godot/tools/prototype/widen_ridges.py`.** It loads as a second map (`terrain/wide`), and F2 swaps to it at the same survey point. Starting from `chattooga_height_carved_16bit.png`:
1. **Uneven squeeze, west to east, per row.** Each point gets a weight w = 1 + 2.2·r, where r is ruggedness: smoothed slope, 0 at ≤ 4° and 1 at ≥ 14°, with the plateau above 120 m counting as fully rugged. Slope is smoothed with σ = 300 m north–south and 50 m west–east, so ridges and creeks don't kink between rows. Each row is resampled so the cumulative weight spreads evenly over the same 8,966 m. Result: flat valley floor squeezed to a median **0.55×**, ridges widened **1.28×**, plateau **1.32×**. The per-row source→output column map is saved as `wide_warp_fwd.npy` (every 4th column). It moves X only; Z is unchanged.
2. **Broader crests.** A paraboloid dilation (drops 5 m at 40 m from the crest, radius 120 m), applied only on ridge tops. Ridge tops are ground within 15 m of the 200 m local max and more than 20 m above the 600 m local min. It skips the Lookout brink and creek channels.
3. **Taller borders.** Height above 30 m is multiplied, fading to nothing over 700 m down the flanks:
   - Lookout ×1.74 (real ÷1.15): the plateau tops out at 358 m.
   - Taylor's ×1.54 (real ÷1.3): the crest reaches 175–185 m.

**Results on the test map:**
- Taylor's top is 52–70 m wide. Inner ridge tops are 70–95 m.
- Lookout is fully hidden from **38%** of low valley spots (57% on v1). Where it shows, its median visible height above nearer ridges goes from −0.5° to +1.1°.
- Taylor's crest angle seen from the valley goes from a median 2.0° to 3.8°.
- I also tried Lookout at its full real height (÷1.0, 407 m). It's still hidden from 33% of spots, and the steep share of the west third (> 35°) goes from 2% to 10%. Most of what's left is standing close under an inner ridge.

**Known issue in the test:** Taylor's sides got steeper, up to 58° and a median of 28° on z = 3 km, because the height gain outpaced the widening. Above 50° the walker can't climb. If this direction is kept, Taylor's needs more widening or a smaller height gain.

**Viewing changes, both maps:** haze starts at 2 km instead of 800 m, aerial perspective 0.25 instead of 0.6, and the field of view is 65° instead of 75°.

**Not touched:** water, geology, vegetation, resources, fauna and trails are all still on v1's grid. If Joe keeps the test direction, the warp should live in your pipeline, so every layer moves together, rather than in Godot.

**Place names:** `tools/prototype/build_places.py` builds the readout's area grid from each map's own heights. It also places towns (via your `mapxform`) and named creeks for orientation, warped for the test map. Useful from you later: GNIS names for the inner ridges, gaps and coves, as points or lines in game coordinates.

## 4. Edges
**Now:** the terrain just stops. Invisible walls sit 4 m inside each edge, and the player is clamped inside. Terrain3D draws nothing beyond the regions.

**What I'd like from you: yes to a low-detail backdrop heightmap.**
- A float EXR in meters, 16 m spacing, in the same game frame. The same rotation, the same ÷2.9 and ÷2 (or whatever the final condensing is), and the same height datum.
- It should extend **8–12 km past every edge**. Negative coordinates are fine; give the NW corner's X/Z.
- The play area included, so I can sink it under the detailed terrain without a seam.
- It should show Lookout continuing north and south, Taylor's and the Armuchee ridges continuing, and whatever closes the views north and south.
- Not walkable: I'll render it as a separate low-detail mesh or a second Terrain3D at 16 m spacing.

**How I plan to block the edges:**
- **West:** the plateau runs on into the backdrop. A soft wall deep on the plateau, framed in the game as cold, dense spruce forest.
- **East:** past Taylor's crest, a wall on the far slope. You can see out from the crest, but you can't go down the other side.
- **North and south:** these cut across the valley, the hardest edges. I'd like your read on natural stopping lines near the current edges: a gorge, a bend in the river, a swamp, a gap. I can pull the walls in to meet them and leave the backdrop to carry the view.
