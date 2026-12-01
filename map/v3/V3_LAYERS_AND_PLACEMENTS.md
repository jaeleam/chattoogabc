# Map v3: layers and placements (map data, Dec 1, 2026). **DO NOT PULL.**
This is the contract for what map data will deliver for v3. Terrain building starts when Joe's elevation files 1–3 land.
Everything below uses **the same formats as Map v2**:
- 2 m grid, Godot frame (X east, Z south, NW-corner origin), metres;
- the same height scale;
- point lists as JSON with `pos_xyz`.

The files go in `map/v3/...` and mirror v2's folders. The build switches when the test patch (coast → swamp → Beech Heart) is proven.

## 1. Water, for swimming (PM item 1)
| File | What |
|---|---|
| `water/v3_water_surface_meters.exr` | Water surface height per cell; −10 = dry. Covers creeks, the river, spring pools, swamp pools and the sea. |
| `water/v3_water_depth_mm.png` | uint16, depth in mm (surface − terrain); 0 = dry |
| `water/v3_water_depth.json` | Depth classes: **wade** < 0.5 m, **chest** 0.5–1.2 m, **swim** > 1.2 m. Pixel counts. |
| `water/v3_streams.json`, `v3_swamps.json` | As in v2 (ribbons with Y; swamp pools with `water_y`) |
| `water/v3_springs.json` | Each spring pool: centre, `water_y`, radius, max depth, and the run it feeds. The waking spring is a swimmable blue pool 3–5 m deep. |
| `water/v3_sea.json` | Sea level Y and the shoreline polyline (the tide line for shells) |

**Already done on Map v2** (so the build can test swimming now): `water/chattooga_water_surface_meters.exr`,
`water/chattooga_water_depth_mm.png` and `water/chattooga_water_depth.json`. All are rebuilt from the final terrain.
- **Creeks:** wading depth, 0.3–0.6 m.
- **The Chattooga River:** swims, 1–2 m, up to ~3.4 m in pools.
- **Swamps:** mud, with shallow pools in their low parts (`water_y` in `chattooga_swamps.json`). The pools are always held
  in, never spilling.

## 2. Creature placements (creature design b225179)
- **Marked gator water,** `fauna/v3_gator_water.json`:
  - Polygons of **deep water only** (≥ 1.5 m deep, ≥ 600 m²): swamp sloughs, the river's deep pools, one pool by the coast.
  - Each has a **readable edge**: dark open water with no lilies, a cane fringe on one side, and a basking bank.
  - Never within 30 m of a causeway's centre line; never in a spring pool or a creek you have to wade.
  - **One is in plain view of the trade camp's boardwalk,** 40–80 m off, with a basking bank (the tutorial's gator lesson).
  - Fields: `outline_xz`, `water_y`, `max_depth_m`, `bask_xyz`, `warn_bubbles_m: 10`, `warn_hiss_m: 15`.
- **Gopher tortoise burrows,** `fauna/v3_burrows.json`:
  - On the coast's well-drained sand ridges and in open scrub (slope < 8°, never in wet ground).
  - Clusters of 3–8, at least 15 m apart.
  - **One guaranteed cluster within 150 m of tutorial chapter 4.**
  - Fields: `pos_xyz`, `facing_xz` (the mouth faces downslope).
- **Glyptodont carapace shelter,** in `poi/v3_landmarks.json`:
  - One old carapace (about 3 m long, half buried, enterable) on the prairie near chapter 4–5, in sight of the live
    glyptodont set piece but away from its grazing ground.
  - It works as a shelter spot: a respawn and rest point, like the rock shelters.
- **Also:** spring hubs for creature design's spring rules, and the region map with first-visit thresholds (section 5).

## 3. Materials found only in one region (systems design 10aa60c, `docs/systems/v3/data/v3.json`)
Every `gatherables_v3` id gets a placement layer, in `materials/v3_materials.json` (nodes as points) plus
`materials/v3_<id>_density.png` (8 m, 0–255) for the dense ones. The geology decides where each goes:

| Region | Material (id) | Where it's placed |
|---|---|---|
| Coast | `saw_palmetto` | Density over dry scrub and sand ridges; thin in the prairie; none in wet ground |
| | `shell_tideline` | Pickups along the shoreline polyline, respawning with the tide; thicker at the points and in coves |
| | `quartz_sand` | Dig nodes on open dune sand and blowouts |
| | `tide_pool_salt` | Nodes on the low shore flats and in tide pools, a few dozen |
| | `limestone_cobble` | **Only in the spring runs and inside sinkholes** (hard rule; no stone anywhere else on the coast) |
| | `scrub_pine_pitch` | Nodes on scrub pines (sand pine and slash pine stands on the ridges) |
| | reeds | Only on the spring runs (systems design's rule) |
| Swamp | `cane_stand` | Canebrakes on swamp edges, the causeway fringes and creek banks (also the stealth cover) |
| | `swamp_clay_bank` | Banks at the pool and slough edges |
| | `cedar` | Atlantic white cedar stands in the swamp interior and on dry islands |
| Beech Heart | chert, clay | As on v2: chert quarries on the cherty ridges, clay on creek banks |
| | antler sheds | Pickups in elk and deer ground |
| | hickory staves, beechnuts, hickory nuts | From the tree species map |
| South Lookout | malachite, flowstone | **Inside the deep caves only** (copper) |
| North Lookout | `soft_iron` | Sky-Iron Crater and its fragment field (as on v2) |
| | pine nuts, cranberries | The jack pine savanna, and the bogs |
| Taylor's flank | hematite, red ochre | The real Red Mountain beds on the flank, as outcrop bands |
| Frozen North | lick salt, peat, spruce gum | The salt lick; muskeg; spruce stands |
| | wool, hide, ivory, fur | From animals (creature design) |

## 4. Coast tutorial places (`coast_tutorial` in v3.json)
`start/v3_coast_tutorial.json` has 5 chapter anchors, **all within ~1.5 km of the waking spring**, each one a small readable
place:
1. **The blue spring** (the waking site; no predators within 400 m). Spring run with cobbles and reeds.
2. **The scrub** (~300–500 m inland, on a sand ridge with pines and palmetto).
3. **The tide line** (~300–700 m to the shore, from the spring's outlet run down to the beach).
4. **The prairie and the tortoise burrows** (~700–1,000 m). The glyptodont watch spot, and the carapace shelter close by.
5. **The north edge** (~1,200–1,500 m): the **swamp-edge trade camp** with a **boardwalk** overlooking the marked deep water
   (section 2). Then the start of the three swamp crossings.
- Each anchor has `pos_xyz`, a radius and a facing for the first view.
- The **skip / "start at the base"** spawn sits in the Beech Heart, beside the Great Beech.

## 5. Regions and thresholds
- `poi/v3_regions.png` (8 m) with ids:
  - coast, swamp, beech_heart, south_lookout, north_lookout, pigeon, taylors, long_valley,
  - west_pass, gorge_pass, frozen_north.
- `poi/v3_regions.json`: names, act, danger, cold rating (from v3.json), plus a **threshold polyline per region edge**:
  - the swamp's fog line;
  - the bluff lines;
  - the moraine before the ice.
  The build can show the region name on crossing.
- Each region also gets a **gate pillar** position for art's star sign, on the main route in.

## 6. Caches and ruins: counts by region (caches.md, section 3)
Placed into `geology/v3_caches.json`, with `id`, `kind`, `region`, `pos_xyz` and `setting`.

| Region | Sage | Clan | Ruins | Kill sites | Scavenge |
|---|---|---|---|---|---|
| Coast | 1 | 3 | 2 | 1 | 4 |
| Swamp | 1 | 2 | 2 | 2 | 2 |
| Beech Heart | 2 | 4 | 3 | 2 | 4 |
| South Lookout | 1 | 2 | 2 | 1 | 3 |
| North Lookout | 1 | 2 | 1 | 2 | 2 |
| Taylor's | 1 | 2 | 2 | 1 | 2 |
| Routes north | 1 | 3 | 2 | 1 | 2 |
| Frozen North | 1 | 3 | 3 | 2 | 2 |

**Placement rules:**
- **Sage caches:** in overhangs or by the region's gate pillar, off the main route but in sight of it.
- **Clan caches:** buried near trails, camps and springs.
- **Ruins:** old camps, a shell-midden camp on the coast, the drowned village in the swamp.
- **Kill sites:** at water, licks and bog edges.
- **Scavenge spots:** at rock shelters, shell middens and drift lines.
- **Way caches:** one on each route north.
- Contents come from systems design; who left them comes from lore.
