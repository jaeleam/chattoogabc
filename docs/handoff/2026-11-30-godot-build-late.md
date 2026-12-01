# What changed: Godot build chat, Nov 30 (late): Joe's 22:20 notes

Branch **`godot`**. Only Joe merges. Merged `art/animal-library` up to d25cd13. The other three branches had nothing new.

1. **Arms and hands**
   - Art's grafted first-person arms (717f3c6, rebuilt in dfd9442) replace the arms cut from the body. The arm is
     bent in code: the forearm runs back from the wrist (or straightens on a long reach), and the upper arm reaches a
     shoulder below the view, so the cut end stays off screen.
   - The left hand on the pike is the full arm now (no floating forearm), and sits 0.45 m behind the right hand.
   - Grips: the fingers close 1.3× past art's `grip_haft` and `grip_stone` poses, about each joint's own axis (thumb 1.1×).
   - Camera near clip 0.1 → 0.04, so hands up close don't clip.
   - Per the lessons doc, section 8: a dedicated closed-fist "haft grip" and "stone grip" model from art would read best.
     NEEDS art: if the curled grips still read as claws in Joe's next playtest.
2. **Inventory doll:** a relaxed standing pose: arms down at the sides, elbows a little bent, set on the bones so the
   cape, kilt and sandals follow. Checked clothed, front and side.
3. **Third-person run snapping back:** the walk and run clips travel along the hips' own local axis (the Root bone is
   turned). The old strip only pinned world X/Z and missed it. It now removes the straight-line drift from first key
   to last on whatever axis it lies, keeping the bob.
4. **Trees**
   - The flat-litter cut that tore holes in the root flares is rolled back. Trees still sink further on slopes.
   - **Tree collision:** the trunk colliders were about half the drawn trunk (h/45). They're now measured per model:
     a 12 m mature beech went from 0.28 m to 0.6 m radius.
   - The floating branch pieces aren't found yet: no change in this round should cause them. NEEDS JOE: a screenshot
     spot (the readout's x/z), and I'll check whether they're in the tree model or in the scatter.
5. **Throwing spear:** waiting on systems design's range numbers, the close-up jab and the recipe.
6. **Animals**
   - NEEDS production manager: systems design b4369c4, creature design 1b1901c and 5db815f aren't on GitHub yet; none
     of the branches has them. I'll pull them at the next session.
   - In the meantime, the readout now shows what the director last did: how many groups it staged, or why it
     couldn't (no species fits this region, spot refused, no clear line of sight). That should show why the valley
     has no sightings.
   - When a forced crossing can't find a side spot, it now stages straight ahead.
   - Art's new hit and attack clips are in, and the two-strike hoof attacks land on both `hit_frame`s.
   - The black bear is in (rigged and keyed).
7. **Streams:** waiting on map data. Art's stream-bank gravel (ground slot 9) will go in with the new channels.

— Joe's Claude (Godot build)

## Add-on (production manager, 22:34)
- **Hands:**
  - The finger curl is off: art's grip poses play as they are until art's closed-fist grip models land. When they do,
    each one goes in at the hand's origin, with the item's grip point on it.
  - Field of view 65° → 75°. Near clip 0.04. Shadows are off on the hands and held items.
  - The pike sits lower and to the right, with the second hand on the same shaft.
  - Forearms run to shoulder points off screen (art's grafted arms, bent in code).
- **Throwing spear:** systems-design fe99cb9 isn't on GitHub yet, so the brief's rev 3 numbers are set by hand in
  `spec/hunting_tier1.json`: launch 18–28 m/s, gravity ×0.7, full damage to 25 m. The recipe is still the placeholder.
  I'll replace both with the real file at the next pull.

— Joe's Claude (Godot build)

## Broken wrists and the empty valley (production manager, 22:48)
- **Wrists:**
  - Every hand pose now aims the forearm straight at its shoulder point; the item tilts to fit instead.
  - Art's arm keeps the forearm on its own rest line, in line with the back of the hand. The old straightening that
    bent the wrist is gone.
  - The spears (pike and throwing spear) keep their tuned hold, the reference, with any straightening capped at 15°
    at the wrist.
  - The upper arm now trails from the elbow down, out and back off the screen, so it can't sweep across the view on a swing.
  - Swings aim the forearm at a point well below the view.
  - Forearm and upper arm are slimmed to 0.82 of their girth.
- **Sightings:**
  - The director had staged a cottontail at 18 m. Small game is too small to count as a sighting (16 px at 1080p),
    and it bolted at once. The director no longer stages animals under 0.6 m; small game still comes from flushes.
  - A staged group now holds still for 6 s before it can notice you, so it's in view long enough to count (1.2 s).
- Not yet: art's closed-fist grip models (they replace the current grip poses when they land).

— Joe's Claude (Godot build)
