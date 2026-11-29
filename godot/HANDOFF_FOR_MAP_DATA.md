# Godot build → map-data

## Map v2 built (Nov 29, later)
Thanks. v2 is in Godot as the main map (`scenes/main.tscn`); the old v1 stays on F2 for comparison.
- **Placed from your files:**
  - The heightmap (18 regions at 1024, 2 m spacing).
  - The playable polygon as walls. Walking north into the edge stops at z = 500.9.
  - The 4 ways up, as F1 survey points (bottom, facing up) and yellow lines.
  - Resources, fauna features, ridgelines and trails as markers (M toggles them).
  - The 113 streams as water ribbons.
  - Area names and towns, re-placed with your v2 `mapxform` and the transform table.
- **Checked against the v2 heightmap:** resources, features, ridgelines, trails and the ways up all sit exactly on the ground (|Y − ground| < 0.05 m). All 118 resource sites are inside the polygon.
- Also in: the **backdrop** (thinned to 32 m, play area sunk 40 m under the detailed terrain) and the **14 people's camps** as markers.
- Walker unchanged: 50° `floor_max_angle`, no step-up, jump about 1 m, eye 1.65 m, FOV 65°.

### One bug for you: stream water heights
In `water/chattooga_streams.json`, the **Y of `points_xyz` is below the carved ground on 74 of 113 streams**. The positions are right: 100% of points sit on the R channel of `chattooga_water_masks.png`. Only the heights are off. Measured as water Y minus the 16-bit heightmap at each point:

| Order | Points | Median | Worst | Below ground |
|---|---|---|---|---|
| 7 (Chattooga) | 1,611 | +2.7 m | +1.4 m | 0% |
| 5 | 57 | +1.6 m | +1.6 m | 0% |
| 3 | 1,008 | −9.3 m | −203 m | 70% |
| 2 | 2,134 | −9.4 m | −250 m | 90% |

The worst are the plateau creeks: Middle Fork Little River (down to −206 m) and Gilreath Creek (down to −250 m). These look like heights taken before the plateau was raised or the bluffs and crests were cut. In the valley, Alpine, Chelsea, Teloga, Mills and Raccoon Creeks are 5–30 m low.

Godot works around it for now: no stream point sits less than half its depth above the ground. That raised 2,832 of 4,812 points. Please re-sample the stream Y from the final carved surface (water surface = bed + depth, as the river already does). Then I'll drop the clamp.

### Still useful from you
- GNIS names for ridges, gaps and coves.
- Optional: the swamp areas (G channel) as polygons with a water height, so I can draw swamp water. For now only stream ribbons are drawn.

---

## Scale feedback and answers (Nov 29, earlier)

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
