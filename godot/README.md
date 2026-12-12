# Chattooga Valley: Godot project

The game now runs **Map v3, the coast test patch** (Joe's switch, Dec 12, 2026): the beach act of the fantasy RPG,
coast → Great Swamp → Beech Heart, from `map/v3/` (test patch v1 + v1.1 settlements). Map v2, the Chattooga Valley
(`map/`), stays in the project; F2 switches between the two.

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
3. Press F5. You start on the beach beside the stranger's wreck, facing the sea. The fishing village is ~1.1 km east.

## Maps
| Map | Scene | What it is |
|---|---|---|
| **Map v3 (coast)**, the main scene | `scenes/main_v3.tscn` | **8 × 10 km frame**; the playable patch is Z 2600–10000 (4000 × 3700 at 2 m; the 1300 rows north of it are padding behind the edge). Sea at Y 0 with waves, the blue spring, swamp pools, the meltwater river, 145k trees, the 7 settlement pads flattened and grey-boxed, the wreck, the raid route (M), regions with act, danger and cold. Built from `map/v3` by `tools/rebuild_v3.sh`; checked by `tools/v3_check.tscn`. Its own save (`user://save_v3.json`). |
| **Map v2** | `scenes/main.tscn` | **11.52 × 5.90 km** (5759 × 2948 at 2 m), 18 Terrain3D regions, heights 0–377 m. Near-real heights, uneven west–east squeeze with the strip under Lookout at near-real width, walkable ridge crests, Lookout bluff with four ways up, playable edge from `chattooga_bounds.json`. Built from map-data `623093e`. |

The earlier comparison maps (v1, the widened test and the 10.47 km v2) are retired. F2 switches between v3 and v2.

## What's placed from the map-data layers (v2)
All positions come straight from the JSON files (X east, Z south, meters, NW corner at the origin). Copies live in `terrain/v2/layers/`.
- **Playable edge:** invisible walls along `playable_polygon_xz`, one per segment. The walker is also kept inside the polygon. Tested: walking north into the edge stops at z = 500.9 (edge at 500).
- **Water:** a flat ribbon along each of the 113 stream centerlines, at its water height and `width_m`. Always on. No swimming yet: you walk on the channel bed.
- **Swamps:** a flat water plane at `water_y` inside each outline in `water/chattooga_swamps.json` (30 patches, including Summerville Bottoms).
- **Markers (M toggles):**
  - Resource sites: caves (with mouth direction), chert quarries and nodules, iron, coal.
  - Fauna features: springs, mineral licks, grazing grounds, fords, dens with species.
  - Lines: the 4 ways up (yellow, with length and max grade), the 15 ridge paths (orange), the 49 game trails (brown).
  - Waterfalls.
  - People's camps (14: settled, nomadic, hostile), from `people/chattooga_camps.json`.
- **Backdrop:** map-data's 16 m backdrop, thinned to 32 m (953 × 810), drawn as one mesh 10 km past every edge. The play area is sunk 40 m beneath the detailed terrain. Built by `tools/build_backdrop.gd` into `terrain/v2/backdrop.bin`.
- **Ground textures:** painted from map-data's `ground/chattooga_ground_control.png`. It's encoded into Terrain3D's control map (base, overlay, blend) by a short Python step into `data/ground/control_terrain3d.bin`, then `build_map.gd --control-raw`. 11 slots (`terrain/ground_assets.tres`):
  - Slots 0–4 use the art chat's textures (duff, sandy opening, lichen sandstone, boulder field, seep moss). They're seam-healed and packed by `tools/prototype/prep_ground_textures.py` into `terrain/textures/ground/`.
  - Slots 5–10 (limestone rubble, beech litter, grass opening, bottomland mud and sedge, stream-bank gravel, ridge rock) use their fallback slot's texture, tinted, until their art exists. To swap one in, drop `<slot_name>_albedo_height.png` and `<slot_name>_normal_rough.png` into `terrain/textures/ground/` and rebuild with `--ground`. The map doesn't change.
- **Gameplay layer** (`poi/chattooga_poi.json`):
  - The readout names the region (with its danger rating) from `chattooga_regions.png`, and the nearest landmark within 400 m.
  - The 10 landmarks stand as rough stone silhouettes at `silhouette_height_m` until the hero meshes exist. They're always visible, and they're on the map.
  - The ~470 POIs (12 types) and the 12 rock shelters from `ground/chattooga_ground.json` are markers (M).
- **Readout names:** area, nearest named creek, nearest modern town, plus "on Way up N" or "on a ridge path" when you're on one.

Stream heights: fixed in map-data (Nov 29). Every point is at or above the carved ground, checked with bilinear sampling. `map_layers.gd` keeps a 5 cm never-below-ground safety net.

## What's in this build (combined build, Nov 29)
- **Map data** from map-data `dfe313c` (carved stream channels with banks and per-point widths, 6 river fords, the Lookout plateau as a jack pine savanna): terrain (with the Sky-Iron Crater carved in), ground control, places, minimap, scatter and fauna with model paths, the art mapping, Joe's movement speeds, the starting area and the metals progression.
- **Metals** (`geology/chattooga_metals.json`): markers (M) for the sky-iron mass and its 34 fragments, the two copper caves (with their dens), the hematite beds and the clay beds. A dark lump sits on the crater floor as the main mass. The fragments and clay beds are pickups (Sky-Iron Fragment, Clay) to carry for the later tiers; nothing uses them yet. The copper cave interiors aren't built yet. The 9 sage caches are left unmarked and unbuilt.
- **Starting area** (`map/start/chattooga_start.json`, `scripts/start_area.gd`): a new game begins 25 m east of the Great Beech, facing west toward it and the bluff. Beech Spring and Beech Spring Run are drawn and drinkable. The guaranteed starter pickups are there (6 cobbles in the run, 8 reed clumps, 10 stick spots, 4 straight saplings, 3 bark spots). No predators spawn within 700 m for the first 20 minutes of play. The readout shows the next first goal (spring, camp, quarry, way up, Split Rock) with distance and direction until you've been within 20 m of it. For testing, a new game starts with one of every item (`GS.START_WITH_ALL` in `scripts/game_state.gd`; set it false for the real empty-handed start). Saves from earlier builds are ignored.
- **Ground:** beech litter (slot 6) is now the art chat's texture, toned down a little for the valley (desaturated 38% in its packed albedo, then the slot tint).
- **Grass and sedge** (`scripts/grass.gd`, `shaders/grass_card.gdshader`): the art chat's alpha cards as crossed quads with wind sway, from map-data's undergrowth map at 60% of its count, drawn to about 100 m around you. Sedge in bottomland and marsh, grass elsewhere. Ferns wait for their cards. The cards' bottom 3% is cut (the grey line), they sit 8 cm into the ground, and every face is lit as if facing up so crossed quads don't stripe.
- **First-person hands:** the art chat's right hand holds what's in the hotbar slot: a haft grip for the spear, hafted hammerstone, digging stick, torch, sticks and saplings, a stone grip for small things, open when empty. The hand is drawn 25% over true size and the tools at their own size (the hafted hammerstone a bit smaller), the skin tinted toward the body's olive-tan, and the forearm carried on off the screen. The spear is held in both hands, right hand at the rear, left hand up the shaft.
- **Scatter** (`terrain/v2/scatter/`, built by `tools/prototype/build_scatter_instances.py` then `tools/build_scatter.gd` into the Terrain3D instancer): 190k trees (beech, white pine, hemlock, oak and hophornbeam in their sizes, the jack pine brow set, snags; species without models use the nearest built tree), 123 hero trees, 133k boulders (the tumbled blocks, and the flat slabs on lichen sandstone, at Rock City and the caprock pavements, per map-data's rule), 12 rock-shelter slabs, 50k mossy logs, chert decor. map-data's 96k small rocks are real stones you can pick up (`scatter/loose_stones.bin`), not decoration. Thinned for frame rate: trees 25%, boulders 15%, logs 30% of map-data's density. Trees draw to 1.2 km, giant boulders 3 km, small things 80–200 m.
- **Collision for scatter** (`scripts/scatter_collision.gd`): cylinders for trunks and boulders, and the rock-shelter slabs, in 64 m cells around you. You can't walk through trees or rocks; logs you step over.
- **Loose sticks, stones and chert** (`scripts/pickups.gd`): spread from map-data's pickup density, more stone on boulder ground and chert at the nodule and quarry sites. Never on the ways up, trails or streams.
- **Animals** (`scripts/animals.gd`): groups appear 120–450 m from you by vegetation zone and the fauna JSON's weights and group sizes, scaled to true size. Prey run from you inside 30 m. No animations yet (the art models have none), no attacks, no hunting. Caribou, tapir, gray wolf and black bear have no models and don't appear.
- **Player, tier 1:** inventory, hotbar, every tier 1 item, crafting, clothing, camp pieces, health, stamina, water, saving. Cold is written but switched off (`GS.COLD_ENABLED` in `scripts/game_state.gd`).

## Rebuilding after a map-data sync
From the repo root, with `map/` synced and LFS pulled:
```
python3 godot/tools/prototype/build_derived_maps.py --map map --godot godot          # control map, keep-clear, pickups, grass, vegetation
godot --headless --path godot --script res://tools/build_map.gd -- --height=res://data/terrain/chattooga_height_carved_meters.exr --control-raw=res://data/ground/control_terrain3d.bin --ground=res://terrain/v2/layers/chattooga_ground.json --name=v2 --label="Map v2" --vsq=1.25 --vsq-west=1.15
python3 godot/tools/prototype/build_scatter_instances.py --map map --out godot/terrain/v2/scatter
godot --headless --path godot --script res://tools/build_scatter.gd                    # always after build_map
```
Then `build_places.py` and `build_minimap.py` as below, and copy the changed `map/**/*.json` layers into `godot/terrain/v2/layers/`.

## Tier 1 systems (systems design's spec, `spec/tier1.json`)
- **Recipes** come from the spec: costs, tools that aren't used up (`a|b` = either), stations (the wooden spear needs a lit fire pit within 3 m), and a craft time (a progress bar; closing the inventory cancels it). New items: cordage, grass, gourd, pitch, fire starter (5 uses).
- **Fire:** a new fire pit holds 16 min of fuel (4 sticks), unlit. Click it with the fire starter in hand to light it (3 s, 1 use). E with sticks in hand adds 4 min each, up to 32. E with a torch in hand at a lit pit lights the torch: 8 min of burn while it's in hand; put it away and it goes out, keeping its time.
- **Gathering** (`scripts/gather.gd`): reed clumps on stream banks (E, 3 charges), gourd vines on wet ground (E), standing saplings at forest edges (chop), bark on standing trees (chop; white pine and hemlock give pitch once stripped), fallen logs (chop for bark, E for sticks), chert quarries (hammer), and every grass and sedge card (E, 2 grass). Tool hits add the tool's power against the node's work (hammerstone 3, hafted 6); a wrong tool says what's needed. Things regrow on play time, only when you're 30 m+ away. Building over them hides them; packing up starts their regrowth. Loose sticks come back to the same spot after 30 minutes.
- **Hunting** (`scripts/animals.gd`): swings hit animals for the spec's damage (spear 14, hafted hammerstone 10, hammerstone 6, fists 2; the digging stick none). Wounds bleed (1 hp/s per 10 damage). A doe (45 hp) takes about 3–4 spear hits. A kill leaves a carcass: E to butcher (6–60 s by size). Tier 1 gets small game whole, and meat, fat, bone, sinew and antler from bigger kills; hides need a chert edge (tier 2).

## Animals (creature design's spec, `spec/chattooga_creatures.json`)
- **Encounters:** groups spawn 60–320 m out, mostly ahead, out of view, 70% at places animals use; an encounter director stages a sighting after 75 s without one and forces a crossing at 140 s; small game flushes as you walk; pigeon flocks fly over forest every 3–6 minutes. Region densities and predator rules are the spec's. The readout shows seconds since the last sighting.
- **Behaviour:** notice range by your speed and the cover, an alert pause (they stare), then flee and look back (prey), hold ground and charge if crowded (mastodon, sloth, peccary, rut elk), or stalk and attack (dire wolf packs of 4+, the short-faced bear inside 15 m, the jaguar from behind). Wolves keep off a lit torch or fire. Blocking halves damage.
- **Animation:** the art chat's keyed clips, waves 1 and 2: doe, buck, elk cow and bull, cottontail, turkey, pigeon, dire wolf, peccary, gray fox, mastodons. Walk and run play at game speed ÷ each clip's authored speed (`*.clips.json`). Hit, attack and death play through. Bodies sit on the ground under the front and back feet, pitched to the slope.
- **Hunting** (systems design `spec/hunting_tier1.json`, creature design's hit zones):
  - Damage is the weapon's, times the zone: vitals ×2, head and neck ×1.5 (mastodon ×0.5), body ×1, legs ×0.6 plus a limp.
  - Unaware animals take ×1.5.
  - Wounds bleed for 20 s.
  - **F7** draws the zones.
- **Attacks** land on the clip's hit frame, and only if you're in reach at the animal's height. A block facing the animal takes half and costs stamina; with no stamina the guard breaks.
- **Hit feel** (Driftwright's): sounds (`assets/sfx/`, via `scripts/sfx.gd`), blood, a hit marker, hitstop, the animal squashes and is shoved. When you're hit: a red flash, the view snaps, a stagger.
- **Springs:** map data's 8 (7 GNIS plus Beech Spring). At most 2 groups within 250 m of one, only one of them a large herd.

## Survival controls
| Key | |
|---|---|
| 1–8, mouse wheel | pick a hotbar slot (while flying, 1–3 still set fly speed) |
| Left click | use what's in hand (`scripts/viewmodel.gd`): punch (bare fists, both raised); smash with the hammerstone (lifted high, brought down); swing the hafted hammerstone wide from the side; dig with the digging stick; quick cuts with the torch, sticks and saplings; thrust the pike (two hands; hold the click for a power thrust, the bar under the crosshair fills); throw the throwing spear (hold to throw harder; walk over and press E to take it back, a white mark shows it on the minimap; it can break into 2 sticks); place a camp piece; fill the gourd at water or drink from it (brought to your mouth) |
| Right mouse (hold) | block: bare fists (both come up), the torch, the hafted hammerstone, the pike |
| C | crouch: lower and slower; animals notice you at 0.35 (still) to 0.5 (moving), less again in grass |
| Space at a ledge / wall | pull up over a ledge to 2.15 m; at a taller face, grab on and climb (W up, A/D sideways, Space lets go; uses stamina; 5 m at most on Map v2) |
| In deep water | swim (look down to dive, Space up, C down, Shift fast); 14 s of breath under water; push into a bank to climb out |
| F7 | debug: draw every animal's hit zones |
| H | swap the torch to the other hand |
| E | pick up the stick, stone, reeds, bark, sapling or chert you're looking at (aim at it or just next to it; the prompt shows when it's in reach, about 3.5 m); drink with your hands at a stream, spring or swamp; sleep on a placed bedroll or lie down in a placed tent (saves, and you wake there; a bedroll laid inside the tent is the best night's sleep) |
| R | turn the camp piece you're placing |
| X | pack up the camp piece you're looking at |
| I | inventory (Driftwright-style handling): click to pick up / put down / swap, or drag between slots; right-click takes half a stack or drops one; Shift-click moves hotbar ⇄ pack; 1–8 over a slot moves it to that hotbar slot; E over clothing (or drop it on the doll) wears it, right-click a worn piece to take it off; Sort tidies the pack. The doll is your survivor in your clothing, holding what's in hand: drag to turn, wheel to zoom |
| M | survey labels and markers (off in play) |
| F5 | third-person view over the shoulder: the survivor idles, walks, runs and jumps with the art chat's clips (root motion stripped); aiming still uses the crosshair |
| F9 | debug: one of every item |
| F10 | new game (deletes the save) |

- **Items:** reeds, bark strips, straight saplings (raw), hammerstone, hafted hammerstone, wooden spear, digging stick, torch (lights 14 m around you), gourd water carrier (5 drinks), bark kilt, reed cape, fibre sandals, fibre tent, reed bedroll, fire pit, and the raw stick, stone and chert.
- **Crafting:** hammerstone (1 stone), digging stick (1 sapling), wooden spear (1 sapling), torch (1 stick), hafted hammerstone (stick + stone), fire pit (8 stones + 4 sticks), bark kilt (3 bark strips), fibre sandals (2 bark strips), reed cape (6 reeds + 1 bark strip), reed bedroll (8 reeds), fibre tent (12 reeds + 2 saplings + 2 bark strips). These are placeholders until the gear plan sets real recipes.
- **Picking things up** names what you got; the first time you pick up a kind of item, a card shows its picture, name and what it's for.
- **Camp pieces** go only on level ground (under about 35°), inside the playable edge, and off the ways up, trails and streams. A green ghost means it fits. You can walk into the tent and lay the bedroll inside it; only the fire pit is solid.
- **Stats:** stamina goes on sprinting (12/s) and jumps (8) and comes back after a second. Water lasts about 40 minutes; at zero you slowly lose health. Falls over 4 m hurt. At zero health you wake at your bedroll, or at the start if you haven't slept in one.
- **Saving:** sleeping on a bedroll saves, and the game autosaves every 2 minutes. The save is `user://chattooga_save.json` (position, inventory, clothing, stats, placed camp pieces, what you've picked up).

## Controls (test walker)
| Key | |
|---|---|
| WASD, mouse | move, look |
| WASD | jog, 3.25 m/s (the normal pace) |
| Ctrl | walk, 1.4 m/s |
| Shift | sprint, 6 m/s (uses stamina) |
| Space | jump (4.5 m/s, about 1 m) |
| F | hover mode: constant 5 m/s (8 with Shift), 3 m above the ground, for straight-line timing |
| V | fly mode: free flight where you look; **1 / 2 / 3 = 10 / 20 / 50 m/s**; Space climbs, C descends. It passes the edge walls but stays over the map; V again drops you back inside the playable edge |
| Tab | full map (a small map is always in the top-right corner, with your position and heading) |
| T | start or stop the crossing timer (elapsed time, straight-line and walked distance) |
| F1 | next survey point: plateau top → escarpment foot → valley floor → Taylor's crest → under Lookout at z = 1.2 and 2.95 km (looking west, then east) → Way up 1–4 (bottom, facing up) → a valley ridge path |
| F2 | switch to a comparison map, when there is one |
| M | show or hide the markers |
| Esc | free the mouse |

Walker: eye height 1.65 m, capsule 1.8 × 0.35 m, `floor_max_angle` 50°, no step-up, field of view 75°. Map-data seals the escarpment at 50°, so keep it at or below that.

The readout's real elevation uses v2's vertical factors: ÷1.15 on the Lookout side, ÷1.25 elsewhere. Towns are modern, for orientation only. Directions are map directions, with map north straight up. Real north is 32° to the left of that.

## Rebuilding from map-data
When `map/` changes, merge `map-data` into this branch, then from the repo root:

```
git lfs pull
bash godot/tools/sync_map_data.sh
python3 -c "import cv2,numpy as n; c=cv2.imread('godot/data/ground/chattooga_ground_control.png',-1).astype(n.uint32); ((c[:,:,2]<<27)|(c[:,:,1]<<22)|(c[:,:,0]<<14)).astype('<u4').tofile('godot/data/ground/control_terrain3d.bin')"
godot --headless --path godot --script res://tools/build_map.gd -- --height=res://data/terrain/chattooga_height_carved_meters.exr --control-raw=res://data/ground/control_terrain3d.bin --ground=res://terrain/v2/layers/chattooga_ground.json --name=v2 --label="Map v2" --vsq=1.25 --vsq-west=1.15
cp map/terrain/chattooga_bounds.json map/terrain/chattooga_escarpment.json map/geology/chattooga_resources.json map/fauna/chattooga_fauna.json map/water/chattooga_streams.json map/water/chattooga_swamps.json map/people/chattooga_camps.json map/ground/chattooga_ground.json map/poi/chattooga_poi.json godot/terrain/v2/layers/
python3 -c "import cv2; r=cv2.imread('map/poi/chattooga_regions.png',-1); r[2::4,2::4].copy().tofile('godot/terrain/v2/regions.bin')"
python3 godot/tools/prototype/build_minimap.py --heights map/terrain/chattooga_height_carved_16bit.png --hmax 377.1 --layers godot/terrain/v2/layers --places godot/terrain/v2/places.json --out godot/terrain/v2/minimap.png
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
scenes/              main.tscn (map v2), player.tscn, hud.tscn
scripts/             main.gd (edge, walls, survey points), map_layers.gd (water + markers), places.gd,
                     player.gd, hud.gd, map_config.gd
terrain/             v2/: Terrain3D data, map_info.json, places.json, areas.bin, regions.bin, minimap, layers/, backdrop;
                     ground_assets.tres + textures/ground/ (the 11 ground slots);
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
