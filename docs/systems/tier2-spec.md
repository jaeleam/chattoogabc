# Seven Sages: Tier 2 systems spec (chert, fur, bow, pottery)

Systems design chat, Nov 30, 2026. **Status: draft for Joe to mark up.** Not for the build yet: tier 2 needs hunting, which doesn't exist.
Data: [`data/tier2.json`](data/tier2.json). Gear list: Project doc `seven-sages-player-gear.md` (Joe's picks). Same rules as tier 1
(cost consumed, tools kept, station within 3 m).

## 1. The way into tier 2

Tier 2 opens with **chert** and **the first kill**:
1. Pick up chert (nodules, creek nodules, quarries; all reachable in tier 1).
2. With just the **hammerstone**, knap the simple flake tools: **hide scraper** and **flint digger**.
3. Kill something with the **wooden spear** and butcher it. Antler or bone makes the **knapping kit**.
4. The knapping kit makes the fine tools: **knife, spear points, axe, arrowheads**. The knife opens sewing, bows and shafts.

So the player can prepare (scraper in hand) before the first hunt, and the first kill pays off at once.

## 2. New materials

| Material | From | Notes |
|---|---|---|
| Chert | tier 1 sources | Already in. |
| Pitch | white pine and hemlock (tier 1 harvest) | Hafting glue. |
| Meat | any kill | Food system is still to come (no hunger stat yet). |
| Bone | any kill | Awls, needles, gorge hooks, spit, alternate knapping kit. |
| Antler | antlered deer, elk, caribou (bulls/bucks) | Knapping kit, atlatl hook. |
| Sinew | medium and larger kills, **knife only** | Bowstrings, sewing, hafting. |
| Fat | medium and larger kills | Tanning. |
| Raw hide | hoofed animals | Tanned into leather. |
| Fur pelt | wolf, bear, other furbearers | Cured into fur. |
| Feathers | bird kills (turkey, waterfowl) | Fletching. |
| Leather / Cured fur | tanning station | Clothing, tents, bags. |
| Worked clay | clay pit | Pottery. |
| Bow stave | drying rack | Bow. |
| Log | felled trees (flint axe) | For later building. |

## 3. Butchering

Hold E on a carcass. What you get depends on the best cutting tool in the inventory:

| Tool | Gets |
|---|---|
| Hammerstone (either) | meat, bone, fat, antler |
| Hide scraper | + raw hide / fur pelt |
| Butchering knife | + sinew, full yield, half the time |

| Size class | Examples (creature design decides) | Meat | Bone | Fat | Hide or pelt | Sinew | Extras | Time |
|---|---|---|---|---|---|---|---|---|
| Small | rabbit, turkey, beaver | 1 | 1 | 0 | 1 (small game hide = 1 raw hide) | 0 | birds: 4 feathers | 3 s |
| Medium | white-tailed deer, wolf, caribou | 4 | 2 | 1 | 2 hide or 1 pelt | 2 | antlered males: 1 antler | 8 s |
| Large | elk, bison, bear, stag-moose | 8 | 4 | 3 | 4 hide or 2 pelts | 4 | antlered males: 2 antler | 15 s |
| Megafauna | mastodon, mammoth, ground sloth | 20 | 8 | 6 | 6 hide | 6 | tusk/ivory (for later) | 30 s |

Times are with the hammerstone; the knife halves them.

## 4. Stations

| Station | Cost | Tools to build | What it does |
|---|---|---|---|
| **Large campfire** | 12 stones + 8 sticks | – | Fuel 16 sticks (4 min each), warmth 40, light 16 m. Fires pottery. The cooking spit goes over it. Lights like the fire pit. |
| **Hide tanning station** | 4 saplings + 4 cordage + 2 stones | digging stick | Raw hide + 1 fat → leather; fur pelt + 1 fat → cured fur. 4 min each, 2 at a time. Needs the hide scraper in the inventory. |
| **Drying and smoking rack** | 4 saplings + 6 sticks + 3 cordage | – | Meat → dried meat (15 min, or 8 min within 4 m of a lit fire = smoking). Sapling → bow stave (10 min). Holds 6. |
| **Cooking spit** | 2 saplings + 2 sticks + 1 bone | – | Placed over a lit fire pit or large campfire. Cooks meat, 45 s each. |
| **Clay pit** | 4 stones | digging stick | 3 clay + 2 grass (temper) + 1 drink of water from a carrier → 2 worked clay. Shape pots here. |

Fire pit and large campfire are separate pieces; the fire pit stays useful as a small camp fire.

## 5. Recipes

### Knapping
| Item | Cost | Tools | Notes |
|---|---|---|---|
| Hide scraper | 1 chert | hammerstone | A simple flake. Lets you take hides. |
| Flint digger | 1 chert + 1 stick + 1 cordage | hammerstone | Digs clay beds (1 hit). Dig power 8. |
| Knapping kit | 1 antler **or** 2 bone, + 1 cordage | hammerstone | Antler billet and pressure flaker. |
| Butchering knife | 2 chert + 1 cordage | knapping kit | Also a weapon (12 damage). Full butchering. |
| Large spear point | 2 chert | knapping kit | |
| Arrowheads ×4 | 1 chert | knapping kit | Also used for darts. |
| Flint axe | 3 chert + 1 sapling + 2 sinew + 1 pitch | knapping kit | Chop 12. Fells trees. 16 damage. |
| Chert-tipped spear | 1 wooden spear + 1 large spear point + 1 sinew + 1 pitch | – | 22 damage, reach 2.6 m. |

### Ranged
| Item | Cost | Tools / station | Notes |
|---|---|---|---|
| Atlatl | 1 stick + 1 antler + 1 sinew | knife | Throws darts. |
| Darts ×2 | 1 sapling + 2 arrowheads + 2 sinew + 2 feathers | knife | 28 damage, about 30 m. Need the atlatl. |
| Bow stave | 1 sapling | drying rack, 10 min | |
| Bow | 1 bow stave + 3 sinew | knife | The Sage's anachronism. |
| Arrows ×4 | 1 sapling + 4 arrowheads + 2 sinew + 4 feathers | knife | 24 damage, about 40 m, 0.8 s draw. |
| Quiver | 2 leather + 1 sinew | sewing kit | With a quiver in the inventory, arrows and darts stack to 40 (otherwise 10). |

### Gear and tools
| Item | Cost | Tools | Notes |
|---|---|---|---|
| Sewing kit | 2 bone + 2 sinew | knife | Bone needle, awl, sinew. |
| Leather drink pouch | 2 leather + 1 sinew | sewing kit | 8 drinks (the gourd holds 5). |
| Hide backpack | 4 leather + 2 sinew + 2 cordage | sewing kit | +8 pack slots while carried. |
| Fishing pole | 1 sapling + 3 cordage + 1 bone | knife | Fishing needs fish (creature design). |
| Snare | 3 cordage + 1 stick | – | Placed; catches small game (creature design). |

### Pottery (clay pit, fired in the large campfire)
| Item | Worked clay | Notes |
|---|---|---|
| Clay bowl | 1 | Eat and drink from it later (food system). |
| Clay pot | 3 | Carries 10 drinks; boils water and stews once food exists. |
| Storage jar | 5 | Placed; 8 slots of storage. |

Shaping is by hand at the clay pit (4 s). Unfired pieces go into a lit large campfire: up to 3 at once, 6 min, burning 2 sticks of fuel.
No cracking for now (a crack chance is an easy add if Joe wants risk). Grass temper is a nod to the Southeast's real
fibre-tempered pottery, the oldest in North America; the Sage just brings it early.

### Clothing (sewing kit)
"Better protection and warmth than tier 1, but not that much of a step up" (Joe). Two new equipment slots: **head** and **hands**.

| Piece | Slot | Cost | Warmth | Protection |
|---|---|---|---|---|
| Wolf-fur hat | head | 1 cured fur + 1 leather + 1 sinew | 4 | 2 |
| Fur mantle and hide vest | chest | 2 cured fur + 2 leather + 2 sinew | 12 | 4 |
| Leather bracers | hands | 2 leather + 1 sinew | 2 | 2 |
| Hide kilt with fur panel | legs | 2 leather + 1 cured fur + 1 sinew | 6 | 2 |
| Fur and hide foot-wraps | feet | 1 cured fur + 1 leather + 1 sinew | 4 | 1 |
| **Set total** | | | **28** (tier 1: 14) | **11** (tier 1: 2) |

Protection is percent damage reduction, so the full set takes 11% off. Tier 1 gets protection too: cape 1, kilt 1, sandals 0.

### Camp
| Item | Cost | Tools | Warmth | Notes |
|---|---|---|---|---|
| One-person fur tent | 4 saplings + 3 leather + 1 cured fur + 4 sinew | digging stick | 25 | |
| Family lodge | 8 saplings + 8 leather + 2 cured fur + 6 sinew | digging stick | 30 | Sleeps 4. |
| Large lodge | 12 saplings + 14 leather + 4 cured fur + 10 sinew | digging stick | 35 | Sleeps 8. |
| Fur sleeping bag | 2 cured fur + 2 leather + 2 sinew | sewing kit | +20 asleep | Open and rolled, like the bedroll. |

(Fibre tent: 15.)

## 6. Tool powers added in tier 2

| Tool | Chop | Hammer | Dig | Cut | Damage |
|---|---|---|---|---|---|
| Butchering knife | 2 | – | – | 6 | 12 |
| Flint axe | 12 | 4 | – | – | 16 |
| Flint digger | – | – | 8 | – | 3 |
| Chert-tipped spear | – | – | – | – | 22 |

Felling (if Joe agrees, see tier 1 spec): beech or oak 60 chop work (axe: 5 hits) → 6 sticks + 4 bark strips + 1 log.

## 7. Open for Joe
1. Felling: flint axe only (recommended), or the hafted hammerstone too, slowly?
2. Is there a **hunger** stat? Meat, cooking, drying and bowls only matter with one. Recommend yes, in the same pass as cold.
3. Pottery cracking: none (as written), or a small chance?

## 8. Hand-backs
- **Creature design:** which species are small, medium, large or megafauna; which drop pelts, antler or feathers; fish for the pole, small game for the snare.
  Hunting itself (animals that can be hit and die, carcasses) is the blocker for all of tier 2.
- **Art:** concept sheets exist for most of the tier 2 gear; new ones needed for worked clay, bow stave, meat/dried meat, bone, antler, sinew, fat, hide, pelt, feathers, log.
