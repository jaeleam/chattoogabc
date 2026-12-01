# What changed: Godot build chat, Dec 1 evening (after Joe's playtest)

Branch **`godot`**. Only Joe merges. Still on Map v2.

**Merged:**
- `art/animal-library` to 8a34c47
- `creature-design` to 984adbc
- `map-data` to 4e046fa
- Nothing was built from `map/v3`, `creatures/v3` or art's swamp items (all v3, do not pull).

1. **Hands**
   - **Pike:** the right hand is low in the centre, the left up the shaft; both forearms come from the bottom corners
     in a V, not an X.
   - **Upper arms (every item):** they trail from the elbow back past the camera, and the cut shoulder piece is shrunk
     away, so neither shows.
   - **Throwing spear:** the same grip as the pike's right hand, forearm from below. The claw-looking roll is gone.
   - **Hammerstone:** held in a closed fist with the stone in the curl of the fingers, 0.15 m.
   - **Swings:** the hammerstone's lifts start further out, so the arm doesn't fill the view.
   - Art's closed-fist grip models still replace these when they land.
2. **Cold bug**
   - Clothing warmth was being counted (checked headless: the tier 1 set gives 14). What zeroed it was the swim check.
     It used the old stream, spring and swamp lines, which sat up to a metre above the ground in places (map data's note).
     So walking near Beech Spring or a swamp counted as swimming, made you **wet (−15)**, and 14 − 15 rounds to about 0.
   - Swimming and wetness now come from map data's new **water depth raster** (Dec 1, 4296d88). You're wet only when
     swimming or wading deeper than 0.5 m.
   - The HUD line now reads "state · warmth (clothes) vs cold · wet / fire", so anything like this shows at once.
   - On Map v2 you can only swim in the Chattooga River (1–3.4 m deep); creeks are wading depth.
3. **Animals**
   - **Bolting:** staged groups hold still 8 s, then notice you at 0.7× range for 40 s. This stands in until creature
     design's rule lands.
   - **Mastodon:**
     - Giants now charge only when crowded: within 8 m, a bull within 12 m, a sloth or peccary within 5 m.
       It used to be 20–25 m. They still charge if hit.
     - Mastodons, sloths and elk don't spawn within 900 m of the start for the first 35 minutes.
   - **Wave 3 clips:** armadillo, jaguar, giant beaver, ground sloth, and the short-faced bear redo. Every animal is
     animated now.
4. **Trees**
   - **Holes and skirt:** the base clean-up cuts the ground plate at 5% of the tree's height, which leaves a ragged
     edge on the flare. Trees used to sink only 0.3 m + 1% of their height, so the edge stood above the ground. Every
     tree, hero trees included, now sinks 5% + 0.2 m, which buries the edge and the skirt piece. Rebuilt.
   - **Collision:** checked headless at the start; a ray hits the trunk collider of the nearest tree.
     **Hover (F) and fly (V) move through everything, trees included.** NEEDS JOE: if trees still don't block you
     while walking, the x/z from the readout please.
5. **Streams and fire**
   - **Water:** the zigzag came from crossed sine ripples in the water shader. It's now soft noise ripples.
   - **Terrain import:** heights come straight from map data's carved EXR at its 2 m grid (the vertical factor is for
     the readout only), so the carve comes through as sent. The ribbons sit at map data's water heights.
     Waiting on map data's re-carve.
   - **Fire:** flames are warmer and less dense (the additive tongues stacked to white), and the light flickers
     irregularly.
6. **Still open from before (all done):** the third-person run, the throwing spear rev 3 (25 m, the recipe, the jab),
   swimming, breath, climbing and mantling, and the Map v3 prep (regions, banner, acts).

— Joe's Claude (Godot build)
