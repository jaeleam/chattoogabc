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


## Controls (test walker)
| Key | |
|---|---|
| WASD, mouse | move, look |
| Shift | sprint (8 m/s; walking is 5 m/s) |
| Space | jump |
| F | hover mode: constant speed a few meters above the ground. Use it for the straight-line ridge-to-ridge time (target about 20 min). |
| T | start or stop the crossing timer (shows elapsed time, straight-line and walked distance) |
| F1 | jump to the next survey point: plateau top → escarpment foot → valley floor → Taylor's Ridge crest |
| Esc | free the mouse |

The readout shows position across the map, and ground height both in game meters and as the real elevation it stands for.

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

It writes `terrain/data/` (Terrain3D regions, 2 km each), `terrain/map_info.json` (size and height range, which the game reads), the placeholder look, and the scene if it's missing. The map's north-west corner is at the world origin, with +X east and +Z south, matching `map/README.md` in the repo.

`tools/make_test_heightmap.gd` regenerates the stand-in heightmap.

## Layout
```
addons/terrain_3d/   Terrain3D 1.1.0
data/                copy of ../map layers (git-ignored; filled by tools/sync_map_data.sh)
scenes/              main.tscn (map), player.tscn, hud.tscn
scripts/             main.gd (bounds, edge walls, survey points), player.gd, hud.gd, map_config.gd
terrain/             built Terrain3D data, material, textures (generated)
tools/               build_map.gd, sync_map_data.sh, make_test_heightmap.gd
```

## Notes
- Terrain3D's region size has to come before `data_directory` in `main.tscn`, or Terrain3D crashes on load. The build tool writes them in that order.
- Terrain3D crashes under Godot's `--headless` *game* mode. The build tool is fine headless, but the game needs a real display.
- The textures are placeholders: 64 px pixel noise in late-autumn grass, rock and dirt, slope-blended by Terrain3D's auto shader with nearest filtering. Ground-cover zones replace them later.
