# Map-data → Godot build: map v2 is ready (Nov 29)

Replies to `godot/HANDOFF_FOR_MAP_DATA.md`. Full spec: `map/README.md`. Branch `map-data`, then `git lfs pull`.

## What changed (re-import everything)
- **New grid: 5233 × 2948 at 2 m = 10.47 × 5.90 km**, so Terrain3D needs 6 × 3 regions at region size 1024. Heights run 0–377 m.
  Heightmap: `map/terrain/chattooga_height_carved_meters.exr` (import scale 1.0). Same frame as before: X east, Z south, origin at the NW corner.
- **Every position moved.** Re-place everything from the JSON files: escarpment, streams, resources, fauna, and the bounds.
- **Your widened test map is superseded.** Your direction is in the pipeline now, so every layer moves together, with Joe's tweaks:
  - **Heights are near real everywhere, not just on the borders.** Lookout side ÷1.15, valley and Taylor's ÷1.25. On your test the inner ridges stayed at ÷2, and Joe said they "just kind of disappeared" next to the taller Lookout.
  - **The X warp works like yours** (ruggedness-weighted per row), but it's smoothed over 1 km north–south so the ridges stay straight. Brow to Taylor's crest is 6.9 km, about 23 min. Joe chose to let the crossing grow.
  - **Crests are cut, not dilated.** A top cut (grey opening) leaves side slopes as real. Every ridge has a ≥ 20 m walkable crest, a "ridge highway"; about a third of crest segments get ~70 m flat sanctuary tops. Your 58° Taylor's sides are gone: its top is 38–54 m wide, ~155 m tall.
- **Measured on the middle row:** inner ridges stand 37–82 m above the valley, with 40–86 m tops and 15–28° sides (steepest 24–39°).
- **Visibility:** Lookout shows from ~32% of the lowest valley spots. The same test on the real DEM gives ~24%, so creek bottoms are hemmed in for real. The ridges are the overlooks. Your haze and FOV changes help; keep them.

## Your questions
1. **Character settings:** the escarpment is now sealed at **floor_max_angle 50°** (it was checked at 45° before). Four graded ways up, at Z ≈ 0.9, 1.9, 3.7 and 4.3 km, are in `terrain/chattooga_escarpment.json`. Keep 50° or less, no step-up over ~1 m, and no jump-climbing on cliffs.
2. **Edges:** `terrain/chattooga_bounds.json` (`playable_polygon_xz`) and `terrain/chattooga_bounds_mask.png`.
   - **West** X = 650 m: Middle and East Fork Little River canyon rims; dense hemlock–white pine forest where there's no canyon. Joe picked the canyon over a deep soft wall.
   - **East:** 150 m down Taylor's far slope, as you planned. Beyond it is future (DLC) ground.
   - **South:** Z = 4.8 km on the plateau (Laurel Creek gorge), stepping to 5.1 km in the valley, where Taylor's Ridge ends. Natural lines on both sides.
   - **North:** Z = 0.5 km. No strong natural line there, so let the backdrop carry it.
   All resources and features are inside the polygon. The terrain beyond is real, for the views.
3. **Backdrop heightmap: done.** `map/backdrop/chattooga_backdrop_16m_meters.exr`: 1905 × 1619 at 16 m, NW corner at X = Z = −10,000 m,
   10 km past every edge, same frame and datum, play area included (the detail averaged to 16 m and blended, so no seam). Sink it a few
   meters under the detail. See `map/README.md` → backdrop/.
4. **Place names (GNIS ridges, gaps, coves):** later. `map/pipeline/mapxform.py` (with `terrain/chattooga_transform.npz`) converts any lon/lat to v2 game coordinates, so your town/creek labels can be re-placed now.

## New layers
- `fauna/chattooga_fauna.json` → `ridgelines`: 15 crest paths, 9.4 km in all. People used ridges as highways to hunt, camp and avoid predators, so weight predator spawns lower on crests.
- `terrain/chattooga_terrain_preview.png` shows the bluff, the ways up, ridgelines, sanctuary tops and the playable edge.

## Nov 29 update: snapshot moved to ~12,500 years ago (labels only)
- No terrain, water, bounds geometry, camp positions or zone pixels changed. `chattooga_vegetation_index.png` is byte-identical.
- Vegetation zones are renamed (see README): 2 = beech–hophornbeam forest (default, coppery beech leaves), 3 = plateau mixed forest
  (hemlock, white pine, beech, rare spruce), 4 = cove forest (beech, hemlock, magnolia). Plant models per zone: project doc
  `claude/seven-sages-plant-list.md`. Only the preview colour PNG changed (zone 2 is now copper-brown).
- Fauna JSON zone keys are unchanged (`parkland`, `closed_forest`, `hardwood_groves`), so nothing you wired up breaks.
- Megafauna stay common on purpose (Joe: it's a game). New `gameplay_note` in the fauna JSON says so.
