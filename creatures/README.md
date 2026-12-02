# Creature design: Seven Sages (Chattooga County, fall, ~12,500 years ago)

How animals behave in play. Owned by the creature design chat; the build chat implements, art animates.
Megafauna are kept more common than they really were, on purpose (Joe).

| File | What | For |
|---|---|---|
| [`opening.md`](opening.md) | The first 30 minutes, animal side: what's in view minute by minute, threat phases, predators that warn before they bite | build, systems design |
| [`stalking.md`](stalking.md) | Arrival grace, staging outside notice range, scaled flee distances, the wary walk-off, giants near the start, and a table of notice and flee distances by movement and cover | build |
| [`encounters.md`](encounters.md) | Why Joe saw no animals in 30 minutes, and spawn rules by zone and region to get a sighting every 2–3 minutes | build |
| [`behavior.md`](behavior.md) | Behaviour sheet for all 18 species: herd or loner, role, when they notice and flee, attacks, day or night | build |
| [`animations.md`](animations.md) | Clip list per animal, in priority order, plus attack, warning and hit-reaction clips | art |
| [`hit-zones.md`](hit-zones.md) | Hit-zone shapes per species, which states count as unaware, spears stuck in fleeing animals, the hide scraper as the skinning edge | build, systems design |
| [`hunting.md`](hunting.md) | Size class and materials per species, tier 1 hunting, fish, small game, drops, and where tier 2 materials come from | build, systems design |
| [`chattooga_creatures.json`](chattooga_creatures.json) | All of the above as data | build |
| [`v3/`](v3/README.md) | **Map v3, do not pull yet:** coast and swamp species, danger by region and act, migration, swamp stealth |
| `tools/build_creature_spec.py` | The source: edit it, run it, and it rewrites the JSON, `behavior.md`, `animations.md` and `hunting.md` | creature design |

**Inputs:** map-data's `map/fauna/chattooga_fauna.json` (species ids, zone weights, group sizes, true sizes; this spec doesn't repeat them), `map/poi/chattooga_poi.json` (regions and danger ratings), the art handoffs on `art/animal-library`, and `godot/scripts/animals.gd` (the current spawner).

## Joe's calls (Nov 30, night)
- A tier 1 wooden spear **can** kill a deer: hard, not instant (a vital hit and a short track; see `hunting.md`). Spears will be throwable (systems design).
- Small game must be huntable in tier 1.
- **No stand-ins:** caribou, gray wolf, black bear and tapir wait for their real models.
- Animal animation: art keys clips by script (it worked on the deer), wave by wave from `animations.md`.

## Open
- New small game (squirrel, grouse, raccoon, muskrat, box turtle, waterfowl) and fish species: proposals in `hunting.md` for animal research to confirm and art to build.

## Change log
- **Dec 1, evening:** after Joe's playtest: arrival grace (8 s), staging outside notice range, flee distance scaling with notice, the wary walk-off, turkey hunting methods, no giants near the start in the calm phase (`stalking.md`). v3: gator #1 passive until chapter 5 if the glyptodont ground can't move.
- **Nov 30, 23:xx:** Map v3 started in `creatures/v3/` (do not pull): coast and swamp species, danger by region and act, migration, stealth.
- **Nov 30, night (2):** flee and charge acceleration per species (deer 0.6 s, as systems design asked in fe99cb9).
- **Nov 30, late night:** agreed systems design's opening (b4369c4): timeline, the gentle wolf pair, first-hour valley limits, packs of 2–3 near the start, forced crossings prey only, butcher times 3/8/12/20 s, crouch, throw noise.
- **Nov 30, later:** after Joe's playtest: the opening's animal side, threat phases, predator warning and attack tuning, balance fixes (valley too quiet, plateau too deadly), crouch numbers, combat clip list.
- **Nov 30, late:** hit zones, awareness, stuck spears and field skinning for systems design (f4d0684); spring rules for map data's 8 springs (cfa33d0): smaller hubs, caps, shared hubs for close pairs.
- **Nov 30, night:** Joe's answers; size classes (small, medium, large, megafauna) and materials per species for systems design; tier 1 hunting (hit zones, bleeding, deer with a spear, small-game methods); fish; small-game candidates; spring rules.
- **Nov 30:** first version: encounter rules, behaviour sheet, animation list, hunting and drops.
