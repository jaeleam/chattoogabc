# Creature design for Map v3 "The Long Walk North": DO NOT PULL yet

Map v2 stays live and keeps `creatures/chattooga_creatures.json`. This folder is for Map v3; the build should read it only when it switches to the v3 map.

| File | What |
|---|---|
| `coast-swamp-species.md` | The 7 new coast and swamp species (the glyptodont is a herd of 2-4): giant and gopher tortoise, alligator, tundra swan, pampathere, glyptodont, manatee (watch only) |
| `north-species.md` | The 5 new Frozen North species: Columbian mammoth, helmeted musk ox, stag-moose, horse, ancient bison; spawn weights by north zone |
| `systems-asks.md` | Answers to systems design (10aa60c): fish for the net, pelt sources by region, the glyptodont herd set piece, a guaranteed gopher tortoise, guards for the drowned village and the north's ruins |
| `v3-rules.md` | Danger by region and act (replaces v2's play-time phases), the opening re-keyed to coast, swamp edge and Beech Heart, springs, wolf pack sizes by region, herd migration, swamp fog and cane stealth, animal materials by region |
| `v3_creatures.json` | All of it as data |
| `build_v3_spec.py` | The source: edit, run, and it rewrites the JSON and both docs |

Coast, swamp and north species are all specced. Caribou (v2 spec) still needs its model.
