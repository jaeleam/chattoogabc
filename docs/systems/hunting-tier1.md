# Seven Sages: tier 1 hunting (pike, throwing spear, thrown stones)

Systems design chat, Nov 30, 2026 (rev. 3, night: longer throwing range, Joe). **Status: PULL.**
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
| Launch speed | **18 + 10 × charge m/s** (18 tap, 28 full) along the crosshair; a real projectile at **0.7× gravity** (a readable arc) and light drag (loses 10% of its speed per second in flight); no aim assist or trajectory line |
| Falloff | **full damage to 25 m**, falling evenly to 60% at 40 m, and 50% past 50 m. Useful to about **40 m**; a full lob carries about 60 m. |
| Stamina | 8 per throw |
| Tired arm | below 25 stamina, throws wobble up to ±3° |
| Jab (target within 1.6 m) | 6 damage, 5 stamina, 0.5 s. Not a weapon to fight with. |
| Block | weak (section 6) |

**Recipe (final; replaces the build's placeholder):** 1 straight sapling → **2 throwing spears**. Tool: hammerstone (or hafted) in the
inventory. Station: within 3 m of a **lit fire pit** (shape, then fire-harden). Craft time 8 s. Stack 4.

**Range check against creature design** (`chattooga_creatures.json`, 1b1901c). Full throw, 28 m/s:
| Distance | Flight time | Aim above the target | Deer (12 m/s) runs | Turkey (7) | Fox (9) |
|---|---|---|---|---|---|
| 10 m | 0.36 s | 2.5° | 4 m | 2.5 m | 3 m |
| 20 m | 0.72 s | 5° | 9 m | 5 m | 6.5 m |
| 25 m | 0.90 s | 6° | 11 m | 6 m | 8 m |
| 30 m | 1.08 s | 7.6° | 13 m | 7.6 m | 10 m |
| 40 m | 1.45 s | 10° | 17 m | 10 m | 13 m |

- **Where shots happen:** creature design's notice range is alert × speed × sight. A deer (alert 60 m) notices a **crouch-walking** player at
  30 m in semi-open woods, 21 m crouched in grass or brush, 39 m on open ground; then it **stares 2–4 s** before it bolts. So the normal
  shot is **20–35 m at a staring animal**: flight 0.7–1.3 s, well inside the stare. That's what full damage to 25 m and useful to 40 m are for.
- **Bolting animals run away from you,** mostly in line, so hitting one is a matter of **reach**, not sideways lead: a deer that bolts at
  20 m is about 28–30 m off when a full throw arrives (inside the useful range, at about 85% damage). Before this change it was out of reach.
- **Crossing shots** need a lead of about half a deer's body length per 5 m at 20 m; hard, as it should be.
- **Ask to creature design:** a short acceleration when fleeing (0 → top speed over about **0.6 s**), so the first moment of a bolt is catchable.
  Turkeys flushing into flight and pigeons stay hard targets on purpose.
- **Tap throws** (18 m/s) are for under 15 m: at 25 m a tap takes 1.4 s to arrive.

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
| Full at 35 m, vitals, alerted | 38 | 7 hp left, bleeding 3.8/s: drops within about 25 m. |
| Full at 35 m, body, alerted | 19 | 26 hp left, bleeding 1.9/s (the clock pauses while the spear is in): about 14 s, about 165 m. |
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
