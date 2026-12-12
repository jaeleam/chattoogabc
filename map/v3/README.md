# map/v3: PULL (Joe switched the game to Map v3, Dec 12, 2026)
The game now runs this test patch (godot branch, `scenes/main_v3.tscn`). Map v2 under map/ stays in the repo for comparison (F2 in game).

## Test patch v0 (Dec 1): coast → Great Swamp → Beech Heart
Rebuild: `bash map/v3/pipeline/run_patch.sh` (after `map/pipeline/run_all.sh`). Preview: `v3_test_patch_preview.png`.
- **Frame:** the v3 map's own frame: 8 × 10 km, X east, Z south, NW-corner origin, 2 m grid, metres, the same height
  scale as v2. **The patch covers Z 2600–10000 m.** Its first row is Z = 2600, and every JSON gives full v3 coordinates.
  Sea level is Y 0.
- **Terrain:** `terrain/v3_patch_height_meters.exr`, plus a 16-bit PNG scaled between its min and max.
- **Water:**
  - `water/v3_water_surface_meters.exr` (−10 = dry) and `water/v3_water_depth_mm.png`;
  - `v3_streams.json` (v2 format with `kind`);
  - `v3_springs.json`, `v3_sea.json`, `v3_swamp_pools.json`;
  - `v3_crossings_and_deep_water.json`: the causeways, the ford, the boardwalk pool and the gator-water candidates.
- **Places:**
  - `poi/v3_regions.png` (8 m) and `v3_regions.json` (regions, km², threshold lines);
  - `start/v3_coast_tutorial.json` (5 chapters plus the start points);
  - `fauna/v3_burrows.json`;
  - `poi/v3_landmarks.json` (the glyptodont shell shelter and the herd ground).
- **Sources:** `source/` (3DEP 10 m clips of Pigeon Mountain, the Ocala springs and the Panhandle dunes); v2's terrain
  for the Beech Heart and South Lookout.

## Test patch v1 (Dec 1, evening): the review fixes, plus ground, vegetation and scatter
1. **Waking start:** on dry bank, 0.49 m above the spring water and 5 m back from the pool (`start/v3_coast_tutorial.json` → `starts.act1_waking`).
2. **Chapter 4:** now at about (3760, 8030) by Old Shell. It's 581 m from the spring and ~470 m from the camp, no longer
   overlapping chapter 5. A cluster of 6 burrows sits within 150 m of it.
3. **Glyptodont grazing ground:** 123 m from chapter 4, 100 m from the shell, more than 350 m from gator pool #1 and away
   from the swamp edge.
4. **The middle causeway** now passes ~130 m west of the boardwalk pool. The pool's **basking bank** (`bask_xyz`) is on the
   far side: 85 m from the camp and 146 m from the causeway.
5. **Gator water near a causeway:** candidates within 30 m of one carry `no_basking_bank_toward_xz` and a far-side
   `bask_xz`.
6. **Coast:**
   - The shoreline now has coves and points, with the chapter 3 beach kept calm.
   - There are 8 **sinkholes**. The low ones hold ponds, and their rims are limestone rubble, the coast's stone source.
   - There are 10 **pine islands** in the prairie.
   - Ground: **scrub sand** on the west ridges, **wet prairie** on the east flats, dunes and beach.
   - The features are listed in `poi/v3_coast_features.json`.
7. **Swamp:**
   - The north edge is a dry margin with fingers and hammock islands; standing water forms only on near-flat ground.
   - There are 141 separate water bodies; the largest holds a third of the water. About 31% of the swamp is wet.
   - Size: 11.4 km² (v0: 13.7). The Beech Heart grew to 17.2 km² within the patch.
8. **Region edges:** soft weights everywhere. The ground blends over 10–20 m between slots and over ~150 m between
   regions; the preview shows the blended colours.
- **Ground:** `ground/v3_ground_control.png` (v2 format; slots 0–16) and `v3_ground.json` (slot list with fallbacks).
  The new slots pending art are beach_sand, scrub_sand, wet_prairie, swamp_muck, dune_grass_sand and sea_floor.
- **Vegetation:** `vegetation/v3_vegetation_index.png` + `v3_vegetation_zones.json`. v2's zones 1–10 carry over, plus 11
  coast scrub, 12 wet prairie, 13 pine island, 14 beach and dunes, 15 cedar swamp forest, 16 canebrake and 17 sedge marsh.
- **Scatter:** `scatter/v3_trees.png`, `v3_undergrowth.png` (**B** = palmetto or cane), `v3_pickups.png` (**A** =
  shells; coast stones only at the spring run and the sinks), `v3_keep_clear.png` and `v3_scatter.json` (formats,
  species 1–19, budget).

## Test patch v1.1 (Dec 12): the beach act's settlements (Joe's Option A, the drop-in)
Rebuild: `python3 map/v3/pipeline/build_patch_settlements.py map` (reads only the published v1 files, so no work/ folder
is needed). Output: `poi/v3_settlements.json`. Terrain, water and every other v1 file are unchanged.
- **Pads:** each has a footprint polygon, a level height (`level_y`), a kind and a danger. The build flattens the
  footprint to `level_y` and blends to the natural ground over `blend_m` (14 m), never into water. Each pad starts at
  the spec's rough spot and moves to the nearest place where the whole footprint plus 6 m is dry, above the tide and
  levels with little cut or fill.

| Place | Kind | Centre (km) | Size | Level Y | Moved from spec | Danger |
|---|---|---|---|---|---|---|
| the fishing village | village | (3.45, 9.05) | 120 × 90 m | 5.32 | 0 m | 1 |
| the seers' hut | hut | (3.53, 8.54) | 30 × 24 m | 6.99 | 32 m | 1 |
| the river-mouth town | town | (6.68, 8.87) | 250 × 200 m | 5.56 | 193 m | 1 |
| the scrub-ridge village | hostile village | (0.80, 8.00) | 140 × 110 m | 28.42 | 0 m | 2 |
| the prairie village | hostile village | (7.35, 7.75) | 140 × 110 m | 5.80 | 0 m | 3 |
| the raiders' island camp | raider camp | (4.22, 6.66) | 90 × 70 m | 10.43 | 283 m | 3 |
| the village watch post | watch post | (3.99, 7.62) | 40 × 30 m | 7.75 | 0 m | 2 |
| the stranger's wreck | wreck (not flattened) | (2.352, 9.116) | 18 × 6 m | 1.01 | 97 m | 1 |

- **Moves:** the town moved ~190 m north-west of the spec spot (the river mouth itself is wet marsh) and the raiders'
  camp moved ~280 m west to the nearest dry island that is 50–320 m off the middle causeway. The wreck moved ~100 m to
  dry sand above the tide.
- **Jetties:** the village's runs south into the sea (~76 m); the town's is a short landing on the river mouth.
- **The wreck and the new start:** `starts.act1_wreck` (16 m up the beach from the wreck, facing it and the sea)
  replaces `starts.act1_waking`. `act2_watch_post` and `act3_start_at_base` are the swamp and heart act starts.
- **The raid route:** the middle causeway from its north end, past the watch post (the old trade camp), across the
  prairie to the village (3.7 km), plus a spur from the causeway to the camp.
- **Danger:** coast 1, swamp 3, Beech Heart 2, South Lookout 3; village, seers, town and wreck 1; watch post and the
  scrub-ridge village 2; the prairie village and the raiders' camp 3 (the act's best loot).
- **Retired:** the survival tutorial's 5 chapter spots and the waking-spring start (`start/v3_coast_tutorial.json`
  stays in the repo but the game no longer reads it).
