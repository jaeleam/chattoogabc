# Seven Sages: systems design

The rules of play, written before the build chat codes them. Branch `systems-design`. Owner: the systems design chat.

| Doc | Status | What's in it |
|---|---|---|
| [tier1-spec.md](tier1-spec.md) | **Final for build** (first-pass numbers) | Tier 1 recipes, fire, gatherables and regrowth, harvesting rules and tool powers |
| [data/tier1.json](data/tier1.json) | Final for build | The same as data: new items, recipes, fire, regrow rules, gatherables, tool powers |
| [tier2-spec.md](tier2-spec.md) | Draft for Joe | Chert, fur, bow, pottery: materials, butchering, stations, recipes, clothing, camp |
| [data/tier2.json](data/tier2.json) | Draft | The same as data |

Item ids match `godot/scripts/items.gd` on branch `godot`. Every recipe input and output in the data is checked against
`items.gd` plus the new items listed in each data file.

**Units:** craft times in seconds; regrowth and burn times in minutes of play (the save's play clock) until day and night exist.
