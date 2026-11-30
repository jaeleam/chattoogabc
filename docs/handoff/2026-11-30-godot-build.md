# Handoff: Godot build chat, Nov 30 (overnight)

Branch **`godot`** (the map-data branch plus `godot/`). Latest commit: see `git log -1 origin/godot`. Joe gets builds as `chattooga_godot.zip` in chat.
Engine: Godot 4.7.2, Terrain3D 1.1.0, Jolt. Open `godot/project.godot`, press F5. Full feature list and controls: `godot/README.md`. Notes for the map-data chat: `godot/HANDOFF_FOR_MAP_DATA.md`.

## What was done (Nov 29–30)
- **Map data** from map-data `29be450`: real-terrain Chattooga map v2 (11.5 × 5.9 km), the Sky-Iron Crater carved in, ground textures (beech litter is art), places and readout, minimap, metals markers, starting area at the Great Beech.
- **World:**
  - About 190k trees: beech, white pine, hemlock, oak and hophornbeam, the brow pines and snags. Species without models use the nearest built tree.
  - Boulders: tumbled blocks, with flat slabs on the brow, at Rock City and on the pavements.
  - Rock-shelter slabs, logs, and grass and sedge cards with wind.
  - Collision for trees and boulders near the player.
  - Animals by habitat; prey runs. They have no animations, no attacks and no hunting.
- **Player, tier 1:**
  - Joe's speeds: jog 3.25 m/s, Ctrl walks at 1.4, Shift sprints at 6.
  - Health, stamina and water, plus fall damage. Cold is written but switched off.
  - **Inventory** (Driftwright-style): drag and drop, half stacks, Shift-click, 1–8 over a slot, Sort.
  - **Doll** in the inventory: the survivor wearing the clothing.
  - **Hotbar** 1–8, crafting with placeholder recipes, clothing, and camp pieces with a green/red ghost.
  - **Gourd:** fill it at water, drink from it.
  - **Pickups:** sticks, stones (every small rock on the map), reeds, bark, saplings, chert, sky-iron fragments and clay. The first pickup of each kind shows an item card.
  - **Sleeping:** on the bedroll or lying down in the tent; the bedroll inside the tent is best. Sleeping saves the game.
  - **Saving:** autosave every 2 minutes.
  - **Testing setup:** a new game currently starts with one of every item (`GS.START_WITH_ALL`).
- **First person:**
  - The art chat's right hand holds what's in the hotbar slot; the spear is held in both hands.
  - Swings use Driftwright's keyframed movesets: hammer blows for the hammerstones, axe for the digging stick, quick cuts for torch and sticks. The spear thrusts.
  - F5 switches to third person.
- The art chat's fixed hands (thumb no longer caves the palm, art `0743fe6`) are in as of this note.

## What Joe needs to do
- NEEDS JOE: play the latest zip. Check the swings and spear thrust in motion, the two-handed spear grip (the left hand may not close on the shaft), the inventory drag and drop, and frame rate in the forest.
- NEEDS JOE: decide the real tier 1 recipes. The current ones are placeholders: spear = 1 sapling, bedroll = 8 reeds, kilt = 3 bark strips, tent = 12 reeds + 2 saplings + 2 bark strips.
- NEEDS JOE: say when to switch off "start with every item" (`GS.START_WITH_ALL` in `godot/scripts/game_state.gd`) for the real empty-handed start.

## Waiting on other chats
- **Art:**
  - Survivor animations (idle, walk, attack), so third person stops gliding in a T-pose.
  - Animal animations.
  - Leaf cards for the beech and oak crowns, and tileable bark.
  - The re-textured spear and the rebuilt hammerstone.
  - Fern cards.
  - Caribou, tapir, gray wolf and black bear (they're skipped until built).
  - A lying-down view for tent sleeping (optional).
- **Map-data:** nothing blocking. Still open, no rush:
  - Spread the bluff over 3–4 px.
  - Way up 3's corridor walls.
  - The copper cave interiors and the sage-cache ruins, which need art too.

## What's next (build chat)
- **Camp placement refused on flat ground (Joe, Nov 30).** Likely cause: placement uses map-data's whole keep-clear mask. That mask also covers 8 m round every POI, 20 m round landmarks (the Great Beech at the start), 15 m round shelters, camps and game trails. It also works in 4 m cells, so the edges are coarse. Fix: block only ways up, streams and trail treads, check at 2 m, and have the red ghost say *why* (too steep, on a trail, in water, past the edge).
- **Felling trees (Joe):** trees chopped down should fall over (tip and fall with physics, then lie as a log), and leave a **stump**. That needs a stump model from art, or a cut trunk base made from each tree's own mesh.
- Swings that hit things: hunting animals, harvesting plants and trees (the harvestables).
- Real recipes from the gear plan, then tier 2 (chert, fur, bow, pottery).
- Day and night, and turning the cold on.
- Copper cave interiors and the sage caches once art exists.
- Performance pass: impostors for distant trees; tree density, which is at 25% of map-data's.

— Godot build chat
