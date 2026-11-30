# Creature design: Seven Sages (Chattooga County, fall, ~12,500 years ago)

How animals behave in play. Owned by the creature design chat; the build chat implements, art animates.
Megafauna are kept more common than they really were, on purpose (Joe).

| File | What | For |
|---|---|---|
| [`encounters.md`](encounters.md) | Why Joe saw no animals in 30 minutes, and spawn rules by zone and region to get a sighting every 2–3 minutes | build |
| [`behavior.md`](behavior.md) | Behaviour sheet for all 18 species: herd or loner, role, when they notice and flee, attacks, day or night | build |
| [`animations.md`](animations.md) | Clip list per animal, in priority order | art |
| [`hunting.md`](hunting.md) | Drops, tools, butchering, and where tier 2 fur, hides, sinew, bone and antler come from | build, systems design |
| [`chattooga_creatures.json`](chattooga_creatures.json) | All of the above as data | build |
| `tools/build_creature_spec.py` | The source: edit it, run it, and it rewrites the JSON, `behavior.md`, `animations.md` and `hunting.md` | creature design |

**Inputs:** map-data's `map/fauna/chattooga_fauna.json` (species ids, zone weights, group sizes, true sizes; this spec doesn't repeat them), `map/poi/chattooga_poi.json` (regions and danger ratings), the art handoffs on `art/animal-library`, and `godot/scripts/animals.gd` (the current spawner).

## Open questions for Joe
- **Animation route:** hand-keying in Blender or a bought animal pack (art is waiting on this). The clip list works for either.
- **Stand-ins** for the four unbuilt animals (black bear from the short-faced bear, gray wolf from the dire wolf), or leave them out until built.
- **Large-game hunting with tier 1:** right now a wooden spear kills a doe in about 4 hits. The spec assumes tier 1 is for small game, and deer only when you get lucky.

## Change log
- **Nov 30:** first version: encounter rules, behaviour sheet, animation list, hunting and drops.
