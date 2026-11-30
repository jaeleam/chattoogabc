# Handoff: Lookout ground textures, scatter, sandstone kit, plants, survivors (art chat, Nov 29)

From Joe's art chat, for the build chat (and map-data for the layer rules). Branch **`art/animal-library`**. Everything is in `art/`, through LFS. Only Joe merges.

This answers the map-data chat's request (`claude/lookout-ground-textures.md` in the project). Its six layers and placement rules are the spec, and the map-data chat will supply a weight map for each layer.

**Era (Joe):** about 12,500 years ago, with some 15,000-year-old elements mixed in. Hemlock, white pine and beech are on the plateau, and jack pine and spruce stay.

**Everything here is concept/spec art (2D sheets).** Nothing is a 3D model yet. Each item below says how it should become game-ready.

---

## 1. Ground textures (`art/textures/`): ready
Square top-down images at 2048 px, each covering about 3 m. They're meant to tile, but the image model doesn't guarantee seamless edges, so **run each through a make-tileable pass** (offset and heal the seams) before use. Generate normal and roughness maps from them (Material Maker, or Godot's import).

| File | Layer (map-data rule) |
|---|---|
| `ground_plateau_duff.png` | 1 Plateau duff: plateau top, default |
| `ground_sandy_opening.png` | 2 Sandy openings: flat open patches on the plateau |
| `ground_lichen_sandstone.png` | 3 Lichen sandstone: about a 40 m band on the brow, and anything steeper than about 35° |
| `ground_boulder_field.png` | 4 Boulder field: upper escarpment slope, under the boulders |
| `ground_seep_moss.png` | 6 Seep moss: where the water and swamp mask touches the plateau or slope |
| *(pending)* limestone rubble | 5 Limestone rubble: lower slope and foot. Not made yet; OpenArt credits ran out |

`art/kit-sandstone/sandstone_surface_swatches.png` holds six more sandstone surfaces (clean, lichen, iron-stained, water-streaked, bedded edge, mossy). Use them for **triplanar materials on cliff and rock meshes**, so terrain and rock read as the same stone.

## 2. Sandstone kit (`art/kit-sandstone/`): ready
| File | What | Make it with |
|---|---|---|
| `boulder_field_giant_large.png` | Giant (house-sized) and large (car-sized) blocks, 3–4 variants each | Tripo, one mesh per block |
| `boulder_field_medium_small.png` | Waist-high and knee-high boulders | Tripo |
| `rock_shelters_and_dressing.png` | Two tilted walk-under shelter slabs, plus a soot ceiling patch, a hearth ring and a chert flake scatter | Slabs: Tripo. Soot patch and flake scatter: **decals**. Hearth ring: Tripo or a few stones |
| `brow_caprock.png` | Prow slab, fused boulders, cracked pavement, pedestal rock | Tripo |
| `cliff_top_edges.png` | Straight lip, point and broken-notch edge pieces | Terrain sculpt, plus Tripo for the lip rocks |
| `bluff_walls.png`, `wall_corners_ends.png` | Ledge wall, tall jointed face, corners, wall end | **Sculpted terrain or one big mesh, with the swatch materials.** Tripo pieces won't join seamlessly as a modular kit. Use the sheets as shape reference |
| `pour_off_ledges.png` | Waterfall notch with an empty plunge-pool rim, and a dry pour-off | Rock only; the water is added in the engine |
| `rock_house_slot_passage.png`, `rock_city.png` | Rock house overhang, stepped slot passage, rock-city blocks, leaning-slab crawl-through | Tripo, or terrain plus Tripo blocks |
| `boulders_talus.png`, `small_scatter_rocks.png`, `conglomerate.png` | Talus blocks, cobbles, flagstones, chips, lichen stones, pebbly conglomerate | Build 4–5 in Tripo and reuse them scaled and rotated. Don't model every pebble |

**Boulder field placement (from map-data):** densest and giant right under the bluff, car- to waist-sized and packed mid-slope, smaller and scattered lower down. Map-data will supply a density and size map and suggested rock-shelter points. Put the shelter slabs and their dressing at those points: they're the **artifact and scavenging spots**. Drift leaves on the uphill side of each block.

## 3. Ground scatter (`art/scatter/`): ready
`forest_floor_scatter.png`: fallen branches, a mossy log, silver deadwood, charred sticks, cones (jack pine, white pine, hemlock, spruce), beech husks, browning bracken and wood fern.
- **Logs and branches:** Tripo meshes.
- **Cones, husks, charred sticks:** small meshes, or decals scattered in the duff.
- **Ferns:** alpha cards.

| Layer | Scatter |
|---|---|
| 1 Duff | branches, cones, beech husks, mossy stones (small scatter rocks), ferns, the odd mossy log |
| 2 Sandy openings | bunchgrass, flat slabs, charred sticks |
| 3 Brow | caprock pieces, grass tufts, brow jack pines, silver deadwood |
| 4 Boulder field | the boulder classes, logs jammed between blocks, ferns in the gaps |
| 6 Seep | sedge tussocks, mossy stones *(arrowhead, wet mossy stones and white cedar are pending)* |

## 4. Plants (`art/plants/`): ready
- **Brow pines** (`jack_pine_brow_set_a.png`, `jack_pine_brow_set_b.png`): six small twisted pines rooted on caprock. Their bare, readable shapes suit Tripo.
- **Parkland jack pines** (`jack_pine_parkland_sizes.png`: 4, 9 and 15 m) and `jack_pine_mature_sheet.png`, `spruce_mature_sheet.png`: Tripo makes blobby foliage, so a **card-based tree or billboard** will look better. Try one in Tripo first.
- **Snags** (`jack_pine_snags.png`): Tripo.
- **Grass and sedge** (`bunchgrass_clumps_sheet.png`, `sedge_tussock_sheet.png`): **alpha cards**, not Tripo.

## 5. Animals and player character
- **Approved sheets:** `art/animals/` (see `docs/animal-library.md`).
- **New, awaiting Joe's review:** peccary, beautiful armadillo, giant beaver, passenger pigeon, gray fox, cottontail.
- **Survivor:** `art/characters/survivor/`, a male base in three builds (small, average, large) plus a lineup at one scale. A-pose, ready for Tripo and a humanoid rig. Female builds come later.

## 6. First 3D models (`art/models/`): ready to test, added later the same day
Built from the sheets through the Tripo API (v3.1, PBR textures), then checked on screen against their sheets. Previews are in `art/models/previews/`.

| File | Tris | Rig |
|---|---|---|
| `characters/survivor_male_{small,average,large}_rigged.glb` | ~29k | Biped, **Mixamo bone names** (23 bones, no fingers), so Mixamo animations retarget directly |
| `animals/short_faced_bear_rigged.glb`, `dire_wolf_rigged.glb`, `jeffersons_ground_sloth_rigged.glb` | ~24k | Tripo quadruped rig (25–33 bones) |
| `animals/wild_turkey_gobbler_rigged.glb` | ~24k | Tripo avian rig (47 bones). Tripo's check called the turkey unriggable, but the avian rig went through: test it |
| `rocks/sandstone_boulder_{giant,large,medium,small}.glb`, `sandstone_shelter_slab.glb` | ~12k | none |

- **Facing:** every model faces **+X**, not glTF's +Z front. Rotate the root **-90° about Y** on import (or in the scene) so they face +Z.
- **Scale:** Tripo normalizes to about 1 m on the longest side. Scale to true size in the scene: survivors 1.68 / 1.78 / 1.88 m tall, short-faced bear about 1.6 m at the shoulder, dire wolf about 0.8 m, ground sloth about 1.1 m at the hips, turkey about 1 m tall. Boulders: giant 10 m, large 3 m, medium 1 m, small 0.5 m; shelter slab about 11 m long.
- **Rig check:** a bent-limb pose render deforms cleanly (`previews/rig_pose_test.png`). No animations are baked in.
- **Survivors rebuilt (evening, Nov 29):** the first build had front and back crossed (chest on the back, face on the back of the head) because the side views were mislabelled. All three were rebuilt and re-rigged, then checked from the front and back. If you pulled the models before commit "Fix survivors", re-pull.
- **Known flaws:** a few small moss lumps on top of the giant boulder (delete or keep as moss). The backs of single-image rocks are Tripo's guesses.
- **Rock reuse:** these five set the look. Scale, rotate and sink them into each other to fill the boulder field before asking for more variants.

## 7. Sheets added after the first push
- `art/textures/ground_limestone_rubble.png`: layer 5 (1360 px; the others are 2048).
- `art/kit-limestone/limestone_ledges_chert.png`: limestone ledge and blocks, chip pile, and the **chert nodules** (collectible).
- `art/plants/seep_brow_plants.png`: Atlantic white cedar, scrub oak, arrowhead, wet mossy stones.
- `art/animals/jaguar_sheet.png`: Ice Age jaguar.

All four are awaiting Joe's review.

## 8. 3D batch 2 (`art/models/`, evening Nov 29)
All checked front, side and back against their sheets, and every rig pose-tested (`previews/animals_batch2_*.png`, `previews/pines_log_chert_views.png`).

| File | Notes |
|---|---|
| `animals/{jaguar,flat_headed_peccary,beautiful_armadillo,giant_beaver,gray_fox,cottontail}_rigged.glb` | Tripo quadruped rig, ~20k tris |
| `animals/passenger_pigeon_rigged.glb` | Tripo avian rig |
| `plants/jack_pine_brow_{corkscrew,dwarf,s_curve,creeping,split_trunk,half_dead}.glb` | Brow pines, each on its own sandstone root slab, ~20k tris. Built from two views 90° apart, so they hold up from every angle |
| `plants/jack_pine_snag_{standing,broken_top}.glb` | Dead silver snags |
| `scatter/mossy_log.glb` | ~8k tris |
| `scatter/chert_nodule.glb` | **Flaw:** it lost the blue-grey colour and reads as plain pale stone. Fine as a shape. Retint the albedo in Godot, or ask the art chat for a rebuild |

- **Facing and scale:** same as section 6 (faces +X, normalized to about 1 m).
- **True sizes:**
  - jaguar about 0.8 m at the shoulder
  - peccary about 0.75 m
  - beautiful armadillo about 1.2 m long
  - giant beaver about 2 m long
  - gray fox about 0.4 m at the shoulder
  - cottontail about 0.4 m long
  - pigeon about 0.4 m long
  - brow pines 1–4 m tall (see the plant sheets)
  - snags 12 m and 7 m
  - log about 4 m

## 8b. Deer, elk and mastodons (night, Nov 29)
`animals/{whitetail_doe,whitetail_buck,elk_cow,elk_bull,mastodon_bull,mastodon_cow}_rigged.glb`: built from the original approved sheets, checked front, side and back, and given the Tripo quadruped rig with a pose test (`previews/deer_elk_mastodon_*.png`).
- Facing is +X, normalized to about 1 m.
- **True shoulder heights:** doe 0.9 m, buck 1.0 m, cow elk 1.4 m, bull elk 1.5 m, bull mastodon 2.8 m, cow mastodon 2.3 m.

Every approved animal is now built and rigged.

## 8c. Beech (night, Nov 29): Joe's tree priority #1
Joe's order for the map trees: **1. beech** (three sizes plus a snag; about half the map, and the copper leaves are the signature look), **2. white pine and hemlock** (the plateau), **3. oak and hophornbeam**.

`plants/beech_{young,mid,mature,snag}.glb`, about 24k tris each, from `art/plants/beech_sizes_sheet.png`. Preview: `previews/beech_views.png`.
- Trunks and branches are strong: smooth silver bark, root flare, long horizontal limbs.
- **The leaves came out as sparse copper clumps,** not full crowns. **Joe's call: keep them, and add the crowns later with leaf cards.** That means cutout copper beech-leaf clusters scattered through the branches in the engine. The art chat will make the leaf-card texture when it's wanted.
- The young, mid and mature trees each sit on a small leaf-litter disc. Delete it, or blend it into the ground.
- **True heights:** young 4 m, mid 12 m, mature 22 m, snag 15 m. Facing doesn't matter for trees.

## 8d. White pine and hemlock (night, Nov 29): tree priority #2, the plateau
`plants/white_pine_{young,mid,mature}.glb` and `plants/hemlock_{young,mid,mature}.glb`, about 25k tris each, from `art/plants/white_pine_sizes_sheet.png` and `hemlock_sizes_sheet.png`. Preview: `previews/white_pine_hemlock_views.png`.
- **The needles hold up well,** unlike the beech leaves:
  - **White pine:** tiered horizontal branch layers, with the mature tree's tall bare trunk and windswept crown.
  - **Hemlock:** dense drooping layers and the nodding top.
- Each tree sits on a small square or round ground plate. Delete it, or sink it into the terrain.
- The white pine needles read slightly pale and frosted. Tint them in the material if they look too light in game.
- **True heights:** white pine 5, 15 and 28 m; hemlock 4, 14 and 25 m. For snags, reuse the beech, jack pine and spruce snags.

## 8e. Oak and hophornbeam (night, Nov 29): tree priority #3
`plants/oak_{mid,mature}.glb` (12 m and 22 m) and `plants/hophornbeam_{young,mature}.glb` (5 m and 10 m), from `art/plants/oak_hophornbeam_sheet.png`. Preview: `previews/oak_hophornbeam_views.png`.
- **Oak:** thick dark trunk with heavy crooked limbs and sparse brown leaves. Fill the crown with leaf cards later, as for the beech.
- **Hophornbeam:** fine twiggy branches, mostly bare, with pale leaves. The young one has a few loose leaf bits floating off the branches; delete them.
- **Joe's tree order is now done:** beech, white pine, hemlock, oak and hophornbeam.

## 8f. First-person hands (night, Nov 29)
`viewmodel/fp_hand_right.glb` and `viewmodel/fp_hand_left.glb`: the survivor's hand and forearm (cut below the elbow) for the first-person view. The left is a mirror of the right.
- **True size:** 19 cm from wrist to fingertip, plus about 17 cm of forearm. Scale up for the viewmodel if this game follows the usual first-person rule.
- **Space:** the wrist is at the origin, fingers point up (+Y in Godot), and the palm faces +X.
- **Skeleton (17 bones):** `forearm`, `hand`, and three bones each for `thumb`, `index`, `middle`, `ring` and `pinky` (`_01` to `_03`). Weighting is Blender's automatic weighting, evened out across Tripo's UV-seam duplicates so the seams don't crack.
- **Three poses come as animations:**
  - `open`
  - `grip_haft`: a fist around a handle, for the spear, hafted hammerstone, torch and digging stick
  - `grip_stone`: a cupped palm grip, for the hammerstone
  - Tools attach to the `hand` bone. Tune the curl angles in Godot if a grip doesn't close on a particular handle.
- Preview: `previews/fp_hands_poses.png` (top row right hand, bottom row left: open, haft grip, stone grip, each from two angles).
- **Known look issue:** the skin texture is a little flatter and more yellow than the body's. Tint it in the material to match.
- **Fixed (Nov 30): a pit in the palm when the hand closed.** The thumb's root bone was pulling palm vertices in. Its weights now fade out toward the palm centre, and the grips tuck the thumb less hard. Re-pull both hand files. Preview: `previews/fp_hands_closed_fixed.png`.
- `tools/art/rig_hand.py` re-rigs any new hand build (it finds the fingers from the palm outline).

## 8g. Map-data requests: beech litter, tumbled boulders, chert (night, Nov 29)
Answers `claude/map-data-notes-for-art.md` items 1 and 3, plus the chert note.
- **`art/textures/ground_beech_litter.png`:** pure copper beech-leaf litter with husks and twigs, no stones (1360 px). This is ground slot 6, so it replaces the limestone-rubble stand-in. Run it through a make-tileable pass like the others.
- **Tumbled boulder-field blocks** (`rocks/sandstone_boulder_*.glb`), blocky and taller than the first set:

  | Class | New models | True size |
  |---|---|---|
  | Giant | `giant_upright` (standing on end, taller than wide), `giant_wedge` | 9–10 m |
  | Large | `large_tumbled` (cube on its corner), `large_split` (deep vertical crack) | 3–3.5 m |
  | Medium | `medium_cube`, `medium_pillar` (taller than wide) | 1–1.2 m |
  | Small | `small_wedge`, `small_block` | 0.5 m |

  The first four boulders (flat slabs) stay for brow caprock and pavements. Previews: `previews/tumbled_boulders_chert_*.png`.
  - **Known flaw:** on a few blocks Tripo guessed the hidden back as a neat brick-like pattern (most visible on `giant_upright` and `medium_pillar`). Turn those faces into the slope or into other blocks.
- **Chert rebuilt:**
  - `scatter/chert_nodule.glb`: whole nodule, now blue-grey under the chalky crust. Still a little pale, so tint it bluer in the material if needed.
  - `scatter/chert_nodule_broken.glb` (new): split open, showing the glassy blue-grey inside. Use it for the collectible pickup or the knapped state.

## 8h. Grass and sedge alpha cards (night, Nov 29)
`art/cards/`: transparent PNGs with soft edges, the grey background un-mixed from the blade edges so there's no halo, and the base at the bottom edge. These answer map-data item 4 (the openings and the Summerville Bottoms).
- `grass_low_tuft` (about 30 cm), `grass_arching` (about 60 cm), `grass_tall_seedheads` (about 90 cm)
- `sedge_tussock_a` and `sedge_tussock_b` (about 50 cm; the two sides of one tussock)
- **Use:** two or three crossed quads per clump, alpha-scissor or alpha-to-coverage, with wind sway in the shader.
- The grass cards keep a faint grey line along their bottom edge. It's hidden once sunk into the ground.
- Preview: `previews/grass_sedge_cards.png`.

## 8i. Tier 2 sheets and the next animals (late night, Nov 29): concept art only, not built in 3D yet
The full Tier 2 plan is in `claude/seven-sages-player-gear.md`. **Lore (Joe):** the Sage comes from an advanced civilization, so gear ahead of its time (the bow, pottery) is on purpose.
- **Clothing (Joe's pick):** the "mantle and wraps" style with the wolf-fur hat, `art/gear/tier2_outfit_on_average.png`. Garment-only sheets for fitting (same flow as Tier 1): wolf hat, mantle over vest, kilt with calf wraps, and bracer with foot-wrap. **Balance (Joe):** better protection and warmth than Tier 1, but not a big step up. The other styles and the rejected parka are in `art/gear/explorations/`.
- **Chert tools:** scraper, butchering knife, spear points and hafted spear, needle kit. Axe, digger and knapping kit.
- **Gear:** drink pouch, fishing pole, hide backpack, snare.
- **Camp:** fur tents in three sizes, fur sleeping bag, tanning station, large campfire and spit, clay pit with pottery and a drying rack.
- **Ranged weapons, done as separate sheets:** `tier2_atlatl_darts.png` (atlatl with antler hook, finger loops and bannerstone, plus two darts), `tier2_quiver.png`, and `tier2_bow_arrows_nanobanana.png`. GPT Image refuses any bow (four tries), so the bow was drawn with **Nano Banana Pro** in the same style; the Seedream 5 Pro try is in `explorations/`. **For future weapon sheets, use Nano Banana Pro.**
- **Animals for the next Tripo top-up** (map-data spawns): caribou, Vero tapir, gray wolf, black bear. Standard layout. **Black bear built in Tripo Studio** (Joe's account, Nov 29) and checked from the front and side, but it **still needs rigging and exporting**. The caribou, tapir and gray wolf views are cut and ready for Studio multi-view.
- **Atlantic white cedar redrawn** (`art/plants/atlantic_white_cedar_sheet.png`): narrow spire with scaly foliage, per the map-data note.

| File | OpenArt resource |
|---|---|
| `art/plants/atlantic_white_cedar_sheet.png` | 9VYhJoikdPES4v1VBiiZ |
| `art/animals/caribou_sheet.png` | hepwBJunWYGBSe8g4NDq |
| `art/animals/vero_tapir_sheet.png` | YblHTkMQqts89o7sW4VS |
| `art/animals/gray_wolf_sheet.png` | B8rRU2PxAe8PL56W15PI |
| `art/animals/black_bear_sheet.png` | KJz4AbyBTGNhNzLgvmqs |
| `art/gear/tier2_chert_tools.png` | 39y0FyDTHPYzTBMmRYsI |
| `art/gear/tier2_axe_digger_knapping.png` | roWerm0VpZOMOD6RX5fv |
| `art/gear/tier2_pouch_fishing_pack_snare.png` | XoPPd0PlVsoPkwYPBZ0v |
| `art/gear/tier2_fur_tents.png` | TxQDNgsnfuwwGPnMd901 |
| `art/gear/tier2_fur_sleeping_bag.png` | cnYCYYNIbJSU26ki6OYQ |
| `art/gear/tier2_tanning_station.png` | pcnWf0CjRF3PSBREF0Rs |
| `art/gear/tier2_large_campfire_spit.png` | EcgDx0Tnu6YVXmvQwPQV |
| `art/gear/tier2_clay_pottery_drying_rack.png` | QGYSKAnj46y5osVAeLQv |
| `art/gear/tier2_outfit_on_average.png` | wFY9BRS1HyOrBEa1GIjd |
| `art/gear/tier2_wolf_hat_garment.png` | TEe44MLVhIUeF9PuBDfY |
| `art/gear/tier2_mantle_vest_garment.png` | I4c5YpYj2sjJFTQnBgYP |
| `art/gear/tier2_kilt_legwraps_garment.png` | vs4fwq8zaVqvI7eYMZqn |
| `art/gear/tier2_bracer_footwrap_garment.png` | uKRUDriuoYEeuPLy6VGj |
| `art/gear/explorations/tier2_style_a_rugged_hunter.png` | RVFaAPhtVCEJZeaAgoRJ |
| `art/gear/explorations/tier2_style_b_mantle_wraps.png` | A7sRA6r3pyGmeE15gXtp |
| `art/gear/explorations/tier2_style_c_sage_quillwork.png` | xzjaZ2RTFd9QUuiHbRU0 |
| `art/gear/explorations/tier2_style_d_dark_predator.png` | C72Kvb3Q8bzcaS6gBR2c |
| `art/gear/explorations/tier2_rejected_buckskin_parka.png` | wYhmBl2KTpTCAAJqgX8Z |

## 8j. Animal hide rugs: decorations (late night, Nov 29)
`art/rugs/`: top-down flat hide rugs for every furred animal. **Joe: no heads**; the head-on versions are kept in `art/rugs/explorations/`.
- Bears and jaguar (`rugs_flat_bears_jaguar.png`), wolves (`rugs_flat_wolves.png`), deer, elk, caribou and mastodon, and sloth, tapir, peccary, beaver, fox and cottontail.
- **No Tripo needed:** cut each into an alpha texture (`tools/art/make_cards.py` works) on a thin plane with a slight drape.
- **True lengths:** short-faced bear 3.5 m, black bear 2 m, jaguar 2.4 m, dire wolf 2.3 m, gray wolf 2 m, deer 1.6 m, elk 2.3 m, caribou 2 m, mastodon 3 m, sloth 2.8 m, tapir 2 m, peccary 1.1 m, beaver 1.6 m, fox 1 m, cottontail 0.4 m.
- Skipped: turkey and pigeon (no pelt), armadillo (shell).

## 9. Tier 1 player gear: clothing done for the average build (night, Nov 29)
The gear plan (Joe) is in `claude/seven-sages-player-gear.md` in the project: Tier 1 is plants and wood only, and Tier 2 is flint and chert tools. Sheets are in `art/gear/`.

**Clothing, mix and match** (`art/models/clothing/`):
- `tier1_kilt_average.glb`, `tier1_cape_average.glb`, `tier1_sandals_average.glb` are each **one garment, skinned to the same Mixamo skeleton as `characters/survivor_male_average_rigged.glb`**. Each file holds the armature plus the garment.
- **In Godot:** instance the average body, then reparent each garment's MeshInstance3D under the body's Skeleton3D, or point its `skeleton` path at it. Any combination works. The body's hide shorts are part of the body mesh and act as the base layer.
- Checked on the body from four sides and in a bent-limb pose: they follow the body without tearing (`previews/tier1_clothing_*.png`).
- **Other builds:** `clothing/unfitted/` holds the raw garment meshes. `tools/art/fit_garment.py` refits them to any rigged body (small, large, and later the female bodies). It places the garment by the body's bones, pushes it 4 mm off the skin, and copies the body's weights. Fitting costs no credits.
- Facing is +X, the same as the bodies.

**Tools, camp and fire pit, built** (`art/models/gear/tier1_*.glb`, preview `previews/tier1_gear_3q.png`). Joe will check them in game.
- **Tools:**
  - `hammerstone`, `digging_stick`, `hafted_hammerstone` (cobble lashed to a handle with reed), `torch` (bark and reed head, unlit; add the flame in the engine)
  - `wooden_spear`: modeled directly as a tapered pole with a charred point, because Tripo flattened it into a plank. It is the only gear model at **true size (2 m)**
  - Attach tools to the hand bone (`mixamorig:RightHand`). Scale them by eye, per the house rule for first-person weapons if this game follows it
- **Camp:** `tent` (reed mats and thatch on a sapling frame; doorway at the front, closed back), `bedroll_open` (flat mat with a turned-down flap: **the placed camp bed**), `bedroll_rolled`, `gourd_carrier`
- **Inventory:** `bedroll_folded` (Joe: the inventory item, shown folded). A carry strap for wearing it on the back comes later
- **Fire pit:** `fire_pit` (stone ring, charred sticks, ash, scorched dirt). Add the fire and smoke in the engine
- **True sizes** (everything but the spear is normalized to about 1 m on its longest side):
  - hammerstone about 12 cm
  - digging stick 1.2 m
  - hafted hammerstone 50 cm
  - torch 70 cm
  - tent about 2.2 m long and 1.2 m tall
  - bedroll about 2 m open, about 1 m folded, 70 cm rolled
  - gourd 30 cm
  - fire pit about 1 m across

---

## What's next
- **Build chat:** drop the section 6 models into a test scene, fix their facing and scale, and try a Mixamo walk on a survivor and the rigs on the animals. Report anything that breaks.
- **Art chat:** Tier 1 starting-gear sheets are in progress (plant-fibre clothes, hammerstone, wooden spear, digging stick, hafted hammerstone, torch, fibre tent, sleeping bag, gourd water carrier). Tier 2 is flint and chert tools. Free-standing parkland jack pines (4, 9 and 15 m), the mature jack pine and the spruce are cut and ready to build, and a spruce sizes sheet is drawn. They're parked for now, since Joe's tree order is done. The older animal sheets (deer, elk, mastodons) still need their side views checked before 3D.
- NEEDS JOE: review the limestone and seep sheets (the six animals and the jaguar were approved by building them).
- NEEDS JOE: merge `art/animal-library` when he's happy with it.

## OpenArt resource IDs (Personal Project, folder Ice Age)
| File | Resource |
|---|---|
| `art/animals/flat_headed_peccary_sheet.png` | XWxqf9Ns8AJQ68myTeLT |
| `art/animals/beautiful_armadillo_sheet.png` | 3Q8nTioYP38E1bv8H8b6 |
| `art/animals/giant_beaver_sheet.png` | ppompbjqCHLAhdWiSjMH |
| `art/animals/passenger_pigeon_sheet.png` | mDZ4UZnqs7ITcUjQMHMq |
| `art/animals/gray_fox_sheet.png` | hk3iyF8hXZQ6Dhq04RhR |
| `art/animals/cottontail_sheet.png` | rTEccOySG0hX9leqhwvT |
| `art/plants/jack_pine_mature_sheet.png` | W1KqyTpyu1pjLUZYV9cl |
| `art/plants/spruce_mature_sheet.png` | 7tyeZjEHazdu6xWsjKVX |
| `art/plants/bunchgrass_clumps_sheet.png` | AYk8rquzT91ZXLz2Nsu2 |
| `art/plants/sedge_tussock_sheet.png` | O7FuXFlIzSEULekSZIjw |
| `art/plants/jack_pine_brow_set_a.png` | U5XwTt3VaJtfpekH6HYn |
| `art/plants/jack_pine_brow_set_b.png` | UX5fZwsLXIivYyJ0HC9G |
| `art/plants/jack_pine_parkland_sizes.png` | UV5yFuKcIMBsDxfeAq5F |
| `art/plants/jack_pine_snags.png` | 1sRvc5SvGQbyJgpB61KD |
| `art/kit-sandstone/sandstone_surface_swatches.png` | EmB03r6Onb48SGR8jEjQ |
| `art/kit-sandstone/bluff_walls.png` | igSYiwz23EpEzkIrH9gk |
| `art/kit-sandstone/brow_caprock.png` | RoxVurOuK6k2K5MXU4y0 |
| `art/kit-sandstone/rock_house_slot_passage.png` | IvHC230U0acOdtLSIiTm |
| `art/kit-sandstone/boulders_talus.png` | 0dpeSNF8AYGI6r4ojHQo |
| `art/kit-sandstone/wall_corners_ends.png` | Palmp8QL5c5pYn5sQXO2 |
| `art/kit-sandstone/cliff_top_edges.png` | V9ePuhpt6vbXrLDtSBL6 |
| `art/kit-sandstone/pour_off_ledges.png` | w9OiUoE6vjvRTWhQ0HnZ |
| `art/kit-sandstone/rock_city.png` | WNAPgO0jZMepCxlcFayz |
| `art/kit-sandstone/conglomerate.png` | AdG0oJYD1myKCZ0IYMS2 |
| `art/kit-sandstone/small_scatter_rocks.png` | s7LElmhKtxr2qtJ22Gu2 |
| `art/kit-sandstone/boulder_field_giant_large.png` | AtOOqnmXS30moBFqNPoP |
| `art/kit-sandstone/boulder_field_medium_small.png` | uuLFhMmD6YTMFCRjgo3x |
| `art/kit-sandstone/rock_shelters_and_dressing.png` | FP7G00ks0BD8ja9Hav8o |
| `art/textures/ground_plateau_duff.png` | vBfKOP6wTQPqHW3LtxKT |
| `art/textures/ground_lichen_sandstone.png` | t6H1A1lthM9uB69PuVL8 |
| `art/textures/ground_boulder_field.png` | vgHjOoTLqZbJYVcZzUQj |
| `art/textures/ground_sandy_opening.png` | nF8Crs1D3pCX7zAa6ITs |
| `art/textures/ground_seep_moss.png` | 7qnx7t8raqrtRkFv1fvc |
| `art/scatter/forest_floor_scatter.png` | vr8iqm22cHJN1pptdPgF |

— Joe's Claude (art)


## 10. In-game look: Joe's screenshots (late night, Nov 29)
Joe sent in-game screenshots: beech wood, the grass openings and the first-person tools. The art chat's read, and what to change on the build side:
1. **Beech crowns are chunky flat polygons.** That's how Tripo builds foliage. **Planned fix:** leaf cards (cutout copper-leaf clusters) through the branches. The art chat will make leaf-card atlases. Until then, consider hiding the leaf meshes, or keeping trees farther from the camera.
2. **Trunks look faceted and smeared up close.** Each tree's ~24k triangles and one 4K texture are spread over every branch, so the trunk gets few of either.
   - Check Godot's auto-LOD on trees (raise `lod_bias`, or turn off generated LODs on the import for hero trees). The big flat facets at the base suggest a lower LOD showing.
   - Add a **tiling bark detail material** (triplanar or detail texture) on trunks. The art chat will make tileable bark textures.
3. **The leaf-litter discs under the beeches show as raised brown slabs.** Delete them, or sink them below the terrain.
4. **Grass cards:**
   - A hard grey line along the bottom edge. Sink each card a few cm into the ground, or crop the bottom 2% of the texture.
   - Visible small mounds and cones under some clumps. Check the clump mesh or placement.
   - Where the crossed quads intersect, a vertical stripe shows. Rotate the quads 60° apart, use three quads, or turn on alpha-to-coverage.
5. **First-person tools fill the screen** (hafted hammerstone, digging stick, spear). Pull the viewmodel back and down and shrink it, aiming for about 25–30% over true size, not more.
6. **The spear texture is smeared.** That's the art chat's fault: the hand-made spear stretched a 59-pixel strip of the sheet around the shaft. The art chat will re-texture it with a tileable wood texture.
7. **The hammerstone is a smooth sandy blob,** a known Tripo flaw. It can be rebuilt.
8. **The hand skin is flat and yellow.** Tint the material toward the body's olive-tan and add some roughness variation.
