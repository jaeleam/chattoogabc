# Seven Sages: the first 30 minutes

Systems design chat (lead), with creature design (the animal side), Nov 30, 2026. **Status: PULL.**
Data: [`data/opening.json`](data/opening.json) (goal chain, tutorial prompts, tips). New systems it relies on: [camp-and-food.md](camp-and-food.md).

**Joe's playtest:** "I spawn in and don't know what to do, then animals pop up everywhere and kill me."
**Aim:** a calm, beautiful first ten minutes with one thing to do at a time; a working camp, a fire and a first meal by about minute 20;
a reason to look past the valley; and the first real danger arriving after that, from far off, with a warning, and survivable.

## 1. Rules for the opening (all of them switch off at minute 35, or once the player has slept once, whichever comes later)

| Rule | Value | Owner |
|---|---|---|
| No hostile predators staged or spawned anywhere within **1,200 m** of the player | first **25 min** of play | creature design (extends today's 700 m / 20 min start rule) |
| First predator: a staged, readable encounter (section 4) | minute 25–35 | creature design |
| Prey sightings | one staged at minute 1–2 at Beech Spring; then the normal director, at its gentler pace (section 4) | creature design |
| Starting stats | health 100, stamina 100, water **60**, no food buffs (Hungry from minute 5: mild) | systems design |
| **Newcomer grace:** dying in the first 35 min keeps the whole inventory; you wake at your bedroll or the Great Beech | | systems design |
| After grace: dying drops the pack (not the hotbar or worn clothing) in a bundle at the spot, marked on the minimap until picked up | | systems design |
| The goal tracker (top left) shows the current goal, its distance and an arrow | always, until the chain is done; can be hidden in options | build (UI) |

Water at 60 means a drink in the first few minutes. Food is Enshrouded-style (Joe): no hunger bar, just buffs, and a mild
*Hungry* (no passive healing, slower stamina) from minute 5 until the first meal, so the hunt and the cook have a felt point without
any danger. See camp-and-food.md section 2.

## 2. Minute by minute

Times are for a player who follows the tracker at a jog with some looking around. Distances are from the spawn (map-data's start json).

| Min | What the player sees and does | Goal in the tracker | What it teaches |
|---|---|---|---|
| 0:00 | Fade in under the **Great Beech**, facing west: the tree, the Lookout bluff behind it, late-autumn light, birdsong. No HUD for 4 s, then the bars and the first goal fade in. One line of the Sage's thought: *"Thirsty. There's water close; I can hear it."* | **Drink.** Beech Spring, 243 m W | Looking around; the tracker |
| 0:30 | On the way, the first item card: a **loose stone** or **stick** picked up by walking over the prompt. | | E picks things up |
| 1–2 | **Staged sighting:** a doe and fawn (stand-in: a doe at 0.6 scale, Joe OK) drinking at Beech Spring, unaware, 60–80 m off as the player arrives. They lift their heads, stare, stamp and trot off into the beech. No threat. | | Animals notice you; prey runs |
| 2–3 | Kneel and drink at the spring (E). The gourd vine by the spring shows its prompt. | **Make a hammerstone** | |
| 3–5 | Cobbles lie in the spring run below. Pick one up, open the inventory (I), craft the hammerstone (1 stone). | **Gather reeds** | The crafting tab; tools kept vs consumed |
| 5–8 | Reed clumps along the run (E, 3 pulls each). Craft 2–3 cordage. Optional: pick the gourd and make the carrier (fill it at the spring). | **Make fire** | Cordage is the binding in everything |
| 8–13 | Sticks and bark east and south of the spring. Craft the fire starter (2 sticks + 1 bark), the fire pit (6 stones + 4 sticks). Place it (green ghost), click it with the fire starter: flames, smoke, crackle. Save point: *"A fire. Somewhere to come back to."* | **Make throwing spears** | Placing camp pieces; lighting; a home base |
| 13–16 | Cut a sapling with the hammerstone (4 hits), craft **2 throwing spears** at the lit fire. | **Hunt something small** | Chopping; the fire as a crafting station |
| 16–20 | **Staged flush:** a cottontail (or turkey) bolts 15–25 m ahead within 150 m of the fire. Click to throw (or hold to throw harder); stones work too. Retrieve the spear (E). Butcher the rabbit (3 s). | **Cook and eat** | Throwing, retrieving, butchering |
| 20–22 | Roast the meat at the fire (camp-and-food.md), eat it: the first food buff (more health, slow healing). *"Better."* Beechnuts under the Great Beech are the backup food if the hunt fails. | **Make a bedroll** | Cooking; food fixes hunger |
| 22–26 | Reeds or grass for the bedroll. Place it by the fire. Sleeping on it sets where you wake and saves. | **Look east** | Respawn point; saving |
| 24–26 | **The reason to explore:** a thin column of smoke rises over the trees to the NE: the **Chelsea settled camp** (838 m). And the first **sage mark** shows on the map (section 3). The tracker offers both. | **Find the smoke** / **Find the mark** (player's choice) | There's more out there |
| 25–35 | **First danger, readable** (section 4): a wolf howl from one side, then two wolves crossing open ground 150–200 m off. They watch, follow at a distance, and leave if the player keeps a torch or stays near the fire. If the player is weak or carrying fresh meat, they come in, one at a time, with a growl first. | | Fire and torches keep wolves off; meat draws them |
| 30+ | Free play. Remaining tracker goals: build a tent, reach the camp, the sage mark, the chert quarry (716 m SE, for later). | | |

## 3. A reason to explore: the sage marks
The Seventh Sage isn't the first. Earlier sages left **marks**: an ochre handprint on a rock shelter wall, a carved stone, a cache.
- **First mark:** the **rock shelter** in the boulder field (665 m W, up the slope under the bluff): map-data's "first artifact spot".
  When the first fire is lit, the minimap shows a faint ochre symbol there; the Sage thinks *"Someone was here before me. Up there, under the cliff."*
- **At the mark:** a small reward (a better hammerstone or a cordage bundle) and a short memory that points to the next mark,
  chaining toward the 9 sage-cache ruins (map-data) over the game.
- **Hand-back:** the marks' names, the memory text and which caches they point to are **lore's**; their placement is **map-data's**
  (the cache sites exist). The reward items are systems design's (kept small: a tier 1 head start, never a tier skip).

## 4. Animals in the opening (creature design owns; these are the asks)
1. **Pace:** Joe saw **1 sighting in 10 min in the valley** and **11 on the plateau**, with dire wolves killing him. Target for the valley
   in the first 30 min: a sighting every **2–3 min**, mostly prey (deer, turkey, small game). The plateau should be the dangerous place,
   but readable (section 5).
2. **Staged at minute 1–2:** doe and fawn at Beech Spring (above); the fawn is a doe at 0.6 scale until a fawn exists.
3. **Staged at minute 16–20:** a small-game flush near the player's fire, within 150 m, if they haven't hunted yet.
4. **First predator, minute 25–35:** a **gentle** pair: gray wolves; until they're built, **young dire wolves with gray-wolf rules** (Joe OK).
   - Heard before seen: a howl from their direction 20–40 s before they appear.
   - Shown in the open at 150–200 m, not behind the player.
   - They follow but don't attack unless the player is under 40 health, sprinting away, or carrying fresh meat; even then one at a time, with a growl first.
   - They keep 12 m off fire and a lit torch (already built).
5. **Dire wolf packs and the short-faced bear** stay out of the valley floor in the first hour; plateau and far edges only.
6. **Crouch:** player numbers are in camp-and-food.md section 6; creature design sets the notice factor.

## 5. Readable danger after the opening (asks to creature design)
- **Warnings before attacks:** every predator gives a sound and a visible tell (howl, growl, huff, tail lash) at least **3 s** before
  its first attack, unless the player walked into a jaguar's ambush zone without looking (the jaguar's own rule).
- **Pack size by distance from the start:** dire wolf packs of 2–3 within 2 km of the Great Beech; full packs (4–8) only beyond.
- **No forced predator encounters:** the director's forced-crossing (at 140 s without a sighting) uses **prey only**.

## 6. Tutorial prompts and survival tips
The goal chain's prompts (one short line each, shown under the tracker) and the **Survival tips** page for the character screen are in
[`data/opening.json`](data/opening.json). The build makes the UI; the text is final unless Joe edits it.
- **Prompts** appear when a goal starts, and again if the player hasn't made progress in 90 s. They name the key ("E", "I", "click").
- **Tips** unlock as the player meets the thing (first fire, first wolf, first death, …), with a dot on the character screen tab when a new
  one unlocks. All tips can be read at any time once unlocked.
