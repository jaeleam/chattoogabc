# Chattooga Valley map data

Real-world source data for the Seven Sages Region 1 north map: Chattooga County, Georgia, as it may have
looked about 15,000 years ago. This folder is maintained by the **map-data chat** (data sourcing).
**Build chats: treat it as the source of truth for terrain, water, geology, resources and vegetation.
Don't edit these files by hand; ask for a change and the pipeline gets re-run.**

## The map at a glance
- **West edge:** Lookout Mountain (Cumberland Plateau), about 2 km of plateau top to explore, ending at the escarpment.
- **East edge:** Taylor's Ridge (Armuchee ridges). Its hooked south end closes the valley in the bottom-right corner.
- **Middle:** ridge-and-valley with the Chattooga River (east side, at the foot of Taylor's Ridge), named creeks, swamps and grassy openings.
- Escarpment to Taylor's Ridge crest is about 6 km in-game, about 20 minutes at a 5 m/s walk.

## Coordinates and scale (applies to every file)
| | |
|---|---|
| Grid | 4483 × 2948 samples, **2 m** vertex spacing |
| World size | 8,966 m (X) × 5,896 m (Z) |
| Godot axes | **X = east** (image columns), **Z = south** (image rows), Y = up. Origin = top-left corner of every image. Pixel (row r, col c) → X = 2c, Z = 2r. |
| Heights | Meters, 0 to 218.8. 0 = lowest valley floor (real elevation 180.5 m). |
| Condensing | Real distances ÷ 2.9, real heights ÷ 2. Slopes come out about 1.45× steeper than real. |
| Rotation | Rotated 32° so the ridges run straight north–south in-game. **Real north points up-left.** Use this for sun direction and "north-facing" logic if it matters. |

Real lon/lat → game coordinates: `pipeline/mapxform.py` → `lonlat_to_game_px(lon, lat)` returns (row, col); multiply by 2 for meters.

## Layers

### terrain/
| File | What it is |
|---|---|
| `chattooga_height_carved_meters.exr` | **The heightmap to use.** 32-bit float, values in meters, RGB (all three channels equal). Rivers carved, swamps slightly sunk. |
| `chattooga_height_carved_16bit.png` | Same heights as 16-bit greyscale, 0–65535 = 0–218.77 m. Godot may cut 16-bit PNGs to 8 bits on import, so prefer the EXR. |
| `chattooga_height_lite_1025.png` | 1025 × 674 low-res version (8.75 m per pixel) of the uncarved terrain, for quick tests. Same 0–218.77 m scale. |
| `meta.json` | The numbers above. |
| `chattooga_terrain_preview.png` | Shaded view with a 1 km grid. |

**Terrain3D:** Vertex Spacing 2.0, Region Size 1024, import the EXR with Import Scale 1.0 and Height Offset 0.
The EXR is already in meters, so don't use the 300–500 scale trick from the Terrain3D docs.

### water/
| File | What it is |
|---|---|
| `chattooga_water_surface_meters.exr` | Water surface height in meters wherever there's water or swamp; **-10** elsewhere. Use it to build or offset a water mesh, or in a shader. |
| `chattooga_water_masks.png` | **R** = flowing water (river and creeks), **G** = swamp and wet ground (reeds, mud, slow movement), B unused. |
| `chattooga_streams.json` | 114 stream centerlines for Path3D or river meshes: `name` (null if unnamed), `order` (1–7; 7 = Chattooga River), `width_m`, `depth_m`, `points_xyz` (X, Y = water height, Z). |

Water widths and depths in-game: river 14 m wide and about 3 m deep (you have to swim it); creeks 2.4–12 m wide. Representative, not every rivulet.
Modern farm ponds, mill ponds, reservoirs and ditches were all removed.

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

`chattooga_resources.json` → `sites[]`, each with `type`, `tier`, `pos_xyz` (on the terrain surface), `rock`, `note`.
Caves also have `facing_dir_xz`, the downhill direction (X, Z), so the mouth faces out of the slope (0,0 for sinkholes).

| type | tier | count | placement rule |
|---|---|---|---|
| `cave_entrance` | major | 5 | limestone/dolomite on steep slopes, favoring bluff bases near the plateau caprock |
| `cave_entrance` | sinkhole | 4 | flatter valley karst |
| `chert_quarry` | major | 4 | chert outcrops, 2 on each side of the valley |
| `chert_nodule` | creek | 90 | creek gravel bars; densest where streams cross chert or Knox, a few everywhere |
| `chert_nodule` | field | 25 | scattered on Knox ground |
| `iron_outcrop` | major | 3 | Red Mountain hematite beds (1 at Lookout's foot, 2 on Taylor's Ridge) |
| `iron_nodule` | field | 12 | brown ore in the valley's red clay |
| `coal_seam` | major | 3 | seams in plateau bluffs and gorges |
| `coal_float` | field | 8 | loose coal on the plateau |

Real geology picks the major sites; the creek/field scatter is spread out on purpose for gameplay.

### vegetation/
`chattooga_vegetation_index.png` holds one byte per pixel, the zone for about 15,000 years ago:

| Value | Zone | Where |
|---|---|---|
| 1 | Grass & sedge openings (prairie-like) | valley floors, some benches — 19% |
| 2 | Jack pine–spruce parkland (open) | the default — 44% |
| 3 | Spruce–jack pine forest (closed) | plateau top, cold north-facing slopes — 25% |
| 4 | Hardwood refuge groves (oak, hophornbeam) | sheltered low hollows, especially under the escarpment — 5% |
| 5 | Bottomland thicket (alder, willow, birch, sedge) | creek and river banks — 1% |
| 6 | Marsh & fen | swamps — 1% |
| 7 | Rocky barrens & bluffs | escarpment faces, steep ridge sides, bare crests — 4% |
| 8 | Water | |

Zones only; plant models aren't chosen yet. Use the index for ground textures and scatter rules (tree type, density, grass, reeds).

## Rebuilding (map-data chat)
```
pip install -r map/pipeline/requirements.txt
bash map/pipeline/run_all.sh        # about 1 minute; rebuilds terrain/, water/, geology/, vegetation/
```
Raw inputs live in `source/` (see `SOURCES.md`). Intermediate arrays go to `map/work/` (git-ignored).
The scatter is seeded, so a rebuild is identical; change the seed in `build_resources.py` to re-roll the scatter spots.
Previews for terrain, water and vegetation were rendered separately and aren't regenerated by `run_all.sh`.
