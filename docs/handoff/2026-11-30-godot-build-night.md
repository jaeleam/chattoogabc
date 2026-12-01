# What changed: Godot build chat, Nov 30 (night): playtest fixes, then the "go" list

Branch **`godot`**. Only Joe merges. This answers the production manager's two night briefs (Joe's playtest notes, and "go").
Playtest fixes came first, in the order asked.

**Merged into `godot` this session:** `art/animal-library` (up to 7d99f23), `creature-design` (a418fa8), `systems-design`
(0646a63, which includes f4d0684 and the hunting rev 2 data), and `map-data` (cfa33d0). Tier 2 rev 3 and `skills.md`
came in as docs only; nothing was built from them (DO NOT PULL). Art's `DO_NOT_PULL.md` list was followed: the
superseded `tier1_wooden_spear_stuck*`/`_broken` props were left out. The early short-faced bear clips were taken out of the build, so the bear glides on its rigged model until wave 3.

## 1. First-person arms and grips
- **Real arms.** The flat tan cylinders are gone. The arms are now the survivor's own upper arm and forearm, cut from the
  third-person body mesh at load time, with the same skin texture, on their own skeleton. Each frame the forearm runs
  straight out of the hand's wrist and the upper arm reaches back to a shoulder below the view, so the wrist never bends wrong.
- **Hands match the arms:** the first-person hands are tinted to the body's average skin colour (worked out from both textures).
- **Right hand / left hand:** the right hand model was correct, but its poses showed the palm and curled fingers to the
  camera, which reads as a left hand seen from the back. The left hand was the right model mirrored the wrong way round.
  Every pose is now "aimed": grip point, thumb direction, forearm toward its own shoulder. The left hand uses art's left model.
- **Grips:**
  - Pike: right hand at the rear, left hand 0.6 m up the shaft, both closed on it.
  - Digging stick: gripped near the top with the point down toward the ground ahead (it was gripped at the wrong end).
  - Hammerstone: 0.11 → 0.15 m, sitting in the palm with the fingers round it. Art's rebuilt quartzite cobble is in.
  - Hafted hammerstone: held near the butt so its end doesn't poke out. Its block is just the haft, held diagonally toward the screen centre.
  - Torch: a new block pose that doesn't twist the arm.
- **Fists:**
  - A new guard: backs of the hands and knuckles forward.
  - Punches alternate hands: right jab, left jab, right hook, left hook.
  - Both fists come up when you block; the left one no longer vanishes.
- **Gourd:** drinking now plays the animation, lifting it to the mouth. The drink action was never wired to the animation before.
- **Fast check tool:** `tools/vm_preview.tscn` renders every held item at rest, blocking and mid-swing in about 13 s, with no
  terrain. `--vary=` tries pose variants. `tools/prototype/contact_sheet.py` lays the shots out on one sheet.
- **For art:** full first-person arms aren't needed now, since the body's arms work. The higher-quality hands are still
  wanted. A fully clenched empty-fist pose would help the guard.

## 2. Hits you can feel (Driftwright's)
- **Sounds:** Driftwright's noise-built `swing`, `block`, `hit_flesh` (its chitin hit, pitched down), `pickup`, `land_in`
  and rock steps, in `assets/sfx/`, played through `scripts/sfx.gd`. A swing that lands on wood or stone knocks too.
- **On an animal:**
  - a hit sound and a burst of blood
  - a white hit marker on the crosshair, red for a kill
  - a hitstop that grows with the blow
  - the animal squashes and gets shoved back
  - it plays its `hit` clip; hit, attack and death now play through instead of being cut off by idle and walk
- **On you:**
  - a red flash
  - the view snaps
  - a stagger that slows you for up to 0.75 s on a heavy blow
- **Blocking (Driftwright's guard):** you have to face the attacker. A block takes half damage and costs stamina; with no
  stamina left the guard breaks and you take the full hit.
- **Animal attacks:**
  - The `attack` clip plays, and the blow lands on its `hit_frame` from `clips.json`.
  - It only lands if you're still in reach **and at the animal's height**. **Bug fixed:** the dire wolves can't hit you
    38 m up any more, nor when hovering or flying.
- **The pike's thrusts never landed before.** Releasing the click didn't check for a hit. They now do: thrust 14, power thrust 24 (hunting data).

### Matched to `claude/lessons-from-earlier-builds.md` (production manager, 21:43)
- **Hitstop:** exactly as the doc gives it. `Engine.time_scale = 0.06`, restored by a timer that ignores time scale.
  The length per blow comes from Driftwright's `MELEE_FEEL`: fists 0.035 s, stone 0.06, hafted hammerstone 0.11,
  pike 0.06, power thrust 0.096. Hitstop only plays when something was hit.
- **Camera shake:** Driftwright's formula, `shake² × 0.07` on the camera offsets, decaying at 3.5/s. Per blow: fists
  0.25, stone 0.5, hafted 1.0, pike 0.5, power thrust 0.7. When you're hit: Dregs' `0.2 + dmg / 35`.
- **Strike:** the weapon head moves on the u³ ease-in (unchanged; it was already Driftwright's).
- **Animal attacks:** Dregs' `_strike()` form, decided when the blow lands. Horizontal reach + 0.5 m, height under
  1.8 m (2.5 m for bears, mastodons and sloths), and you must be inside its 75° front arc.
- **Blocking:**
  - Driftwright's guard: blows from in front only (dot > 0.35).
  - Cost and chip by guard: bare forearm 2.4 stamina per point with 35% through; torch and hafted hammerstone 1.9
    with 15%; pike 1.6 with 10%.
  - **Guard break** when stamina runs out: the rest leaks through, then 1.2 s at 60% speed with no blocking.
  - **Parry:** a blow landing within 0.22 s of raising the guard costs nothing, staggers the animal for 1.4 s and tips it back.
- **Knockdown** (neither game had one; done the doc's way, a timer plus a camera tween): a blow of 35 or more puts you
  down for 1.6 s, with the view dropped and rolled and no moving. Art's knocked-down and get-up clips can drive third person later.
- **Notices:** Driftwright's log rules. At most 5 lines, 8 s each then a 1.2 s fade, repeats replace each other, and
  "In hand" replaces the last one.
- **Sounds:** a per-sound gap, so many hits in one frame play one sound.
- Not taken yet: damage-number floaters (we use the hit marker), a guard shove, a dodge, and the one-time "first
  block" and "first parry" tips (they fit the first-30-minutes spec).

## 3. Crouch
- **C** crouches: the camera drops 0.55 m, you move at most at a slow walk and can't sprint.
- Animals notice you at **half range** (creature design's `crouch_if_added`, 0.5).
- (C still flies down while flying.)

## 4. Bugs
- **Negative "seconds since last sighting":** a new game or a loaded save wound the clock back past the last sighting. It's clamped now.
- **"In hand" notices:** they now replace each other instead of stacking.
- **Giant "Beech" text in the sky:** that was the survey label for the Great Beech (the markers layer). Survey labels are
  off in play now; **M** still shows them.
- **Inventory doll:** no idle animation. He stands in the rest pose the clothing was fitted to, so the cape fits.
- **The freeze (Joe: "flying over a wolf pack"):**
  - What happened: the director kept staging groups ahead of the player even in flight. The wolves then charged and
    attacked a player who was out of reach. Attacks used to ignore height, so they could also wear his health down
    and set off the collapse and respawn mid-flight.
  - Now:
    - Attacks check height.
    - While you're flying or hovering, animals don't notice you, predators drop their stalk or charge, and no new
      groups are staged.
  - Joe: it was a stall of a few seconds. That's loading: each species' model was loaded and measured on the main
    thread the first time it spawned. All animal models now load in the background at start and are measured one
    per frame, and the clip data is cached.

## 5. World
- **Tree bases:** the clean-up now also drops the flat, upward-facing litter inside the root-flare ring (the brown patch),
  and keeps the trunk and the sloped flare. Trees on slopes sink by the rise across their base.
- Waiting on map data for the smoother stream channels, the Lookout texture rules and the bluff placements. Art's
  sandstone bluff-wall kit will be the cliff mesh once those placements land.
- **Map data cfa33d0 is in:**
  - the 8 springs (7 GNIS plus Beech Spring), with rebuilt trails, camps, POIs, licks, scatter, places and minimap
  - **49 gourd vines** from `chattooga_gourds.json` (2 charges each), replacing the random wet-ground vines
  - standing saplings from the pickups **B channel**; 1 in 25 of map data's ~740k is a cuttable node
- **Spring rules (creature design):**
  - at most 2 groups within 250 m of a spring, only one of them a large herd
  - springs under 800 m apart share one cap

## 6. The "go" list
- **Pike / throwing spear split:**
  - **Pike:** the 2 m spear (`tier1_pike.glb`), melee only. Click to thrust, hold for a power thrust (charge bar under the crosshair), right-click blocks.
  - **Throwing spear:** new, 1.3 m (art's `tier1_throwing_spear.glb`, so no stand-in was needed), stack of 4.
    - Click throws; hold to charge for distance and damage. Uses the throw numbers from hunting data: 16 + 12 × charge
      damage, 12 + 10 × charge m/s, falloff past 15 m, a wobble below 25 stamina.
    - It flies under gravity. On an animal it sticks (up to 3); the bleed clock pauses while it's in, medium animals
      slow to ×0.85, and the spears come back when you butcher.
    - On the ground it stands slanted where it landed: walk over and press **E** to pick it up. A white spear marker
      shows on the minimap.
    - It breaks by surface (3%, trees 8%, rock 20%) and leaves 2 sticks.
    - Not done yet: the weak close-range jab. For now every click throws.
  - Right-click is block everywhere it applies.
  - NEEDS systems design: a recipe for the throwing spear. A placeholder (the pike's, making 2) is in for now.
- **Hit zones:**
  - creature design's shapes in body units per family: vitals ×2, head and neck ×1.5 (mastodon ×0.5), body ×1, legs ×0.6 with a limp
  - unaware ×1.5, using creature design's list of states
  - the armadillo's shell ×0.6 unless clubbed
  - tiny game: any hit kills a pigeon, a stone kills a cottontail
  - bleeding lasts 20 s
  - **F7** draws every animal's zones
  - The zones follow the animal's body and slope, but **not its bones** yet (nearest-bone attaching is next). They sit
    right on standing and walking animals and are loose on a running one.
- **Wave 1 and 2 clips are in:** doe, buck, elk cow and bull, cottontail, turkey, pigeon, dire wolf, peccary (rig
  repaired), gray fox and mastodons.
  - Walk and run play at game speed ÷ the clip's authored speed (`clips.json`).
  - The cottontail's `hop` stands in for walk and `freeze` for alert; wolves `sneak` while stalking.
- **Felling groundwork:** the beech stump, top and log are in `assets/models/plants/felled/`. Not wired to a tree yet (flint axe, tier 2).
- **Also imported:**
  - `survivor_male_average_spear.glb` and its clips
  - the first-person throw clips
  - the throwing-spear bundle and props
  - the harvesting props (ember fire pit, hand drill, cordage coil, whole gourd, sapling stump)
  - the flattened-grass and stripped-bark decals
  - the minimap spear icon
  Most aren't wired yet; see "What's next".

## What's next
- Hit zones on the nearest bones. The throwing-spear bundle on the back in third person. Thrown stones on the same
  click-and-charge scheme.
- Wire the harvesting props: embers when a fire dies, the sapling stump, the stripped-bark decal, flattened grass.
- The world items above, once map data sends them.
- The first-30-minutes spec when it comes.

— Joe's Claude (Godot build)
