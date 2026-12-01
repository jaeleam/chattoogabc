# Encounter rate: seeing an animal every 2–3 minutes

**Problem (Joe, Nov 30):** about 30 minutes of walking without seeing an animal.
**Target (map data):** a sighting every 2–3 minutes at a walk. At 1.4 m/s that's one every 170–250 m.
All the numbers below are also in `creatures/chattooga_creatures.json` → `encounters` and `regions`.

## Why nothing shows up now

From `godot/scripts/animals.gd` on the `godot` branch:

1. **Everything spawns too far away.** Groups appear 120–450 m from you, about 285 m on average. With the default 75° camera on a 1080p screen, that's how big a deer looks:

   | Distance | 25 m | 50 m | 100 m | 120 m | 285 m | 450 m |
   |---|---|---|---|---|---|---|
   | Deer (1.25 m tall), px | 41 | 21 | 10 | 9 | **4** | 2 |
   | Elk (1.85 m), px | 61 | 31 | 15 | 13 | 5 | 3 |
   | Mastodon (3.1 m), px | 102 | 51 | 26 | 21 | 9 | 6 |
   | Cottontail (0.25 m), px | 8 | 4 | 2 | 2 | 1 | 0.5 |

   Even the nearest spawn (120 m) makes a deer 9 px tall: a speck among trunks.
2. **They never come into your path.** Each group wanders ±25 m around where it appeared. You only see one if your route happens to pass close to it.
3. **Half spawn behind you** (the direction is random over 360°) and despawn as you walk away.
4. **No animation.** A still, grey-brown shape in beech litter reads as a log or a rock.
5. **No alert pause.** Prey bolt at 9 m/s the moment you're inside 30 m, often before you've looked.
6. **No small life close in:** no flushes, no birds overhead, no calls.
7. **Some spawn attempts fail silently.** In marsh, talus woodland and rocky barrens most species have zero weight (and near the start predators are filtered out), so the attempt finds nothing and does nothing.

For the build chat, separately: the sunk deer is probably the height being sampled only under the animal's centre, so on a slope the downhill legs go into the ground. Sampling under the front and back feet and pitching the body to match would fix it.

## Proposed rules

Four layers, so there's always something to see but it still feels natural.

### 1. What counts as a sighting
An animal (or a flock) on screen, **at least 16 px tall at 1080p**, with a clear ray from the camera to its head, chest or rump, for **1.2 s** out of any 3 s. Ten birds of a flock in view also count.
16 px works out to about **the animal's height × 52 metres** (deer 64 m, elk 95 m, mastodon 160 m).

**Please add a debug readout** (seconds since the last sighting, sightings in the last 10 minutes) so Joe can tune by playing.

### 2. Ambient animals (what lives around you)
- Spawn **60–320 m** away (was 120–450), with **65% in the 120° ahead of you**.
- Spawn only where the camera can't see the spot (out of view, or behind terrain or trees), unless it's 180 m or more off, so nothing pops in.
- At most **10 large groups** at a time. Despawn past **400 m**, and only after 10 s out of view. A group you've seen stays until 500 m.
- **Snap to places animals use** (70% of spawns, within 120 m): grazers to grazing grounds, springs, licks, fords and burned glades; browsers to giant beeches; den animals to dens, rock-ledge shelters and caves; beavers and tapirs to beaver dams and sloughs; mastodons to licks, springs and the Mastodon Lick. These spots are mostly open, so the animals are visible, and players learn where to find them.
- If a zone has no species for the spot, **use the region's list** instead of giving up.

### Springs (updated Nov 30, night, for map-data cfa33d0)
Springs are now the **7 real GNIS springs plus Beech Spring** (8 instead of 14), each named in the fauna file. Read them from the data (`features` of type `spring`); don't hard-code positions.

There are fewer water stops, and two pairs sit close: **Blowing + Beech** (627 m, by the start, with a lick 184 m from Blowing) and **Gamble + Hair** (621 m). The rest are 1–2.7 km from their nearest neighbour. To keep animals from piling up there:
- **Small, mild hubs:** within **200 m** of a spring, grazers and browsers count ×1.3 at dawn and dusk, and the jaguar ×1.3 at night. This applies to ambient spawns only; the director ignores it.
- **A cap per spring:** at most **2 groups within 250 m** (its resident plus one), and only one of them a large herd (elk or mastodons). A lick near a spring counts toward that spring's cap.
- **Close pairs share one hub and one cap** (springs under 800 m apart): one resident between them, at one spring at dawn and the other at dusk.
- **6 residents**, one per hub, so going back finds animals there:

  | Hub | Resident |
  |---|---|
  | Blowing / Beech | deer; from 10 min a mastodon family at the Blowing Spring lick (740 m from the spawn), the opening's "giants on the horizon"; no other herd here in the first 20 minutes |
  | Gamble / Hair | elk |
  | Hemphill | deer |
  | Knox | mastodon family (a lick 350 m away) |
  | Perennial | deer or elk |
  | Marble | elk |

- **Drinking isn't tied to springs:** animals also drink at any stream, ford (8 now) or slough within 150 m.
- **One group per anchor:** each spring, ford, lick, grazing ground or den holds one group at a time. The next spawn snaps to the next-nearest anchor, or stays where it rolled.
- **Spacing:** groups at least **120 m** apart. The director never stages within 150 m of an existing group, or of its last staged spot in the past 3 minutes.
- **Beech Spring** at the start keeps the safe-start rule (prey only for the first 20 minutes).

### 3. The encounter director (the guarantee)
It tracks the time since your last sighting.
- **After 75 s without one**, it stages an encounter; **at 140 s** it forces one. It never stages one within 40 s of a sighting.
- **Where:** within 35° of the way you're heading (your average direction over the last 8 s), at a spot with a clear line of sight to the animal's chest. Six tries.
- **How far:** no farther than the species' readable distance (in the behaviour sheet; about height × 50) and the zone's sight cap: **open 140 m** (grass openings, jack pine savanna, marsh), **semi-open 100 m** (beech forest, talus woodland, barrens), **closed 60 m** (plateau mixed forest, coves, bottomland thicket). No closer than the animal's flee distance + 5 m; predators no closer than 40 m.
- **Fallback:** if no spot has a clear view, the group enters from the side (70–90° off your heading, 60–80 m out, out of view) and **walks across your path 40–60 m ahead**.
- **Doing something:** in its active hours, 60% grazing, foraging or drinking, 30% crossing, 10% bedded. Outside them, 70% bedded and 30% feeding.
- **Which species:** map-data's zone weight × the region's multiplier × activity (1.0 in active hours, 0.35 outside) × 0.3 if it was the last species staged (for variety).

### 4. Flushes, flocks and big moments (cheap, frequent life)
- **Flushes:** every 45 m you walk, roll a chance by zone: grass openings and bottomland 35%, beech forest and jack pine savanna 30%, coves 25%, plateau mixed forest 15%, marsh, barrens and talus 10%. On a hit, a cottontail, turkey, ground flock of pigeons, gray fox (dusk) or armadillo (night) is hidden 8–20 m ahead and bolts when you reach it. At most one every 30 s. These alone give a sighting about every 2 minutes in open country.
- **Pigeons overhead:** every 3–6 minutes over beech and mixed forest in fall, a flock of 100–300 crosses 40–80 m up. Render it as one MultiMesh or particle flock, not separate animals.
- **Nature events,** one every 10–15 minutes, picked to fit the place: dire wolves running down a deer across an opening; elk bulls bugling and sparring (it's the fall rut); mastodons at a spring or lick; a short-faced bear on a carcass at a bone scatter with wolves waiting; a pigeon mega-flock that dims the light; a giant beaver at its dam at dusk; later, caribou filing through a ridge gap in the cold months.

**Rough rate:** flushes give about one sighting per 160 m, the director caps any gap at about 2.5 minutes, and ambient animals and flyovers come on top. That should land at one sighting every 1.5–2.5 minutes. If it feels too busy, raise `nudge_after_s` and lower the flush chances.

## Balance pass after Joe's playtest (Nov 30, night)

Joe's readouts: **valley 1 sighting in 10 minutes; plateau 11, with dire wolves killing him.** Causes found in `animals.gd`, and the fixes (all in `chattooga_creatures.json` → `encounters.balance_fixes_nov30`, `threat_phases`, `predator_attack_tuning`):

**Valley too quiet**
- In beech forest the director placed animals up to 100 m out, and the tree colliders near the player blocked its single chest ray on most of its 6 tries. **Sight caps are now semi-open 60 m and closed 40 m; 12 tries, anchors and grass openings first; a spot counts as visible if any of 3 rays (head, chest, rump) is clear,** for placing and for counting sightings.
- The forced crossing was spawned without checking the player could see it. **Now the crossing point is checked first, then the other side.**
- Flush rolls only happen while walking, and Joe was working at the start. **Staying within 60 m of one spot for 60 s now rolls a flush as if 45 m had been walked.**
- The opening (`opening.md`) puts prey in view in the first 30 s and keeps the start area stocked with small game.

**Plateau too deadly**
- The predator share was only applied to staged encounters. **It now caps ambient spawns too: at most 1 predator group within 400 m (2 in danger-4 regions).**
- Dire wolves were boosted ×1.5 on the plateau and attacked by day; a pack of 4–8 biting 14 each every 1.5 s killed in 2–3 s. **Now: threat phases (no predators for 20 min, a gentle introduction to 45 min), a 3 s+ warning before any bite, at most 2 biting at once for 10 every 2 s, packs hold off a raised weapon, torch or fire, break off when one is hurt, and don't start fights by day on a healthy player.** The plateau boost is ×1.0 until 45 min.
- Dusk and night species count ×0.6 by day until day and night exist.

**Crouch:** crouched still ×0.35, crouch-walking ×0.5, and ×0.7 more in grass, cane or brush cover. A grazing doe that notices a walker at 60 m notices a crouch-walker in grass at 21 m, which puts throwing range (15–20 m) within reach only by stalking. Predators' notice range drops the same way.

## Regions

Danger ratings are map-data's. Predator share is the most staged encounters that can be predators.

| Region | Danger | Density | Predator share max | More of | Less of | Notes |
|---|---|---|---|---|---|---|
| 1 Lookout Plateau | 4 | 0.8 | 35% | short-faced bear ×1.5, dire wolf ×1.5, caribou ×2, elk ×1.2 | turkey ×0.5, cottontail ×0.7 | open jack pine savanna: long views, fewer but bigger animals |
| 2 Lookout Bluffs & Boulder Field | 4 | 0.6 | 35% | jaguar ×2, gray fox ×2, peccary ×1.5, black bear ×1.5 | elk ×0.3, caribou ×0.3, mastodon ×0.5 | predators at dens, shelters and caves; boulder tops over 1.5 m are safe from wolves |
| 3 Inner Valley | 2 | 1.3 | 10% | elk ×1.5, mastodon ×1.5, cottontail ×1.5, deer ×1.2, turkey ×1.2 | — | the showcase: herds grazing under the Lookout wall |
| 4 Ridge & Valley | 2 | 1.0 | 15% | pigeons ×1.3, sloth ×1.3, deer ×1.1 | — | crests are sanctuaries (below) |
| 5 Summerville Bottoms | 3 | 1.0 | 25% | tapir ×2, giant beaver ×2, jaguar ×2 | dire wolf ×0.5, elk ×0.5, caribou ×0.3 | short sight lines: stage at 30–70 m |
| 6 Taylor's Ridge | 2 | 0.8 | 10% | deer ×1.2, turkey ×1.2, gray fox ×1.3 | — | crest highway, few predators |

## Predator rules
- After any predator encounter, **no staged predator for 4 minutes.**
- **Short-faced bear:** at most one staged every 15 minutes, and none in the first 10 minutes of play.
- **Jaguar:** the director only stages it as a glimpse, slinking away at 30–45 m. Its attacks come from its own ambush behaviour, never from the director.
- **Ridge crests:** within 40 m of a ridgeline, predators ×0.3 and deer and turkey ×1.2 (map-data's note: people travelled the ridges; predators patrolled the valleys).
- **Camps:** no predators within 300 m of a people camp.
- **Safe start:** keep map-data's rule (no predators within 700 m of the spawn for the first 20 minutes).

## Waiting on other systems
- **Day and night** aren't in yet, so `active` hours can't apply. Until they are, treat it as late afternoon: day and dawn/dusk animals active, night animals mostly bedded.
- **Animations:** most of this works with gliding models, but sightings will improve a lot once walk, graze and alert exist. Art is keying them by script, wave by wave, from `animations.md`.
- **Audio** (for the audio role, later): elk bugles carry about 800 m, plus turkey putts and gobbles, peccary grunting, dusk wolf howls and the beaver's tail slap. Hearing an animal first makes you look for it, which turns a nearby animal into a sighting.
- **Not-built species** (caribou, tapir, gray wolf, black bear) stay out of spawns until their real models are rigged. **Joe: no stand-ins.**
