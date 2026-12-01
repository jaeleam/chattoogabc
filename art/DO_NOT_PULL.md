# What the build should and shouldn't pull from `art/animal-library`

The build chat merges this branch into `godot`. Game assets are the models in `art/models/` (except the folders below),
the textures in `art/textures/`, and the cards in `art/cards/`. Everything else is source art, review material or
superseded work.

## Do not pull

| Path | Why |
|---|---|
| `art/models/previews/` | review images for Joe, not game assets |
| `art/**/explorations/` | rejected concept rounds |
| `art/models/clothing/unfitted/` | raw garment builds before fitting; the fitted `tier1_*_average.glb` are the game files |
| `art/models/animals/whitetail_doe_walk_test.glb` | Tripo's preset walk; superseded by `whitetail_doe_anim_keyed.glb` |
| `art/models/animals/short_faced_bear_anim_keyed.glb` | an early pass on the old leg rules; wave 3 redoes it. Use the `_rigged.glb` until then |
| `art/models/plants/felled/beech_mature_top.glb` | only if the build doesn't do the falling tree yet; it's otherwise fine |
| Concept and spec sheets: `art/animals/`, `art/plants/`, `art/gear/`, `art/rugs/`, `art/characters/`, `art/scatter/`, `art/kit-sandstone/`, `art/kit-limestone/`, `art/vibe/` | source art the models were built from |
| `art/models/gear/tier1_wooden_spear_stuck.glb`, `_stuck_ground.glb`, `_broken.glb` | the 2 m spear is now the pike (melee only); use the `tier1_throwing_spear_*` props |
| `tools/art/` | the scripts that make the assets; nothing in the game uses them |

## Pull

| Path | What |
|---|---|
| `art/models/animals/*_rigged.glb` | rigged animals with no clips |
| `art/models/animals/*_anim_keyed.glb` + `*_anim_keyed.clips.json` | animals with keyed clips (route A); the JSON lists each clip's frames, loop flag and the speed it was authored at |
| `art/models/characters/*` | survivors (Mixamo skeleton), plus `survivor_male_average_anim.glb` with idle, walk, run, jump, slash |
| `art/models/clothing/tier1_*_average.glb` | fitted Tier 1 clothing |
| `art/models/gear/`, `art/models/harvest/` | tools, camp items, harvesting props |
| `art/models/plants/`, `rocks/`, `scatter/` | trees, rocks, scatter; `plants/felled/` for felled trees |
| `art/models/viewmodel/` | first-person hands |
| `art/textures/`, `art/cards/` | ground textures, gear textures, decals, grass and sedge cards |
| `art/ui/` | HUD and minimap icons |

New files land under the same rules. If a new folder appears and isn't listed here, ask in `docs/handoff/` before pulling it.

## Map v3 content (Dec 1): pull at the v3 switch, not before
- `art/models/v3/` and `art/textures/v3/`: swamp and coast items (river cane, cane spear, fish net, crude pots, swamp clay bank). Built for Map v3; the build stays on Map v2 until map data's test patch is proven.
