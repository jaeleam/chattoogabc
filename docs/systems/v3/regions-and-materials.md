# Map v3: tiers and materials by region (shared job 2)

Systems design chat (lead), Nov 30, 2026, night. **Status: DO NOT PULL** (Map v3; the build stays on Map v2 until Joe switches).
Data: [`data/v3.json`](data/v3.json) (`regions`, `region_materials`, `recipes_v3`). Map data places, research checks the materials.
Item ids reuse tier 1 and tier 2 ids where they exist.

## 1. The ladder
| Act | Region | Tier it teaches | Cold (day) | What the player leaves with |
|---|---|---|---|---|
| 1 | **Florida Coast** | Tier 1, coast version | 0 | Fire, cordage, shell tools, throwing spears, gourd, bedroll and tent, food buffs; shell beads to trade |
| 2 | **Great Swamp** | Tier 1+ | 5 (wet) | Cane spears, a fish net, crude swamp pots and stew, pottery skill started; the first boss camp |
| 3 | **Beech Heart** | **Tier 2** | 10 | Chert tools, furs and leather, the bow, real pottery, trade; the base |
| 4a | **South Lookout** (copper caves) | **Tier 3** | 20 | Copper, the smelter and smith bench |
| 4b | **North Lookout** (Sky-Iron Crater, jack pine savanna) | **Tier 4** | 25 | Meteoric iron, the forge, glass |
| 4c | **Taylor's flank** | **Tier 5** | 15 | Hematite, ochre, the bloomery: smelted iron |
| – | Routes north (high west pass / gorge / Long Valley) | – | 25–35 (cold snaps +15) | – |
| 5 | **The Frozen North** | Endgame cold gear | 40–60 | Musk ox wool, mammoth hide and ivory, salt; the end |

Tiers 3, 4 and 5 can be done in any order after tier 2 is in hand, but the stations chain (section 4), so most players go 3 → 4 → 5.

## 2. What each region has that others don't (why you travel)
**Only here** means the material can't be gathered anywhere else; you trade for it or carry it.

| Region | Only here | Common here | Scarce or missing here |
|---|---|---|---|
| **Coast** | **palmetto fronds** (fibre), **shells** (whelk, quahog, oyster), **quartz sand**, sea salt (from tide pools, slow) | pine pitch (scrub and slash pine), grass, sticks, scrub-oak saplings, gourds at the blue spring, limestone cobbles at the spring and sinks | **stone** (only at the spring run and sinkholes), reeds (only on the spring run), **chert** (none on our coast, so the shell tools matter) |
| **Great Swamp** | **river cane**, **swamp clay**, **Atlantic white cedar** (light, rot-proof wood) | reeds, sedge, arrowhead tubers, fish, gourds | dry ground, stone |
| **Beech Heart** | **chert** quarries, **pottery clay** (the clay bank), **antler** and the main deer, wolf and bear furs, **hickory staves** (bows), beechnuts and hickory | everything of tier 1, the valley forage | – |
| **South Lookout** | **malachite and native copper** (deep caves), cave **flowstone** (later: lamps) | hemlock and white pine (pitch), charcoal wood | clay (carry it up from Beech Heart) |
| **North Lookout** | **sky-iron** (crater node and nodules), **jack pine nuts**, **cranberry** (bogs) | pitch, charcoal wood | clay, sand (carry them in) |
| **Taylor's flank** | **hematite ore**, **red ochre** | limestone (flux), charcoal wood | – |
| **Frozen North** | **musk ox wool**, **mammoth hide and ivory**, **caribou winter fur**, **lick salt**, spruce gum | spruce, peat (slow fuel) | dry firewood (spruce only), clay |

**Cross-region needs (the travel loop):**
| To make | You need from |
|---|---|
| Tier 1 at Beech Heart without shells | nothing: the valley has its own tier 1 (Map v2's) |
| Tier 3 clay smelter (South Lookout) | **Beech Heart clay** + local charcoal and copper |
| Tier 4 glass (North Lookout) | **coast quartz sand** + **wood ash** (any large campfire) + the forge |
| Tier 5 bloomery (Taylor's) | Taylor's hematite + **Beech Heart clay** + limestone flux + charcoal |
| North cold gear | tier 2 **sewing kit** + North furs and wool; **lick salt** keeps meat from spoiling on the trek |
| Trade | **shell beads** (coast) are the valley camps' favourite trade good (section 5) |

So the coast stays worth a trip back (sand, shells, salt), and Beech Heart's clay feeds every metal tier.

## 3. The coast's own tier 1
Same tools and items as Map v2's tier 1 (ids unchanged), with coast alternatives. Every Map v2 recipe still works where its materials exist.

| Item | Coast recipe | Notes |
|---|---|---|
| **Palmetto fronds** (new material) | Hand gather from saw palmetto (charges 3 × 2, back 1 / 15 min) | The coast's fibre; also thatch |
| Cordage | **2 palmetto fronds** (new alternative) | Alongside bark, reeds and grass |
| **Whelk hammer** (new tool) | 1 whelk shell + 1 stick + 1 cordage | Same powers as the hafted hammerstone (chop 6, hammer 6); 10 damage. The coast's big tool |
| Hammerstone | 1 stone (limestone cobble) **or 1 whelk shell** | Shell hammerstone works the same |
| **Shell scraper** (new tool) | 1 quahog shell | Scrapes hides; skins **small** game and gives **poor** medium hides (half leather). The chert scraper is still the real one |
| Digging stick | 1 sapling (scrub oak) | |
| Fire starter | 2 sticks + **1 palmetto frond** (alternative to bark) | |
| **Pitch torch** (coast) | 1 stick + 1 pitch + 1 palmetto frond | Burns **12 min** (the bark torch burns 8) |
| Shredded-bark kilt → **palmetto skirt** | 4 palmetto fronds + 1 cordage | Same slot and warmth (4) |
| Reed cape → **palmetto cape** | 6 palmetto fronds + 2 cordage | Same slot and warmth (8) |
| Fibre tent | 4 saplings + **10 palmetto fronds** + 4 cordage | Palmetto thatch instead of reeds |
| Bedroll | 12 grass + 2 cordage (as now) | |
| **Shell beads** ×3 (trade good) | 1 whelk or quahog shell; hammerstone; 4 s | Stack 50. See section 5 |
| Throwing spears, pike, fire pit, gourd carrier | as Map v2 | Fire pit needs 6 stones: the spring is where the stones are |

## 4. Swamp unlocks (tier 1+)
| Item | Recipe | What it does |
|---|---|---|
| **River cane** (new material) | Chop cane stands (work 6: hammerstone 2 hits): 3 charges × 2 cane, back 1 / 20 min | Shafts, mats, spears |
| **Cane spears** ×3 | 1 cane; hammerstone; no fire needed (split-cane point) | A better throwing spear: launch 20 + 11 × charge m/s, damage 13 + 11 × charge, **stack 6**, break 8% (rock 30%). Lighter and further, but it breaks more and hits a bit softer than the wooden one |
| **Fish net** (placed) | 8 cordage + 2 cane + 4 stones | Set across a stream or channel: catches 1 fish per 10 min, holds 4 (creature design's fish). Also a hand net later |
| **Swamp clay** (new material) | **Dig by hand** at swamp clay banks (E, 1.5 s), 3 charges × 1, back 1 / 30 min | No flint digger needed |
| **Crude pot** (unfired) | 3 swamp clay + 1 grass (temper), by hand | |
| **Crude pot** | fire it **in a lit fire pit**: 6 min, 2 sticks of fuel; **pottery skill**, crack chance **60%** at level 0 (−8 per level, min 15%) | Holds 6 drinks; cooks stew. Teaches pottery before tier 2 |
| **Stew** | crude pot over a lit fire: 1 meat + 1 tuber (or 2 nuts) + 2 drinks of water, 30 s → 2 servings | Food buff: max health +15, sprint cost −15%, and **Warm** +10 for 15 min (cold-and-warmth.md) |
| **Cedar plank** (later) | Atlantic white cedar, flint axe | Light, rot-proof: canoe and building pieces, later |

Real pottery (tier 2: Beech Heart clay, flint digger, clay pit, large campfire, 35% crack at level 0) stays in Beech Heart.
The crude pot's skill XP counts toward it. Swamp clay can be used in the clay pit too, at 2 swamp clay per clay.

## 5. Shells as a trade good (and a light barter rule)
- **Shell beads** are the coast's currency: whelk and quahog shells, 3 beads each.
- Every friendly camp barters. Each item has a **value**; a trade is fair when what you give is worth at least what you take.
- **Beads are worth 2 each** everywhere except the coast (worth 1 there). Example values: cordage 1, meat 2, leather 6, cured wolf fur 12, antler 8,
  chert 3, spear point 8, clay 2, copper ingot 20. Camps sell what their region has and want what it lacks (Beech Heart camps buy beads,
  salt and sand; the swamp-edge camp buys meat and furs; the North buys clay, beads and dried food).
- The barter screen, camp stock and refresh are a later spec (trade); these values are the start.

## 6. Asks
- **Research:** confirm the coast materials (saw palmetto fibre, whelk and quahog tools and beads, limestone cobbles at springs and sinks, quartz sand, sea salt);
  the coast and north forage lists; note that Florida does have chert (Ocala), which we leave out of the coast for the ladder (call it a gameplay choice, or name a stretch).
- **Map data:** placement layers for every "only here" material, plus stones and reeds only on the spring run and sinks on the coast.
- **Art:** saw palmetto (gatherable), whelk and quahog shells (pickups and tools), shell beads, palmetto skirt and cape (reskins of tier 1),
  cane stands, cane spears, a fish net in water, swamp clay bank, crude pot (raw, fired, cracked), stew in a pot.
- **Creature design:** fish for the net; which coast and swamp animals give which pelts.
