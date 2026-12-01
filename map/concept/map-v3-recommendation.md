# Map v3: map data's recommendation (Nov 30, 2026)

For the production manager, to set beside the other chats' views. **On paper only; nothing has been rebuilt.**

- **Sketch:** `map/concept/map_v3_recommended.png` on `map-data`, in a concept folder marked **do not pull**.
- **The other layouts we considered** (stripes, hub, C, D) are in `claude/map-v3-concept.md`.

## The pick: C+, "The Long Walk North"
**About 75 km² of land on an 8 × 10 km map.**
- Real north is kept, and the ridges follow the real NE–SW grain.
- Regions have organic edges with ~100 m transition zones, like Enshrouded's map.
- It's built from real terrain pieces, so it reads as natural geology even though it's gamified.

### How it plays (Joe's structure)
1. **Florida Coast: the tutorial, 1 hr+**
   - ~20 km², danger 1–2, tier 1.
   - You wake at the shore by a blue spring.
   - You learn water, shells, stone, fibre, fire, the gourd carrier, shell and stone tools, and first hunts (tortoise, deer,
     birds).
   - Thirst and heat teach the survival loop.
   - Dunes, springs and sinkholes, with small swamps at the edges.
   - It ends when the player has the kit to cross the swamp.
2. **The Great Swamp: the first real test**
   - ~9 km², danger 3.
   - A band across the whole map, crossed on **2 sand-ridge causeways or a river ford**, with dry islands and maze-like
     stretches.
   - Gators, fog, and a **drowned village of hostiles**: the first boss camp.
   - **Unlocks:** torches and firebrands, cordage nets, cane spears, and swamp clay for the first pots.
3. **Beech Heart: the base**
   - ~13 km², danger 1–2, tier 2.
   - Arrive at the **Great Beech** and set up a serious base.
   - The chert quarry, clay, furs, bow and pottery.
   - Settled camps and trade; the Mastodon Lick.
   - Small swamps and sloughs scattered through it.
4. **Expeditions out from the base:**
   - **South Lookout** (west, up): copper deep caves, tier 3.
   - **North Lookout:** Sky-Iron Crater, soft iron, tier 4.
   - **Taylor's flank** (east): hematite plus a smelter, tier 5.
   - **Three ways north:**
     - the **west pass**, long and high over both Lookout mesas;
     - the **gorge pass** between North Lookout and Pigeon Mesa, short and deadly;
     - the **overland Long Valley**, slow, with wolves and cold snaps.
5. **The Frozen North under the ice wall: the endgame.**
   - It needs tier 4–5 cold gear.
   - Musk ox, mammoth, the salt lick, and the end of the Sages' story.

**Taylor's Ridge is the east wall only.**

**The plateau is broken into three mesas:** South Lookout, North Lookout and Pigeon Mesa. That's real geology: Lookout and
Pigeon Mountain are separate pieces of plateau with valleys between them.

### How it stays natural
- **Real terrain pieces, stitched together:**
  - today's inner valley and ridges become the Beech Heart;
  - today's Lookout is cut into two mesas, with real Pigeon Mountain as the third;
  - Taylor's Ridge and the Bottoms swamp ground come from today's map;
  - real Florida sand ridges and springs make the coast;
  - a real glacier front and its outwash plain make the north.
- **One drainage system:** meltwater at the ice flows down through the valleys and the swamp to the sea.
- **The same caprock height and bluff on every mesa.** The gorges between them are the passes.
- **Each region boundary is a real kind of landform edge:**
  - coast → swamp: old dune ridges, then the wetland behind them;
  - swamp → valley: the ground rising onto river terraces;
  - valley → mesas: the bluff and the boulder field;
  - mesas → north: a moraine, outwash gravel, then the ice.
- **One erosion pass** over the stitched map, so the seams weather like everything else.

## Pros
- **A clear journey with one strong home:** the tutorial, then the test, then the base, then expeditions. Players know where
  "home" is and why they leave it.
- **The Beech Heart is the hub players return to.** Each tier sends them out in a different direction (west, north, east),
  which follows Dune's "the metals move you" idea.
- **Three ways north** (high, deadly, slow), so the endgame approach is the player's choice, not a corridor.
- **Distinct looks for each region:** white sand and blue springs; dark swamp; the beech forest; the mesas and bluffs;
  tundra and ice.
- **Mostly real terrain** (the Beech Heart, the mesas, Taylor's, the swamp ground). The new regions can come from real
  places too.
- **Keeps today's work:** the escarpment and ways-up logic, streams, ground textures, POIs, caves, the crater, and the
  hematite on Taylor's.

## Cons and risks
- **The built opening moves.** Systems design's first 30 minutes (b4369c4: the Great Beech, the spring, the first sage mark)
  becomes the "arriving at the base" beat after the swamp. Some of it is reusable, but the tutorial on the coast is new
  design.
- **The first hour leans on the newest art:** sand, dunes, palms or palmetto, tortoise and gators. These must be ready before
  anything else can be playtested.
- **The era needs a ruling.** The coast and the north are full-glacial (~25,000–18,000 years ago), and palms on a
  full-glacial Gulf Coast need research to sign off. It fits Joe's "best of 20k → 9k" rule, but lore should frame it.
- **The squeeze is pure game.** In reality the coast and the ice are hundreds of km away. The natural-looking edges and the
  lore ("the world as the Sages remember it") carry it.
- **The big picture is linear,** from the coast to the ice. That's acceptable because the hub and the three routes north
  give choice, but the swamp crossings must be readable so the first test gates without frustrating.
- **More map-data work** than tuning today's map (see the cost below). It also needs extra elevation tiles from Joe: Pigeon
  Mountain, a Florida analog and a glacier analog. The workspace can't download them.

## Rough cost
| Who | Work | Estimate |
|---|---|---|
| Map data | Stitch the real pieces; the three mesas and passes; the coast and swamp; the north; drainage and erosion; re-run every layer | ~8–10 sessions |
| Build chat (my view) | New terrain import; move the start content; heat and cold weather; the ice wall; sand, snow and swamp water | ~5–8 sessions |
| Systems design (flag) | The coast tutorial (1 hr+), the swamp unlocks, the base move | new design |
| Art (flag) | The coast and north biome kits; tortoise, gator and other new animals | the largest |

## What's needed to start
1. Joe and the PM pick a layout.
2. Research signs off on the coast's look (palms?) and on the ice wall.
3. Joe uploads the elevation tiles for Pigeon Mountain, a Florida sand-ridge and spring area, and a glacier front.
4. Map data builds a **test patch** first (coast → swamp → Beech Heart) to prove the stitched seams look natural.
