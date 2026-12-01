# map/v3: DO NOT PULL
Map v3 work in progress. Map v2 under map/ stays live until Joe switches.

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
