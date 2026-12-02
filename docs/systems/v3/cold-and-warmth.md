# Map v3: cold and the warmth ladder

Systems design chat, Nov 30, 2026, night. **Status: PULL for v3 prep** (the build is preparing "region-based danger and cold" without switching maps).
On Map v2 it can be switched on with the v2 ratings in section 2. Data: `cold` in [`data/v3.json`](data/v3.json).

**The idea:** each place has a **Cold** number; you have a **Warmth** number. If your warmth covers the cold, you're fine. If it doesn't,
your **body heat** drains, slowly enough to push in for a while and get back out. Clothing, not walls, decides how far north you can go.

## 1. Warmth (yours)
| Source | Warmth |
|---|---|
| Clothing | the sum of what you wear (table below) |
| Near a fire | fire pit **+25** within 4 m; large campfire **+40** within 6 m |
| Torch in hand | +5 |
| Inside a tent (any) | the tent's warmth (fibre 15, fur 25–35) |
| Food buff **Warm** | +10 (stew, hot food, fat-rich north food), 15 min |
| Rested (bedroll in tent) | +5 for its 20 min |
| Wet | **−15** while wet and for 3 min after (swimming, wading deeper than the knee, rain later) |

**Clothing sets** (head, chest, hands, legs, feet):
| Set | Warmth | Where it's enough (day / night) |
|---|---|---|
| None | 0 | the coast by day |
| Tier 1 (palmetto or bark and reed; sandals) | **14** | coast, swamp and Beech Heart by day; Beech Heart nights need a fire or tent |
| Tier 2 furs (wolf hat, fur mantle, bracers, hide kilt, foot-wraps) | **28** | Lookout and Taylor's by day; their nights with a fire |
| Tier 3 copper scale coat set (fur mantle over scales, fur-lined helmet) | **32** | the routes north by day in mild weather |
| Tier 4 mail and fur mantle set | **36** | the routes north; a cold snap needs a fire |
| **North cold gear** (new, needs the tier 2 sewing kit and North materials) | **60** | the Frozen North by day |
| North cold gear + **musk ox wool linings** | **70** | the ice front by day; nights with fire |
| Fully kitted: linings + **outer fur-out parka** + **wolf ruff** | **83** | the ice front at night without a fire, briefly |

**North cold gear** (each piece also gives the protection of tier 2 furs):
| Piece | Slot | Recipe (sewing kit) | Warmth |
|---|---|---|---|
| Fur hood | head | 1 cured caribou fur + 1 leather + 1 sinew | 8 |
| Caribou parka | chest | 3 cured caribou fur + 2 leather + 3 sinew | 24 |
| Fur mittens | hands | 1 cured fur (any) + 1 sinew | 6 |
| Fur trousers | legs | 2 cured caribou fur + 1 leather + 2 sinew | 12 |
| Mukluks | feet | 1 large hide (sole: **musk ox, bison or stag-moose**) + 1 cured fur + 2 sinew | 10 |
| Musk ox wool lining (×1 per piece, up to 5) | any of the five | 2 musk ox wool + 1 sinew | +2 each (a game material: STRETCH) |
| **Wolf-fur ruff** (optional) | on the hood | 1 cured wolf fur + 1 sinew | +3 |
| **Outer parka, fur out** (optional) | over the caribou parka | 2 cured caribou fur + 1 leather + 2 sinew | +10 |

Metal armour (tier 3–4) counts its fur parts as above; it isn't warmer for being metal.
The set follows recent Arctic caribou clothing (research's review): fur-in parka with a fur-out parka over it for deep cold, a wolf ruff round the hood, mittens not gloves, tough-hide soles. Mammoth hide is too thick to sew: it's for tent covers, shields and mats later.

## 2. Cold (the place)
| Region | Day | Night |
|---|---|---|
| Florida Coast | 0 | 5 |
| Great Swamp | 5 (plus wet) | 15 |
| Beech Heart | 10 | 20 |
| Taylor's flank | 15 | 25 |
| South Lookout plateau | 20 | 30 |
| North Lookout (crater, savanna) | 25 | 35 |
| Routes north (pass, gorge, Long Valley) | 25–35 | 35–45 |
| Frozen North, forest-tundra | 40 | 55 |
| Frozen North, the ice front | 55 | 70 |
| Caves (any region) | 10, always | 10 |

**Modifiers:** ridge crests and the high pass **+5** (wind); **cold snap** (a weather event, routes north and the North, about one in three
in-game days, lasting a day) **+15**; first frost onward, nights **+5** in Beech Heart and north of it.
**Map v2 (if switched on there):** valley 10 / 20, plateau 20 / 30, Taylor's crest 15 / 25.
Night only matters once day and night exist; until then use the day value.

## 3. Body heat (what happens when you push too far)
**Comfort = Warmth − Cold.** Body heat is a hidden 0–100 meter shown as a **thermometer** by the bars.

| | Rule |
|---|---|
| Comfort ≥ 0 | body heat comes back **+0.5/s** (+2/s within a fire's warmth range) |
| Comfort < 0 | body heat falls **0.02 × |comfort| per second**: at −10, 0.2/s (empty in about 8 min); at −30, 0.6/s (about 3 min) |

| Body heat | State | Effects | Tells |
|---|---|---|---|
| 75–100 | fine | – | breath fog when cold > 20 |
| 50–75 | **Chilled** | stamina comes back 20% slower | shiver sound, a faint frost at the screen corners |
| 25–50 | **Cold** | max stamina −30%; no passive healing; move speed −10% | stronger frost, hands shake in view |
| 1–25 | **Freezing** | lose 0.5 health/s; can't sprint | heavy frost, muffled sound, the Sage: *"I have to get warm. Now."* |
| 0 | **Hypothermia** | lose 1 health/s until warmed | – |

- **Warnings:** the first time comfort goes negative in a region, the HUD shows **"Cold here: 35 · Your warmth: 28"** for 5 s. Crossing into a
  region shows its name and a **cold rating** (0–5 snowflakes: 1 per 12 cold, by day).
- **Sleeping** with comfort below 0 isn't allowed ("Too cold to sleep") unless inside a tent with a fire within 4 m.
- **Dying of cold** follows the normal death rules.
- **Fire is the answer:** a fire pit gives +25 at 4 m, which is why the routes north have shelters and why fuel matters there (spruce burns
  2 min per stick; peat 6 min, slow to light).

## 4. Why it works as a gate
With tier 2 furs (28) a player can reach North Lookout by day (25) but feels its nights (35) without a fire; at the routes north (25–35, snaps
+15) the furs run out; in the Frozen North (40+) tier 2 furs drop you to *Cold* in about 3½ minutes and empty in about 7 (at the ice front, about 3): enough for a look, not a stay. **North cold gear** (60–70)
is the key, and it needs North materials, so the first trips north are short raids for caribou fur and musk ox wool, from a fire, then home.
Nothing is ever walled off: a player can always try.

## 5. Asks
- **Build:** the meter, thermometer, region crossing banner, frost and shiver effects; wet status from swimming (the breath-meter work).
- **Creature design:** caribou, musk ox and mammoth as the sources of cold-gear materials; herds moving south in cold snaps (already planned).
- **Art:** north cold gear set (hood, parka, mittens, trousers, mukluks) on the survivor; frost overlay; thermometer icon.
- **Research:** done (claude/research-review-systems-v3.md): soles from musk ox, bison or stag-moose hide; ruff and outer parka added.
