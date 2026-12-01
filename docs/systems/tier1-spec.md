# Seven Sages: Tier 1 systems spec (plants, wood and stone)

Systems design chat, Nov 30, 2026. **Status: PULL. Final for build, numbers are first-pass** (tune in playtest once harvesting works).
Data for the build chat: [`data/tier1.json`](data/tier1.json). Item ids match `godot/scripts/items.gd`; new ids are marked **new**.

Time is **minutes of play** (the save's play clock) until day and night exist. When they do, the build converts with one factor.

---

## 1. How recipes work

- **Cost** is consumed. **Tools** must be in the inventory (hotbar or pack) and are not consumed. **Station** means the player
  must stand within 3 m of it.
- A recipe with **alternatives** (cordage, bedroll) is several rows with the same output. The crafting menu shows each row.
- **Craft time** is a short hold so crafting has weight. Moving cancels it; nothing is lost.
- **Placed** items are crafted into the inventory as a camp piece, then placed from the hotbar like today.

## 2. Tier 1 recipes

| Item | Cost | Tools | Station | Time | Notes |
|---|---|---|---|---|---|
| Hammerstone | 1 stone | – | – | 1 s | The first item. Any loose stone works. |
| **Cordage** (new) | 2 bark strips | – | – | 2 s | The binding in almost every recipe. |
| Cordage | 3 reeds | – | – | 2 s | |
| Cordage | 5 grass | – | – | 3 s | Slow, but grass is everywhere. |
| Digging stick | 1 sapling | hammerstone | – | 3 s | The hammerstone shapes the point. |
| **Fire starter (hand drill)** (new) | 2 sticks + 1 bark strip | – | – | 3 s | 5 uses, then it's gone. |
| Fire pit | 6 stones + 4 sticks | – | placed | 4 s | Starts with those 4 sticks as fuel. |
| Torch | 1 stick + 1 bark strip + 2 reeds | – | – | 2 s | Unlit when made. |
| Wooden pike (id `wooden_spear`) | 1 sapling | hammerstone | **lit fire pit** | 8 s | Shape the point, then fire-harden it. Melee only. |
| **Throwing spear** ×2 (new) | 1 sapling | hammerstone | **lit fire pit** | 8 s | Short and light; stacks 4. Thrown (hunting-tier1.md). |
| Hafted hammerstone | 1 hammerstone + 1 stick + 2 cordage | – | – | 4 s | Consumes the bare hammerstone. |
| Gourd water carrier | 1 gourd + 1 cordage | hammerstone | – | 3 s | The hammerstone opens the gourd. |
| Shredded-bark kilt | 4 bark strips + 1 cordage | – | – | 5 s | |
| Reed and bark-fibre cape | 6 reeds + 2 bark strips + 2 cordage | – | – | 6 s | |
| Plaited fibre sandals | 4 grass + 1 cordage | – | – | 4 s | |
| Reed bedroll | 8 reeds + 2 cordage | – | – | 5 s | |
| Reed bedroll | 12 grass + 2 cordage | – | – | 6 s | Same item; grass takes more. |
| Fibre tent | 4 saplings + 10 reeds + 4 cordage | digging stick | placed | 8 s | The digging stick sets the frame. |

**Changes from the placeholders in `items.gd`:** cordage, fire starter, gourd and the throwing spear are new items; the wooden spear is renamed the Wooden Pike (same id); every recipe above replaces its placeholder.
The fire pit drops from 8 stones to 6; the spear now needs the lit fire pit.

**What a full kit costs** (one of each, cordage from reeds): 6 saplings (7 with a pair of throwing spears), 8 stones, 8 sticks, 8 bark strips, 65 reeds (26 direct + 13 cordage), 4 grass, 1 gourd.
The starting area's 8 reed clumps give 48 reeds, so the player has to range out to streams or use grass and bark for cordage. That's 20–30 minutes of play for the whole kit, by design.

### Fire

| | Value |
|---|---|
| Fire pit fuel | 1 stick = 4 min burn. Holds up to 8 sticks (32 min). E with sticks in hand adds one. |
| Lighting a pit | Fire starter in hand, LMB on the pit: 3 s, uses 1 charge. Needs at least 1 stick of fuel. |
| Torch burn | 8 min. Light it at a lit fire pit (E with the torch in hand) or with the fire starter (1 charge). |
| Putting a torch away | Moving it to the pack puts it out and keeps its remaining time. A burnt-out torch is gone. |
| A pit that runs out | Goes out (unlit, embers model if art has one). Add fuel and relight. |
| Fire starter | 5 charges, shown as a durability bar. |

Warmth and light ranges stay as `items.gd` has them (fire pit 25 warmth, 10 m light; torch 14 m). Cold stays off.

## 3. Gatherables and regrowth

Two kinds:
- **Pickups** lie loose on the ground. Taking one takes the whole thing (E). Some respawn at the same seeded spot.
- **Nodes** are living or fixed sources with **charges**. Each charge gives a yield. Charges come back one at a time.

### General rules
1. **Timers run on play time** and are saved. Each taken pickup or spent charge stores the play time it was taken.
2. **No pop-in:** something only reappears when its timer is done **and** the player is more than 30 m away
   (or it's in a cell being spawned in). Never in front of the player.
3. **Building over** a pickup or node (the camp piece's footprint plus 0.3 m) **hides** it. It doesn't give the player anything.
   When the piece is packed up (X) or destroyed, the hidden things start their normal full regrow timer from that moment.
   (Joe's rule: they come back if the building goes. Going with "grow back" rather than "pop back"; if he wants it instant, set the timer to 0.)
4. **State is only stored for things that have been touched**, keyed by cell and index (as pickups do now), so the
   190k trees and the grass cards cost nothing until used.
5. **Full inventory:** the yield drops on the ground at the player's feet as a pickup.

### Gatherable table

| Source | Kind | Gather with | Charges | Yield per charge | Regrows | Where |
|---|---|---|---|---|---|---|
| **Grass tuft** | node | hand (E), 0.6 s | 1 | 2 grass | 20 min | Every grass and sedge card in reach (openings, plateau savanna, marsh, bottomland). Sedge gives grass too. |
| Reed clump | node | hand (E), 1 s | 3 | 2 reeds | 1 charge / 10 min | Stream edges, swamps, the Summerville Bottoms; 8 at the start. |
| Standing sapling | node | chop | 1 | 1 sapling + 2 sticks | 40 min | Forest edges and openings (see hand-back below). |
| Bark, standing tree | node | chop | 3 | 1 bark strip | 1 charge / 20 min | Beech, oak, hophornbeam, hemlock, white pine, snags. The trunk shows a stripped patch while it has no charges. |
| Bark, fallen log | node | chop | 4 | 1 bark strip | never | Mossy logs; the 3 start-area bark spots. |
| Sticks, fallen log | node | hand (E), 1 s | 1 | 2 sticks | 30 min | Any mossy log. |
| **Pitch** (new, for tier 2) | node | chop | 2 | 1 pitch | 1 charge / 30 min | White pine and hemlock only. |
| Loose stick | pickup | hand (E) | – | 1 stick | 30 min, same spot | Under trees (pickup density map). |
| Loose stone | pickup | hand (E) | – | 1 stone | never | Everywhere; 96k on the map. |
| **Gourd vine** (new) | node | hand (E), 1 s | 2 | 1 gourd | 1 charge / 45 min | Wet ground by streams (see hand-back). Ripe in fall. |
| Loose chert nodule | pickup | hand (E) | – | 1 chert | never | Nodule sites. |
| Creek chert nodule | pickup | hand (E) | – | 1 chert | 60 min, same spot | In stream channels ("the creek washes out new ones"). |
| Chert quarry | node | hammer | 6 | 1 chert | 1 charge / 15 min | The quarry sites. |
| Loose clay lump | pickup | hand (E) | – | 1 clay | never | As now. |
| Clay bed | node | dig, **flint digger only** (tier 2) | ∞ | 1 clay | – | Clay beds. The digging stick can't, per the gear plan. |
| Sky-iron fragment | pickup | hand (E) | – | 1 soft iron | never | The 34 fragments. |

**Food and medicine plants** come from the plant research chat. They'll use the same node shapes: a **bush** (hand, charges, regrows),
a **root patch** (dig with the digging stick, 1 charge, regrows slowly) and a **nut tree** (hand, picked up from the ground under it:
beech mast, acorns, hickory, which fits the fall setting). They go in once that list lands.

## 4. Harvesting rules

**Hand gathering** is E: no stamina, a short hold, no tool. **Tool harvesting** is LMB: swing at the node within the tool's reach.

Each node has **work** per charge for one **action**. Each hit adds the tool's **power** for that action. When the work is reached,
one charge drops. Hits per charge = work ÷ power, rounded up.

| Tool | Chop | Hammer | Dig | Reach | Stamina per swing | Against creatures |
|---|---|---|---|---|---|---|
| Bare hands | – | – | – | 1.2 m | 3 | 2 damage (a punch) |
| Hammerstone | 3 | 3 | – | 1.6 m | 6 | 6 damage |
| Hafted hammerstone | 6 | 6 | – | 2.0 m | 8 | 10 damage |
| Digging stick | – | – | 3 | 1.8 m (to the ground) | 4 | **None.** It digs and hoes; it doesn't fight. |
| Wooden pike | – | – | – | 2.6 m | 10 | 14 damage (thrust) |
| Throwing spear | – | – | – | 1.6 m | 5 | 6 damage (jab); thrown in hunting-tier1.md |
| Torch | – | – | – | 1.4 m | 4 | 3 damage (combat is for creature design) |

| Node | Action | Work per charge | Hammerstone | Hafted |
|---|---|---|---|---|
| Standing sapling | chop | 12 | 4 hits | 2 hits |
| Bark, standing tree or log | chop | 6 | 2 hits | 1 hit |
| Pitch | chop | 6 | 2 hits | 1 hit |
| Chert quarry | hammer | 9 | 3 hits | 2 hits |
| Root patch (later) | dig | 3 | – | – (digging stick: 1 hit) |

**Rules**
- **Wrong tool:** the swing still happens and costs stamina, nothing is harvested, and the HUD says what's needed:
  "Needs something that chops." Same wording for hammers and digs.
- **Out of stamina:** can't swing until stamina is back above the swing's cost.
- **Partial work** on a node is kept for 30 s, then resets (so you can't chip at a tree once an hour).
- **Feedback:** chips or dust on each hit, the yield message on each charge ("+1 bark strip"), and the node's look changes when it's empty
  (stripped trunk, cut stump on the sapling spot, flattened grass).
- **Digging stick** (Joe): LMB is a downward dig at the ground point in front, not a swing at things. On a creature it does nothing.
  It also sets the tent frame (tent recipe tool). Hoeing, planting and tubers use it once food plants exist.
- The hafted hammerstone costs more stamina per swing but half the swings, so it's about **a third cheaper** per charge. That's its point.

### Felling trees: decided (Joe, Nov 30)
**Flint axe only** (tier 2). Tier 1 cuts saplings and strips bark; the hammerstones can't fell trees. Numbers are in tier2-spec.md.

### Throwing and hunting
The pike, the throwing spear, thrown stones and hit zones are in [hunting-tier1.md](hunting-tier1.md).

## 5. Survival numbers (as built, unchanged)

Kept as `game_state.gd` has them; the only additions are the swing costs above.
Health 100; stamina 100, comes back at 25/s after 1 s, sprint 12/s, jump 8; water lasts about 40 min, at zero you slowly lose health;
falls over 4 m hurt. Cold (warmth) stays written but off.

## 6. Hand-backs (not systems design)

- **Map data:** gourd vines on wet ground near streams and springs (a few hundred; one by Beech Spring at the start).
  Until then, the build can spawn them in the bottomland thicket zone along streams.
- **Map data or build:** a standing-sapling layer. The build can use the young-beech scatter instances near openings and edges if they're dense enough.
- **Art:** a stripped-bark trunk decal, a cut sapling stump, a flattened grass card, an unlit fire pit with embers, a hand drill, a cordage coil, a gourd (whole).
- **Build:** everything in sections 2–4; `data/tier1.json` has it as data.
