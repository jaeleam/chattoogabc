# Chattooga Valley map data (v2)

Real-world source data for the Seven Sages Region 1 north map: Chattooga County, Georgia, as it may have
looked about 12,500 years ago (fall; game snapshot moved from 15,000 on Nov 29). This folder is maintained by the **map-data chat** (data sourcing).
**Build chats: treat it as the source of truth for terrain, water, geology, resources, vegetation and fauna.
Don't edit these files by hand; ask for a change and the pipeline gets re-run.**

> **v2 (Nov 29) replaces v1 completely.** New proportions, new edges, new grid size. Every layer moved together,
> so re-import everything, including positions from the JSON files.

## The map at a glance
- **West:** Lookout Mountain (Cumberland Plateau). A wall of caprock bluffs with **four ways up**; the playable edge is
  about 0.65 km onto the plateau, along the Little River fork canyons.
- **East:** Taylor's Ridge is the border. The crest is walkable with a view east; the wall sits 150 m down the far side.
  The far side is future (DLC) ground.
- **Middle:** ridge-and-valley with the Chattooga River on the east side, named creeks, swamps and grassy openings.
- Lookout's brow to Taylor's crest is about **7.7 km**. **Movement speeds (Joe, Nov 30): walk ~1.4 m/s, jog ~3–3.5 m/s,
  sprint ~6 m/s with stamina.** Crossing takes ~40 min at a jog and ~90 min at a walk; adjust if it feels too big.
- **Inner valley (Nov 29):** the strip from Lookout's foot ~1.6 km east gets near-real width, so there's an open valley
  floor (~0.6–1.3 km) under the mountain and the first small ridge stands on its own instead of crowding the slope.
- **Ridges are real obstacles and real destinations:** near-real heights, steep sides, a continuous walkable crest on
  every ridge (people used ridges as highways), and about a third of crest segments with flatter-than-real tops for
  building (sanctuaries with a view).

## Coordinates and scale (applies to every file)
| | |
|---|---|
| Grid | **5759 × 2948** samples, **2 m** vertex spacing |
| World size | 11,516 m (X) × 5,896 m (Z) |
| Godot axes | **X = east** (image columns), **Z = south** (image rows), Y = up. Origin = top-left corner of every image. Pixel (row r, col c) → X = 2c, Z = 2r. |
| Heights | Meters, 0 to 377. 0 = lowest valley floor (real elevation 180.5 m). |
| Vertical | Near real: real heights ÷ 1.15 on the Lookout side, ÷ 1.25 for the valley and Taylor's Ridge. |
| Horizontal | Z (north–south): real ÷ 2.9. X (west–east): **uneven**. Flat ground (valley floors, plateau top) is squeezed about 3–4×, rugged ground (ridges, escarpment) about 1.3–1.6×, average 2.11×. Exception: the inner valley at Lookout's foot (~1.6 km real) is squeezed only about 1.1–1.5×. |
| Rotation | Rotated 32° so the ridges run straight north–south. **Real north points up-left.** |

Real lon/lat → game: `pipeline/mapxform.py` → `lonlat_to_game_px(lon, lat)` returns (row, col); multiply by 2 for meters.
It reads the X warp table in `terrain/chattooga_transform.npz`. Use it for any real-world point (place names, sites).

## Playable area — `terrain/chattooga_bounds.json`, `terrain/chattooga_bounds_mask.png`
`playable_polygon_xz` is the edge line. The mask is white inside (shrunk 6 m so walls can sit on the line).
| Edge | Where | Natural feature |
|---|---|---|
| West | X = 650 m | Middle Fork and East Fork Little River canyon rims; dense hemlock–white pine forest where there's no canyon |
| East | 150 m down Taylor's far slope | Walk the crest and look out, but not down the far side |
| South | Z = 4,800 m on the plateau, stepping to Z = 5,100 m in the valley | Laurel Creek gorge on the plateau; the south end of Taylor's Ridge |
| North | Z = 500 m | No strong natural line; let the backdrop carry the view |

Some layers extend past the edges so the views beyond are real; spawn points, resources and features in the JSON files are all inside.

## Layers

### terrain/
| File | What it is |
|---|---|
| `chattooga_height_carved_meters.exr` | **The heightmap to use.** 32-bit float, meters, RGB (all three equal). Rivers carved, swamps sunk, escarpment bluffs, shaped crests. |
| `chattooga_height_carved_16bit.png` | Same, 16-bit, 0–65535 = 0–377.1 m. Godot may cut 16-bit PNGs to 8 bits, so prefer the EXR. |
| `chattooga_height_lite_1025.png` | 1025 × 577 (10.2 m per pixel), before water and bluffs; for quick tests. Same 0–377.1 m scale. |
| `chattooga_escarpment.json` | **The 4 ways up Lookout:** `top_xyz`, `bottom_xyz`, `points_xyz` (path), `length_m`, `max_grade_deg` (all ≤ 28.5°). Also `waterfalls_xyz`. |
| `chattooga_escarpment_barrier.png` | White = caprock bluff (20 m near-vertical drop). |
| `chattooga_bounds.json` / `_mask.png` | Playable area (above). |
| `chattooga_transform.npz` | The real→game X warp table (used by `mapxform.py`). |
| `meta.json`, `chattooga_terrain_preview.png` | Numbers, and a map of the bluff, ways up, ridgelines, sanctuary tops and edge. |

**Terrain3D:** Vertex Spacing 2.0, Region Size 1024 (6 × 3 regions), EXR import scale 1.0, height offset 0.

**The escarpment is a wall with four ways up**, at Z ≈ 0.9, 1.9, 3.7 and 4.3 km: graded ramps about 10 m wide, up spurs
and ravines. Everywhere else the plateau rim is a 20 m caprock bluff. The pipeline verifies that with a **50° walkable
limit** (the walker's `floor_max_angle`), the plateau can only be reached from the valley through those four routes
inside the playable area. Keep floor_max_angle ≤ 50°, no step-up over 1 m, and no cliff-jumping.

**Ridges (measured on the middle row):** inner ridges stand 37–82 m above the valley with tops 40–86 m wide and sides
averaging 15–28° (steepest 24–39°). Taylor's Ridge stands about 155 m with a 38–54 m top. Like the real valley, Lookout is
hidden from most low creek bottoms (visible from ~32% of the lowest spots; the real valley is ~24%) and shows from the
ridges and open ground, which is what makes the ridgetops overlooks.

### water/
| File | What it is |
|---|---|
| `chattooga_water_surface_meters.exr` | Water surface height where there's water or swamp; **-10** elsewhere. |
| `chattooga_water_masks.png` | **R** = flowing water, **G** = swamp/wet ground, B unused. |
| `chattooga_streams.json` | 113 stream centerlines: `name`, `order` (7 = Chattooga River), `width_m`, `depth_m`, `points_xyz`. Y = water surface on the final terrain (bed + 0.85 × depth, never below ground; fast drops are bluff waterfalls). |
| `chattooga_swamps.json` | 29 swamp patches (62 ha) as outline polygons in X/Z with a `water_y` for a flat water plane. |

River 14 m wide, ~3 m deep (swim it); creeks 2.4–12 m. Modern ponds, reservoirs and ditches removed.

### geology/
`chattooga_rock_index.png` holds one byte per pixel:

| Value | Rock | Game meaning |
|---|---|---|
| 1 | Plateau sandstone & coal measures | Plateau ground; coal |
| 2 | Chert (Fort Payne, Armuchee) | Flint/chert source |
| 3 | Limestone (cave-forming) | Caves, karst |
| 4 | Knox dolomite (cherty) | Valley karst, sinkholes, red clay, chert and iron nodules |
| 5 | Red Mountain Formation | Red hematite iron ore; caps Taylor's Ridge |
| 6 | Shale & mixed | Ordinary ground |

`chattooga_resources.json` → `sites[]` (`type`, `tier`, `pos_xyz`, `rock`, `note`; caves also `facing_dir_xz`), all inside the playable area:
5 bluff caves + 4 sinkhole caves; 4 chert quarries; 54 creek-gravel + 25 field chert nodule spots; 3 hematite beds + 12 brown-ore
nodule spots; 3 coal seams + 8 coal float spots on the plateau. Real geology picks the major sites; the scatter is spread for gameplay.

### vegetation/
`chattooga_vegetation_index.png`, one byte per pixel, about 12,500 years ago. **Nov 29 relabel:** the zone pixels did
not change, only what grows in them (cool, moist beech forest instead of jack pine–spruce). Plant models per zone:
project doc `claude/seven-sages-plant-list.md`.

| Value | Zone | Share |
|---|---|---|
| 1 | Grass, sedge & burn openings (fire- and grazing-kept; includes the open inner-valley floor) | 19% |
| 2 | Beech–hophornbeam forest (the default; coppery beech leaves held into winter) | 41% |
| 3 | Plateau mixed forest: hemlock, white pine, beech, rare spruce relics; plateau top and cold north-facing slopes | 25% |
| 4 | Cove forest (beech, hemlock, magnolia): sheltered low hollows | 4% |
| 5 | Bottomland thicket (alder, willow, birch, elm, ash, sedge) | 1% |
| 6 | Marsh & fen (sedge, arrowhead; Atlantic white cedar at springs) | 1% |
| 7 | Rocky barrens & bluffs (stunted pine, oak scrub) | 5% |
| 8 | Water | |
| 9 | Open talus woodland: scattered oak and beech among boulders on Lookout's lower slope | 4% |
| 10 | **Jack pine savanna** (Joe, Nov 30): Lookout plateau top. Mostly grass, with jack pine clumps (~25% of it) and charred snags; dense woods (zone 3) only in hollows, on north slopes, at canyon heads and along creeks | plateau ~58% |

### fauna/
`chattooga_fauna.json`:
- **`species`**: 13 animals with zone weights, group size, activity, season, threat and evidence (mastodons, not mammoths).
- **`features`**: 14 springs (2 USGS-mapped + 12 karst), 3 mineral licks (gamified), 11 grazing grounds, 6 fords, 9 cave dens with species.
- **`trails`**: 49 game trails linking springs, licks, grazing grounds and the 4 ways up (trails only reach the plateau via those).
- **`ridgelines`** (new): 15 crest paths ≥ 400 m long, about 9.4 km in all. People travelled, hunted and camped along ridges;
  ground predators patrol the valleys more, so give predators a lower spawn weight on crests.

Zone keys in the JSON are unchanged so nothing breaks: `parkland` = beech forest, `closed_forest` = plateau mixed forest,
`hardwood_groves` = cove forest.

**Megafauna are deliberately common.** By 12,500 years ago the real ones were in their last centuries (gone by ~12,600–11,700).
Joe's call: it's a game, so keep more of them around. Spawn weights are game numbers, not population estimates.

`chattooga_trails_mask.png` is the game trails as a mask. Species evidence: see `SOURCES.md`.

| Animal | Where | Group | Threat |
|---|---|---|---|
| White-tailed deer | edges everywhere | 1–6 | prey |
| Elk | grassy openings, beech forest | 6–25 | low |
| Caribou | openings and beech forest; **winter migrants** | 10–40 | prey |
| American mastodon | beech and plateau forest, coves, bottomland; springs and licks | 3–8 (bulls alone) | high if provoked |
| Flat-headed peccary | beech forest, coves, rocky barrens; caves | 8–20 | medium |
| Vero tapir | bottomland, marsh | 1–2 | low |
| Jefferson's ground sloth | cove forest, plateau forest (rare) | 1 | medium |
| Giant beaver | marsh, slow river bends | 1–3 | low |
| Wolf (smaller pack) | openings, beech forest | 2–4 | medium |
| Dire wolf | openings, beech forest; cave dens | 4–8 | high |
| Pleistocene jaguar | coves, forest, water edges; cave dens | 1 | high |
| Giant short-faced bear | roams; drawn to carcasses | 1 | apex |
| Black bear | forest, coves; winter cave dens | 1–3 | medium |

### poi/ — gameplay regions, landmarks, points of interest (Nov 29)
Gamification on top of the real map (Joe: "based off of true but more game appropriate"). Real geology and vegetation decide
**what** can go where; the spacing is for pacing.
- `chattooga_regions.png`: 8-bit region id per 2 m pixel (0 = outside the bounds). `chattooga_poi.json` → `regions` has the
  name, gameplay notes and a danger rating (1–5):
  1 Lookout Plateau (4) · 2 Lookout Bluffs & Boulder Field (4) · 3 Inner Valley (2) · 4 Ridge & Valley (2) ·
  **5 Summerville Bottoms (3)** · 6 Taylor's Ridge (2).
- **10 landmarks** (`landmarks`): one-of-a-kind silhouettes to steer by, each with what it is, its real basis and a
  silhouette height: Split Rock (hints at a way up), Pour-off Falls (on the main bluff), Rock City, Lightning Pine
  (Taylor's crest beacon), Stepping Stones Ford, Mastodon Lick, Great Beech, Sentinel Knob, The Sink, Cedar Spring.
- **~470 points of interest** (`pois`), 12 types: sinkhole, canebrake, slough, beaver dam, burned glade, deadfall tangle,
  giant beech, ledge overlook, rock-ledge shelter, bone scatter, plateau bog, caprock pavement. Together with camps,
  shelters, springs, fords, licks, caves, quarries and ways up, **every walkable spot is within ~250 m of something**.
- `chattooga_poi_preview.png`: the regions, landmarks and POIs.

**Summerville Bottoms** (Joe): the river floodplain around Summerville is the swampiest ground in the county. Inside it the
wet-ground test is looser (`build_water.py`), so marsh and sloughs spread wider (swamp 1.0% → 1.5% of the map) and the
low ground around them is bottomland thicket. Gameplay: slow going, fog at dawn, ambush predators, tapir and giant beaver,
rich in cane, cattail, fish and furs.

### geology/ — metals progression (Joe, Nov 30)
Tiers: **2** chert, fur, bow, pottery · **3 copper** · **4 soft iron** · **5 hard (smelted) iron**.
- `chattooga_metals.json`:
  - **Tier 3 copper:** veins 260 m and 340 m inside two caves, behind the short-faced bear and dire wolf dens.
    Deliberately game-y; there's no real copper in this limestone.
  - **Tier 4 soft iron:** the **Sky-Iron Crater** on the plateau (1804, 2102): ~32 m across, 5 m deep, carved into the
    terrain by `build_crater.py`. It has a main mass plus 34 fragments in a strewn field. Loosely inspired by the real
    Holland's Store iron meteorite (Chattooga County, 1887).
  - **Tier 5:** the 3 Red Mountain hematite beds plus a smelter (charcoal, clay furnace, bellows).
  - 8 **clay beds** (pottery, furnace).
- `chattooga_sage_caches.json`: 9 **lost sage caches**, each a small ruin under an overhang (tumbled wall, collapsed
  roof, soot, carved marks). They hold copper items to recycle (tier 3), plus lore and recipe hints.
- Preview: `chattooga_metals_preview.png`.

### names/ — placeholder place names (PM, Nov 30)
`chattooga_names.json`: real modern names placed in game coordinates, **for orientation while building only; they
won't be in the final build**. Sources: named streams, waterbodies and springs (USGS NHD), towns, and, once
`map/source/DomesticNames_GA.txt` is added, USGS GNIS ridges, gaps, valleys, summits, springs, caves, falls and cliffs.
Each entry has `name`, `kind`, `pos_xyz`, `inside_playable` and `source`.

### start/ — the starting area (Joe, Nov 30: option A)
`chattooga_start.json`: spawn at the **Great Beech** in the Inner Valley under Lookout (facing west), a new **Beech
Spring** at the foot of Lookout 240 m west, and **Beech Spring Run** (also appended to `water/chattooga_streams.json`)
flowing ~1 km past the start. Guaranteed starter pickups within ~200 m (cobbles for the hammerstone, reeds, sticks,
straight saplings, bark), a 700 m predator-free start for ~20 min, and the first goals with walk/jog times: the spring
3 / 1 min, a rock shelter 8 / 3, the chert quarry 9 / 4, the nearest way up 10 / 4, Split Rock 12 / 5, the Chelsea
camp 15 / 7. Preview: `chattooga_start_preview.png`.

### scatter/ — scatter maps for the build (Nov 29)
All in the same frame. Scales and tables in `chattooga_scatter.json`.
- `chattooga_trees.png` (4 m): R × 2 = trees per hectare, G = dominant species id, B = second species id (~70/30 mix).
  14 species with height ranges in the JSON (beech ~54% of trees, white pine ~12%, hemlock ~11%, hophornbeam ~8%,
  oak ~8%; jack pine ~1% on the brow, spruce ~0.2% as rare relics). Talus woodland kept sparse; burned glades, sanctuary
  tops and the bluff face mostly clear.
- `chattooga_hero_trees.json`: Great Beech, Lightning Pine, Cedar Spring grove, giant-beech POIs, burned snags.
- `chattooga_undergrowth.png` (4 m): R × 0.5 = grass/sedge tufts per 100 m², G × 0.25 = ferns/shrubs per 100 m².
- `chattooga_boulders.png` (2 m): R × 6/255 = boulders per 100 m² (all classes), G = max size class
  (1 small 0.4–0.8 m, 2 medium 0.8–1.5 m, 3 large 1.5–4 m, 4 giant 5–12 m). Lookout boulder field, brow caprock,
  plateau outcrops, Rock City, ridge-crest outcrops, ledges at POIs.
- `chattooga_keep_clear.png` (2 m): R = 255 no trees/boulders/big scatter; G = 255 no grass either.
- `chattooga_pickups.png` (4 m): R × 0.1 = loose sticks per 100 m², G × 0.1 = loose stones per 100 m².
- `chattooga_scatter.json` also has small scatter per ground slot and expected counts (the budget).

### ground/ — texture region map (Nov 29)
Ground textures for Terrain3D, same 2 m grid as the heightmap. Rules from the project doc `claude/lookout-ground-textures.md`;
textures from the art chat (`art/textures/ground_*.png`, branch `art/animal-library`).
- `chattooga_ground_control.png`: RGB. **R = base slot, G = overlay slot, B = blend** (0 = base only; base always dominates).
- `chattooga_ground_index.png`: the dominant slot only. `chattooga_ground_preview.png`: coloured preview.
- Boulders moved to `scatter/chattooga_boulders.png`.
- `chattooga_ground.json`: slot table, fallbacks, rules, and **12 rock-shelter points** (artifact/scavenging spots at the bluff base).

| Slot | Texture | Where | Share |
|---|---|---|---|
| 0 | plateau_duff | plateau top; also cold north slopes in the valley | 28% |
| 1 | sandy_opening | plateau openings | 0.5% |
| 2 | lichen_sandstone | ~40 m band on the real rim, the bluff face, Lookout ground > 35° | 3.5% |
| 3 | boulder_field | upper escarpment slope (sandstone) | 2.2% |
| 4 | seep_moss | within 10 m of water or swamp on the plateau and slope | 0.2% |
| 5 | limestone_rubble *(pending art → use 3)* | lower escarpment slope and foot | 2.2% |
| 6 | beech_litter *(pending → use 0)* | valley default: beech and cove forest | 38% |
| 7 | grass_opening *(pending → use 1)* | valley openings incl. the inner-valley floor | 19% |
| 8 | bottomland_mud_sedge *(pending → use 4)* | bottomland and marsh | 1.8% |
| 9 | stream_bank_gravel *(pending → use 5 → 3)* | channels and a 5 m bank strip | 0.4% |
| 10 | ridge_rock *(pending → use 2)* | valley barrens, valley ground > 35° | 4.7% |

### people/ — camps for a fall snapshot ~12,500 years ago
`chattooga_camps.json` → `camps[]`: `type`, `pos_xyz`, `size`, `people`, `near` (what's close and how far), `fall_activities`,
`real_world` (lat/lon and nearest town, for comparing with known sites), plus `structures` / `role` / `tactic` by type.
| Type | Count | Where and why |
|---|---|---|
| `settled_camp` | 3 | Gathering camps of several families (25–60 people): two on Chattooga River terraces at fords and creek mouths, one at the foot of Lookout by a spring and a chert quarry. Early sites cluster where rivers, physiographic boundaries and stone sources meet. |
| `nomadic_camp` | 6 | Small task camps: 2 hunting camps at grazing grounds, a stone-working camp at a chert quarry (heat-treating pit), a ridge overlook camp, a plateau hunting camp, and a nut-and-hide camp in an oak hollow. |
| `hostile_camp` | 5 | Raider spawn points that pop up and move: they watch the ways up Lookout, fords and trails from cover, and stay 1.5 km or more from the big camps. |
`confluences_xyz` lists creek mouths. `chattooga_camps_preview.png` maps it all.

### backdrop/
| File | What it is |
|---|---|
| `chattooga_backdrop_16m_meters.exr` | Low-detail scenery heightmap, **1905 × 1619 at 16 m**, float meters, RGB. Covers **X −10,000 to 20,464 m, Z −10,000 to 15,888 m**: 10 km past every map edge. |
| `chattooga_backdrop_meta.json` | NW corner (−10,000, −10,000), spacing, extents, notes. Pixel (r, c) → X = −10,000 + 16c, Z = −10,000 + 16r. |
| `chattooga_backdrop_preview.png` | Shaded view; the white box is the play map. |

Same frame and datum as the map: rotation, Z ÷ 2.9, heights ÷ 1.15 (Lookout side) / ÷ 1.25. Past the edges, X uses the map's mean squeeze.
Inside the play-map rectangle it holds the detailed heightmap averaged to 16 m and blended over 400 m, so it meets the detail without a
seam. Sink it a few meters under the detailed terrain and render it as a separate low-detail mesh (not walkable). Heights can go
slightly negative (lower ground beyond the map). It shows Lookout running on north and south, the next valley and plateau to the west,
and the Armuchee ridges and folded ridges past Taylor's to the east. Source: USGS 3DEP 1 arc-second tiles n35w086 + n35w085.

## Rebuilding (map-data chat)
```
pip install -r map/pipeline/requirements.txt
bash map/pipeline/run_all.sh        # about 2 minutes; rebuilds every layer
python3 map/pipeline/measure_terrain.py map/work/carved.npy   # ridge widths, slopes, Lookout visibility
```
Raw inputs are in `source/` (see `SOURCES.md`); intermediates go to `map/work/` (git-ignored). Everything is seeded, so a
rebuild is identical. The main knobs sit at the top of `build_heightmap.py` (crossing distance, vertical factors,
sanctuary share), `build_escarpment.py` (bluff height, number of ways up) and `bounds.py` (edges).

## Still to come
- Place names (ridges, gaps, coves) as game-coordinate points/lines.

### Nov 30 (late night)
Smoothed stream centrelines (Chaikin) and Beech Spring Run meander. Channel banks reach full height at the water's
edge. New `carve_streams.py` gives a monotonic bed, and water is capped under the bank lip. De-terraced the
contour-derived DEM on slopes. The Lookout bluff follows the caprock contour, with bluff creases softened. Lichen is
limited to faces, the brow and outcrops. New `build_bluffs.py` writes `terrain/chattooga_bluff_faces.json` for the
bluff-wall kit. The first sage mark is in `start/chattooga_start.json`. The Great Beech is pinned. Run order now
includes `carve_streams.py` and `build_bluffs.py` after `build_crater.py`.
