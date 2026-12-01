# Seven Sages: tier 1 hunting (spear thrust and throw, thrown stones)

Systems design chat, Nov 30, 2026. **Status: PULL. Ready for build** once animals can be hit (the build's "swings that hit things" job).
Data: [`data/hunting_tier1.json`](data/hunting_tier1.json). Animal hit points, bleeding, flee distances and drops are creature design's
(`creatures/behavior.md`, `creatures/hunting.md` on branch `creature-design`); this doc is the player's side.

## 1. The problem with the current numbers
A doe has 45 hp; the spear thrust does 14. That's 4 thrusts on an animal that flees at 30 m and runs 12 m/s, so **as built, a tier 1 spear
can't kill a deer.** Three things fix it: the **throw**, **hit zones** and an **unaware bonus**. Bleeding (creature design: 1 hp/s per 10 damage taken)
then finishes a wounded deer, so one good hit is a kill you have to track.

## 2. Wooden spear

| Attack | Input | Damage | Stamina | Notes |
|---|---|---|---|---|
| Thrust | LMB | 14 | 10 | Reach 2.6 m, as now. |
| **Power thrust** (board: "add a power attack") | hold LMB 0.6 s, release | 24 | 18 | Slower recovery (0.8 s). |
| **Throw** | hold RMB to ready, LMB to throw | 16–28 by charge | 12 | Release RMB without throwing to cancel (no cost). |

**Throw**
- **Charge:** builds from 0 to full over 1.0 s while RMB is held. Minimum 0.3 s to throw.
- **Damage:** 16 + 12 × charge (16 at the minimum, 28 full).
- **Flight:** a real projectile with gravity. Launch speed 12 + 10 × charge m/s along the crosshair. No trajectory line, no aim assist.
- **Range falloff:** full damage out to 15 m, falling evenly to 60% at 30 m and beyond. Effective hunting range is about 15–20 m.
- **Tired arm:** below 25 stamina, the throw wobbles up to ±3°.
- The spear **leaves the hotbar** when thrown. Carrying 2–3 spears in the pack is the hunter's trick (they stack 1 per slot).

**Landing, pickup and breakage**
| Hits | Result | Break chance |
|---|---|---|
| An animal | Sticks in it and goes with it (creature design: up to 3 per animal, a 25% chance per 50 m of brush that it falls out onto the blood trail). When it dies, the spear comes out as the first butchering step. If it leaves the simulation alive, the spear drops at its last position. | 3% |
| Ground, log, tree trunk | Sticks in at the hit angle; a glancing hit lies flat. | ground 3%, tree 8% |
| Rock, boulder | Bounces off and lies flat. | 20% |
| Water | Lies on the channel bed (you walk on the bed already). | 0% |

- **Pickup:** E, like any pickup. A thrown spear **never despawns** and shows a small spear marker on the minimap and a highlight within 40 m until picked up.
- **Broken:** the point snaps. What's left is a pickup worth **2 sticks**. A new spear is 1 sapling at the fire pit.
- Thrusts never break the spear.

## 3. Thrown stones (small game)
Any **stone** in the hotbar can be thrown the same way (hold RMB, LMB).
| | Value |
|---|---|
| Damage | 5 + 3 × charge (5–8) |
| Launch speed | 14 + 6 × charge m/s; full damage to 10 m, 60% at 20 m |
| Stamina | 3 |
| After | It's a normal loose stone where it lands. Never breaks. |

## 4. Hit zones and the unaware bonus (all weapons, thrown or held)
| Zone | Damage × | Effect |
|---|---|---|
| Vitals (heart and lungs, just behind the shoulder) | 2.0 | |
| Head and neck | 1.5 | |
| Body | 1.0 | |
| Legs | 0.6 | Limps: run speed × 0.6 for the rest of its life. |

- **Unaware:** an animal that hasn't noticed the player (not in its alert state) takes **× 1.5**. Stacks with the zone.
- **Shapes, which states count as unaware, and overrides** (mastodon head ×0.5, armadillo shell ×0.6 against spears and stones, tiny animals head and body only) are creature design's: `creatures/hit-zones.md` on branch `creature-design` (a418fa8).

## 5. Check: can tier 1 kill a deer and small game? (Joe: yes to both)
Doe 45 hp, buck 55. Bleed = 1 hp/s per 10 damage taken, for **20 s** (creature design; the 20 s clock pauses while a spear is stuck in the animal). Run 12 m/s, then they stop after 150–250 m.

| Hit | Damage | Doe result |
|---|---|---|
| Full throw, vitals, unaware | 84 | Dead on the spot (buck too). |
| Full throw, vitals, alerted | 56 | Dead (buck: 56 vs 55, dead). |
| Full throw, body, unaware | 42 | 3 hp left, bleeding 4.2/s: drops within about 10 m. |
| Full throw, body, alerted | 28 | 17 hp left, bleeding 2.8/s: about 6 s, drops 60–80 m away. Follow the blood. |
| Full throw, legs, alerted | 17 | 28 hp left, bleeding 1.7/s, limping: about 16 s, drops 100–150 m away. |
| Half-charge throw, body, alerted | 22 | 23 hp left, bleeding 2.2/s: about 10 s, drops 120–130 m away. |
| Power thrust, vitals, unaware (stalked to 2.6 m) | 72 | Dead. Hard to get that close (bedded deer flush at 15 m). |
| Thrust, alerted | 14 | Only ever one hit; 31 hp left, bleeding 1.4/s for 20 s: **3 hp left**, bedded 150–250 m off. Follow the blood and finish it. |

**So:** one solid throw kills a doe, and where you hit decides whether you walk up to it or track it. Bucks need a good hit.
An elk cow (90 hp) dies only to an unaware vitals throw or a long blood trail, which fits creature design's "large game waits for tier 2".

| Small game (hp) | What kills it in tier 1 |
|---|---|
| Cottontail (5) | One stone at any charge; any weapon hit. |
| Passenger pigeon (2) | One stone, on the ground. |
| Wild turkey (8) | A full stone to the head, or an unaware stone at half charge or more (×1.5); a thrown spear always. |
| Gray fox (15) | A spear throw; or 2 full stones. |
| Beautiful armadillo (20) | Run it down (it runs 4 m/s, you sprint 6) and club it: hammerstone ×4 or hafted ×2. |

## 6. Butchering in tier 1
Creature design's tool table stands: small game by hand; bigger kills give meat and bone with the hammerstone but a ruined hide
until a chert edge exists. Nothing to add here; tier 2 says what the chert edge is.

## 7. Hand-backs
- **Creature design:** done in a418fa8 (`creatures/hit-zones.md`): shapes, unaware states, stuck spears, field skinning.
- **Art / build:** throw animation (raise, throw), the spear stuck in the ground and in a carcass, a broken spear, a minimap spear marker.
