# Seven Sages: tier 1 foraging (fall)

Systems design chat, Nov 30, 2026. **Status: PULL.** Foods give Enshrouded-style buffs (camp-and-food.md section 2: 3 food slots, a mild Hungry, no damage).
Data: [`data/forage_tier1.json`](data/forage_tier1.json). Source: plant research's `claude/seven-sages-forage-list.md` (Project doc).
Zones are map-data's vegetation zones: 1 openings, 2 beech forest, 4 cove, 5 bottomland, 6 marsh, 7 barrens and bluffs, 9 talus woodland, 10 jack pine savanna.

## 1. The ten fall foods

Each food gives a buff for a time (camp-and-food.md section 2). Water is thirst restored. All gathering is E unless it says otherwise.

| Food | Where (zone) | How it's gathered | Raw | Processed | Spoils |
|---|---|---|---|---|---|
| **Beechnut** | 2, 4; lots under giant beeches | Pick up husks on the ground: 3 husks per pickup, each **40% dud** (empty or wormy, see mast) | max stamina +5, 5 min | **Roasted** at a fire: max stamina +10, 12 min | never |
| **Hickory nut** | 2, 4, 9, ridge crests | Pick up in-shell nuts under hickories (2 per pickup) | can't eat in the shell | **Crack:** hammerstone at an anvil (any boulder, rock slab or the fire pit's ring, within 2 m): 1 nut → 1 nutmeat, 3 s. Nutmeat: max stamina +15, 15 min | never |
| **Acorn** | 2, 9, 7, plateau margins | Pick up under oaks (4 per pickup) | max stamina +5, 5 min, and **Bitter** | **Leach** in a creek (section 2): max stamina +8, 10 min; then roast: max stamina +12, 15 min | never |
| **Hazelnut** | 1, forest edges, 9 | Shrub node: 3 charges × 3 nuts, back 1 charge / 30 min | max stamina +5, 5 min | roasted: max stamina +8, 10 min | never |
| **Wild grape** | 5, 6, creek banks | Vine node: 3 charges × 4 grapes, back 1 / 30 min | stamina regen +15%, 8 min; +3 water | – | 60 min |
| **Persimmon** | 1, 2 edges, 9 | Fruit on the ground under the tree (2 per pickup), back 30 min | **Before first frost:** stamina regen +5%, 3 min, and **Pucker**. **After:** stamina regen +25%, 15 min; +2 water | dried (tier 2 rack): stamina regen +20%, 20 min, never spoils | 90 min |
| **Hackberry** | 5, 6, 9, limestone ground | Tree node: 4 charges × 5 berries, back 1 / 40 min | stamina regen +10%, 10 min; they hang on into winter | – | never |
| **Goosefoot seed** | 1, burns, camp edges | Seed-head stand: strip by hand, 1 charge → 1 handful, back 45 min | sprint and jump cost −5%, 5 min | **Parch** at a fire: sprint and jump cost −15%, 15 min | never |
| **Arrowhead tuber** | 6 marsh, sloughs | **Dig** with the digging stick in the mud: 3 charges × 1 tuber, 1 hit each, back 1 / 60 min | sprint and jump cost −10%, 8 min | roasted: sprint and jump cost −20%, health regen +0.1/s, 20 min | 120 min |
| **Pokeberry** | 1, 2 edges, burns | Bush node: 3 charges × 4 berries, back 30 min | **Poison** (section 4) | – | never |

Eat with E on the item in the pack, or from the hotbar with a click. One item is one serving (a handful of nuts or berries).

## 2. Processing

| Process | Where | Input | Output | Time |
|---|---|---|---|---|
| **Roast** | lit fire pit or large campfire (10 nut or seed slots, 4 meat or tuber slots) | beechnuts, acorns (leached), hazelnuts, arrowhead tubers | roasted version | nuts 8 s, tubers 15 s; burns 60 s after done like meat |
| **Parch** | same fire, the seed slots | goosefoot handful | parched goosefoot (meal) | 10 s |
| **Crack** | an anvil (boulder, rock slab, fire-pit ring) within 2 m; hammerstone or hafted in the inventory | hickory nut | hickory nutmeat | 3 s each (hafted 2 s) |
| **Leach** | a **leaching bag** placed in a **stream or spring run** (not a swamp: the water has to move) | up to 20 acorns | leached acorns | **30 min** of play |

**Leaching bag** (new, tier 1): 4 reeds + 1 cordage, placed from the hotbar. It **must** go in running water (the opposite of other
camp pieces). It holds only acorns. When done it shows a ripple and a prompt; nothing spoils or floats off while you're away.

## 3. Debuffs (new statuses, shown as icons by the bars)

| Status | From | Effect | Lasts |
|---|---|---|---|
| **Bitter** | raw acorns | thirst drains 2× and stamina comes back 20% slower | 4 min (each more adds 1 min, up to 10) |
| **Pucker** | unripe persimmon | the next 2 foods give half the buff for half the time | until 2 foods are eaten, or 3 min |
| **Sick (mild)** | nightshade berries; raw wild gourd flesh | lose 10 health over 20 s; can't sprint; water −10 | 3 min |
| **Sick (strong)** | pokeberries; mayapple root | vomit: lose 25 health over 30 s, water −20, and one food buff is lost; can't sprint; stamina comes back at half speed | 5 min |

Sickness never kills on its own: it stops at 5 health. Medicine plants (plant research's list) will cure it later; for now sleeping
on a bedroll clears it.

## 4. Hazard plants: the trap
| Plant | Where | Looks like | What it does |
|---|---|---|---|
| **Pokeweed** | 1, 2 edges, burns | **"Purple berries"** on red stems (and wild grapes are purple too) | Sick (strong). Later: a purple dye (tier 2+). |
| **Nightshade** | 1, camp edges, burns | **"Black berries"** | Sick (mild) |
| **Mayapple** | 2, 4 | dug by mistake as **"a root"** with the digging stick (a dead-back plant in fall) | Sick (strong) |
| **Wild gourd** | 5, by water | already in: a container | Its raw flesh: Sick (mild). Only the "Eat" option on a fresh gourd does this. |

**How the player learns:** a hazard shows only its look-alike name ("Purple berries") until the player has been sick from it once,
or has read the tip about it. Then it's renamed for good ("Pokeberries: poison") and the eat option warns first.
Wild grapes always show their real name, so the lesson is "if you don't know its name, don't eat it."

## 5. First frost (the season gate)
There are no seasons yet; the game is one fall. **First frost** is a one-time world event:
- It comes at the **first waking after 90 minutes of play** (or at 120 min if the player never sleeps).
- That morning the ground and grass have a white frost tint for 10 minutes, breath shows, and the Sage thinks *"Frost. The persimmons will be sweet now."*
- From then on persimmons are ripe. It's saved; it never goes back. (When the cold is on, nights get colder after it too.)

## 6. Mast years and mast drops (coordinate with creature design)
**Mast year (rolled once per new game):**
| Year | Chance | Beechnut pickups | Dud chance |
|---|---|---|---|
| Mast | 40% | ×2 | 30% |
| Normal | 40% | ×1 | 40% |
| Bust | 20% | ×0.4 | 55% |

The first beechnut pickup tells the player which ("A good mast this year." / "Mostly empty husks.").

**Mast drop (a world event):** every 45–75 min of play, one beech stand (a patch about 150 m across around a giant beech) drops heavily for 30 min.
- In it: beechnut pickups ×4 and the dud chance 10 points lower.
- Readable from afar: the sound of nuts and husks pattering down, a flock of passenger pigeons landing, then turkeys.
- The Sage: *"The beeches are dropping."* A minimap marker shows the stand for 5 min.
- **Ask to creature design:** during the drop, stage turkey, pigeons and deer at the stand, and the **black bear** (the real model is coming, Joe) on the second half of the
  event in mast years; in a mast year, raise turkey, pigeon, deer and bear weights in zones 2 and 4 by ×1.5 for the whole game.
  Not during the opening's first 35 min.

## 7. Tips (added to the survival tips page)
- **Foraging:** "Nuts keep forever. Fruit doesn't. Roast what you can: it's stronger and lasts longer."
- **Bitter:** "Acorns are bitter until they've soaked in running water. Make a leaching bag and leave them in a creek."
- **Poison:** "If you don't know a berry's name, don't eat it."
- **Frost:** "Persimmons pucker your mouth until the first frost. Then they're the sweetest thing in the valley."
- **Mast:** "When the beeches drop, everything comes to eat. So should you; so do bears."

## 8. Placement and models (routed)
**Map data**: node layers by zone (density per hectare, a first pass to tune):
| Node | Zones | Density / ha | Notes |
|---|---|---|---|
| Beechnut ground pickups | 2, 4 | 3 (×4 within 30 m of giant beeches) | ties to the beech scatter; × the mast year |
| Hickory trees (nut pickups) | 2, 4, 9, ridge crests | 1.5 | a hickory model or an oak stand-in |
| Oak acorn pickups | 2, 9, 7, plateau margins | 2 | under the existing oaks |
| Hazel shrubs | 1, edges, 9 | 2 | edge thickets |
| Grape vines | 5, 6, creek banks | 1 | along streams |
| Persimmon trees | 1, 2 edges, 9 | 0.5 | |
| Hackberry trees | 5, 6, 9, limestone | 0.8 | |
| Goosefoot stands | 1, burns, camp edges | 3 | also round people's camps |
| Arrowhead mud patches | 6, sloughs | 2 | the water's edge |
| Pokeweed | 1, 2 edges, burns | 1.5 | near grapes where they overlap: the trap |
| Nightshade | 1, camp edges, burns | 1 | |
| Mayapple (dead-back) | 2, 4 | 1 | looks like a dig spot |
| Mast-drop stands | giant beeches | – | the event picks from these |

Plus: **one** of each of beechnut, hazel, goosefoot and a grape vine within 250 m of the Great Beech, and a pokeweed near the grape (the opening's lesson).

**Art:** models: hickory tree (or confirm the oak stand-in), hazel shrub, persimmon tree with fruit, hackberry tree, grape vine on a sapling,
goosefoot stand, arrowhead clump in mud, pokeweed (red stems, purple berries), nightshade, dead-back mayapple, leaching bag in water,
beech husks on the ground. Icons for every food, raw and processed. Status icons: Bitter, Pucker, Sick.
