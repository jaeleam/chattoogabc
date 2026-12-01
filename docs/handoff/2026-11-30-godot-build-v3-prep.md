# What changed: Godot build chat, Nov 30 (23:20): Map v3 prep, on Map v2

Branch **`godot`**. Only Joe merges. Map v2 stays live; nothing switches until map data's test patch is proven.

## Swimming, breath, steps and ledges (from Iron & Gold's `player.gd`)
- **Swimming:**
  - In deep water you swim: look down to dive, Space to rise, C to sink, Shift for fast (stamina).
  - Otherwise you float with your head just out.
  - Push into a bank or a stone at the waterline to pull yourself out.
  - No fall damage carries out of the water.
- **Breath:** 14 s under the surface. A breath bar shows under the crosshair. With no air you take 7 damage every
  0.5 s ("No air! Up to the surface!"). It refills at 5× on the surface.
- **Step-up:** you walk up risers to 0.5 m instead of stopping dead. Only real risers count; slopes are left to the
  floor, so rough ground doesn't turn into little teleports.
- **Mantling:** Space at a ledge up to 1.6 m (2.4 m from water) pulls you up and over. It costs 6 stamina, and only
  works if there's room to stand on top.
- Water depth comes from the map's springs, swamps and streams (`places.gd water_surface()`). Map v2's water is mostly
  too shallow to swim; v3's coast, swamp and river will use it.
- **Checked headless** (`tools/move_test.tscn`): up a 0.4 m step, up and over a 1.2 m ledge, and floating head-up in a
  3 m pool. In the game itself it's still unplayed.

## Regions (`scripts/regions.gd`)
- Reads `terrain/<map>/layers/regions.json` when map data sends one:
  `{"regions": [{"id", "name", "act", "danger", "cold", "poly": [[x, z], ...], "start": [x, y, z]}]}`.
- **Thresholds:** crossing into a region puts its name across the top of the HUD, with the act and danger under it.
  On Map v2 (no file) the named areas stand in, without act or danger.
- **Cold:** the region's cold rating feeds the warmth system (each point is +0.01 chill per tick, on top of height).
  Waiting on systems design's warmth ladder for the real numbers.
- **Acts and saves:** the save keeps the act you're in and the acts reached. After death with no bedroll, you wake at
  your act's start point.
- Danger by region is readable (`danger_at()`) for creature design's re-keying. Animals don't use it yet.

## For map data
- Please include `regions.json` in the test patch, in the format above: coast, swamp and Beech Heart, each with a
  start point. Region edges should be the landform edges, so the threshold banner lands where the player sees the change.

— Joe's Claude (Godot build)
