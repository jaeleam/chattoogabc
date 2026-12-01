# Seven Sages: systems design

The rules of play, written before the build chat codes them. Branch `systems-design`. Owner: the systems design chat.
The build chat merges this branch into `godot` itself. **Only build what's marked PULL.** DO NOT PULL docs are drafts for Joe.

| Doc | Pull? | What's in it |
|---|---|---|
| [tier1-spec.md](tier1-spec.md) + [data/tier1.json](data/tier1.json) | **PULL** | Tier 1 recipes, fire, gatherables and regrowth, harvesting rules and tool powers |
| [hunting-tier1.md](hunting-tier1.md) + [data/hunting_tier1.json](data/hunting_tier1.json) | **PULL** | Rev 2: wooden pike (melee, block) and throwing spear (click to throw, hold to charge, stack 4); thrown stones; hit zones; the deer and small-game check |
| [opening-30min.md](opening-30min.md) + [data/opening.json](data/opening.json) | **PULL** | The first 30 minutes: rules, minute-by-minute plan, goal chain, tutorial prompts, survival tips, sage marks, asks to creature design |
| [camp-and-food.md](camp-and-food.md) + `camp_and_food` in data/tier1.json | **PULL** | Cooking at the fire pit, Enshrouded-style food buffs (3 slots, mild Hungry), reed basket and buried cache, pack 32 and bigger stacks, tent vs bedroll, crouch, butchering flow, death |
| [forage-tier1.md](forage-tier1.md) + [data/forage_tier1.json](data/forage_tier1.json) | **PULL** | The 10 fall foods, roasting, parching, cracking, acorn leaching, Bitter/Pucker/Sick, hazard plants and their look-alike names, first frost, mast years and mast drops, placement densities |
| [tier2-spec.md](tier2-spec.md) + [data/tier2.json](data/tier2.json) | **DO NOT PULL** | Tier 2 draft: chert, fur, bow, pottery, stations, clothing, camp, felling, hunger |
| [skills.md](skills.md) | **DO NOT PULL** | Craft skills (pottery, knapping, hide-working, fire-making); data in tier2.json |

Item ids match `godot/scripts/items.gd` (branch `godot`) and creature design's ids (branch `creature-design`). Every recipe input
and output in the data is checked against those plus the new items listed in each data file.

**Units:** craft times in seconds; regrowth, burn and spoil times in minutes of play until day and night exist.

**Map v3:** see [v3/README.md](v3/README.md) (only the cold system is PULL, for v3 prep).
