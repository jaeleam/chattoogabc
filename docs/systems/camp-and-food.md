# Seven Sages: tier 1 camp and food (cooking, food buffs, storage, inventory, tent vs bedroll, butchering, crouch)

Systems design chat, Nov 30, 2026. **Status: PULL** (all of it, food buffs included: Joe, Nov 30).
Data: the `camp_and_food` block and new recipes in [`data/tier1.json`](data/tier1.json). Supports [opening-30min.md](opening-30min.md).

## 1. Cooking at the fire pit (tier 1)
- **Roast:** with raw meat in hand, E on a **lit** fire pit puts it on the stones. Up to **4 pieces** at once, each done in **20 s**
  (a sizzle and a colour change). E takes them off.
- **Burnt:** left on more than **60 s** after done, a piece burns (a weaker buff, never spoils).
- Roasting is also the tier 1 answer to small game: no spit needed. The cooking spit (tier 2) cooks 3 at once, faster, and a bit better.
- **Beechnuts** (new, tier 1 forage): picked up by hand under beech trees in fall (more under the Great Beech and hero beeches).
  Edible raw; roasted on the fire pit (8 s, up to 10 at once) they fill more. **Hand-back to plant research** to confirm, and for the rest of the forage list.

| Food | Buff | Spoils after | Source |
|---|---|---|---|
| Raw meat | max health +5, 5 min | 30 min | butchering |
| Roasted meat | max health +20, health regen +0.2/s, 20 min | 90 min | fire pit, 20 s |
| Burnt meat | max health +10, 10 min | never | left on too long |
| Spit-cooked meat (tier 2) | max health +25, health regen +0.25/s, 25 min | 90 min | cooking spit |
| Dried meat (tier 2) | max health +15, health regen +0.15/s, 30 min | never | drying rack |
| Nuts, fruit, seeds, roots | see forage-tier1.md | | |

Eat with **E on the item in the inventory**, or put food on the hotbar and click. Spoiled food is gone (it turns to nothing; no sickness yet).

## 2. Food buffs (Joe: hunger on, light, Enshrouded-style)
There's **no hunger bar**. Eating gives a **buff** for a while; going without only slows you down a little.

| | Rule |
|---|---|
| Food slots | **3**. Each food you eat fills a slot with its buff and a timer (icons by the bars). |
| Same food again | refreshes its own slot; it doesn't take a second one |
| All 3 full | a new food replaces the slot with the least time left |
| Stacking | different foods stack, even when they buff the same thing |
| **Hungry** | after **5 min** with no food slots: no passive healing (sleep still heals) and stamina comes back 15% slower. **No damage, ever.** |
| Start of a new game | no food slots, so Hungry from minute 5: mild, and a reason for the first meal |
| Raw vs processed | processing roughly doubles the strength and the time |

**The five buff kinds** (each food family has its own, so a good meal is a mix):
| Kind | Effect | Foods |
|---|---|---|
| **Hearty** | max health + | meat |
| **Mending** | health regen + | cooked meat, roasted roots (as a second effect) |
| **Energy** | max stamina + | nuts: beech, hickory, acorn, hazel |
| **Quick** | stamina regen + | fruit: grape, persimmon, hackberry (grapes and persimmons also give water) |
| **Endurance** | sprint and jump cost − | seeds and roots: goosefoot, arrowhead |

A full meal at camp (roasted meat, hickory nutmeat and grapes) is about +20 health, +15 stamina and +15% stamina regen for 8–20 minutes.
**Carry** (Joe's example) waits for a weight system; when there is one, nut fats add carry.
Food only buffs; water stays the survival need.

## 3. Storage (tier 1)
| Piece | Cost | Tools | Slots | Notes |
|---|---|---|---|---|
| **Reed basket** (placed) | 10 reeds + 2 cordage | – | 12 | Open storage at camp. Pack it up (X) to move it; it must be empty. |
| **Buried cache** (placed) | 1 reed basket + 4 bark strips + 6 stones | digging stick | 20 | A lined pit under a stone cap. **Food spoils at half speed** in it, and scavengers can't smell it. Can't be packed up; X on it digs it out and gives back the basket (it must be empty). |

Both show on the minimap as a small icon. Storage jar (tier 2) is unchanged.

## 4. Bigger inventory
- **Pack: 24 → 32 slots** (hotbar stays 8). The inventory window gets a 4th row.
- **Bigger stacks for bulk materials:** reeds 40 → 60, sticks 30 → 50, stones 30 → 40, bark strips 30 → 40, grass 60 → 80,
  cordage 30 → 40, saplings 10 → 15, meat 10 → 20, beechnuts 40.
- **Tier 2 hide backpack:** +8 → **+12** slots (pack 44).

## 5. Tent vs bedroll (each gets its own role)
**The bedroll is your bed; the tent is your shelter.**

| | Bedroll in the open | Tent, no bedroll | **Bedroll inside the tent** |
|---|---|---|---|
| Sleep | yes | rest only (sit out a while; no save) | yes |
| Sets where you wake and saves | yes | no | yes |
| Health while sleeping | +25 | +10 | **back to full** |
| On waking | – | – | **Rested:** stamina comes back 25% faster, food buffs last 20% longer and thirst drains 20% slower, for 20 min |
| Warmth (when the cold is on) | +5 | tent's 15 | 15 + 5 |
| Can sleep with a predator within 150 m | no ("Not safe to sleep") | – | no |
| Fast to move | yes: packs into a hotbar item | no: 8 s to pack, needs its pack slot | |

So a bedroll alone is a quick save-and-respawn anywhere; the tent with a bedroll inside is home, and worth going back to.
(Shelter from rain comes with weather later; the tent will block it.)

## 6. Crouch (player side; creature design sets the notice factor)
| | Value |
|---|---|
| Key | **C** toggles crouch (Ctrl stays walk). Sprint or jump stands you up. |
| Speed | 1.0 m/s; eye height 1.65 → 1.0 m |
| Stamina | no cost; comes back at the normal rate |
| Throwing from a crouch | allowed, no penalty; the throw itself is a noise (creature design: does it alert?) |
| **Ask to creature design** | crouch as a notice factor: suggested **0.5 moving, 0.35 still**, and crouching in grass, sedge or brush counts as closed cover |

## 7. Butchering (shorter, with a crouch and a fade)
Joe: 60 s standing still is too long. New flow, the same for every size:
1. **Hold E** on the carcass (with a cutting tool in hand if the size needs one: hands for small, hide scraper or knife for medium, …).
2. The view **drops to a crouch** over the carcass and the tool works in first person (a short looping cut).
3. Moving, blocking or taking damage **cancels** before the fade; nothing is lost, and progress is kept for 30 s.
4. For the last **0.8 s** the screen **fades to black**, then back: the carcass is now cut up (a bone scatter or a skinned body), and the
   take window opens (choose what to carry; the rest stays for creature design's 10 minutes).

| Size | Before (creature design) | **New** | With the hide scraper (×1.25) |
|---|---|---|---|
| small | 6 s | **3 s** | – |
| medium | 20 s | **8 s** | 10 s |
| large | 35 s | **12 s** | – |
| megafauna | 60 s | **20 s per stage** (3 stages; take what you can carry each time) | – |

Butcher times are creature design's numbers: this is the ask to change them. Scent and scavengers stay theirs.

## 8. Death
- **First 35 min (newcomer grace):** keep everything; wake at the bedroll or the Great Beech.
- **After:** the **pack** drops in a bundle where you died (hotbar and clothing stay with you), marked on the minimap, never despawns.
  Wake at your bedroll (or the Great Beech) with health 50, water at least 40, and no food buffs.
