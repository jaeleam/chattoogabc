# Seven Sages: tier 1 hunting (pike, throwing spear, thrown stones)

Systems design chat, Nov 30, 2026 (rev. 2, night: the spear is split in two, Joe). **Status: PULL.**
Data: [`data/hunting_tier1.json`](data/hunting_tier1.json). Animal hit points, bleeding, flee distances, hit-zone shapes, awareness
states and stuck spears are creature design's (`creatures/behavior.md`, `creatures/hit-zones.md` on branch `creature-design`).

**Rev. 2 (Joe):** the wooden spear is now the **pike**: melee only, never thrown. The new **throwing spear** is a short, light,
stackable missile. **Right-click is block on everything**; the old "hold RMB + LMB to throw" scheme is gone. Thrown stones use the
throwing spear's click-and-charge scheme.

## 1. Controls (every throwable: throwing spear, stone)
- **Click LMB:** a quick throw at no charge.
- **Hold LMB:** charges from 0 to full over **0.8 s**; release to throw. Holding past full keeps it at full (no drain).
- **RMB:** block, as on every item. Blocking cancels a charge without a throw or a stamina cost.
- **Up close:** if an animal is under the crosshair within **1.6 m**, a click **jabs** instead of throwing (throwing spear only).

## 2. Pike (item id `wooden_spear`, display name **Wooden Pike**)
Keep the id so saves and code don't break; only the name changes. 2 m long. Never thrown.

| Attack | Input | Damage | Stamina | Notes |
|---|---|---|---|---|
| Thrust | LMB | 14 | 10 | Reach 2.6 m. |
| Power thrust | hold LMB 0.6 s, release | 24 | 18 | Recovery 0.8 s. |
| Block | RMB | – | – | See section 6. |

Recipe unchanged: 1 sapling, hammerstone, at a lit fire pit, 8 s.

## 3. Throwing spear (new item `throwing_spear`)
About 1.3 m, light, fire-hardened point.

| | Value |
|---|---|
| Recipe | 1 sapling → **2 throwing spears**. Tool: hammerstone. Station: lit fire pit. 8 s. |
| Stack | **4** per slot. Carry a stack or two. |
| Throw damage | 14 + 12 × charge (**14** tap, **26** full) |
| Launch speed | 14 + 8 × charge m/s along the crosshair; a real projectile with gravity; no aim assist or trajectory line |
| Falloff | full damage to 15 m, falling evenly to 60% at 30 m and beyond. Effective hunting range 10–20 m. |
| Stamina | 8 per throw |
| Tired arm | below 25 stamina, throws wobble up to ±3° |
| Jab (target within 1.6 m) | 6 damage, 5 stamina, 0.5 s. Not a weapon to fight with. |
| Block | weak (section 6) |

**Landing, retrieval and breakage**
| Hits | Result | Break chance |
|---|---|---|
| An animal | Sticks in it and goes with it (creature design: up to 3 per animal; a 25% chance per 50 m of brush that it falls out onto the blood trail; the bleed clock pauses while it's in). On death it comes out as the first butchering step. If the animal leaves the simulation alive, the spear drops at its last position. | 4% |
| Ground, log | Sticks in at the hit angle; a glancing hit lies flat. | 4% |
| Tree trunk | Sticks in. | 10% |
| Rock, boulder | Bounces and lies flat. | 25% |
| Water | Lies on the channel bed. | 0% |

- **Pickup:** E. Picking one up adds it back to the stack. Thrown spears **never despawn**; each shows a small marker on the minimap
  and a highlight within 40 m until picked up.
- **Broken:** leaves **1 stick**.

## 4. Thrown stones
Any **stone** in the hotbar. Same click-and-charge scheme; no jab.

| | Value |
|---|---|
| Damage | 5 + 3 × charge (5 tap, 8 full) |
| Launch speed | 14 + 6 × charge m/s; full damage to 10 m, 60% at 20 m |
| Stamina | 3 |
| After | A normal loose stone where it lands. Never breaks. |

## 5. Hit zones and the unaware bonus (every weapon, thrown or held)
Vitals ×2, head and neck ×1.5, body ×1, legs ×0.6 with a permanent limp (run ×0.6). Unaware ×1.5, stacking with the zone.
Which states count as unaware, the shapes and the overrides (mastodon head ×0.5, armadillo shell ×0.6 against spears and stones,
tiny animals head and body only) are in creature design's `creatures/hit-zones.md`.

## 6. Block (optional refinement)
The build already blocks a flat 50%. If per-item values are wanted:

| In hand | Damage blocked |
|---|---|
| Pike | 60% |
| Hafted hammerstone, digging stick | 50% |
| Hammerstone, torch, fists | 40% |
| Throwing spear, stone | 30% |

## 7. Check: is the doe killable with each, "hard, not instant"?
Doe 45 hp, buck 55. Bleed = 1 hp/s per 10 damage taken, for 20 s; the 20 s clock pauses while a spear is stuck in the animal.
Deer run 12 m/s and stop after 150–250 m.

**Throwing spear**
| Hit | Damage | Doe |
|---|---|---|
| Full, vitals, unaware | 78 | Dead on the spot. |
| Full, vitals, alerted | 52 | Dead. (Buck: 3 hp left, bleeding 5.2/s, drops within a few metres.) |
| Full, body, unaware | 39 | 6 hp left, bleeding 3.9/s: drops within about 20 m. |
| Full, body, alerted | 26 | 19 hp left, bleeding 2.6/s: about 7 s, drops 80–90 m away. |
| Full, legs, alerted | 16 | 29 hp left, bleeding 1.6/s, limping: about 19 s, drops about 135 m away. |
| Tap, body, alerted | 14 | 31 hp left, bleeding 1.4/s: dies in about 22 s if the spear stays in; if it falls out, the clock runs out and it beds down on about 3 hp, 150–250 m off. |

**Pike** (you must get within 2.6 m: an ambush at a spring or trail, a bedded deer, or finishing a wounded one)
| Hit | Damage | Doe |
|---|---|---|
| Power thrust, vitals, unaware | 72 | Dead. |
| Thrust, vitals, unaware | 42 | 3 hp left, bleeding 4.2/s: dead in about a second. |
| Power thrust, body, alerted | 24 | 21 hp left, bleeding 2.4/s: about 9 s, drops about 100 m away. |
| Thrust, alerted | 14 | Bleeds 1.4/s for 20 s: **3 hp left**, bedded 150–250 m off. Follow the blood and finish it. |

**So:** both kill a doe, neither instantly unless the hit is a good one. The throwing spear is the hunting weapon; the pike finishes
wounded animals and wins ambushes. An elk cow (90 hp) still only falls to a perfect hit or a long blood trail.

**Small game**
| Animal (hp) | Tier 1 kill |
|---|---|
| Cottontail (5) | Any stone, any spear hit. |
| Passenger pigeon (2) | Any hit. |
| Wild turkey (8) | A full stone to the head; an unaware stone at half charge or more; any throwing-spear hit. |
| Gray fox (15) | A full throwing-spear hit, or 2 full stones. |
| Beautiful armadillo (20) | Run it down (it runs 4 m/s, you sprint 6) and club it: hammerstone ×4, hafted ×2. Spears and stones hit its shell at ×0.6. |

## 8. Hand-backs
- **Art:** a throwing spear model (about 1.3 m, fire-hardened point; reuse the spear's texture), a stack-of-spears icon, a broken
  throwing spear, the throw animation (raise, throw; a short wind-up while charging), and a jab.
- **Build:** rename the wooden spear's display name to "Wooden Pike" (keep the id); remove its throw.
