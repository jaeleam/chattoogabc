# Map v3 concept: five bands, south → north (map data, Nov 30, 2026)

For Joe and the production manager. **On paper only; nothing has been rebuilt.** Joe will compare it against the current map
before anything is built.

**Sketch:** `map/concept/map_v3_layout.png` on the `map-data` branch. It's a concept image only (**do not pull** into Godot).
Bands 2–4 in the sketch are drawn from today's real terrain, turned 90°.

## The idea in one paragraph
One map, **5.9 km wide × 13.3 km tall ≈ 78 km²** (today: 11.5 × 5.9 = 68 km²). It's laid out as five bands from south to
north, like Conan's desert-to-frozen-north or Enshrouded's biome ladder.

The geology lines up. In the real world these landscapes run **SE → NW** in the same order:
- the Coastal Plain;
- the broad Coosa valley around Rome;
- Chattooga's ridge-and-valley;
- the Cumberland Plateau (Lookout runs on toward Chattanooga);
- the ice, far to the north.

Today's map runs west (plateau) → east (Taylor's). **Turned 90°, so today's west becomes north, it already is bands 2, 3
and 4, in the right order.** Only the two ends (Florida plain, frozen north) are new ground. About 70% of the map stays
real Chattooga terrain.

## Layout (north at top)
| # | Band | N–S depth | Area | What it is | Danger (1–5) | Tiers | Terrain source |
|---|---|---|---|---|---|---|---|
| 5 | **Frozen north**: "Under the Glacier Wall" | 1.8 km | ~11 km² | Tundra and spruce parkland, braided meltwater outwash, kettle ponds, wind-blown silt, cold wind off the ice. A Big Bone Lick-style **salt lick**: mammoth, musk ox, caribou, stag-moose. The **ice wall** is the north border. | 5 | endgame; needs tier 4–5 cold gear | **New** |
| — | *Frost Gate (4↔5)* | — | — | Climate is the barrier, not a cliff. The plateau's north back-slope drops gently into the cold. One sheltered **canyon road** (a Little River Canyon stand-in, real on Lookout) leads north. Past the weather line, the cold kills without gear. | | | New, short |
| 4 | **Cumberland Plateau**: Lookout | 2.6 km | ~15 km² | Today's plateau: jack pine burns, bogs, Rock City, **Sky-Iron Crater** (soft iron), copper caves in the bluff overhangs | 4 | 3–4 | **Reused as-is** |
| — | *Bluff line + boulder field (3↔4)* | 0.6 km | ~4 km² | Today's bluff: the 5 ways up plus the hidden scramble, rock shelters, sage caches, Pour-off Falls | 4 | | **Reused as-is** |
| 3 | **Ridge & valley**: the Beech Heart (home) | 3.6 km | ~21 km² | Inner valley, **Great Beech start**, Mastodon Lick, Sentinel Knob, the first small ridges | 1–2 | 1–2 | **Reused as-is** |
| 2 | **Open valleys**: Summerville Bottoms | 2.0 km | ~12 km² | Broad flats, the Chattooga River, swamps, canebrake; the biggest settled camps and the hostiles; clay; fishing | 2–3 (people) | 2–3 | **Reused, squeezed** from 3.0 → 2.0 km |
| — | *Taylor's Ridge (1↔2)* | 0.9 km | ~5 km² | The wall between the valleys and the south. **3 wind gaps plus the river's water gap**. Red Mountain **hematite** (tier 5 ore), Lightning Pine | 3 | 5 (ore) | **Reused**, narrowed to crest plus slopes |
| 1 | **Florida plain**: "The Lost Gulf Coast" | 1.8 km | ~11 km² | Sand ridges and relict dunes, **blue springs and sinkholes** as the only water, scrub oak, sand pine, saw palmetto, sabal. A salt-marsh strip, with the lowered Gulf as the south edge. Heat and thirst. | 3 | 2–3, side region | **New** |

**Total:** 13.3 km × 5.9 km ≈ **78 km²**. Every band spans the full width, so the bands are long and shallow. Pushing to
80 km² would give 0.3 km more to the new bands.

### Crossings
- **1 ↔ 2:** Taylor's Ridge. There are 3 gaps plus the river's water gap, and you can see across from both sides. The south
  is reachable early, through a gap, but it's hot.
- **2 ↔ 3:** no wall. The flats narrow and the ridges rise. Fords on the Chattooga River tributaries.
- **3 ↔ 4:** the bluff line, today's sealed escarpment unchanged. 4 graded ways up plus the hidden scramble.
- **4 ↔ 5:** the Frost Gate, a weather wall rather than a cliff. One canyon road. Gated by cold gear (tier 4–5), not
  climbing.
- **Optional spine river (STRETCH):**
  - It runs from glacier meltwater down the plateau canyon, over the bluff as the big falls, and through the valleys out to
    the Gulf.
  - It's one landmark you can follow through every band, and the water gap in Taylor's.
  - The real Chattooga flows SW along the valley, so the spine would be a second, invented river (or the Chattooga
    re-routed). It's in the sketch but entirely optional.

## Start, and the danger and tier gradient
- **Keep the start at the Great Beech.** It stays at the north edge of band 3, under the bluff, with today's terrain around
  it unchanged. Joe's 30-minute opening still works: the spring, the reeds and cobbles, the first sage mark at the shelter
  up the boulder slope, and the Chelsea camp smoke.
  - Only the compass flips. "Look east" for the smoke becomes "look south", because the camp now lies south of the start.
- **The gradient is a ladder north with a side trip south,** not a straight south→north ramp:
  - **Home (3):** danger 1–2, tiers 1–2.
  - **South first (2, then 1):** people in the Bottoms (tier 2–3). Then the Florida plain, a hot, dry tier 2–3 side region
    with one thing the north needs: **salt** (preserving meat for the long cold trip), plus shells, sabal fibre and hides.
  - **Up (4):** copper caves (3), then soft iron at the crater (4).
  - **Taylor's hematite plus a smelter (5),** back south.
  - **The frozen north (5):** the final band, where hard-iron gear and cold gear finally pay off, and where the "song that
    holds back the ice" lore lands.
- **Why not start in the far south like Conan?** It would throw away the opening that's built and tuned. The plateau would
  also sit only ~2 km from the frozen north, which squeezes the endgame. And the Gulf plain is the least-supported band, so
  it shouldn't be the first thing players judge the world by.

## What of today's map is reused, and where
- **Reused as-is (turned 90°):**
  - the plateau, the bluff line, the inner valley and the first ridges (old X 0–6.8 km);
  - every gameplay layer on them: the escarpment seal and ways up, streams and stream-bed gravel, ground textures, POIs,
    shelters, caches, Sky-Iron Crater, copper caves, camps, springs, fords and dens, and the start;
  - the pipeline itself, plus a rotate step.
- **Reused, squeezed:** the Summerville flats (old X 6.8–9.8 km, compressed 3.0 → 2.0 km, the same X-warp method we
  already use) and Taylor's Ridge (old X 9.8–10.7 km: crest and slopes).
- **Dropped:** about 1 km of Taylor's east flank, and ~1 km of flats squeezed out of band 2. Real place names keep their
  real neighbours.
- **New terrain, two options:**
  - **(a)** Stylized, procedural: dunes, karst sinks and springs; outwash, kettles and the ice wall.
  - **(b) My pick: real analog terrain.** For example, Florida's sand ridges and sinkhole country (Ocala or the Big Bend
    springs) for band 1, and a real glacier front with its outwash plain in Alaska (USGS 5 m elevation data exists) for
    band 5. Every band would then be real ground, which keeps the map's identity.
  - Either way, the elevation data has to be uploaded by Joe (this workspace can't download it).

## Rough cost, compared with today's map
| Who | Work | Estimate |
|---|---|---|
| **Map data (me)** | Rotate and re-cut bands 2–4, then re-seal and re-run every layer (~1–2 sessions). Band 1: terrain, springs and sinks, vegetation, ground slots, fauna, POIs (~2–3). Band 5: the same, plus the ice wall, braided channels and the Frost Gate (~2–3). Band blends, fixing the gradient, a full re-check (~1). | **~7–10 sessions.** Today's map took about that much to reach v2.1 |
| **Build chat (my view)** | A new Terrain3D import (similar size, new shape). Everything hand-placed moves with the rotation: staged beats, encounter zones, the minimap. Two new ground and shader sets (sand, snow and tundra), heat and cold weather systems, the ice wall and its backdrop, new water types (spring pools, sinkholes, braided rivers, the sea edge). | **~5–8 sessions**, the most risk in the weather systems and the ice wall |
| **Art (flag; not asked)** | The biggest cost. Two new biome kits: 15–25 plants, rocks and props, plus 8–10 ground textures. 6–8 new animals (tortoise, glyptodont, gator, capybara; musk ox, stag-moose; caribou is already planned). | Several waves; credits-limited |
| **Today's map** | Keep going as is | 0 |

Performance should be about the same (+15% area). The long, thin shape just means more Terrain3D regions along one axis.

## Trade-offs to weigh
- **Research recommended against a seamless map with compressed edges** (claude/map-size-comparison.md, option (a)),
  because squeezing ~500 km between real neighbours undercuts the "real Chattooga" identity. This concept softens that:
  70% stays real, the order follows real geology, and the new bands could be real analog ground. It is still a stylized
  world in the end, though.
- **Felt size:** north to south is 13.3 km, about **65 min jogging** end to end, against 55–60 min along today's long axis.
  East to west shrinks to 5.9 km (~30 min).
- **Orientation:** the bluff faces south and the ridges run east to west. In the real world the ridges run NE–SW and the
  bluff faces SE, so this is a game north. Sun and shadows change on every face.
- **Era:** bands 1 and 5 are full-glacial (~25,000–18,000 years ago), not the 12,500 snapshot. That fits the
  "best of 20k → 9k" menu (proposal-time-pockets), but the lore should frame it, for example as "the land the sea took back"
  and the Sages' walk to the ice.

## For research to sanity-check (under the era rule)
1. **Band 1:** the look (sand ridges, blue springs, scrub, sabal and palmetto at full-glacial temperatures: were palms
   there, or further south?) and the animals. Which are REAL for the full-glacial Gulf Coastal Plain, and which are STRETCH:
   giant tortoise, glyptodont, pampathere, capybara, gator, camelids, horse, Columbian mammoth, sabertooth?
2. **Band 5:** the plant mix at the ice margin (tundra versus spruce parkland, and how close to the ice), and the Big Bone
   Lick fauna list (mammoth, mastodon, musk ox, stag-moose, caribou, bison, horse) as REAL or STRETCH. Is a visible ice
   *wall* fair, or was the margin a long low ramp?
3. **The Frost Gate:** is a sharp climate line acceptable as game flavor?
4. **Band 2:** do the Summerville Bottoms still read right as "broad open valleys" once squeezed and placed south of the
   ridges?

## Decisions for Joe
1. Five bands, south → north, at ~78 km²: yes, or keep today's map?
2. Today's map turned 90° (west becomes north): OK?
3. New bands as real analog terrain or stylized?
4. Keep the Great Beech start (recommended), or move the start south?
5. The spine river: in or out?
