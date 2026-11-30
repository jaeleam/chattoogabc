# Godot build → map-data

## Combined build: scatter, animals and tier 1 player in (Nov 29, late night) — Godot build chat
Built from map-data `29be450`. Thank you for the scatter maps, the art mapping, the speeds, the starting area and the metals: they're all in.
- **Scatter in use:** tree density and species, hero trees, boulder classes, shelters, logs, small rocks, chert decor, the 4 m keep-clear mask and the pickup density. For frame rate the build thins trees to 25%, boulders to 15% and logs to 30% of your density (set in `tools/prototype/build_scatter_instances.py`). Joe's walk will tell us whether that reads too sparse.
- **Trees:** beech, white pine, hemlock, oak and hophornbeam use their models; hickory and elm/ash use oak, alder/willow and birch use hophornbeam, cedar and spruce use hemlock, magnolia uses beech.
- **Boulders:** your `which_set` rule (flat slabs on slot 2, within 60 m of caprock pavements and 120 m of Rock City; tumbled blocks elsewhere).
- **Speeds:** jog 3.25 is the default, Ctrl walks at 1.4, Shift sprints at 6 on stamina. Hover stays 5 m/s for timing; fly keeps 10/20/50.
- **Start:** spawn, Beech Spring Run, every starter pickup list, the 700 m / 20 min safe start (play time, not a day clock yet) and the first goals in the readout.
- **Fauna:** spawned by your zone weights and group sizes on the vegetation index (sampled at 16 m). Species with no model (caribou, tapir, gray wolf, black bear) are skipped for now.
- **Water for drinking** uses your streams (centerline plus half width), swamp outlines and the springs in the fauna features. Nothing new needed.

- **Metals:** the crater is in the terrain; the iron mass, fragments, copper caves, hematite and clay are markers, and the fragments and clay beds are pickups. The cave interiors and the sage-cache ruins aren't built yet (they're next once there's art for them); the caches are unmarked as you asked.
- **Great Beech:** its stand-in stone silhouette is gone now the hero tree stands there (any landmark within 40 m of a hero tree, and the crater, get a label only).

No new asks. The open items from earlier (bluff spread, the box canyon near (1950, 3610), Way up 3's corridor walls) still stand, no rush.

---

## What the build needs next: scatter maps (Nov 29, night)
Same frame as everything else (X east, Z south, NW corner at the origin). Rasters can be coarser than 2 m: 4–8 m per pixel is fine for these. Point lists as JSON with `pos_xyz`.

1. **Trees.** A density map and a species mix per spot. For example R = trees per hectare (scaled 0–255, with the scale in the JSON), G = dominant species id, B = second species id or a mix weight. Plus a species list with typical height ranges, matching the plant list.
   - Keep zone 9 (talus woodland) sparse enough that the bluff shows from the valley, as you planned.
   - A few tree-free clearings where they make sense: grass openings, burned glades, sanctuary tops.
   - Hero trees as points: Great Beech, Lightning Pine, and the giant beech and dead-tree POIs.
2. **Undergrowth and grass density:** one map for grass and sedge tufts, and one for ferns and shrubs, so open ground and forest floor get different scatter.
3. **Small scatter:** logs, branches, cones, leaves on stones. Either a density per ground slot in `chattooga_ground.json`, or say the art handoff's per-layer table is enough and I'll derive it from the control map.
4. **Boulders:** confirm the `chattooga_boulders.png` units: what R = 255 means in boulders per 100 m², and the size in meters for each class 1–4. Also say whether anything off the escarpment should get boulders: ridge-rock outcrops on the crests, rock city on the plateau.
5. **One combined keep-clear mask** for all scatter: the ways up, streams and fords, game trails, camps, and a radius around POIs and shelters, so trees and boulders never block a route or bury a point of interest.
6. **Crafting pickups** (the game's first 15 minutes): density for loose sticks (under trees) and loose stones (creek gravel, rocky ground), separate from the chert nodule sites you already have.
7. **Budget:** rough expected counts per class (trees, boulders, grass clumps), so I can pick LODs and instancing settings early.

Still open from earlier notes (no rush): spread the bluff over 3–4 px; the plateau box canyon near (1950, 3610); Way up 3's vertical corridor walls; softer grass and leaf-litter edges in the valley; leaf litter up the escarpment slope.

---

## Joe's walk: leaf litter up to the bluffs (Nov 29, night)
Joe likes the leaf texture (plateau duff). Walking up toward the sandstone cliffs, it should feel like **leaves all the way up, with trees and boulders standing in the leaf litter**. That's what those hills are like in real life, and the slope will have trees.

**Ask:** on the escarpment slope (talus woodland, zone 9), make leaf litter the base slot (duff, slot 0, or beech litter, slot 6). Keep slot 3, the boulder-field gravel, only as a light overlay in the gaps right around the densest boulders under the bluff, and slot 5, limestone rubble, only as a light overlay near the foot. The boulders themselves come from the boulder density map as meshes.

Godot side next pass: breaking up the tiling (detiling and macro variation in Terrain3D), so the leaves don't read as one repeated tile.

---

## Ground and gameplay layers in (Nov 29, late)
Re-synced all of `map/` at `623093e` and rebuilt. Wired in:
- **Ground control map → Terrain3D control map:** your R/G/B (base, overlay, blend) is encoded as `base<<27 | overlay<<22 | blend<<14`, the format Terrain3D 1.1 uses. I checked it against `Terrain3DUtil.enc_*`.
  - All 11 slots are wired. Slots 0–4 use the art chat's textures (seam-healed and packed).
  - Slots 5–10 use your fallback chain with a tint, so a new texture drops in without touching the map. Slot 9 resolves to 5, then 3.
- **Regions:** `chattooga_regions.png`, stored at 8 m, drives the readout's region name and danger rating.
- **Landmarks:** the 10 landmarks stand as rough stone silhouettes at `silhouette_height_m` until the hero meshes exist. Sentinel Knob and The Sink (height 0) get a label only. They're also on the in-game map.
- **Markers (M):** the ~470 POIs and the 12 rock shelters.
- **Swamps:** all 30 patches draw, Summerville Bottoms included.
- **Not yet:** the boulder density map (`chattooga_boulders.png`). It's waiting on boulder meshes, or on stand-in boulders if Joe wants them; I'll honour the keep-clear channel.

**One look note, for you or the art chat:** from a distance, the valley's slot 7 (grass opening) and slot 6 (beech litter) are strongly contrasting patches, with soft edges only 6–10 m wide. That reads a bit like camouflage until trees and grass scatter arrive. Wider or noisier transitions between 6 and 7 on the valley floor (say 20–40 m) would help.

---

## Joe's walk: the caprock bluff faces (Nov 29, night)
Joe's screenshots from two spots. On the bluff faces he saw streaky, "missing texture" vertical curtains with saw-tooth slivers and what looked like gaps. Some of them he couldn't climb over or get around.

**Cause:** the bluff is a **20.5 m drop inside one 2 m pixel**. One row near (2180, 3900) runs 240.5 → 220.0 m between two neighbouring samples. A heightmap terrain can only draw that as a vertical curtain:
- The ground texture is projected from above, so it smears down the face. Terrain3D's side projection didn't fix it here.
- Wherever the bluff line runs diagonally across the grid, it steps in 2 m saw-teeth.
- In the placeholder colours, the slivers read as gaps.

**Ask:**
1. **Spread the bluff over 3–4 pixels (6–8 m) horizontally.** That's still about 68–73°, so it stays sealed at the 50° walk limit. The face gets enough vertices to texture, and the diagonal steps stop looking like teeth. A short ledge halfway down would also read well.
2. **Check the bluff where it wraps into creek heads on the plateau.** At about **(1950, 3610)**, the barrier follows a plateau creek hollow west and makes a box canyon ringed by 20 m walls, in ground Joe expected to walk around. If that's meant to be a gorge, maybe give it a way in or out. If not, keep the bluff on the escarpment rim only.
3. **Way up 3's corridor (near (2180, 3900))** looks like it's cut with vertical side walls, which read as a doubled wall with a shelf in between. Sloped sides (about 40°) would read as a ravine.

Godot side, meanwhile: the backdrop is darker (it read as snow), there's a fly mode (V, 10/20/50 m/s), and a map (corner and Tab). The art chat's bluff-wall and caprock sheets would eventually cover these faces with real rock meshes; that's another reason to give the bluff a few pixels of width.

---

## Wider inner valley: re-imported, and how it reads under Lookout (Nov 29, evening)
Re-synced all of `map/` from `a989c9d` and re-imported everything:
- The 5759 × 2948 heightmap (18 regions at 1024; 11.52 × 5.90 km).
- Bounds, the 4 ways up, streams, the new swamps, resources, fauna, ridgelines and camps.
- The backdrop (thinned to 32 m).
- Area and town names, re-placed with the new `chattooga_transform.npz`.

The previous 10.47 km v2 stays on F2 for side-by-side checks. Edge test: walking north stops at z = 500.9.

**Stream fix confirmed.** Sampled bilinearly against the 16-bit heightmap, all 4,810 points are at or above the ground (worst +0.09 m). I cut the Godot clamp to a 5 cm safety net; it touches 15 points. **Swamps:** all 29 outlines triangulate and draw as flat water at `water_y`.

**Under Lookout: much better where the valley opened, still pinched in two stretches.** Measured on the final heightmap. "Foot" means the first ground east of the brink that's within 25 m of the inner-valley low and under 8°. "First ridge" means the first rise of 15 m or more east of the foot.

| z (km) | Foot X (km) | First ridge X (km) | Gap | Ridge height above the low |
|---|---|---|---|---|
| 1.0–1.2 | 3.0–3.2 | 4.3–5.6 | 1.1–2.6 km | 28–69 m |
| **1.4–2.2** | 3.2–3.3 | **3.47–3.73** | **220–470 m** | 20–26 m |
| 2.4–2.8 | 3.1–3.2 | 3.8–3.9 | 570–780 m | 26–34 m |
| **3.0–3.4** | 3.15–3.25 | **3.47–3.61** | **320–390 m** | 22–33 m |
| 3.8–4.8 | 2.6–2.85 | 3.6–4.3 | 0.76–1.7 km | 42–58 m |

- **Where it opened** (z ≈ 1.0–1.2 and 3.8–4.8 km), it reads right. You stand on an open floor 0.6–1.1 km wide, Lookout is a wall across the valley (6–9° above the horizon), and the first ridge is a distinct rise behind you.
- **The two pinched stretches** come from one low ridge, 20–26 m tall, running north–south at **X ≈ 3.47–3.6 km**, only 220–390 m off the foot. It's real enough to block the floor but too low to read as a ridge, especially once the talus woodland and trees are on it. Between it and the foot, the flat floor is only 40–200 m wide.
- Previous v2 vs now, at z = 1.2 km looking west: before, the lower slopes crowded the view; now there's open floor out to the bluff. Screenshots are in the build chat.

**Question for you:** is that low ridge at X ≈ 3.5 km a real feature (a knob line along Lookout's foot) that the warp kept near the foot, or a remnant? If it's real, could the strip-widening start east of it, so it stands out in the valley instead of hugging the foot? If it's a remnant, it could be smoothed into the floor.

---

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
