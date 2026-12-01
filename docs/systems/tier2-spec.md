# Seven Sages: Tier 2 systems spec (chert, fur, bow, pottery)

Systems design chat, Nov 30, 2026 (rev. 2, night). **Status: DO NOT PULL. Draft for Joe to review.**
Data: [`data/tier2.json`](data/tier2.json). Gear list: Project doc `seven-sages-player-gear.md` (Joe's picks). Same rules as tier 1
(cost consumed, tools kept, station within 3 m). Recipe keys starting with `#` mean "any item with that tag" (e.g. `#cured_fur_small`).

**Rev. 3 (Nov 30 night):** the spear split: chert-tipped pike (melee) and chert-tipped throwing spears. **Rev. 2:** Joe's answers folded in (felling = flint axe only; hunger on with the cold; pottery cracking as a skill, see [skills.md](skills.md)).
Animal materials now use **creature design's item ids and drop tables** (branch `creature-design`, `creatures/hunting.md`), replacing my size-class table.

## 1. The way into tier 2

1. Pick up chert (nodules, creek nodules, quarries; all reachable in tier 1).
2. With just the **hammerstone**, knap the simple flake tools: the **hide scraper** and **flint digger**.
   **The hide scraper is the "sharp chert edge"** creature design asks for: it skins small and medium kills in the field and scrapes hides at camp.
3. Kill a deer with the **wooden spear** (see [hunting-tier1.md](hunting-tier1.md)) and butcher it. A buck's antler, or 2 bones, makes the **knapping kit**.
4. The knapping kit makes the fine tools: **knife, spear points, axe, arrowheads**. The knife opens sewing, bows and shafts.

## 2. Materials

From animals, per creature design (ids as theirs): `meat`, `fat`, `bone`, `long_bone`, `sinew`, `antler`, `feathers`, `bladder`,
`hide_small/medium/large/huge`, `fur_wolf/bear/jaguar/fox/beaver/rabbit/caribou`. Trophies (`teeth_claws`, `tusk_ivory`, `beaver_incisor`,
`shell_plates`) wait for later tiers.

New from systems design: `leather`, `cured_fur_<species>` (tags `cured_fur_any`, `cured_fur_small` = fox, beaver, rabbit,
`cured_fur_large` = bear, caribou, jaguar), `worked_clay`, `potsherd`, `bow_stave`, `spear_point`, `arrowhead`, `log`, cooked foods.

## 3. Butchering
Creature design owns drops, butcher times and scent, and confirmed the hide scraper as the field skinning edge (a418fa8). Size classes are theirs: small, medium, large, **megafauna**. The tool gate:

| Size | Tool needed for hide or fur | Without it |
|---|---|---|
| small | hands | – |
| medium | hide scraper (×1.25 butcher time) or knife | meat, bone, long bone and fat; hide ruined |
| large | knife | same |
| megafauna | knife and flint axe | same |

A **poor hide** (creature design: 3+ hits, or blunt kills) tans to half the leather, minimum 1.

## 4. Stations

| Station | Cost | Tools to build | What it does |
|---|---|---|---|
| **Large campfire** | 12 stones + 8 sticks | – | Fuel 16 sticks (4 min each), warmth 40, light 16 m. Fires pottery. Takes the cooking spit. |
| **Hide tanning station** | 4 saplings + 4 cordage + 2 stones | digging stick | Hides → leather; furs → cured furs (below). Needs the hide scraper in the inventory. 2 at a time. |
| **Drying and smoking rack** | 4 saplings + 6 sticks + 3 cordage | – | Meat → dried meat (15 min, or 8 min within 4 m of a lit fire = smoking). Sapling → bow stave (10 min). Holds 6. |
| **Cooking spit** | 2 saplings + 2 sticks + 1 long bone | – | Over a lit fire pit or large campfire. Cooks 3 meat in 45 s. |
| **Clay pit** | 4 stones | digging stick | 3 clay + 2 grass (or 1 potsherd) + 1 drink of water from a carrier → 2 worked clay. Shape pots here. |

### Tanning (skill: hide-working)
| In | Out | Time |
|---|---|---|
| 1 small hide | 1 leather | 3 min |
| 1 medium hide + 1 fat | 2 leather | 4 min |
| 1 large hide + 1 fat | 3 leather | 5 min |
| 1 megafauna hide (`hide_huge`) + 2 fat | 4 leather | 6 min |
| 1 fur (+ 1 fat, except fox and rabbit) | 1 cured fur of that species | 4 min |

## 5. Recipes

### Knapping (skill: knapping)
| Item | Cost | Tools | Notes |
|---|---|---|---|
| Hide scraper | 1 chert | hammerstone | Easy recipe (−10% fail). The chert edge for skinning. |
| Flint digger | 1 chert + 1 stick + 1 cordage | hammerstone | Easy recipe. Digs clay beds (dig power 8). |
| Knapping kit | 1 antler, or 2 bone, + 1 cordage | hammerstone | Antler billet and pressure flaker. No skill roll. |
| Butchering knife | 2 chert + 1 cordage | knapping kit | 12 damage. |
| Large spear point | 2 chert | knapping kit | |
| Arrowheads ×4 | 1 chert | knapping kit | Also used for darts. |
| Flint axe | 3 chert + 1 sapling + 2 sinew + 1 pitch | knapping kit | Chop 12. **The only tool that fells trees** (Joe). 16 damage. |
| Chert-tipped pike | 1 wooden pike + 1 large spear point + 1 sinew + 1 pitch | – | **Stays a pike** (melee only): thrust 22, power thrust 36, block 60%. |
| Chert-tipped throwing spears ×2 | 2 throwing spears + 2 arrowheads + 1 sinew + 1 pitch | – | Thrown like the wooden ones: 20 + 14 × charge (20–34), same range and falloff, stack 4. A break snaps the tip and leaves a plain throwing spear to re-tip. |

### Ranged
| Item | Cost | Tools / station | Notes |
|---|---|---|---|
| Atlatl | 1 stick + 1 antler + 1 sinew | knife | Throws darts. |
| Darts ×2 | 1 sapling + 2 arrowheads + 2 sinew + 2 feathers | knife | 28 damage, about 30 m. |

**Range ladder:** hand-thrown spears (wooden or chert) are for 10–20 m; atlatl darts reach about 30 m; the bow about 40 m. Chert throwing spears join the darts rather than replacing them: hit harder, but at half the range.
| Bow stave | 1 sapling | drying rack, 10 min | |
| Bow | 1 bow stave + 3 sinew | knife | |
| Arrows ×4 | 1 sapling + 4 arrowheads + 2 sinew + 4 feathers | knife | 24 damage, about 40 m, 0.8 s draw. |
| Quiver | 2 leather + 1 sinew | sewing kit | With a quiver, arrows and darts stack to 40 (otherwise 10). |

Hit zones and the unaware bonus from the tier 1 hunting spec apply to every weapon.

### Gear and tools
| Item | Cost | Tools | Notes |
|---|---|---|---|
| Sewing kit | 2 bone + 2 sinew | knife | |
| Leather drink pouch | 1 bladder + 1 leather + 1 sinew | sewing kit | 8 drinks. |
| Hide backpack | 4 leather + 2 sinew + 2 cordage | sewing kit | +8 pack slots. |
| Fishing pole | 1 sapling + 3 cordage + 1 bone | knife | Fish are creature design's. |
| Snare | 3 cordage + 1 stick | – | Placed; small game (creature design). |

### Pottery (skill: pottery)
| Item | Worked clay | Notes |
|---|---|---|
| Clay bowl | 1 | |
| Clay pot | 3 | 10 drinks; boils water and stews. |
| Storage jar | 5 | Placed; 8 slots. |

Shape by hand at the clay pit (4 s). Fire in a lit large campfire: up to 3 pieces, 6 min, 2 sticks of fuel.
**Each piece can crack** (Joe): 35% for a beginner, down to 3% at pottery 5 (skills.md). A cracked piece leaves a potsherd for temper.

### Clothing (sewing kit)
Two new equipment slots: **head** and **hands**. Furs follow creature design's sources and Joe's picks.

| Piece | Slot | Cost | Warmth | Protection |
|---|---|---|---|---|
| Wolf-fur hat | head | 1 cured wolf fur + 1 leather + 1 sinew | 4 | 2 |
| Fur mantle and hide vest | chest | 1 cured bear fur, **or** 2 cured caribou fur, + 2 leather + 2 sinew | 12 | 4 |
| Leather bracers | hands | 2 leather + 1 sinew | 2 | 2 |
| Hide kilt with fur panel | legs | 2 leather + 1 cured fur (any) + 1 sinew | 6 | 2 |
| Fur and hide foot-wraps | feet | 1 cured small fur (fox, beaver, rabbit) + 1 leather + 1 sinew | 4 | 1 |
| **Set total** | | | **28** (tier 1: 14) | **11** (tier 1: 2) |

Protection is percent damage reduction. Tier 1 gets it too: cape 1, kilt 1, sandals 0.

### Camp
| Item | Cost | Tools | Warmth |
|---|---|---|---|
| One-person fur tent | 4 saplings + 3 leather + 1 cured fur (any) + 4 sinew | digging stick | 25 |
| Family lodge (sleeps 4) | 8 saplings + 8 leather + 2 cured fur (any) + 6 sinew | digging stick | 30 |
| Large lodge (sleeps 8) | 12 saplings + 14 leather + 4 cured fur (any) + 10 sinew | digging stick | 35 |
| Fur sleeping bag | 1 cured bear fur + 2 leather + 2 sinew, **or** 2 cured caribou fur + 1 leather + 2 sinew | sewing kit | +20 asleep |

## 6. Felling (decided: flint axe only)
Beech or oak: 60 chop work (axe: 5 hits) → 6 sticks + 4 bark strips + 1 log; the tree falls and leaves a stump (build/art task).
Hammerstones can't fell trees.

## 7. Hunger (Joe: yes, switched on with the cold)
| | Value |
|---|---|
| Hunger | 100 max; empties in about 60 min of play from full |
| At zero | lose 0.1 health/s; stamina comes back at half speed |
| Healing | now needs **both** water and hunger above 50 (today it's water only) |

| Food | Fills | Spoils after | Made |
|---|---|---|---|
| Raw meat | 5 | 30 min | butchering |
| Roasted meat | 18 | 90 min | **tier 1:** E with raw meat at a lit fire pit, 20 s each |
| Spit-cooked meat | 20 | 90 min | cooking spit, 3 at a time, 45 s |
| Dried meat | 15 | never | drying rack |
| Plant foods | – | – | from the plant research chat, later |

Small game alone keeps you fed: a cottontail is 1–2 meat (creature design), so about one rabbit or two every hour; a deer (8–12) lasts most of a play session if you dry it.

## 8. Open for Joe
- Any of the recipe numbers once he reviews.
- Skills: are these four the right crafts (skills.md)?

## 9. Hand-backs
- **Creature design:** fish for the pole and small game for the snare (hit zones and the skinning edge are settled).
- **Art:** icons or models for leather, cured furs, worked clay, potsherd, bow stave, meats, log; unfired and cracked pots.
