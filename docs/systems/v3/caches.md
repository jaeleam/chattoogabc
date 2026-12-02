# Map v3: caches and ruins, and what's inside (shared job 1)

Systems design chat, Nov 30, 2026, night. **Status: DO NOT PULL** (Map v3). Data: `caches` in [`data/v3.json`](data/v3.json).
**Who left them and why** is lore's (waiting on Joe's answer about the 9 caches); **where** is map data's. This page is **what's inside**.

## 1. Rules for every cache
1. **The region's tier, mostly.** Contents are about 70% the region's own tier and materials, 25% supplies from the tier below, and a
   **5% chance of one head-start item** from the next tier up. Never anything two tiers up, and never an item that needs a station the
   player can't build yet.
2. **Fixed plus a roll.** Each cache has a **fixed** part (always there, so map data and lore can rely on it) and **rolls** from its
   region's table, decided when the world is made (seeded, so a cache's contents don't change on reload).
3. **Once.** Caches and ruins don't refill. The exception is **scavenge spots** (rock shelters, shell middens, drift lines): small finds that
   come back after 60 min of play.
4. **Opening one** is E (1 s; a buried cache needs the digging stick, 3 s). The take window is the same as butchering's.
5. **Danger matches value:** ruins in the swamp and the North are near hostiles or predators (creature design and lore decide which).

## 2. Kinds
| Kind | What it is | Fixed contents | Rolls |
|---|---|---|---|
| **Sage cache** (9) | A sealed cache marked with a star sign; the main ones | 1 **star-sign stone** (this region's), 1 **head-start tool** of the region's tier, 1 **Point Codex** point | 2 from the region's rare table |
| **Clan cache** | A people's buried store | food that keeps (dried meat, nuts, parched meal) and cordage | 3 from the region's supply table |
| **Ruin** | An abandoned camp, the drowned village, a miners' camp, a bone hut | the region's materials, a broken tool (gives its materials back) | 4 from the region's salvage table |
| **Kill site / blind** | A hunters' blind or an old kill | weapons and points: throwing spears, a point, bone | 2 from the region's hunting table |
| **Scavenge spot** | A rock shelter floor, a shell midden, a drift line | – | 1 small find from the region's scavenge table; back after 60 min |

## 3. Counts by region (for map data)
| Region | Sage | Clan | Ruins | Kill sites | Scavenge spots |
|---|---|---|---|---|---|
| Florida Coast | 1 | 3 | 2 (old camps, a shell-midden camp) | 1 | 4 (middens, drift lines) |
| Great Swamp | 1 | 2 | **the drowned village** (big; the boss camp) + 1 | 2 (blinds on islands) | 2 |
| Beech Heart | 2 | 4 | 3 | 2 | 4 (rock shelters) |
| South Lookout | 1 | 2 | 2 (old miners' camps by the copper caves) | 1 | 3 (bluff shelters) |
| North Lookout | 1 | 2 | 1 (the crater camp) | 2 | 2 |
| Taylor's flank | 1 | 2 | 2 (an ochre workshop, a smelter ruin) | 1 | 2 |
| Routes north | 1 | **3 (way caches: firewood, food, a spare fur)** | 2 | 1 | 2 |
| Frozen North | 1 | 3 | 3 (mammoth-bone huts) | 2 | 2 |
| **Total** | **9** | 21 | 17 | 12 | 21 |

## 4. Contents by region
**Head-start tool** is the Sage cache's fixed tool. The **rare**, **supply**, **salvage**, **hunting** and **scavenge** tables are what rolls.

| Region | Sage head-start tool | Rare (sage rolls) | Supply (clan) | Salvage (ruins) | Hunting (kill sites) | Scavenge |
|---|---|---|---|---|---|---|
| **Coast** | whelk hammer | 10 shell beads, a quahog shell scraper, 4 throwing spears, a gourd carrier | saw palmetto berries, dried fish, cordage, pitch | palmetto fronds, shells, a broken whelk hammer, a cracked gourd | throwing spears, bone, a point | shells, beads, pitch, a limestone cobble |
| **Great Swamp** | 6 cane spears | a fish net, a crude pot, sinew, 3 chert flakes (a taste of tier 2) | dried fish, arrowhead tubers, cordage, swamp clay | cane, cedar wood, a cracked crude pot, nets, hostile's tools (pike, spears) | cane spears, bone, a point | cane, clay, shells traded inland |
| **Beech Heart** | knapping kit | butchering knife, sewing kit, 2 cured wolf furs, a bow stave | dried meat, hickory nutmeat, leached acorns, cordage, leather | chert, leather, antler, broken knife (2 chert), clay pot shards (potsherds) | chert spear points, arrowheads, sinew, antler | chert, bone, ochre crumbs, beads |
| **South Lookout** | copper awl and needle (tier 3, small) | 2 copper ingots, malachite, a crucible, skin bellows | dried meat, pine nuts, charcoal | malachite, charcoal, broken crucible (clay), copper scraps | copper arrowheads, sinew | charcoal, flowstone chips, bone |
| **North Lookout** | sky-iron awl (tier 4, cold-hammered) | 3 sky-iron nodules, a glass bead string, a fur sleeping bag | pine nuts, cranberries, dried meat, pitch | sky-iron fragments, charcoal, leather | iron-tipped arrows (4), sinew | sky-iron flakes, pitch |
| **Taylor's flank** | hematite pigment stone and **ochre** (tier 5 starts here) | 4 hematite ore, a bloomery tuyere (clay), 10 red ochre | dried meat, hickory, charcoal | hematite, limestone, slag, broken bellows (leather) | points, sinew | ochre, hematite chips |
| **Routes north** | fur mittens (cold gear starts) | caribou fur, a fur hood, 10 lick salt | **firewood (20 sticks)**, dried meat, a spare cured fur | leather, bone, spruce gum | points, bone | spruce gum, sticks |
| **Frozen North** | musk ox wool lining | mammoth ivory, 4 musk ox wool, a caribou parka | salted meat, spruce gum, peat | mammoth hide, ivory, bone, a broken spruce sledge | ivory points, sinew | bone, wool tufts, peat |

## 5. The Point Codex (a top-10 idea, carried by the caches)
Real projectile point types, in research's order (claude/research-review-systems-v3.md). **Fluted = oldest, notched = newest.**
Collected points show on a Codex page (art, name, age), are worth 10 in trade, and **completing a tier** unlocks that point's look for your own
spear and arrow tips (cosmetic). 14 points in 9 tiers:
| Tier | Points (ids `point_<name>`) | Age (approx., years ago) | Where it's found |
|---|---|---|---|
| 0 | Page-Ladson (pre-Clovis) | ~14,550 | **Coast:** one hidden find in the sinkhole wall at the waking spring. The rarest. |
| 1 | Clovis | 13,050–12,750 | **Frozen North** Sage cache (Clovis points are known from Big Bone Lick) |
| 2 | Cumberland, Redstone | ~12,800–12,500 | South Lookout and North Lookout Sage caches |
| 3 | Suwannee, Simpson | ~12,800–12,000 | Coast Sage cache (Suwannee); coast kill site (Simpson) |
| 4 | Quad, Beaver Lake | ~12,600–11,150 | Beech Heart's two Sage caches |
| 5 | Dalton, Hardaway | ~12,600–11,200 | Routes north Sage cache (Dalton) and Beech Heart kill sites; Taylor's Sage cache (Hardaway) |
| 6 | Bolen | ~11,900–11,000 | Swamp Sage cache |
| 7 | Early Side-Notched | ~11,950–10,950 | Swamp kill sites; carried by the swamp's hostiles |
| 8 | Kirk, Palmer | ~10,150–7,750 | **The drowned village:** Kirk in the ruin, Palmer from its leader. "The newest people", coming in with the rising sea (fits lore). |

## 6. Star-sign stones (ties to art's region star signs)
The 9 Sage caches each hold the **star-sign stone** of their region (Beech Heart has two halves of one). They're key items: no weight, no
trade. Set in a ring at the base (a placeable stone circle), each lights its star in the night sky and gives a small permanent bonus while
the ring is at your base: +5 max stamina per stone (+45 for all nine). What all nine open at the end is lore's.

## 7. Asks
- **Lore:** who left each kind (sage caches, clan caches, ruins); the drowned village; the star-sign stones' meaning.
- **Map data:** placement by the counts in section 3; scavenge spots at rock shelters, shell middens and drift lines; way caches on each route north.
- **Research:** check the Point Codex types by region; coast clan-cache foods.
- **Art:** star-sign stones (9), the stone ring, cache looks per kind (sealed sage cache, buried clan cache, ruin piles), Codex point models.
- **Creature design / lore:** guards for the drowned village and the North's ruins.
