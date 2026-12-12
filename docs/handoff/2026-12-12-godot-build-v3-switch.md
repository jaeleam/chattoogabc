# What changed: Godot build, Dec 12: the game switches to Map v3 (the coast)

Joe approved switching from Map v2 to the Map v3 test patch for the fantasy-RPG beach act (Option A, the drop-in;
spec: `option-a-dropin-spec.md` in the project files, part 1). Part 2 (the Beech Heart kingdoms) waits for the
separate map study.

## Map data: test patch v1.1, the settlements (`map/v3/poi/v3_settlements.json`)
Built by `map/v3/pipeline/build_patch_settlements.py`. Terrain and the other v1 files are unchanged. See
`map/v3/README.md` for the table of places, their moves from the spec spots, the danger levels and what's retired.
- 7 flattened pads: the fishing village (start's home), the seers' hut at the blue spring, the river-mouth town,
  two hostile villages (one with a sinkhole back door, one beside a pine island), the raiders' island camp by the
  middle causeway (the captives) and the causeway watch post (the old trade camp).
- The wreck on the beach west of the village, and the new start 16 m up the beach from it (replaces the waking spring).
- The raid route down the middle causeway to the village, with a spur to the camp. Danger on every region and pad.

## Build
- **Main scene:** `scenes/main_v3.tscn`. F2 switches to Map v2 and back.
- **The frame:** v3's own (8 × 10 km, NW-corner origin), so every v3 JSON position drops straight in. The patch is
  Z 2600–10000; the rows north of it repeat the patch's first row and sit behind the playable edge (20 m inside the
  patch).
- **Import** (`tools/rebuild_v3.sh`): `build_v3_inputs.py` lays map/v3 out like Map v2's map-data folder
  (`godot/data/v3/`, not committed) and writes the game's own v3 files; then the existing tools run unchanged
  (derived maps, scatter, minimap, `build_map.gd`, `build_scatter.gd`).
  - Terrain: 20 Terrain3D regions, heights −3.2 to 347 m, the settlement pads flattened with a 14 m blend (never into
    water).
  - Ground: v3's 17 slots. The six new coast slots use their fallback textures, tinted (beach, scrub sand, wet prairie,
    swamp muck, dune grass, sea floor) until art paints them.
  - Scatter: 145k trees (25% of map data's density, as on v2), 39k logs and driftwood, 32k loose stones. Species
    15–19 (sand pine, slash pine, scrub oak, cabbage palm, bay) stand in on the nearest built tree. No boulders on the
    coast. Nothing grows on the pads or the wreck.
  - Grass and sedge from the undergrowth map; palmetto and cane (its B channel) and shells (pickups A) wait for art.
- **Sea:** a water plane at Y 0 over the sea's outline and out to the horizon, with a slow swell and foam bands that
  run up the beach every ~7 s (`shaders/sea_water.gdshader`). The depth comes from a baked map, so it looks the same
  in Forward+ and Compatibility. Swimming works off the beach (3.2 m deep 300 m out).
- **Water for swimming and drinking:** map data's water surface at 4 m (`terrain/v3/water_surface_4m.i16`). The 69
  standing pools (springs, swamp water) are drawn flat from their traced outlines; the river and creeks as ribbons.
  Sea water isn't drinkable.
- **Regions** (`terrain/v3/layers/regions.json`): sea, coast, swamp, Beech Heart, South Lookout, each with its act,
  danger, cold and start point. The threshold banner names them as you cross.
- **Region difficulty lock:** the danger at a spot is the region's, or a settlement's within 60 m of its pad if that's
  higher. Animals spawned there get more health and hit harder (danger 2: ×1.25 health, ×1.2 damage; 3: ×1.5, ×1.4;
  4: ×1.8, ×1.7; 5: ×2.2, ×2.0, in `animals.gd`). There's no loot system yet, so loot doesn't scale.
- **Settlements** (`scripts/settlements.gd`): grey boxes, all solid. Huts with pitched roofs and doors, the town's
  market square and fence, palisades with a gate toward the shore or causeway around the hostile villages and the
  camp, the camp's tents and the captives' pen (three stand-in captives), the watch post's tower, plank jetties you
  can walk out on, and the wreck (heeled hull, fallen mast, planks, crates). M shows each place's name and danger, and
  the raid route in red.
- **Start:** a new game begins at the wreck, facing it and the sea. The first goals are the fishing village and the
  seers' hut. Starter sticks (driftwood) lie along the beach; no predators within 400 m for 20 minutes.
- **Saves:** each map has its own save (v3: `user://save_v3.json`), so a Map v2 position never lands you in the sea.
- **Survey points (F1):** the wreck, then each place.
- **Animals:** v3's new vegetation zones borrow an old zone's weights until creature design re-keys them (coast scrub
  as parkland, wet prairie as grass openings, pine islands as pine savanna, swamp forest and canebrake as bottomland,
  sedge marsh as marsh; none on the beach).

## Checked
- `tools/v3_check.tscn` (headless): every pad flat at its level (worst 5 mm), region and danger right at the wreck,
  village, camp, prairie village and open swamp, the sea at Y 0 and 3.2 m deep off the wreck, the blue spring is water,
  the village is dry, the start is on dry sand. 0 failed.
- v3 and v2 both load with no script errors. Screenshots were rendered in software (Compatibility renderer); nothing
  has been played live yet.

## Not done yet
- **Base 002** (the base rebuild at the switch) isn't exported in this change.
- **Buildings, boats, the wreck and the captives** are grey boxes until art's building kit and NPCs exist.
- **Raiders and villagers** aren't in the game; the raid is a route on the map, not an event yet.
- **The north edge:** the patch ends at Z 2600 (South Lookout) and there's no backdrop past the edges yet.
- **Cold:** the v3 region cold values are placeholders (coast 0, swamp 5, heart 10, Lookout 20) until systems design
  sets them. Cold itself is still off.
