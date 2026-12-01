# What changed: Godot build chat, Nov 30 evening (answers both production-manager briefs)

Branch **`godot`**. Merged into it at the start of the session: `map-data` (to `ee85b84`), `art/animal-library` (to `92373cf`), `creature-design` (`a7cf50a`), `systems-design` (`11f6e42`). No conflicts; nothing was marked "do not pull".
Engine and how to run: `godot/README.md` (controls and every system are listed there). Joe gets the zip in chat.

## 1. Map data
- Built from map-data's carved streams, fords and plateau savanna (`dfe313c`), plus the 30 camps and GNIS names (`3700927`, `ab1d214`).
  - The camps feed the predator rule (no predators within 300 m of a camp).
  - The GNIS names aren't wired into the readout yet.
- **Streams:**
  - Ribbon width now follows the per-point `widths_m`.
  - New flowing-water shader: ripples scroll downstream, the middle is see-through to the bed, and it fades pale toward the banks.
  - Grass stays out of water, trail treads and ways up, using keep-clear G at 2 m.
  - NEEDS JOE: re-check the streams in play.
- **Savanna:** jack pine clumps use the young and mid white pines, as map-data suggested. The brow pines stay on the brow band (ground slot 2).
- **Rebuild:** `godot/tools/prototype/build_derived_maps.py` now makes every derived map: the control map, keep-clear, pickups, grass, no-grass at 2 m, vegetation, and the gatherable spots.

## 2. First-person weapons rework (`godot/scripts/viewmodel.gd`, new)
- **Root cause of "the tool doesn't follow the arm":** the item hung on the hand's bone, while the swings moved a pivot above it.
  - Now the item is a child of the swing pivot itself, with its length along the pivot's +Y and the grip at the pivot's origin. It can only move with the hand.
- **Arms:** both arms are drawn every frame, upper arm and forearm with a bending elbow, from shoulders just off the bottom corners to each wrist. There's always arm in view (Conan Exiles, Vermintide), and the left arm meets the spear where the left hand grips.
- **Idle:** two raised fists. Bare-hand clicks punch: jab, hook, jab.
- **Blocks** (hold right mouse): fists up, the torch held across, the hafted hammerstone's haft across. Blocking halves animal damage.
- **Spear:**
  - The tip now points forward. The point is found as the thin end.
  - Held in two hands.
  - A click thrusts; a held click (0.35 s+) is a power thrust that lunges further, costs 18 stamina and moves the camera.
- **Hammerstone:** the stone lifts beside your head and smashes down in front of you.
- **Hafted hammerstone:** a hammer. Elbow bent, the head swung round wide from your right side; the combo alternates the side swing with an overhead blow. Made a bit smaller (0.42 m in hand).
- **Digging stick:** doesn't attack. It drives down into the ground ahead (a dig) and does 0 damage to animals. Made 50% smaller (0.5 m).
- **Torch:** H swaps it to the other hand. Its flames show while it's lit.
- **Swapping:** "In hand: …" shows whenever the item in hand changes.
- **Gourd:** tipped toward you so its mouth shows. Drinking brings it to your mouth.
- **Moves:** Driftwright's system (wind-up, strike, follow-through, recovery, camera lean), with new moves for the stone, the hammer, the dig, fists and the spear.
- Not checked in motion yet: see "NEEDS JOE" below.

## 3. Third person
- Art's survivor clips are wired in: idle, walk, run (also used for the jog, slowed) and jump. Root motion is stripped. `slash` is unused (art calls it a placeholder).
- The doll in the inventory plays idle too.

## 4. World look and bugs
- **Ground plates under trees:** `godot/tools/clean_tree_bases.gd` cuts every triangle in the bottom 5% of each tree that lies outside the root flare. That's the disc and its debris sticks.
  - Godot's mesh LODs are regenerated on the cleaned trees.
  - The scatter uses `assets/models/clean/*.scn`.
- **Discs under boulders:** each block is sunk deeper on slopes (by its size × the slope), so the downhill edge of its base doesn't show.
  - NEEDS JOE: re-check the example at x 2.75 / z 3.21.
- **Sunk deer:** the ground is now sampled under the front and back feet, and the body is pitched to the slope (creature design's diagnosis).
  - The bounds are measured from the skinned mesh.
- **Grass:**
  - One fall palette for all cards: each card's colour is mostly replaced by its brightness, then tinted straw.
  - The bottom 3% of each card is cut (the grey line).
  - All faces are lit as if facing up, so there's no stripe where the quads cross.
  - Cards sit 8 cm into the ground.
  - The "box with a dark side" by a stream was most likely a reed bundle (lit as plain quads). Reeds now use the grass shader.
- **Fire:** flames, smoke and a flickering light (`godot/scripts/fire.gd`, CPU particles) on the torch head and the fire pit.
- **Tree LOD:** the LOD threshold is set to 0.5 px, so trees keep detail longer. Leaf cards and tileable bark are art's.
- **Camp placement:** as diagnosed.
  - Checked: the slope of the ground under the piece's footprint (up to about 23°), water, trail treads and ways up (keep-clear G at 2 m), the edge of the land, and not on top of yourself.
  - The red ghost and the click message say which check failed.

## 5. Tier 1 systems (systems design's spec, `godot/spec/tier1.json`)
- **Recipes** come from the spec (17 rows): costs, tools kept (`a|b`), stations (the spear needs a lit fire pit within 3 m), and craft times (a progress bar; closing the inventory cancels). New items: cordage, grass, gourd, pitch, fire starter (5 uses).
- **Fire:**
  - A new fire pit starts with 4 sticks of fuel (16 min). Each stick added with E gives 4 min, up to 8 sticks (32 min).
  - Light a pit with the fire starter: click it, 3 s, 1 use.
  - Light a torch at a lit pit with E. It burns 8 min while in hand; stowing it puts it out and keeps its time.
- **Gathering** (`godot/scripts/gather.gd`):
  - Reed clumps on stream banks (E, 3 charges) and gourd vines on wet ground (E), from a new `gather_8m.bin`.
  - Standing saplings at forest edges (chop).
  - Bark on every standing tree: the scatter colliders now carry which tree they are. White pine and hemlock give pitch once their bark is stripped.
  - Fallen logs (chop for bark, E for sticks) and chert quarries (hammer).
  - Every grass and sedge card (E, 2 grass).
  - Work per charge against tool power, partial work kept 30 s, and the wrong-tool messages, all as specced.
  - Regrowth runs on play time and only when the player is 30 m+ away. Building hides what's under it; packing up starts its regrowth.
  - Loose sticks respawn after 30 min. A full pack drops the overflow at your feet.
- **Start area:** its reeds, saplings and bark spots are now gatherable nodes. One gourd vine sits by Beech Spring until map-data's vines land.
- `START_WITH_ALL` stays on.

## 6. Animals, encounters and hunting (creature design's spec, `godot/spec/chattooga_creatures.json`)
- **Encounters** (`godot/scripts/animals.gd`, rewritten):
  - **Ambient spawns:** 60–320 m out, 65% in the 120° ahead, only out of view unless 180 m+ off, with 70% snapped to places animals use (grazing grounds, springs, licks, fords, dens, giant beeches, sloughs, glades, canebrakes, shelters, the Mastodon Lick).
  - Region densities and boosts apply. A zone with no species falls back to the region's list. At most 10 groups.
  - **Despawn:** past 400 m after 10 s unseen; groups you've seen stay to 500 m.
- **Director:**
  - Sightings follow the spec: 16 px at 1080p, a clear line of sight, 1.2 s within 3 s.
  - After 75 s with none it stages one within 35° of your heading, at a readable distance with a clear view. At 140 s it forces a group to cross your path 40–60 m ahead.
- **Flushes and flyovers:**
  - Every 45 m walked there's a chance of a flush: small game 8–20 m ahead that bolts when you get close.
  - Pigeon flyovers come every 3–6 min over forest: a MultiMesh flock of 100–300.
- **Predator rules:** 4 min between staged predators; the short-faced bear at most every 15 min and not in the first 10; none within 300 m of a camp; the start-area safe rule.
- **Debug readout:** seconds since the last sighting, sightings in the last 10 minutes, and the group count.
- **Behaviours (all species, from `behavior.md`):**
  - Notice range follows the spec: alert_m × your speed × cover.
  - Prey: the alert pause and stare, the whole herd alarmed together, flee 150–250 m and look back once.
  - Giants and defensive animals hold their ground and charge if crowded: mastodon 20 m (bull 25 m), sloth 6 m, peccary 6 m, rut elk bull 25 m.
  - Predators stalk and attack: a dire wolf pack of 4+, the short-faced bear inside 15 m, the jaguar from behind inside 12 m.
  - Wolves keep 12 m off fire.
  - Wounds bleed 1 hp/s per 10 damage.
  - Bedded animals notice at half range.
- **Hunting (Joe's decisions):**
  - The tier 1 spear kills a doe in about 3–4 hits plus bleeding (hard, not instant). Small game dies in one or two hits.
  - A kill leaves a carcass; E butchers it in place (6/20/35/60 s by size; moving cancels).
  - Tier 1 gets small game whole. Bigger kills give meat, fat, bone, long bone, sinew, antler, bladder and trophies; hides need a chert edge (tier 2).
  - New items: meat, fat, bone, long bone, sinew, antler, bladder, feathers, rabbit skin, fox pelt, shell, teeth and claws.
  - Throwable spears aren't in yet. Swings and hits are kept separate, so a thrown spear can reuse `hit_animal`.
- **Animation:**
  - Art's keyed clips (idle, walk, run, alert, death) are wired on the doe, buck, bull elk, dire wolf and short-faced bear. Walk and run play back at the animal's speed; death leaves the carcass pose.
  - Clips for other animals are picked up by file name (`<animal>_anim_keyed.glb`) as they land.
  - Route B (code-driven walking) is dropped, as the brief allowed. It was written but never shown working.

## NEEDS JOE
- NEEDS JOE: play-test the weapon moves in motion: the hammerstone smash, the hafted side swing, the spear thrust and power thrust, the dig, fists, blocks, and the gourd drink. The test renders here only show standing poses.
- NEEDS JOE: try a hunt: a doe with the spear, and a cottontail. Then butcher them.
- NEEDS JOE: watch the animal readout. Sightings should come every 1.5–2.5 minutes; say if it's too busy or too quiet.

## Not done yet (next)
- Nature events (wolves running down a deer, the elk rut, mastodons at a lick, …).
- Turkeys flying up when flushed, the beaver diving and the tapir swimming.
- The jaguar's "slink away when looked at".
- Ridge-crest predator multipliers.
- Blood-trail decals.
- Scavengers drawn to butchering.
- GNIS names in the readout.
- Felling trees: waiting on Joe; systems design recommends the flint axe only, in tier 2.
- Gourd vines and the 7 real springs: map-data is on them; the build picks them up at the next merge.

— Godot build chat
