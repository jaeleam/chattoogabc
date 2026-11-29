# Chattooga Valley: Godot project

The Seven Sages Region 1 north map: the real Chattooga Valley terrain, condensed, walkable in first person.
Built from **map v2** (branch `map-data`, folder `map/`; spec in `map/README.md`).

| | |
|---|---|
| Engine | **Godot 4.7.2-stable** (standard build, GDScript). It should open in 4.8 when that goes stable. |
| Terrain | **Terrain3D 1.1.0**, already in `addons/terrain_3d` and enabled. |
| Physics | **Jolt Physics** (Project Settings → Physics → 3D), 60 ticks, physics interpolation on. |
| Renderer | Forward+ |

## Open and play
The built terrain is committed, so it opens and plays straight away.

1. Open `godot/project.godot` in Godot 4.7.2.
2. The first open imports assets and restarts once for the Terrain3D plugin. That's normal.
3. Press F5. You start on the Lookout Mountain plateau, facing east.

## Maps
| Map | Scene | What it is |
|---|---|---|
| **Map v2, wider inner valley** (main) | `scenes/main.tscn` | **11.52 × 5.90 km** (5759 × 2948 at 2 m), 18 Terrain3D regions, heights 0–377 m. Near-real heights, uneven west–east squeeze with the strip under Lookout at near-real width, walkable ridge crests, Lookout bluff with four ways up, playable edge from `chattooga_bounds.json`. |
| Previous v2 | `scenes/main_v2_previous.tscn` | The 10.47 km version from before the inner valley was widened, with its own layers. Kept so F2 can compare the stretch under Lookout. |

## What's placed from the map-data layers (v2)
All positions come straight from the JSON files (X east, Z south, meters, NW corner at the origin). Copies live in `terrain/v2/layers/`.
- **Playable edge:** invisible walls along `playable_polygon_xz`, one per segment. The walker is also kept inside the polygon. Tested: walking north into the edge stops at z = 500.9 (edge at 500).
- **Water:** a flat ribbon along each of the 113 stream centerlines, at its water height and `width_m`. Always on. No swimming yet: you walk on the channel bed.
- **Swamps:** a flat water plane at `water_y` inside each of the 29 outlines in `water/chattooga_swamps.json`.
- **Markers (M toggles):**
  - Resource sites: caves (with mouth direction), chert quarries and nodules, iron, coal.
  - Fauna features: springs, mineral licks, grazing grounds, fords, dens with species.
  - Lines: the 4 ways up (yellow, with length and max grade), the 15 ridge paths (orange), the 49 game trails (brown).
  - Waterfalls.
  - People's camps (14: settled, nomadic, hostile), from `people/chattooga_camps.json`.
- **Backdrop:** map-data's 16 m backdrop, thinned to 32 m (953 × 810), drawn as one mesh 10 km past every edge. The play area is sunk 40 m beneath the detailed terrain. Built by `tools/build_backdrop.gd` into `terrain/v2/backdrop.bin`.
- **Readout names:** area, nearest named creek, nearest modern town, plus "on Way up N" or "on a ridge path" when you're on one.

Stream heights: fixed in map-data (Nov 29). Every point is at or above the carved ground, checked with bilinear sampling. `map_layers.gd` keeps a 5 cm never-below-ground safety net.

## Controls (test walker)
| Key | |
|---|---|
| WASD, mouse | move, look |
| Shift | sprint (8 m/s; walking is 5 m/s) |
| Space | jump (4.5 m/s, about 1 m) |
| F | hover mode: constant speed 3 m above the ground, for straight-line timing |
| V | fly mode: free flight where you look; **1 / 2 / 3 = 10 / 20 / 50 m/s**; Space climbs, C descends. It passes the edge walls but stays over the map; V again drops you back inside the playable edge |
| Tab | full map (a small map is always in the top-right corner, with your position and heading) |
| T | start or stop the crossing timer (elapsed time, straight-line and walked distance) |
| F1 | next survey point: plateau top → escarpment foot → valley floor → Taylor's crest → under Lookout at z = 1.2 and 2.95 km (looking west, then east) → Way up 1–4 (bottom, facing up) → a valley ridge path |
| F2 | switch between the current map and the previous v2 (same survey point) |
| M | show or hide the markers |
| Esc | free the mouse |

Walker: eye height 1.65 m, capsule 1.8 × 0.35 m, `floor_max_angle` 50°, no step-up, field of view 65°. Map-data seals the escarpment at 50°, so keep it at or below that.

The readout's real elevation uses v2's vertical factors: ÷1.15 on the Lookout side, ÷1.25 elsewhere. Towns are modern, for orientation only. Directions are map directions, with map north straight up. Real north is 32° to the left of that.

## Rebuilding from map-data
When `map/` changes, merge `map-data` into this branch, then from the repo root:

```
git lfs pull
bash godot/tools/sync_map_data.sh
godot --headless --path godot --script res://tools/build_map.gd -- --height=res://data/terrain/chattooga_height_carved_meters.exr --name=v2 --label="Map v2 (wider inner valley)" --switch-to=v2_previous --vsq=1.25 --vsq-west=1.15
cp map/terrain/chattooga_bounds.json map/terrain/chattooga_escarpment.json map/geology/chattooga_resources.json map/fauna/chattooga_fauna.json map/water/chattooga_streams.json map/water/chattooga_swamps.json map/people/chattooga_camps.json godot/terrain/v2/layers/
godot --headless --path godot --script res://tools/build_backdrop.gd -- --exr=res://data/backdrop/chattooga_backdrop_16m_meters.exr --meta=res://data/backdrop/chattooga_backdrop_meta.json --map=v2
MAP_TRANSFORM=map/terrain/chattooga_transform.npz python3 godot/tools/prototype/build_places.py --heights map/terrain/chattooga_height_carved_16bit.png --map-dir map --out godot/terrain/v2
```

`build_map.gd` options:

| Option | What it does |
|---|---|
| `--spacing` | Meters per pixel (2.0). |
| `--name` | Map folder under `terrain/` (v2 is the default map, so its scene is `scenes/main.tscn`). |
| `--label` | The name shown in the readout. |
| `--switch-to` | The map F2 switches to. |
| `--vsq`, `--vsq-west` | Vertical factors for the readout. |
| `--rebuild-scene` | Regenerate the map's scene (otherwise it's kept). |
| `--rebuild-assets` | Regenerate the placeholder textures. |

`build_places.py` needs Python with numpy, scipy, opencv-python and pyproj.

## Layout
```
addons/terrain_3d/   Terrain3D 1.1.0
data/                copy of ../map layers (git-ignored; filled by tools/sync_map_data.sh)
scenes/              main.tscn (current map), main_v2_previous.tscn (before the widening), player.tscn, hud.tscn
scripts/             main.gd (edge, walls, survey points), map_layers.gd (water + markers), places.gd,
                     player.gd, hud.gd, map_config.gd
terrain/             v2/ and v2_previous/: Terrain3D data, map_info.json, places.json, areas.bin, layers/, backdrop;
                     shared placeholder material and textures
tools/               build_map.gd, build_backdrop.gd, sync_map_data.sh, make_test_heightmap.gd
tools/prototype/     build_places.py (area names), widen_ridges.py (the scale test that led to v2)
```

## Notes
- In the map scenes, Terrain3D's `region_size` must come before `data_directory`, or it crashes on load. The build tool writes them in that order.
- Terrain3D crashes under Godot's `--headless` *game* mode. The build tool is fine headless, but the game needs a display.
- Placeholder ground: 64 px pixel textures, slope-blended (grass/rock). Ground textures from the vegetation and rock maps come next.
- Map image per map: `terrain/<map>/minimap.png`, from `tools/prototype/build_minimap.py` (hillshade, water, swamps, edge, ways up, ridge paths, towns).
- Terrain material has `projection_enabled` on (side projection for steep faces). The bluff faces still streak, because map-data's caprock bluff is a 20 m drop inside one 2 m pixel. See HANDOFF_FOR_MAP_DATA.md.
- Test hook: `-- --views=DIR;x,height,z,yaw,pitch;...` saves pictures from given spots.
- Test hook: `-- --screenshots=DIR` saves a picture at every survey point plus two aerial views, runs the edge walk test, then quits.
