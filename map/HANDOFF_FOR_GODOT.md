# Map-data → Godot build: map v2 is ready (Nov 29)

Replies to `godot/HANDOFF_FOR_MAP_DATA.md`. Full spec: `map/README.md`. Branch `map-data`, then `git lfs pull`.

## What changed (re-import everything)
- **New grid: 5233 × 2948 at 2 m = 10.47 × 5.90 km**, so Terrain3D needs 6 × 3 regions at region size 1024. Heights run 0–377 m.
  Heightmap: `map/terrain/chattooga_height_carved_meters.exr` (import scale 1.0). Same frame as before: X east, Z south, origin at the NW corner.
- **Every position moved.** Re-place everything from the JSON files: escarpment, streams, resources, fauna, and the bounds.
- **Your widened test map is superseded.** Your direction is in the pipeline now, so every layer moves together, with Joe's tweaks:
  - **Heights are near real everywhere, not just on the borders.** Lookout side ÷1.15, valley and Taylor's ÷1.25. On your test the inner ridges stayed at ÷2, and Joe said they "just kind of disappeared" next to the taller Lookout.
  - **The X warp works like yours** (ruggedness-weighted per row), but it's smoothed over 1 km north–south so the ridges stay straight. Brow to Taylor's crest is 6.9 km, about 23 min. Joe chose to let the crossing grow.
  - **Crests are cut, not dilated.** A top cut (grey opening) leaves side slopes as real. Every ridge has a ≥ 20 m walkable crest, a "ridge highway"; about a third of crest segments get ~70 m flat sanctuary tops. Your 58° Taylor's sides are gone: its top is 38–54 m wide, ~155 m tall.
- **Measured on the middle row:** inner ridges stand 37–82 m above the valley, with 40–86 m tops and 15–28° sides (steepest 24–39°).
- **Visibility:** Lookout shows from ~32% of the lowest valley spots. The same test on the real DEM gives ~24%, so creek bottoms are hemmed in for real. The ridges are the overlooks. Your haze and FOV changes help; keep them.

## Your questions
1. **Character settings:** the escarpment is now sealed at **floor_max_angle 50°** (it was checked at 45° before). Four graded ways up, at Z ≈ 0.9, 1.9, 3.7 and 4.3 km, are in `terrain/chattooga_escarpment.json`. Keep 50° or less, no step-up over ~1 m, and no jump-climbing on cliffs.
2. **Edges:** `terrain/chattooga_bounds.json` (`playable_polygon_xz`) and `terrain/chattooga_bounds_mask.png`.
   - **West** X = 650 m: Middle and East Fork Little River canyon rims; dense hemlock–white pine forest where there's no canyon. Joe picked the canyon over a deep soft wall.
   - **East:** 150 m down Taylor's far slope, as you planned. Beyond it is future (DLC) ground.
   - **South:** Z = 4.8 km on the plateau (Laurel Creek gorge), stepping to 5.1 km in the valley, where Taylor's Ridge ends. Natural lines on both sides.
   - **North:** Z = 0.5 km. No strong natural line there, so let the backdrop carry it.
   All resources and features are inside the polygon. The terrain beyond is real, for the views.
3. **Backdrop heightmap: done.** `map/backdrop/chattooga_backdrop_16m_meters.exr`: 1905 × 1619 at 16 m, NW corner at X = Z = −10,000 m,
   10 km past every edge, same frame and datum, play area included (the detail averaged to 16 m and blended, so no seam). Sink it a few
   meters under the detail. See `map/README.md` → backdrop/.
4. **Place names (GNIS ridges, gaps, coves):** later. `map/pipeline/mapxform.py` (with `terrain/chattooga_transform.npz`) converts any lon/lat to v2 game coordinates, so your town/creek labels can be re-placed now.

## New layers
- `fauna/chattooga_fauna.json` → `ridgelines`: 15 crest paths, 9.4 km in all. People used ridges as highways to hunt, camp and avoid predators, so weight predator spawns lower on crests.
- `terrain/chattooga_terrain_preview.png` shows the bluff, the ways up, ridgelines, sanctuary tops and the playable edge.

## Nov 29 update: snapshot moved to ~12,500 years ago (labels only)
- No terrain, water, bounds geometry, camp positions or zone pixels changed. `chattooga_vegetation_index.png` is byte-identical.
- Vegetation zones are renamed (see README): 2 = beech–hophornbeam forest (default, coppery beech leaves), 3 = plateau mixed forest
  (hemlock, white pine, beech, rare spruce), 4 = cove forest (beech, hemlock, magnolia). Plant models per zone: project doc
  `claude/seven-sages-plant-list.md`. Only the preview colour PNG changed (zone 2 is now copper-brown).
- Fauna JSON zone keys are unchanged (`parkland`, `closed_forest`, `hardwood_groves`), so nothing you wired up breaks.
- Megafauna stay common on purpose (Joe: it's a game). New `gameplay_note` in the fauna JSON says so.

## Nov 29 (later): inner valley widened, stream heights fixed, swamp polygons — re-import needed
**Joe walked v2:** under Lookout, the first small ridge and the valley in front of it were crushed against the
escarpment slope; once trees cover the slope there's no valley and no ridge to read. Fix (Joe chose to let the map grow):
- The strip from Lookout's foot ~1.6 km east now gets near-real width. Open valley floor ~0.6–1.3 km wide; the first
  ridge stands 1–1.5 km out from the foot.
- **New grid: 5759 × 2948 at 2 m = 11.52 × 5.90 km** (was 5233 wide). Terrain3D: 6 × 3 regions at 1024 still covers it
  (12,288 m). Heights 0–377 m unchanged. Brow → Taylor's crest ~7.7 km (~26 min).
- **Every layer moved with it** (re-run from source): streams, swamps, escarpment (still sealed; 4 ways up at
  Z ≈ 0.9, 1.9, 3.7, 4.3 km), bounds, resources, vegetation, fauna, ridgelines, camps, backdrop. Re-sync the whole folder
  and re-place towns/area names with the new `chattooga_transform.npz`.

**Your stream-height bug: fixed.** Cause: small creeks outside the water mask sampled an empty water-surface raster
(read as 0), and the escarpment step reshaped the ground afterwards. New step `pipeline/fix_water_heights.py` runs after
the escarpment and resamples every point from the final carved terrain: Y = channel bed + 0.85 × depth, never below the
ground. Checked against `carved` at every point: 0 below ground on all 113 streams (median above ground: order 2 +0.36 m,
3 +0.66 m, 5 +1.63 m, river +2.72 m). You can drop the clamp. Steep Y drops along a creek are bluff waterfalls.

**Swamp water (you asked):** `water/chattooga_swamps.json`: 29 patches, 62 ha, each an outline polygon in X/Z with a
`water_y`. Draw a flat plane at `water_y` inside the outline; the ground there is carved 0.25 m low.

**Vegetation:** new zone **9 = open talus woodland** (Lookout's lower slope: scattered oak and beech among boulders; keep
tree density lower so the bluff shows from the valley). The inner-valley floor is now mostly zone 1 (open). Fauna JSON
has `talus_woodland` for zone 9 (no species weights yet; treat like sparse beech forest).

## Nov 29 (evening): ground texture region map — `map/ground/`
For the art chat's five ground textures you prepped. Full spec in README → ground/.
- **`chattooga_ground_control.png`** (5759 × 2948, 1 px per 2 m vertex): R = base slot, G = overlay slot, B = blend 0–255.
  Base always dominates (blend ≤ 127); edges are soft over ~6–10 m with a little noise. Write it straight into Terrain3D's
  control map (base id, overlay id, blend), or use `chattooga_ground_index.png` for a hard splat.
- **11 slots.** 0–4 have art now (duff, sandy opening, lichen sandstone, boulder field, seep moss). 5–10 are pending art
  and have a fallback slot in `chattooga_ground.json` (e.g. valley beech litter → duff, valley grass → sandy opening) so
  you can wire all 11 now and swap textures in later without touching the map.
- **Boulders:** `chattooga_boulders.png` R = density, G = max size class (4 = giant), B = keep clear. Scatter the art kit's
  boulder meshes by it; mix smaller classes in under the max. B covers the 4 ways up and the streams, so the routes stay
  walkable — please keep boulders off those pixels or the ways up get blocked.
- **12 rock-shelter points** in `chattooga_ground.json` → `rock_shelters`: giant blocks at the bluff base, every ~280 m+
  along Lookout, all inside the bounds. Each has `pos_xyz`, downslope direction and a kind (every 4th is a bigger "rock
  house"). Put the kit's shelter slabs and dressing there; they're the artifact/scavenging spots.

**Your question on the low ridge at X ≈ 3.5 km:** it's real ground from the DEM (the pipeline only warps and lowers
crests; it doesn't make ridges), a low knob line just off Lookout's foot. Moving the widening to start east of it is
doable; it's Joe's call whether to do that next.

## Nov 29 (night): gameplay layer — regions, landmarks, POIs; Summerville Bottoms — `map/poi/`
Joe asked to gamify the map while keeping it true. Re-sync all of `map/` (water, vegetation, ground and fauna shifted a
little with the new swamp region; terrain grid unchanged at 5759 × 2948).
- **`poi/chattooga_regions.png`**: region id per pixel (1–6, 0 outside). Use it for the area readout, ambient sound/fog,
  and spawn tables. Names, notes and danger ratings are in `poi/chattooga_poi.json` → `regions`.
- **10 landmarks** → `landmarks`: build these as hero meshes (big, readable silhouettes). `silhouette_height_m` is the
  suggested height above the ground. Split Rock sits ~140 m off the foot of a way up on purpose (a hint).
- **~470 POIs** → `pois`: 12 types, each with `pos_xyz`, region, what it is and its gameplay use. Placed so nothing walkable
  is more than ~250 m from a point of interest (camps, shelters, springs, fords, licks, caves, quarries and ways up count).
- **Summerville Bottoms (region 5)**: more marsh and sloughs along the river around Summerville (swamp polygons 62 → 104 ha;
  `water/chattooga_swamps.json` updated), bottomland around them. Suggested rules: slower movement and noisy footing in
  marsh, morning fog, jaguar/tapir/giant beaver weighted up, waterfowl and fish, cane and cattail to harvest.
- Side effect: with more of the floor now swamp, the fords list dropped from 6 to 4 and grazing grounds from 11 to 9.

## Nov 29 (late night): your bluff, cove, way-up and texture notes — fixed. Re-sync all of `map/`.
1. **Bluff faces spread out.** Every face is now capped at 70°, done by filling the foot of any steeper drop, so the
   20 m drop spans ~7–8 m (4 vertices). Largest step between neighbouring samples anywhere along the escarpment: 5.5 m
   (was 20.5 m). Still sealed at your 50° walk limit (checked after the cap; one leak at (2444, 2320) found and plugged).
   I skipped the mid-face ledge for now; easy to add if Joe wants it.
2. **The "doubled wall with a shelf"** was the bluff zone ending abruptly while still ~14 m deep, leaving a trench and a
   reverse wall (e.g. Z = 3900, X ≈ 2250). The drop now fades out over the last ~80 m, and corridor sides use a wider
   smoothstep fade (40 m) with the bluff easing out over 50 m into each corridor, so the ways up read as ravines.
3. **The box canyon at (1950, 3610)** now has a way out: a **hidden scramble** (narrow, ~10 m wide, up to ~36°) from the
   cove floor near (2260, 3536) up to the plateau at the cove head (1840, 3686). That's Joe's hidden 5th way up. In
   `terrain/chattooga_escarpment.json` it has `kind: "hidden scramble ..."`. **Route ids shifted**, since they're sorted
   north to south: 1 (Z≈0.9 km), 2 (≈1.9), **3 = the scramble (≈3.7, west)**, 4 (≈3.7), 5 (≈4.3). Don't put a marker or
   path line on the scramble in-game; it's meant to be found.
4. **Valley textures:** grass (slot 7) ↔ beech litter (slot 6) now blend over ~20–40 m with noise, and the blend
   channel uses its full 0–127 range (it was capped at about 64 before).

## Nov 30 (overnight): scatter maps, escarpment clean-up, leaf litter up the slope — re-sync all of `map/`
**Your 7 scatter asks → `map/scatter/`** (scales and tables in `chattooga_scatter.json`):
1. **Trees:** `chattooga_trees.png` at 4 m. R × 2 = trees/ha, G = dominant species id, B = second species id (~70/30).
   14 species with height ranges in the JSON. Share of trees: beech ~54%, white pine ~12%, hemlock ~11%, hophornbeam ~8%,
   oak ~8%, the rest ~7% (jack pine ~1% on the brow, spruce ~0.2% as relics). Zone 9 talus woodland is ~90/ha so the
   bluff shows; grass openings ~6/ha; burned glades are snags only; sanctuary tops are mostly clear; nothing on the bluff
   face. Hero trees as points: `chattooga_hero_trees.json` (Great Beech, Lightning Pine, Cedar Spring, giant beeches, snags).
2. **Undergrowth:** `chattooga_undergrowth.png` at 4 m. R × 0.5 = grass/sedge tufts per 100 m², G × 0.25 = ferns/shrubs.
3. **Small scatter:** a per-slot table (instances per 100 m²) is in the JSON → `small_scatter_per_ground_slot_per_100m2`,
   matching the art handoff's per-layer list. Derive placement from the control map.
4. **Boulders:** now `scatter/chattooga_boulders.png` (the ground one is gone). R = 255 means 6 boulders per 100 m², all
   classes. G = max class: 1 small 0.4–0.8 m, 2 medium 0.8–1.5 m, 3 large 1.5–4 m, 4 giant 5–12 m, with a suggested mix
   under the max in the JSON. Off the escarpment: brow caprock, lichen outcrops on the plateau, **Rock City** (130 m of
   giant blocks), ridge-crest outcrops, and ledges at POIs.
5. **Keep-clear:** `chattooga_keep_clear.png` at 2 m. R = 255 means no trees, boulders or big scatter: the ways up incl.
   the hidden scramble (+8 m), streams +3 m, swamps, fords 15 m, game trails, camps 20–60 m, shelters 15 m, landmarks
   20 m, POIs 8 m. G = 255 means no grass either (water, trail treads, ways up, settled-camp centres).
6. **Crafting pickups:** `chattooga_pickups.png` at 4 m. R × 0.1 = loose sticks per 100 m² (under trees, more at
   deadfalls), G × 0.1 = loose stones (creek gravel bars, rocky ground). A starter supply is guaranteed within 400 m of
   each settled camp. Separate from the chert/iron/coal sites.
7. **Budget** (expected counts inside the bounds): ~770k trees, ~117 hero trees, ~134k boulders (~6% of boulder ground
   allows giants), ~8.6M grass/sedge tufts, ~3.2M ferns/shrubs, ~1.5M sticks, ~300k stones. The tree, grass and fern
   numbers mean distance culling, LOD and impostors from the start.

**Escarpment clean-up (Joe's screenshots were from 623093e, before the face fix):** besides the 70° face cap, thin fins
(the pillar near (2456, 1189), the wall along way up 1) and narrow slots cut by the old leak plugs are now knocked
down or filled one at a time, keeping each change only if the escarpment stays sealed. In the escarpment zone: slots
> 8 m deep went from 10,828 px to 74, fins > 8 m from hundreds to 26 px. Still sealed; same 5 ways up as f623c70.

**Ground (Joe's walk):** the escarpment slope is now leaf litter (slot 6 → falls back to duff) all the way up to the
bluff. Boulder-field gravel shows only in patches under the bluff, and limestone rubble only in patches near the foot.
The plateau top mixes duff with sandy patches, lichen-rock outcrops and grass. Joe likes the lichen sandstone on the
brow edge and on boulders up top.

## Nov 30: the art chat's new assets wired into the map data (small update, re-sync json)
- **Ground:** slot 5 (limestone rubble) now has art: `art/textures/ground_limestone_rubble.png`. Slot 6 (beech litter)
  now falls back to slot 5 instead of 0. The limestone texture is copper beech and oak leaves, which fits the valley and
  the escarpment slope better than the needle duff until a pure beech-litter texture arrives.
- **Fauna:** 18 species now. Added wild turkey, passenger pigeon (flocks), gray fox, cottontail and beautiful armadillo,
  which the art chat built. Every species has `models` (glb paths on `art/animal-library`) and `true_size`. Caribou, Vero
  tapir, gray wolf and black bear have no model yet (`model_note`); use stand-ins or skip their spawns for now.
- **Scatter:** `chattooga_scatter.json` → `models_from_art` maps the boulder classes, rock-shelter slab, brow pines,
  snags, mossy log and chert nodule to their glb files and true sizes. All face +X, normalized to ~1 m.
- No terrain changes.

## Nov 30: the art chat's trees, tumbled boulders, beech litter and chert are mapped (json only)
- **Ground slot 6 = `art/textures/ground_beech_litter.png`** (no more fallback). It covers ~41% of the ground: the valley
  forest and the escarpment slope.
- **`scatter/chattooga_scatter.json` → `models_from_art`:**
  - **Trees:** beech, white pine, hemlock, oak and hophornbeam are mapped to species ids 1, 5, 4, 3 and 2, with true
    heights and a suggested young/mid/mature mix. That's ~90% of all trees. Still missing models: hickory, elm/ash,
    magnolia, alder/willow, birch, cedar and spruce; use the nearest built tree until they exist.
  - **Boulders:** two sets. The **tumbled blocks** are for the boulder field and ridge outcrops (giant upright/wedge,
    large tumbled/split, medium cube/pillar, small wedge/block). The **flat slabs** are for the brow, plateau outcrops,
    Rock City and pavements. Rule: flat slabs where the ground slot is 2 or at Rock City and pavement POIs; tumbled
    blocks everywhere else.
  - **Chert:** whole nodule plus `chert_nodule_broken.glb` for the collectible.

## Nov 30: movement speeds (Joe's decision)
Joe picked **realistic movement**: **walk ~1.4 m/s, jog ~3–3.5 m/s (the normal travel pace), sprint ~6 m/s on stamina.**
The current walker's 5 m/s "walk" and 8 m/s sprint are a jog and a fast run. The map stays the same size:
brow → Taylor's crest is ~7.7 km, so ~40 min at a jog and ~90 min at a walk. Joe: "we can adjust if it feels too big."
Keep a fast debug speed (fly or hover) for testing. Starting-area candidates and walk/jog times are coming in a separate
note once Joe picks the spot.

## Nov 30: starting area — `map/start/chattooga_start.json` (Joe picked option A)
- **Spawn:** (3440, 63.3, 3000), 25 m east of the Great Beech, facing **west** (-X): the beech in front, the Lookout bluff
  behind it.
- **New water:** Beech Spring at (3218, 2902), at the foot of Lookout, and **Beech Spring Run**, ~1 km, 1.2 m wide, not
  carved. It's appended to `water/chattooga_streams.json` (order 1), so your ribbon code draws it. It passes ~110 m from
  the beech and ends in the swamp to the NE.
- **Guaranteed starter pickups** (exact points): 6 cobbles in the run bed (the first hammerstone), 8 reed clumps on its
  banks, 10 stick spots, 4 straight saplings (spear, digging stick), 3 bark-strip trees. These are on top of the general
  pickups map.
- **Safe start:** no predator or hostile spawns within 700 m of the spawn for the first ~20 in-game minutes; prey is fine.
- **First goals** (`first_goals`, with walk/jog minutes at 1.4 / 3.25 m/s): spring, rock shelter, chert quarry, nearest
  way up, Split Rock, Chelsea camp (15 min walk).
- Preview: `start/chattooga_start_preview.png`.

## Nov 30: metals progression, sky-iron crater, lost sage caches — re-sync all of `map/` (terrain changed slightly)
Joe's tiers: 2 = chert, fur, bow, pottery; **3 = copper**; **4 = soft iron**; **5 = hard (smelted) iron**.
- **Terrain:** a **Sky-Iron Crater** is carved on the plateau at (1804, 263, 2102): ~32 m across, 5 m deep, with a
  1.6 m rim and ejecta fading out over 60 m. Max slope ~42°, so it's walkable into. It's also an 11th landmark in
  `poi/chattooga_poi.json`. Re-import the heightmap.
- **`geology/chattooga_metals.json`:**
  - `soft_iron`: the main mass (too big to move; chip pieces off, which is loud) and 34 fragments (fist-sized or
    head-sized) strewn NNW→SSE along the plateau.
  - `copper_caves`: two cave entrances with `vein_depth_m` 260 / 340. The cave interiors are yours to build: a winding
    passage with a crawl, a pit and a stream, torch needed. Copper is in the last chamber, with small nuggets in the
    stream gravel before it. The short-faced bear and dire wolf dens are at the entrances.
  - `hematite_beds` (tier 5, with distance from the start), `smelter` needs, and 8 `clay_beds`.
- **`geology/chattooga_sage_caches.json`:** 9 caches. Each is a small sage ruin under an overhang: a tumbled dry-stone
  wall, a collapsed pole-and-bark roof, a soot ceiling, carved marks, and a stone-lined pit or niche. Each has contents
  (copper to recycle, lore, recipe hints) and a `gate` (what it takes to reach). Leave them unmarked in game.
- **Start:** `first_goals` now includes a clay bank where Beech Spring Run meets the swamp (9 min walk).

## Nov 30 (late): streams rebuilt — re-sync all of `map/` (terrain changed)
From Joe's walk: the creeks read as flat painted strips with grass in them, and Beech Spring Run had beech trees in it.
- **Beech Spring Run** is now generated in `build_water.py`. It's carved, counts as water (so it's in the keep-clear and
  vegetation masks), and is in `streams.json` with the others. Nothing grows in it now.
- **All channels widened and deepened** for the 2 m grid: class widths 2.6 / 3.4 / 4.6 / 6.5 / 9 / 13 / 16 m for orders
  1–7, depths 0.9–3.2 m, with banks sloping out to ~2.3 half-widths.
- **Width varies along every stream** (0.65–1.5×: riffles and pools). New per-point `widths_m` in `streams.json`; please
  use it for the ribbon width.
- **Water sits below the banks:** Y = bed + 0.5–0.7 × depth, so about half a metre below the bank tops on small creeks
  instead of flush with the ground.
- **Look suggestions on your side:** a flowing-water material (scrolling normals, slight transparency showing the bed,
  bank foam or shallow fade at the edges) instead of the flat dark ribbon. Use `keep_clear.png` G (2 m) for grass, not
  only the 4 m undergrowth map, so no tufts stand in narrow water.

## Nov 30: Lookout plateau is now a jack pine savanna (Joe), and the river has 6 fords — re-sync json/png
- **Vegetation zone 10 = jack pine savanna** across the plateau top: ~58% of the plateau region. About a quarter of it is
  jack pine clumps; the rest is grass with lone pines and charred snags (burn scars). Hemlock / white pine / beech
  (zone 3) now holds only the hollows, north slopes, canyon heads and creek sides (~34%). The brow stays lichen rock with
  twisted pines.
- **Ground:** grass opening (slot 7) is the savanna base; needle duff (slot 0) under the clumps; sandy patches and lichen
  outcrops mixed in.
- **Trees:** clumps ~230/ha (jack pine, some white pine), open savanna ~6/ha, burn scars ~25/ha of snags. Total trees
  dropped to ~690k. Grass tufts went up (~10M). Until the free-standing jack pines are built, use the brow pines and the
  young/mid white pines for the clumps.
- **Fauna:** `pine_savanna` (zone 10) weights for elk, caribou, mastodon, deer, wolves, dire wolf, short-faced bear,
  turkey, cottontail, peccary and gray fox.
- **Fords:** the wider channels left trails crossing the river only twice, so shoal fords are now guaranteed every
  ~1.3 km along the Chattooga: 6 in all.

## Nov 30 evening (PM brief): more camps, placeholder names — re-sync json
- **Camps: 30** in `people/chattooga_camps.json`. **5 settled** (new: ~1.6 km NW of Chelsea near the quarry, ~1.2 km SE
  of Menlo, ~4.1 km E of Chelsea); **15 nomadic**, with new fishing and cane-and-cattail camps, and 2 each of the other
  roles (4 hunting); **10 hostile**, at least 1 km from settled camps and 1.2 km from the start. Counts are constants
  at the top of `build_people.py`; creature design and systems design will tune them in balancing.
- The start's nearest settled camp is now ~930 m away (11 min walk). `start/chattooga_start.json` is updated.
- **`names/chattooga_names.json`:** placeholder real names (streams, waterbodies, towns for now; GNIS ridges, gaps
  and coves once Joe adds the GNIS file). Use them for the readout or debug labels only; they're not for the final build.
- **Your older asks** (spread the bluff over 3–4 px; slope way up 3's corridor walls) were done on Nov 29–30 (f623c70,
  60e4dad): faces capped at ~70° over 7–8 m, ravine-style corridor sides. Tell me if anything still looks wrong on the
  current build.

## Nov 30: GNIS names loaded — `names/chattooga_names.json` (placeholders)
71 names on the map, 53 inside the playable bounds. They're placeholders only, for the readout and debug labels:
- 4 gaps: Neal Gap, Jenkins Gap, Mack White Gap, Double Hollow
- 3 valleys ("gulfs" under Lookout): Chelsea Gulf, Lawrence Gulf, Neal Gulf
- 7 springs: Blowing Spring, Hair Spring, Knox Spring and others
- 2 summits: Bald Mountain, Cedar Point
- a pillar: High Rock
- Hawk Ridge, plus anchors for Lookout Mountain and Taylor Ridge
- streams and modern towns
Modern lakes and reservoirs are left out (they're not in the terrain).

## Nov 30 (night, PM brief): real springs, gourd vines, standing saplings
- **Springs are now the 7 real GNIS springs** in the play area: Blowing, Gamble, Hair, Hemphill, Knox, Perennial and
  Marble. Plus **Beech Spring** at the start (gameplay). Each spring has a `name` and `source` in
  `fauna/chattooga_fauna.json`. The 12 inferred karst springs are gone, so there are 8 springs in all, down from 14.
  Trails (now 40), camps, licks, gourds and POIs were rebuilt around them.
- **Gourd vines:** `scatter/chattooga_gourds.json`, 49 vines on wet ground near creeks, springs and swamp edges, at least
  350 m apart, 2 charges each. One is guaranteed at Beech Spring (3190, 70, 2900). This is for systems design's tier-1
  gourd water carrier.
- **Standing saplings:** `scatter/chattooga_pickups.png` **B channel** × 0.1 = straight saplings per 100 m², densest
  at forest edges and gaps, with a supply near every settled camp (~740k in all). The start's 4 guaranteed saplings are
  unchanged.
- **Merging:** everything under `map/` on `map-data` is safe to pull. `map/pipeline/` is the generator (not needed in
  Godot) and `map/work/` is git-ignored. Nothing is marked "do not pull" right now; any future item that is will say so
  in this file.

## Nov 30 (late night, PM brief): streams, Lookout bluffs, lichen, terracing, first sage mark
- **Streams, smoother:** every creek centreline is now smoothed into natural curves, so there are no more straight runs
  with right-angle bends. Beech Spring Run follows a smoothed, gently meandering line (~1.2 km long) instead of the old
  stair-stepped one.
- **Streams, carved deep enough:**
  - Channels have a flat bed, and the banks reach full height (depth + 0.25 m) by the water's edge.
  - A new step, `carve_streams.py`, makes every bed run downhill without a break. Where a creek met a bump, it now cuts
    through it.
  - Water Y in `water/chattooga_streams.json` is capped just under the lower bank lip. 97% of stream points now sit
    below both banks: about 0.4–0.6 m of water in creeks and ~1.6 m in the river.
  - The water ribbon and shader are yours / environment tech art's.
- **Terraced banding:**
  - Most of it was in the source data. Parts of the USGS 10 m DEM were built from 20 ft contours, which left flat
    "treads" every ~6 m of height. These are now smoothed out on sloping ground (`build_heightmap.py`); flats and steep
    rock are left alone.
  - The rest were crease lines from the bluff cut. Those are softened, with the seal re-checked after the change.
- **Lookout bluffs:**
  - The bluff now follows the caprock edge (~22 m below each stretch's plateau top), spurs included. At your
    screenshot spot (z 2.66 km), the face is at x ≈ 2.6 km, at the front of the mountain. Before, it sat in a hollow
    behind a spur.
  - Still sealed: the only ways up are the 5 routes.
- **Route ids changed:** they're sorted north to south and now read 1 = Z 0.94 km, 2 = Z 1.89, 3 = Z 3.38 (new ramp;
  replaces the old Z 3.67 one), 4 = the hidden scramble (Z 3.68), 5 = Z 4.35. Positions are in
  `terrain/chattooga_escarpment.json`. Re-read the ids if you hard-coded any.
- **Where the bluff faces go:** `terrain/chattooga_bluff_faces.json`, for art's sandstone bluff-wall kit.
  - 71 runs, 7.2 km of face in all; faces are 6–70 m tall, median 32 m.
  - Each point gives `top_xyz` (the lip), `bottom_y` (the foot), `height_m` and `outward_dir_xz`.
  - Placement: walls face outward, running from the foot up to the lip. Use corner and end pieces where a run ends or
    turns. Cliff-top edge pieces go along the lip.
  - The ways up and the scramble are gaps in the runs; leave them open.
- **Lichen used sparingly:** slot 2, `lichen_sandstone`, now goes only on the bluff faces themselves, a ~12 m band at
  the brow, and scattered outcrops on the plateau. That's 2.2% of the map.
  - Steep slope that isn't face gets boulder ground (slot 3).
  - The rest of the escarpment slope is leaf litter (slot 6), with boulder patches.
  - Where `ridge_rock` (slot 10) has no art yet, it falls back to limestone rubble (slot 5).
- **First sage mark (systems design b4369c4):** `start/chattooga_start.json` → `sage_marks[0]`.
  - It's at the rock shelter due west of the spawn, 557 m away, up the slope under the bluff (shelter id 7, slab at
    2886, 153, 2922).
  - `mark_pos_xyz` (2884, 155.1, 2924) is the ochre handprint on the back wall, ~1.4 m up, facing `mark_faces_xz`.
  - Show it on the minimap when the first fire is lit.
  - Distance: the opening doc says 665 m. It's now 557 m, because the bluff foot moved to the real caprock edge. Same
    shelter direction, same walk up the boulder field.
- **Great Beech pinned** at (3415, 3000), so the start no longer shifts between rebuilds.
  - The spawn, Beech Spring (241 m) and the starter pickups are unchanged.
  - Chelsea settled camp: 640 m. Chert quarry: 728 m. Nearest way up (route 3): 701 m.
- **Merging:** nothing new is marked "do not pull".

## Nov 30 (night #3, PM brief): streams curve all the way; stream-bed gravel layer; ground slots 7–10 wired
- **Note:** your last map-data merge was dfe313c (18:48). Joe's Beech Spring Run playtest was on that build, so it had
  none of the stream fixes. Pull this one.
- **Curves everywhere:**
  - Every creek and the river now meanders on top of the corner smoothing. The sideways wander is scaled to channel
    size: about 3 m on 35 m bends for small creeks, up to 8 m on 200 m bends for the river.
  - The wander tapers to zero over the last 30 m of each reach, so confluences stay joined.
  - Not one 80 m stretch of any stream is near-straight any more.
- **Carved fully:** the flat bed and full-height banks from 1a296bd are kept, and so is the continuous downhill bed.
  97% of stream points hold their water below both bank lips.
- **Stream-bed layer:** `ground/chattooga_streambed_mask.png`, at the same size as the ground maps.
  - **R** = bed: the water ribbon of every perennial creek and the river.
  - **G** = banks: from the water's edge to the bank top, plus 4 m.
  - **B** = dry gully beds: empty for now, reserved.
  - The same bed and bank pixels are now **slot 9 (stream_bank_gravel)** in the ground control map. They're painted
    last, so the plateau and slope rules no longer paint over them.
  - Excluded: bluff faces (creek pour-offs stay rock) and swamps (stay mud).
- **Ground slots 7–10 now point at art's textures:** 7 `art/textures/ground_grass_opening.jpg`, 8
  `ground_bottomland_mud.jpg`, 9 `ground_stream_gravel.jpg` and 10 `ground_ridge_rock.jpg`. The fallbacks are gone.
- **Still current from 1a296bd:** the Lookout texture rules (lichen only on faces, the brow and outcrops) and the bluff
  placements in `terrain/chattooga_bluff_faces.json`. Route ids are unchanged since then. Nothing is marked "do not pull".

## map/concept/ — do not pull
Concept sketches only (Map v3 five-band idea, Nov 30). Not game data; skip this folder when merging.

## Dec 1: water depth for swimming (Map v2), plus the v3 layer contract
- **New: water rasters rebuilt from the final terrain,** so the surface, the depth and `chattooga_streams.json` always
  agree:
  - `water/chattooga_water_surface_meters.exr`: surface Y per cell; −10 = dry.
  - **`water/chattooga_water_depth_mm.png`:** uint16, depth in mm; 0 = dry.
  - `water/chattooga_water_depth.json`: wade < 0.5 m, chest 0.5–1.2 m, swim > 1.2 m.
- **Where you can swim:**
  - **Creeks:** wading depth, 0.3–0.6 m.
  - **The Chattooga River:** 1–2 m, up to ~3.4 m in pools. This is where to test swimming and the breath meter on v2.
- **Swamps changed:** they are now mud, with shallow pools in their low parts (up to 1 m, ~9 ha in all).
  - The pools are held in and never spill. Each swamp's `water_y` in `chattooga_swamps.json` is its pool level now, not the
    old flat plane, which floated up to a metre above parts of some swamps.
  - Draw the swamp water from the depth raster or from `water_y`.
- **Fixed:** stream water is never below its own bed (it was in a few points at the map edges).
- **Lookout textures and bluffs** (asked again): already in, since **1a296bd**. Lichen is on the bluff faces, a 12 m brow
  band and outcrops only (2.2% of the map). The wall-kit lines are in `terrain/chattooga_bluff_faces.json`. Both come in with
  c423ab6.
- **v3:** `map/v3/` is **do not pull**. `map/v3/V3_LAYERS_AND_PLACEMENTS.md` is the contract for v3's water, creature,
  material, tutorial, region and cache layers.

## Dec 1: Map v3 test patch v0 (DO NOT PULL, for review)
`map/v3/` holds the first v3 test patch (coast → Great Swamp → Beech Heart). It's real terrain, stitched, with one
drainage running to the sea. See `map/v3/README.md`. It isn't for the build yet. Map v2 is unchanged.

## Dec 1 (evening): streams re-carved (no V-trenches); a water height layer and a carve check
- **The channel profile:** one profile is now shared by every step (`pipeline/channel.py`):
  - a **flat bed** at least 1.6 m each side of the centre line, so at least 2 cells;
  - **banks at 1:2.2** (about 24°), never walls;
  - **water** 0.5–0.7 × the depth class over the flat bed, about **0.3 m under bank tops** where the land beside is low.
- **Typical channels:** creeks carry 0.2–0.45 m of water, 4–6 m wide, in a gentle trough about 1 m deep. The river
  carries ~1.9 m of water, ~20 m wide, with ~18° banks.
- **Pools and fords:**
  - Pools are wider and riffles narrower (the existing width variation, now used by the carve).
  - **Shoals (fords):** 7 on the river. The bed rises to ~0.35 m of water under the same water line, and the bed is 1.6×
    wider over ~30 m. They're the river's guaranteed fords in `fauna/chattooga_fauna.json`; there are 11 fords in all.
- **Water to draw:**
  - Every stream in `water/chattooga_streams.json` now has **`water_widths_m`**: the water surface width at each point.
    If you draw ribbons, use that width; the old class width was narrower than the water.
  - Even better, use **`water/chattooga_water_surface_meters.exr`**, the water height per cell (−10 = dry). It's rebuilt
    from the final carve and matches it exactly. Depth is in `water/chattooga_water_depth_mm.png`.
- **Carve check:** `water/chattooga_carve_check.json` has 80 sample cross-sections.
  - After importing `terrain/chattooga_height_carved_meters.exr`, sample your terrain at each `centre_xz` and at
    `bank_offset_m` either side. It should match `terrain_y_*` within ~5 cm, and `water_y` should sit below both banks.
  - If it doesn't match, the import is resampling or smoothing the carve. Please tell me what you see.
- **Lookout textures and bluffs:** done since 1a296bd. Both are summarized in `map/LOOKOUT_TEXTURES_AND_BLUFFS.md`.
