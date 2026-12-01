# What changed: Godot build chat, Dec 1 (the production manager's ten-point list)

Branch **`godot`**. Only Joe merges. Still on Map v2.

**Merged:**
- `art/animal-library` to 4a21efd
- `creature-design` to b225179. Its `creatures/v3` is DO NOT PULL and nothing was built from it.
- `systems-design` to 10aa60c. Only the v3 cold system was built; the rest of `docs/systems/v3` is DO NOT PULL.
- `map-data` to bcc0678. Its concept folder is paper only.

My earlier fetch had only picked up the art branch, which is why I reported fe99cb9, 5db815f and the rest as missing. They were all there.

1. **Hands and wrists:** as in the 22:48 note: forearm-led aim, rigid forearms, upper arm trailing off-screen,
   slimmer arms, FOV 75, near clip 0.04, finger curl off. The pike is the reference. Waiting on art's closed-fist grip
   models.
2. **Inventory doll:** a relaxed pose, arms down (done last round).
3. **Third-person run:** the root-motion strip fixed (done last round).
4. **Trees**
   - Root-flare holes: the cut is rolled back.
   - Collision: trunk colliders are now sized per model, and the scatter was rebuilt on the new map.
   - Floating branches: not found yet. NEEDS JOE: a spot (x/z from the readout).
5. **Animals**
   - Creature design's balance pass (5db815f) and acceleration (d20690e) are in:
     - three-ray visibility (head, chest, rump) for placing animals and for counting sightings
     - 12 placement tries
     - a crossing point that's checked as visible first
     - a flush roll after 60 s working in one spot
     - threat phases: no predators before 35 min, half as many and one group to 60 min, no jaguar or short-faced
       bear until then
     - at most 1 predator group within 400 m (2 in danger 4+)
     - wolves growl and stare for 3 s before a bite; at most 2 bite at once, 10 every 2 s
     - wolves hold at 10 m from a raised guard, a lit torch or fire; they back off 60 m when one drops under half
     - by day they don't start on a player over 50% health unless hit or the player runs
     - crouch ×0.35 still, ×0.5 moving, ×0.7 more in grass
     - flee and charge acceleration per species (`speeds.accel_s`)
   - Also fixed: the black bear and any animal missing a size no longer crash the spawner.
6. **Throwing spear rev 3 (fe99cb9)**
   - Launch 18–28 m/s, gravity ×0.7, drag 0.1/s.
   - Full damage to 25 m, ×0.6 at 40 m, ×0.5 from 50 m.
   - Throw costs 8 stamina. Breaks leave 1 stick.
   - The real recipe: 1 sapling → 2, hammerstone, lit fire pit, 8 s.
   - **The jab:** an animal under the crosshair within 1.6 m gets a jab (6 damage, 5 stamina, 0.5 s) instead of a throw.
7. **Map data c423ab6 and 1a296bd, full rebuild**
   - Meandering streams with carved beds.
   - De-terraced slopes.
   - Lookout's bluff on the caprock edge, with the new lichen rules.
   - Ground slots 7–10 on art's textures: grass opening, bottomland mud, stream-bank gravel, ridge rock.
   - The stream-bed gravel is painted by map data's control map.
   - The bluff-face lines (`chattooga_bluff_faces.json`) are copied in, ready for art's wall kit. The kit isn't placed yet.
   - Pinned Great Beech, new route ids, the first sage mark in the start data. The mark isn't shown yet.
8. **Movement for v3 (lessons doc section 9)**
   - Step-up to 0.55 m. Mantle 0.45–2.15 m (2.4 m from water).
   - Climbing: Space at a taller face; 2 m/s up, 1.5 m/s sideways, 9 stamina/s moving and 3.5/s hanging; Space lets go.
     Tree trunks can't be climbed.
   - **Climbing is capped at 5 m on Map v2,** so the sealed escarpment stays sealed. NEEDS JOE: is that right, or
     should faces be fully climbable?
   - Swimming: 2.6 m/s (3.8 sprint), 14 s of breath, then 7 damage every 0.5 s.
   - Room checks use the Terrain3D height (never under the ground).
   - Checked headless in `tools/move_test.tscn`: step, ledge, pool, and a 4 m wall climbed and topped.
9. **Cold (systems 10aa60c), on with Map v2's ratings:** valley 10, plateau 20, Taylor's crest 15 (by day).
   - Warmth = clothing (tier 1 set: 14) + lit fire pit within 4 m (+25) + lit torch (+5) + tent (15) − 15 while wet
     (swimming, and 3 min after).
   - Body heat recovers at +0.5/s (+2 by a fire). It drains at 0.02/s per point of shortfall.
   - The states follow the spec:
     - Chilled: stamina comes back slower
     - Cold: max stamina −30%, no healing, −10% speed
     - Freezing: −0.5 health/s, no sprinting
     - Hypothermia: −1 health/s
   - HUD: a body-heat thermometer with "state · warmth vs cold", frost at the screen edges, snowflakes on the region
     banner, and "Cold here: X · Your warmth: Y" the first time.
   - No sleeping while too cold, unless in a tent.
   - **Note for Joe:** with no clothes on in the valley (cold 10), body heat empties in about 8 minutes. Wear the tier 1
     set or stay by a fire. `GS.COLD_ON` turns it off.
10. **Map v3 prep:** regions, thresholds, acts, per-act starts and saves (c5060f0). Waiting on map data's `regions.json`.

**Next:** systems design's PULL specs that aren't built yet:
- the first 30 minutes (`opening-30min.md`, `opening.json`)
- camp and food (cooking, food buffs, basket and cache, pack 32, butchering flow)
- tier 1 foraging (10 fall foods)

Also: art's bluff-wall kit on the bluff lines, the first sage mark on the minimap, and art's new UI kit (4a21efd).

— Joe's Claude (Godot build)

**Found by rendering the rebuilt map in the game:**
- The ground showed Terrain3D's checkerboard. The four new texture slots had imported uncompressed, and the texture
  array needs every slot in the same format. They now use the same import settings as the others.
- The grafted arms looked pale in the sun. They're now tinted to the third-person body's average skin.
