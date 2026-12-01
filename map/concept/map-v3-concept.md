# Map v3 concept: a hub-and-spokes world (map data, Nov 30, 2026; revised)

For Joe and the production manager. **On paper only; nothing has been rebuilt.** Joe will compare it against the current map.

- **Sketch (recommended layout):** `map/concept/map_v3b_layout.png`
- **First draft (five stripes, south → north):** `map/concept/map_v3_layout.png`

Both are on the `map-data` branch, in a concept folder marked **do not pull**.

**Why revised:** Joe felt a straight south → north ladder would be boring. He's right, and none of the games he named
actually work that way.

## What the reference games actually do
| Game | Layout | What we borrow |
|---|---|---|
| **Conan Exiles** (Exiled Lands) | You start crucified in the southern desert. The first hour is a route north to a river, then west. The swamp is a side branch to the east, just above the desert. The Frozen North came later as more land; the volcano sits in its northernmost part, with a "hidden things" pocket in the NE. The usual order is desert → highlands → jungle → Frozen North → volcano. | **A river spine** you can follow. **Side branches** off the main line. **A hidden pocket.** **A far landmark** that pulls you (the volcano, for us the ice wall). |
| **Enshrouded** (Embervale) | A web, not a ladder. The Springlands start connects to Revelwood (NW) and the Nomad Highlands. The Highlands connect to four regions and split the map east from west. The late regions loop back (Veilwater → Revelwood). There are **mini-biomes inside regions** (Blackmire in Revelwood; the small Low Meadows zone). Gates are the Flame level against the Shroud, and the **Shroud lies in the valleys**, with safe ground above it. | **Hubs** that connect 2–4 regions. **Loops.** **Mini-biomes.** **Vertical layering** (danger low, safety high). **Gear gates** rather than walls. |
| **Dune: Awakening** (Hagga Basin) | Everyone starts in Hagga Basin South. The next areas are to the north. Guides plan base moves by metal: copper and granite in the south → iron and carbon in the Vermillius Gap → aluminium at the Shield Wall. The endgame (Deep Desert) is a separate map. | **Resources that pull your base across the map.** |

**The common thread:** a clear starting area, a direction that pulls, but **branches, loops and pockets** so each player
chooses a path. Gates are climate, gear or level, not just walls.

## The revised layout (real north stays north): 9.6 × 8.4 km ≈ 80 km²
| Region | Where | ~Area | Danger | What it is | Terrain |
|---|---|---|---|---|---|
| **Beech Heart (home hub)** | centre-west | 7 km² | 1 | The Great Beech start, spring, Mastodon Lick, inner valley. **Four ways out.** | Today's map, in place |
| **Lookout Plateau (high hub)** | the west strip, full height | 16 km² + bluffs 3 | 4 | Jack pine burns, bogs, Sky-Iron Crater (soft iron, tier 4), **deep caves with copper (tier 3)**, in the style of Pigeon Mountain. The bluff line has 5 ways up plus the scramble. The plateau's north end is the **Frost Gate**. | Today's plateau, plus more of the real plateau to the south |
| **Ridge Highways** | centre-east | 8 km² | 2–3 | Today's first ridges and Sentinel Knob, elk, cold snaps on the crests | Today's map, squeezed a little |
| **Summerville Bottoms** | east | 8 km² | 3 (people) | River, swamps, biggest camps plus the hostiles, clay. **Mini-biome: an Atlantic white cedar swamp.** | Today's map |
| **Taylor's Ridge** | the east edge, full height | 5 km² | 3 | Gaps east (DLC later), **hematite (tier 5)**, Lightning Pine | Today's map, plus its real run to the south |
| **Open Valleys** | south-centre | 7 km² | 2 | Broad, gentle, grassy and wooded. **The Sink:** a sinkhole with a cave below (mini-biome). | Today's southern flats, part cut |
| **Florida Plain pocket** | the south edge, past a sandhill rim | 8 km² | 3–4 (heat) | Sand ridges, blue springs and sinkholes, scrub, palmetto; tortoise, glyptodont, gator. **Salt and shells: what the north needs.** | **New** |
| **Cold Hollows** | NE | 6.5 km² | 4 | The ridge-and-valley running on north and getting colder: spruce in the hollows, cold snaps. **The low road north.** A **hidden sage valley** pocket. | **New** (or real Walker County ridges, stretched) |
| **Frozen North** | N / NW, under the ice wall | 12 km² | 5 | Tundra, spruce parkland, braided outwash, kettle ponds; Big Bone Lick-style salt lick (mammoth, musk ox, caribou, stag-moose). Endgame. | **New** |

### How it plays
- **Start in the middle, not at an end.** The Great Beech is a hub with four ways out:
  - **West / up:** the bluff ways up lead to the plateau, the second hub, high and dangerous.
  - **East:** the ridge highways lead to the Bottoms (people and trade), then to Taylor's gaps.
  - **South:** the open valleys lead through the sandhill gap to the Florida pocket.
  - **North:** two roads lead to the endgame. The **high road** crosses the plateau and goes through the Frost Gate. The
    **low road** runs up the Cold Hollows. **They meet in the Frozen North, which makes a loop.**
- **Loops,** not dead ends:
  - Florida → the river → back up to the Bottoms.
  - The high road north ↔ the low road north.
  - The plateau ↔ the valley through 5 ways up.
- **The river spine** (the Chattooga, Conan-style) runs the length of the map, from the Cold Hollows past the Bottoms to the
  Florida pocket. You can always follow it home.
- **Far landmarks:** the ice wall glints on the northern horizon from the plateau, and the Lightning Pine stands on Taylor's.
- **Metals move your base,** Dune-style:
  - Copper (deep caves, west and up) → soft iron (crater, plateau) → hematite (Taylor's, east) → the north.
  - Salt from the south lets you carry food north.
- **Gates are climate and gear,** Enshrouded-style:
  - Climbing gates the bluff.
  - **Heat** gates the south (water and salt).
  - **Cold** gates the north: tier 4–5 gear and musk-ox wool. Wool comes from the north itself, so the first trip is a
    short, hard push.
- **Vertical layering:** the safe high ground is the plateau, but bigger predators live there. The low ground holds people
  and swamps. Under it all are caves (copper, The Sink).
- **Danger is a patchwork, not a stripe.** Home 1. Open valleys 2. Ridges 2–3. The Bottoms 3, from people. Florida 3–4,
  from heat. The plateau and bluffs 4. The Cold Hollows 4. The Frozen North 5.

### What's reused
- **About 60% of the map is today's real terrain, kept where it is.** North stays north, so nothing rotates.
- Everything built for the start stays put: the start, the spring, the first sage mark, the bluff and its ways up, Sky-Iron
  Crater, and the camps. These only shift by a fixed offset, because new land is added on the north side.
- **Squeezed or cut:** about 0.7 km of the east–west flats and the southernmost 0.8 km of today's flats.
- **New:** the Frozen North, the Cold Hollows and the Florida pocket.
  - The plateau and Taylor's continue south on real terrain, through a bigger crop of the same elevation data.
  - The new regions could be **real analog terrain** (Florida sand ridges and springs; an Alaska glacier front and its
    outwash) or stylized.
  - Joe would upload the extra elevation tiles; this workspace can't download them.

### Rough cost (compared with option A, the stripes)
| Who | Revised layout | Option A (stripes) |
|---|---|---|
| Map data (me) | ~7–9 sessions: a bigger real crop and re-seal, plus three new regions and the blends between them | ~7–10 |
| Build chat (my view) | ~4–6 sessions. **No rotation,** so placed content only shifts. The new work is the same: heat and cold weather, the ice wall, sand and snow ground. | ~5–8 (rotation moves everything) |
| Art (flag) | The same two new biome kits and 6–8 new animals; the biggest cost either way | same |

### Trade-offs
- **More real and more fun than the stripes,** but still a stylized world. The Florida pocket and the Frozen North are
  squeezed next to Chattooga, hundreds of km closer than in reality.
  - Research's earlier caution about squeezing in the neighbouring regions still applies, more softly.
  - The lore frame: the Sages' song bending the land, or "the world as it was".
- **Felt size:** about 45 min jogging corner to corner, and every region within ~20–25 min of home. Good for a hub.
- **Era:** the Florida pocket and the Frozen North are full-glacial (~25,000–18,000 years ago). They fit Joe's
  "best of 20k → 9k" rule, but say so in the lore.

## For research (sanity-check under the era rule)
1. Florida pocket: the look (palms and palmetto at full-glacial temperatures?), and the animals as REAL or STRETCH.
2. Frozen North and Cold Hollows: the plant mix near the ice; whether a visible ice *wall* is fair or the edge was a low ramp;
   the Big Bone Lick fauna.
3. Climate gates (the Frost Gate, heat in the south): OK as game flavor?
4. An Atlantic white cedar swamp in the Bottoms and deep caves on the plateau: fair at ~12,500 years ago?

## Decisions for Joe
1. The hub-and-spokes layout (recommended), option A's stripes, or keep today's map?
2. Real north kept (recommended): OK?
3. Two roads north (high and low): yes?
4. New regions as real analog terrain or stylized?
5. Florida as a pocket on the south edge (recommended), or bigger?

---

## Variants C and D: Joe's direction (Nov 30, late)
**Joe's brief:**
- Regions with organic edges and transition areas, not squares (like Enshrouded's map).
- **Start on the Florida coast**, by the water.
- **A great swamp blocks the way north.** Swamps are scattered elsewhere too.
- The **Beech Heart** is where players want to spend their time.
- **Taylor's Ridge is only the east wall.**
- The plateau is **narrower and broken into 2–3 pieces**, with **dangerous passes between them** as ways north, **plus an
  overland route**.

**Sketches:** `map/concept/map_v3c_long_walk.png` and `map/concept/map_v3d_delta_mesas.png`.
- Both are 8 × 10 km, about 75 km² of land plus sea.
- The coloured bands blur ~100 m into each other; those are the transition zones.

### C: "The Long Walk North" (Joe's description, as drawn)
- **Coast (start, danger 1–2):** a shore with a blue spring, dunes and scrub. Thirst and heat are the tutorial, as in Conan's
  desert.
- **The Great Swamp (2–3):** a band across the map. You cross it on **2 sand-ridge causeways or a river ford**. Gators, fog,
  and a drowned village of hostiles.
- **Beech Heart (home, about 14 km²):** the biggest region, with small swamps scattered through it.
- **Three mesas:**
  - South Lookout (3): copper caves.
  - North Lookout (4): Sky-Iron Crater.
  - Pigeon Mesa (4).
- **Three ways north:**
  - **The west pass**, over both Lookout mesas: long and high.
  - **The gorge pass** between North Lookout and Pigeon Mesa: short and deadly.
  - **The overland route**, up the Long Valley along Taylor's: slow, with wolves and cold snaps.
- **Frozen North** under the ice wall.
- **Reuse:** today's inner valley and ridges become the Beech Heart. Today's Lookout is cut in two, and real Pigeon Mountain
  terrain is added. Today's Bottoms swamp moves south and widens. Taylor's stays as it is.
- **Real-world fit:** good. Lookout and Pigeon Mountain really are separate pieces of plateau with valleys between them.

### D: "The Delta and the Three Mesas"
- **Coast start in the SW corner.**
- **The swamp is a maze** across the south half: a delta of channels, with dry islands to hop between. There are many ways
  through and one safe line, which you learn or trade for.
- **Beech Heart** across the middle.
- **Three mesas in a row across the north** (West 3, Middle 4, East 4) form a wall between home and the north.
  - **Two gorge passes** cut between them.
  - The **overland route** is the far-west rim road.
  - The mesa tops are regions of their own: Sky-Iron Crater on the Middle Mesa, a lost sage ruin on the East Mesa.
- **Less real:** the mesas lie east–west, against the real north–south grain of Lookout and Pigeon Mountain.

### Map data's view
- **Agreed:** the organic regions, the transitions, the Beech Heart as the place to live, Taylor's as only a wall, and the
  broken plateau with dangerous passes plus a slower overland route. The broken plateau is real geology (Lookout and Pigeon
  Mountain), and it gives three choices north instead of one.
- **Agreed, with care:**
  - **The coast start.** It's Conan's opening: thirst and the water's edge, then a pull inland. But it **replaces the
    opening that's already built** (systems design b4369c4: the Great Beech, the spring, the first sage mark), and it rests
    the first impression on the newest art (sand, palms, gators). Palms at that time also need research to sign off.
    - **Suggestion:** keep the coast short (10–20 min). The existing Great Beech beats then become "arriving home" after
      the swamp. The opening isn't wasted, just moved later.
  - **The swamp as a blocker.** Give it 2–3 **readable** crossings, so it gates without frustrating.
- **Watch:** from coast to ice, the big picture is still one long walk. The Beech Heart hub, three routes north and the side
  pockets are what keep it from feeling like a corridor. **C does this better; D is more of a puzzle** (the swamp maze, a
  wall of mesas).
- **Recommendation:** C, with D's swamp idea borrowed: a band with some maze-like stretches and dry islands, crossed on the
  causeways.
