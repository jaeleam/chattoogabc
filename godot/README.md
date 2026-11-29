# Chattooga Valley: Godot project

The Seven Sages Region 1 north map: the real Chattooga Valley terrain, condensed, walkable in first person.

| | |
|---|---|
| Engine | **Godot 4.7.2-stable** (standard build, GDScript). It should open in 4.8 when that goes stable. |
| Terrain | **Terrain3D 1.1.0**, already in `addons/terrain_3d` and enabled. |
| Physics | **Jolt Physics** (Project Settings → Physics → 3D), 60 ticks, physics interpolation on. |
| Renderer | Forward+ |

## Open and play
This folder lives on the repo's `godot` branch, next to `map/` from the map-data chat. The built terrain is committed, so it opens and plays straight away.

1. Open `godot/project.godot` in Godot 4.7.2.
2. The first open imports assets and restarts once for the Terrain3D plugin. That's normal.
3. Press F5. You start on the Lookout Mountain plateau, facing east.

## Two maps (scale test)
| Map | Scene | What it is |
|---|---|---|
| **Current (v1)** | `scenes/main.tscn` | The map-data heightmap as-is: real distances ÷2.9, heights ÷2. |
| **TEST: wide ridges, taller borders** | `scenes/main_wide.tscn` | Same valley reshaped for game feel (see below). |

Press **F2** to swap between them. You land at the same survey point, so you can compare the same spot.

The test map, made by `tools/prototype/widen_ridges.py` from the v1 heightmap:
- **Uneven squeeze, west to east:** flat valley floor squeezed to about 0.55–0.6× its v1 width; ridges widened about 1.3×, the plateau about 1.3×. The total width stays the same.
- **Broader crests:** knife-edge tops rounded into benches. Taylor's top goes from 20–30 m to about 55–70 m wide, inner ridges from 30–60 m to 70–95 m.
- **Taller borders:** Lookout at real height ÷1.15 (plateau up to ~358 m), Taylor's at ÷1.3 (crest ~175–185 m).
- Height only. Water, rock types, vegetation, resources and trails aren't reshaped. If the test feels right, the map-data pipeline applies it to every layer.


## Controls (test walker)
| Key | |
|---|---|
| WASD, mouse | move, look |
| Shift | sprint (8 m/s; walking is 5 m/s) |
| Space | jump |
| F | hover mode: constant speed a few meters above the ground. Use it for the straight-line ridge-to-ridge time (target about 20 min). |
| T | start or stop the crossing timer (shows elapsed time, straight-line and walked distance) |
| F2 | switch between the current map and the test map |
| F1 | jump to the next survey point: plateau top → escarpment foot → valley floor → Taylor's Ridge crest |
| Esc | free the mouse |

The readout shows where you are: the area (Lookout plateau, Lookout bluffs, valley floor, valley ridge, Taylor's crest or slopes, east of Taylor's), the nearest named creek within 150 m, and the nearest modern town with distance and direction. Towns are for orientation only; none exist in-game. Directions are map directions, with map north straight up. Real north is 32° to the left of that. The readout also shows position and ground height.

## Rebuilding the terrain from a heightmap
When the map-data chat updates `map/`, merge `map-data` into this branch, then from the repo root:

```
git lfs pull
bash godot/tools/sync_map_data.sh
godot --headless --path godot --script res://tools/build_map.gd -- --height=res://data/terrain/chattooga_height_carved_meters.exr
```

- `--spacing=2.0`: meters per heightmap pixel (v1 is 2 m).
- `--rebuild-scene`: regenerate `scenes/main.tscn`. Leave it off once you've edited the scene by hand.
- `--rebuild-assets`: regenerate the placeholder textures and material.

Add `--name=v1 --label="Current (v1)" --switch-to=wide`. It writes `terrain/<name>/data/` (Terrain3D regions, 2 km each), `terrain/<name>/map_info.json`, the shared placeholder look, and the map's scene if it's missing.

Place names (`terrain/<name>/places.json` + `areas.bin`) come from `tools/prototype/build_places.py`. The test map's heightmap comes from `tools/prototype/widen_ridges.py`. Both need Python with numpy, scipy, opencv-python and pyproj:
```
python3 godot/tools/prototype/widen_ridges.py map/terrain/chattooga_height_carved_16bit.png godot/data/prototype/wide.r16
python3 godot/tools/prototype/build_places.py --heights map/terrain/chattooga_height_carved_16bit.png --map-dir map --out godot/terrain/v1
python3 godot/tools/prototype/build_places.py --heights godot/data/prototype/wide_meters.npy --warp godot/data/prototype/wide_warp_fwd.npy --map-dir map --out godot/terrain/wide
godot --headless --path godot --script res://tools/build_map.gd -- --height=res://data/prototype/wide.r16 --r16-size=4483x2948 --r16-range=0,358.4596 --name=wide --label="TEST: wide ridges, taller borders" --switch-to=v1
``` The map's north-west corner is at the world origin, with +X east and +Z south, matching `map/README.md` in the repo.

`tools/make_test_heightmap.gd` regenerates the stand-in heightmap.

## Layout
```
addons/terrain_3d/   Terrain3D 1.1.0
data/                copy of ../map layers (git-ignored; filled by tools/sync_map_data.sh)
scenes/              main.tscn (map), player.tscn, hud.tscn
scripts/             main.gd (bounds, edge walls, survey points), player.gd, hud.gd, map_config.gd
terrain/             per-map folders (v1/, wide/) with Terrain3D data and places; shared material, textures
tools/               build_map.gd, sync_map_data.sh, make_test_heightmap.gd
tools/prototype/     widen_ridges.py (scale test), build_places.py (area names)
```

## Notes
- Terrain3D's region size has to come before `data_directory` in `main.tscn`, or Terrain3D crashes on load. The build tool writes them in that order.
- Terrain3D crashes under Godot's `--headless` *game* mode. The build tool is fine headless, but the game needs a real display.
- The textures are placeholders: 64 px pixel noise in late-autumn grass, rock and dirt, slope-blended by Terrain3D's auto shader with nearest filtering. Ground-cover zones replace them later.
