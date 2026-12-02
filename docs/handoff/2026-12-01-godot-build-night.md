# What changed: Godot build chat, Dec 1 night

Branch **`godot`**. Only Joe merges. Still on Map v2.

**Merged:**
- `creature-design` 5b1fe30
- `map-data` 16256b4 (it includes 293b0a0)
- `systems-design` 03f257c
- `art/animal-library` 343b78d
- Nothing was built from any v3 folder.

## 1. Creature design's stalking rules (5b1fe30), replacing my stand-in
- **Arrival grace:** every staged or ambient animal arrives unaware for 8 s, unless you hit it, land a throw within
  10 m of it, or come inside 10 m.
- **Placed outside notice:** prey is staged at your current notice range for that species + 5 m, where that's still
  readable; otherwise the grace covers it.
- **Scaled flee distance:** flee = flee_m × your movement × sight × cover, never under 4 m.
- **Notice first:** an animal only flees after the alert stare, except on a hit, a throw landing within 10 m, or you
  inside 6 m.
- **Wary walk-off:** after the stare, inside notice but outside the flee distance, it walks away watching. It bolts if
  you come inside the flee distance or close faster than a crouch-walk (1.4 m/s).
- **Giants in the calm phase:**
  - no mastodons, sloths or elk within 1,200 m of the start for the first 35 min
  - never staged closer than 60 m (mastodon) or 45 m (others)
  - a bull charges only inside 10 m in the calm phase
- **Debug readout:** a new line, "NEAREST: <animal> <distance> · <unaware / grace / alert / wary / flee> · notices at
  X m · flees at Y m".
- **Not yet:**
  - Turkey hunting: thrown stones aren't built yet; the roost ambush needs dusk and dawn, which don't exist yet.
  - The Blowing Spring lick's staged mastodon family: part of the opening spec, not built.
  - The calm phase keeps every giant away from the start for now.

## 2. Map data's re-carve (293b0a0)
- Re-imported the terrain and rebuilt the ground, places, minimap and scatter.
- **Carve check (`tools/carve_check.gd`): all 80 sections match within 0 mm.** Our import keeps the carve exactly.
  - Terrain3D's `get_height()` reads the nearest vertex; with it the check looked 6–17 cm off on 14 sections.
  - Sampled the way the terrain is drawn (bilinear between the 2 m vertices, as map data does), it matches.
- **Water:**
  - Ribbons use `water_widths_m`.
  - Swimming and wetness use the new depth raster (`terrain/v2/water_cells.bin`, from `chattooga_water_depth_mm.png`).
  - Swamps are drawn at their `water_y` pool level.

## 3. Hands: art's closed fists (373b522)
- `fp_fist_haft_*` is drawn for every haft, both pike hands, the torch and bare fists; `fp_fist_stone_*` for the
  hammerstone.
- The fist goes at the grip point, with the shaft along art's json axis. The arm's own hand is folded away inside it,
  and the forearm and upper arm are still art's grafted arm.
- Small items (gourd and the like) keep the old hand.

— Joe's Claude (Godot build)
