"""Seven Sages, Map v3 "The Long Walk North": creature design additions. DO NOT PULL into the build until the switch.

Map v2 (live) keeps creatures/chattooga_creatures.json. This writes creatures/v3/v3_creatures.json and
creatures/v3/*.md. Species and rules from the v2 spec carry over unless a v3 rule here replaces them.

Run: python3 creatures/v3/build_v3_spec.py
Units as in v2: metres, seconds, m/s; damage and hp on the build's weapon scale (player 100 hp).
Sources for which animals: research's claude/map-v3-factcheck.md (Florida Rancholabrean fauna, Big Bone Lick).
"""
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent

# --------------------------------------------------------------------------------------------
# 1. New species: coast and swamp (north comes next)
# --------------------------------------------------------------------------------------------
NEW = {}

NEW["giant_tortoise"] = dict(
    name="Giant tortoise (Hesperotestudo crassiscutata)", tag="REAL (Little Salt Spring, about 13,000-12,000 years ago)",
    regions=["coast"], zones="sand scrub, prairie openings, near springs", group=[1, 3],
    true_size="shell 1.2 m long, 0.6 m tall", size_class="large",
    social="scattered singles or two or three in the scrub", role="slow big prey (the tutorial's first big kill)",
    active="day, in the warm hours", speeds={"walk": 0.25, "run": 0.35, "accel_s": 1.0},
    alert_m=15, flee_m=0, alert_hold_s=[1, 2],
    on_notice="pulls its head and legs into the shell and stays put",
    flee="doesn't flee; withdraws, then plods on 20-40 s after the player leaves",
    defend="none: the shell is its defence",
    attack=None, hp=160,
    hunt="Withdrawn, only the shell can be hit. Flip it: E with a sapling or digging stick as a lever, 4 s (a crouch-and-heave). On its back it can't move and its underside takes full damage: two or three spear thrusts. Little Salt Spring has a giant tortoise killed with a sharpened wooden stake, so this is the real thing",
    hit_zones="chelonian",
    drops={"meat": [20, 28], "fat": [3, 4], "tortoise_shell_large": [1, 1], "bone": [4, 4]},
    materials="shell: a big bowl, a roasting dish over coals, a water basin at camp",
    anchors=["sand scrub", "spring", "prairie opening"], staged_max_m=35, flushable=False,
    anims={"P1": ["idle", "walk", "withdraw (into the shell, then a held loop)", "death"], "P2": ["graze (browse low plants)", "emerge", "on_back (flipped, legs paddling)"], "P3": ["hit (withdraw sharply)"]},
    combat=[("withdraw", "react", "its hit and alert reaction: head and legs in, 0.5 s"), ("on_back", "loop", "after a flip: rocking, legs paddling")],
)
NEW["gopher_tortoise"] = dict(
    name="Gopher tortoise", tag="REAL",
    regions=["coast", "swamp (dry sand islands)"], zones="sandhill and scrub, dry sand ridges", group=[1, 2],
    true_size="shell 0.3 m long", size_class="small",
    social="alone, each at its own burrow", role="small prey, hand-catch",
    active="day", speeds={"walk": 0.25, "run": 0.4, "accel_s": 0.5},
    alert_m=12, flee_m=8, alert_hold_s=[0, 1],
    on_notice="stops, then turns for its burrow",
    flee="heads for its burrow (usually within 15 m); safe once inside",
    defend="none", attack=None, hp=10,
    hunt="Pick it up by hand (E) before it reaches the burrow. A deadfall set at a burrow mouth catches it overnight. The burrows are landmarks: cottontails use them too",
    hit_zones="chelonian",
    drops={"meat": [2, 2], "tortoise_shell_small": [1, 1]},
    materials="small shell: a scoop or dish; a rattle",
    anchors=["burrow (map data: burrows as POIs on dry sand)"], staged_max_m=20, flushable=True,
    anims={"P1": ["idle", "walk", "withdraw", "death"], "P2": ["graze"], "P3": ["dig (at the burrow mouth)"]},
    combat=[("withdraw", "react", "as the giant tortoise")],
)
NEW["alligator"] = dict(
    name="American alligator", tag="REAL",
    regions=["coast (marked water only)", "swamp"], zones="marked deep water: dark, still pools and sloughs; banks beside them", group=[1, 1],
    true_size="3.5 m long, 0.5 m tall", size_class="large",
    social="alone; several may share a big slough, each 40 m+ apart", role="water ambush predator",
    active="basks on banks by day; hunts at dusk and night",
    speeds={"walk": 0.8, "run": 4.0, "lunge_burst_s": 2, "swim": 1.5, "swim_burst": 5.0, "accel_s": 0.2},
    alert_m=30, flee_m=0, alert_hold_s=[3, 3],
    on_notice="on a bank: raises its head, gapes and hisses for 3 s, then slides into the water (most of the time) or lunges if the player is between it and the water within 4 m",
    flee="slides into the water and submerges; resurfaces 20-40 m away after 30-60 s",
    defend="on land it never follows more than 8 m from the water",
    attack={"damage": 30, "cooldown_s": 3, "who": "a player wading or swimming in marked deep water within 6 m of a submerged gator, after the 3 s warning; or one who corners it on the bank. Then it holds and drags: 10 every 1.5 s for up to 4 s; any hit breaks the hold, a head hit always does"},
    warning="3 s, always: a wake heading for the player and bubbles (audible within 10 m), then it surfaces with a hiss (audible 15 m) before the strike. Its eyes and snout show above the water at dusk",
    ambush_rule="only in deep water that map data marks and the build makes readable: dark, still water edged with sedge, with slide marks and a basking bank nearby. Shallow, clear or running water (springs, fords, the spring run, causeway shallows) never has a gator under it",
    hp=200, hit_zones="crocodilian",
    drops={"meat": [14, 18], "fat": [3, 3], "hide_gator": [1, 1], "teeth_claws": "teeth 20", "bone": [4, 4]},
    materials="gator hide: the toughest leather in the south (shields, armour panels, sandal soles, waterproof pouches); teeth for ornaments and trade",
    anchors=["marked deep water", "basking bank"], staged_max_m=50, flushable=False,
    anims={"P1": ["idle (bask)", "walk (high walk)", "swim", "death"], "P2": ["alert_gape_hiss", "slide_into_water", "submerge / surface", "attack_lunge"], "P3": ["hold_drag (loop, on the player)", "hit"]},
    combat=[("wake_bubbles", "warning", "a wake and bubbles moving toward the player, 3 s (an effect plus a slow swim)"),
            ("surface_hiss", "warning", "0.5 s mouth-open hiss as it surfaces"),
            ("attack_lunge", "attack", "1.0 s, hit at 0.4, reach 2.5"),
            ("hold_drag", "loop", "jaws closed on the player, 10 every 1.5 s"),
            ("hit", "react", "0.5 s, releases the hold"),
            ("alert_gape_hiss", "warning", "on a bank, 3 s")],
)
NEW["tundra_swan"] = dict(
    name="Tundra swan", tag="REAL (winter visitor)",
    regions=["coast (the blue spring and lagoons)", "swamp (open water)", "Long Valley ponds on the way"], zones="open water and marsh", group=[6, 40],
    true_size="1.3 m long, wingspan 2 m", size_class="small",
    social="flocks on open water; families inside the flock", role="wary prey; a spectacle",
    active="day; only in cold months and cold snaps (see migration)",
    speeds={"walk": 0.8, "swim": 1.2, "fly": 16.0, "accel_s": 0.4},
    alert_m=70, flee_m=50, alert_hold_s=[2, 4],
    on_notice="necks up, loud calling across the flock",
    flee="the flock runs across the water, wings beating, and lifts off (a 1.5 s take-off run), circles once and lands 300-600 m away",
    defend="none", attack=None, hp=12,
    hunt="Hard with a thrown spear: you need to get within 30 m across open water. Tier 2 arrows and darts reach; swamp nets strung across a flight line at dusk catch them",
    hit_zones="bird_large",
    drops={"meat": [4, 5], "feathers": [10, 12], "down": [2, 2], "bone": [1, 1]},
    materials="the best flight feathers for fletching; down for linings (warmth for the cold ladder); wing bones for awls and whistles",
    anchors=["open water", "spring pool"], staged_max_m=140, flushable=False,
    anims={"P1": ["idle (floating)", "swim", "fly", "death"], "P2": ["takeoff_run (running on water)", "land (splash-down)", "graze (dabble, head under)"], "P3": ["alert (necks up, calling)", "walk (on a bank)"]},
    combat=[("hit", "react", "0.3 s wing flap")],
)
NEW["pampathere"] = dict(
    name="Pampathere (Holmesina)", tag="REAL for Florida, STRETCH for 12,500 years ago",
    regions=["coast", "swamp edge"], zones="prairie openings, scrub edges, marsh edges", group=[1, 2],
    true_size="1.9 m long, 0.9 m tall", size_class="large",
    social="alone or a pair", role="armoured grazer, defensive when cornered",
    active="dusk and day", speeds={"walk": 1.0, "run": 3.0, "accel_s": 0.5},
    alert_m=25, flee_m=12, alert_hold_s=[1, 2],
    on_notice="lifts its head, sniffs",
    flee="trundles to brush 30-60 m away",
    defend="cornered within 3 m: rears slightly and swipes with its digging claws",
    attack={"damage": 12, "cooldown_s": 2.5, "who": "cornered only, after a 3 s huff and claw-scrape warning"},
    hp=150, hit_zones="cingulate",
    drops={"meat": [16, 22], "fat": [3, 3], "scutes": [1, 1], "bone": [4, 4]},
    materials="a set of shell scutes: armour plates and ornaments (systems design: a later tier); claws",
    anchors=["prairie opening", "scrub edge"], staged_max_m=60, flushable=False,
    anims={"P1": ["idle", "walk", "run", "death"], "P2": ["graze", "alert", "hit", "attack_swipe"], "P3": ["dig"]},
    combat=[("huff_scrape", "warning", "3 s huff with a foreclaw scraping the ground"), ("attack_swipe", "attack", "0.9 s, hit at 0.5, reach 1.3"), ("hit", "react", "0.5 s")],
)
NEW["glyptodont"] = dict(
    name="Glyptodont (Glyptotherium floridanum)", tag="REAL for Florida, STRETCH for 12,500 years ago",
    regions=["coast (the set piece)"], zones="prairie and marsh edge near the swamp", group=[1, 1],
    true_size="3 m long, 1.5 m tall", size_class="megafauna",
    social="alone; one or two on the whole coast", role="neutral armoured giant: a set piece to watch, not a tier 1 hunt",
    active="day", speeds={"walk": 0.6, "run": 2.0, "accel_s": 1.2},
    alert_m=30, flee_m=0, alert_hold_s=[3, 5],
    on_notice="stops grazing, turns its rear and tail toward the player",
    flee="doesn't flee; carries on grazing if left alone",
    defend="the tail: if the player comes within 4 m of its rear or side, it lifts and shakes its ringed tail with a huff for 3 s, then swings",
    attack={"damage": 35, "cooldown_s": 4, "who": "only within 4 m of its rear or side, after the 3 s warning; knocks the player down"},
    hp=700, hit_zones="cingulate (shell x0.3 to points)",
    drops={"meat": [60, 80], "fat": [8, 10], "carapace": [1, 1], "bone": [8, 8]},
    materials="the carapace: a roof or shelter shell (a set piece: an old empty carapace as a ready-made shelter on the coast, for map data to place; STRETCH), shield blanks",
    anchors=["prairie opening near the swamp edge"], staged_max_m=150, flushable=False,
    anims={"P1": ["idle", "walk", "death", "graze"], "P2": ["tail_warning (lift and shake)", "attack_tail_swing", "turn_in_place (rear to the threat)"], "P3": ["hit"]},
    combat=[("tail_warning", "warning", "3 s tail lift, shake and huff"), ("attack_tail_swing", "attack", "1.4 s, hit at 0.8, reach 3 behind and to the sides, knockdown"), ("hit", "react", "0.6 s")],
)
NEW["manatee"] = dict(
    name="West Indian manatee", tag="REAL (Pleistocene Florida)",
    regions=["coast (the blue spring run)"], zones="the clear spring run and spring pool", group=[1, 3],
    true_size="3 m long", size_class="megafauna",
    social="1-3 together in the warm spring water", role="watch only (Joe): not a target",
    active="any", speeds={"swim": 0.3, "swim_away": 1.0, "accel_s": 2.0},
    alert_m=6, flee_m=3, alert_hold_s=[0, 0],
    on_notice="nothing much; a player swimming within 3 m makes it drift slowly away",
    flee="drifts off at 1 m/s and settles again 20-30 m on",
    defend="none", attack=None, hp=None,
    hunt="Not huntable: no hit zones, and thrown spears pass through without effect (lore can give the reason). It counts as a sighting and surfaces with an audible breath every 3-5 min, a sound cue to look",
    hit_zones="none",
    drops={}, materials="none",
    anchors=["spring run"], staged_max_m=40, flushable=False,
    anims={"P1": ["drift (loop)", "surface_breathe"], "P2": ["turn", "swim_away"], "P3": []},
    combat=[],
)

# Proposals from research's fact-check that fit the coast and swamp (not in the kickoff list; art cost).
OPTIONAL_NEW = [
    ("giant_box_turtle", "Giant box turtle (Terrapene putnami)", "coast", "hand-catch food, like the box turtle proposal; shell scoop. REAL"),
    ("capybara", "Capybara (Neochoerus)", "swamp edge", "a herd grazer on the marsh edge: alien and memorable; easy tier 1 meat. REAL (Florida Rancholabrean)"),
    ("bobwhite", "Bobwhite quail", "coast", "covey flushes underfoot in the scrub: the coast's flush animal. REAL"),
]

# Map v2 species that live in the coast and swamp too
CARRY_INTO_SOUTH = {
    "coast": ["white_tailed_deer", "wild_turkey", "cottontail", "gray_fox", "beautiful_armadillo", "passenger_pigeon (flyovers)"],
    "swamp": ["tapir", "giant_beaver", "flat_headed_peccary", "white_tailed_deer", "cottontail", "jaguar (sloughs and dry islands)", "dire_wolf (packs of 2-3, dry islands)"],
}

HIT_ZONES_NEW = {
    "chelonian": "shell (top and sides) x0.25 to points and stones, x0.5 to blunt; head, neck and legs x1.5 / x1 but only when out (alert or hit pulls them in); flipped, the underside is the body (x1)",
    "crocodilian": "armoured back x0.6 to points; flanks and belly x1; the neck just behind the head is the vital zone (x2); head x1 (thick skull); legs x0.6; tail x0.5",
    "cingulate": "as the v2 armadillo: shell over the top half x0.6 to points and stones (glyptodont x0.3); head, legs and the flank below the shell edge x1; a small vital zone behind the front leg below the shell edge x2",
}

# --------------------------------------------------------------------------------------------
# 2. Danger by region and act (replaces v2's play-time phases in v3)
# --------------------------------------------------------------------------------------------
REGIONS_V3 = [
    {"region": "Coast", "act": 1, "danger": "1 -> 2", "density": 1.2, "predator_share_max": 0.0,
     "predators": "no land predators at all; alligators only in marked deep water; a gray fox now and then",
     "packs": "none", "notes": "prey-rich and readable: tortoises, turkeys, deer, cottontails, swans in cold months, the manatee"},
    {"region": "Great Swamp", "act": 2, "danger": "3", "density": 1.0, "predator_share_max": 0.25,
     "predators": "alligators in marked water; jaguar ambush at sloughs and on dry islands, never on a causeway; dire wolf packs of 2-3 on dry islands",
     "packs": "2-3", "notes": "causeways are safe lanes: predators x0.3 within 30 m of a causeway's centre line; hostile humans are the drowned village's (not creature design's)"},
    {"region": "Beech Heart", "act": 3, "danger": "1 -> 2", "density": 1.3, "predator_share_max": 0.10,
     "predators": "dire wolf packs of 2-3 anywhere; no jaguar ambush and no short-faced bear",
     "packs": "2-3", "notes": "home: deer, elk, turkey, mastodons at the Lick, trade camps"},
    {"region": "South Lookout (copper caves)", "act": 4, "danger": "3", "density": 0.9, "predator_share_max": 0.25,
     "predators": "dire wolf packs of 4-6; peccaries and black bears in caves",
     "packs": "4-6", "notes": "tier 3 expedition"},
    {"region": "Pigeon Mountain", "act": 4, "danger": "3-4", "density": 0.9, "predator_share_max": 0.30,
     "predators": "dire wolf packs of 4-6; jaguar on the bluffs; caribou on top in cold snaps",
     "packs": "4-6", "notes": ""},
    {"region": "North Lookout (Sky-Iron Crater)", "act": 4, "danger": "4", "density": 0.8, "predator_share_max": 0.35,
     "predators": "dire wolf packs of 4-8; short-faced bear",
     "packs": "4-8", "notes": "tier 4 expedition; caribou"},
    {"region": "Taylor's flank (ochre, hematite)", "act": 4, "danger": "2 early, 3 late", "density": 1.0, "predator_share_max": 0.15,
     "predators": "dire wolf packs of 2-3 on the ochre beds; 4-6 near the smelter site",
     "packs": "2-3 / 4-6", "notes": "ochre is an early, gentle reason to visit"},
    {"region": "Long Valley (overland route north)", "act": 4, "danger": "3-4", "density": 1.0, "predator_share_max": 0.30,
     "predators": "dire wolf packs of 4-6 following migrating herds",
     "packs": "4-6", "notes": "the main migration corridor; cold snaps"},
    {"region": "West pass (high route north)", "act": 4, "danger": "4", "density": 0.7, "predator_share_max": 0.35,
     "predators": "dire wolf packs of 4-8; short-faced bear", "packs": "4-8", "notes": "cold"},
    {"region": "The gorge (short deadly route north)", "act": 4, "danger": "5", "density": 0.6, "predator_share_max": 0.45,
     "predators": "short-faced bear dens; jaguar on ledges; packs of 4-8", "packs": "4-8", "notes": "dangerous on purpose: the fast way pays in risk"},
    {"region": "Frozen North", "act": 5, "danger": "5", "density": 1.0, "predator_share_max": 0.35,
     "predators": "dire wolf packs of 4-8; short-faced bears", "packs": "4-8", "notes": "mammoth, musk ox, stag-moose, horse, bison, caribou, mastodon (species spec next)"},
]

FIRST_VISIT_RULE = ("Entering a region of danger 3+ for the first time: for the first 10 minutes there, predators x0.5, and the first predator "
                    "met in that region is staged readable (seen at 50-90 m, then moving off). After that the region's normal rules apply. "
                    "This replaces v2's play-time 'introduction' phase")

OPENING_V3 = {
    "coast_waking": [
        "Waking at the blue spring: no predators within 400 m of the waking site, ever (the spring run's marked gator pool sits downstream, out of sight of it).",
        "First minutes: life in view. Swans or wading birds lift off the spring (cold months: swans); a gopher tortoise crossing the sand 15-20 m off; the manatee in the run (a breath to look at).",
        "Prey-only director, nudging at 60 s, with working flushes, as in v2's calm phase.",
        "First hunt (systems design's tutorial step): gopher tortoises picked up by hand, then a staged cottontail or bobwhite flush for the first throw.",
        "First big kill: a giant tortoise staged near the player's camp once they have a spear and a lever (the flip).",
        "The armoured giants: a pampathere grazing a prairie opening, and the glyptodont as the set piece near the swamp edge (watch it, don't crowd it).",
        "First danger, readable and avoidable: a basking alligator by marked water. It raises its head, hisses and slides in. The lesson: dark still water is gator water. It never leaves the water to chase.",
    ],
    "swamp_edge": [
        "The gentle wolf pair moves here from v2's minute 25-35: the first time the player approaches the swamp edge from the coast, a howl, then two young dire wolves cross open marsh 60-90 m off, follow at 40-60 m and keep off fire and torches (all v2 pair rules).",
        "From the causeway's first stretch: a gator's eyes in a slough beside it, and a jaguar glimpse on a dry island (slinking away).",
    ],
    "beech_heart_arrival": [
        "v2's Great Beech opening becomes 'arriving at the base': does at a spring as the player arrives, turkeys under the Great Beech, mastodons at the Lick seen from rising ground.",
        "Packs of 2-3 only; no new predator introduction needed here (the player met wolves at the swamp edge).",
    ],
}

SPRINGS_V3 = ("v2's spring rules stay data-driven and apply to whatever springs map data places (200 m hubs, 2 groups each, pairs under 800 m "
              "share a hub). New: the coast's blue spring is the waking site (no predators within 400 m, the manatee, swans in cold months, "
              "tortoises around it). Resident groups are chosen per region: coast springs get tortoises and deer, Beech Heart springs deer and elk, "
              "the north's lick (the Big Bone Lick model) gets mammoths and mastodons")

WOLF_RULES_V3 = ("v2's 'packs of 2-3 within 2 km of the Great Beech' becomes per-region pack sizes (table above): 2-3 in the swamp, Beech Heart and on "
                 "Taylor's ochre beds; 4-6 on South Lookout, Pigeon, the Long Valley and Taylor's smelter site; 4-8 on North Lookout, the west pass, the gorge "
                 "and the north. None on the coast. Warnings, the attacker cap of 2, fire and torch rules and break-offs carry over everywhere")

# --------------------------------------------------------------------------------------------
# 3. Herd migration along the ladder
# --------------------------------------------------------------------------------------------
MIGRATION = {
    "climate_states": "systems design's cold system: normal, cold snap, warm spell. Creature design reads the current state",
    "corridors": ["the Long Valley (main)", "the west pass", "the meltwater river line"],
    "species": {
        "caribou": {"normal": "North Lookout, Pigeon top, the north", "cold_snap": "down the Long Valley into Beech Heart's north edge and the mesa tops", "warm_spell": "the north only"},
        "mammoth": {"normal": "the north", "cold_snap": "the Long Valley and its lick", "warm_spell": "the north only"},
        "musk_ox": {"normal": "the north", "cold_snap": "the Long Valley's north half", "warm_spell": "the north only"},
        "horse_and_bison": {"normal": "the north and the Long Valley's open ground", "cold_snap": "down to the Long Valley's south end", "warm_spell": "the north"},
        "elk": {"normal": "Beech Heart and the mesas", "cold_snap": "Beech Heart lowlands", "warm_spell": "up onto the mesas"},
        "tundra_swan": {"normal": "the swamp's open water (cold months)", "cold_snap": "the coast's blue spring and lagoons as well", "warm_spell": "gone north"},
    },
    "how": [
        "When the state changes, spawn weights shift over 10 minutes of play, not at once.",
        "Stage 1-2 migration columns along an active corridor over the next 20 minutes: a herd filing along a trail at a walk, an event worth seeing and following.",
        "Predators follow the herds: dire wolf packs x1.5 along an active corridor while a migration is on. Risk and reward.",
        "A migrating herd is the easiest place to hunt caribou and, later, mammoth.",
        "Expeditions get a timing choice: go north in a warm spell (fewer herds, milder) or follow the herds in a cold snap (more meat and hides, more wolves, colder).",
    ],
}

# --------------------------------------------------------------------------------------------
# 4. Swamp stealth: fog and cane
# --------------------------------------------------------------------------------------------
STEALTH = {
    "fog": "in swamp fog, sight-based noticing x0.6 for animals (and the player sees less too). It stacks with the v2 sight and crouch factors",
    "cane": "crouched in a canebrake x0.5 (denser than grass, which is x0.7); standing in cane x0.8",
    "wading": "walking through water deeper than 20 cm is loud: x1.3. Crouch-wading slowly is x0.8",
    "alligator": "fog doesn't hide the player from a gator (it feels the water), but its warning is a sound: bubbles at 10 m, the hiss at 15 m",
    "jaguar": "fog helps the jaguar as well. To keep it fair: no jaguar ambush within 40 m of a causeway, fog or not",
}

# --------------------------------------------------------------------------------------------
# 5. Animal materials by region (for shared job 2, systems design leads)
# --------------------------------------------------------------------------------------------
REGION_MATERIALS = [
    ("Coast", "giant tortoise shell (bowls, roasting dish), gopher tortoise shell (scoops), tundra swan feathers and down (cold months), pampathere scutes, gator hide and teeth (marked water)"),
    ("Great Swamp", "gator hide and teeth (the main source), giant beaver incisors and pelt, tapir hide, swan feathers and down"),
    ("Beech Heart", "the staples: deer hide, sinew, antler and bone; elk hide; turkey feathers; wolf fur; mastodon ivory at the Lick"),
    ("Mesas and Taylor's", "bear fur (black bear on South Lookout, short-faced bear on North Lookout), caribou fur in cold snaps, peccary tusks"),
    ("Frozen North", "musk ox wool (the warmest, for top-tier cold gear), mammoth hide and ivory, bison robes, horse hair (cordage) and hide, stag-moose antler (big hafts and tools); species spec next"),
]


def build():
    out = {
        "about": "Map v3 creature design. DO NOT PULL until the build switches to v3. Map v2 keeps creatures/chattooga_creatures.json; its species and rules carry over unless replaced here.",
        "date": "2026-11-30",
        "new_species": NEW,
        "optional_new": [{"id": a, "name": b, "where": c, "why": d} for a, b, c, d in OPTIONAL_NEW],
        "v2_species_in_the_south": CARRY_INTO_SOUTH,
        "hit_zones_new": HIT_ZONES_NEW,
        "regions": REGIONS_V3,
        "first_visit_rule": FIRST_VISIT_RULE,
        "opening": OPENING_V3,
        "springs": SPRINGS_V3,
        "wolf_rules": WOLF_RULES_V3,
        "migration": MIGRATION,
        "stealth": STEALTH,
        "region_materials": [{"region": a, "animal_materials": b} for a, b in REGION_MATERIALS],
    }
    for sid, r in NEW.items():
        r["combat"] = [{"clip": c, "kind": k, "what": w} for c, k, w in r["combat"]]
    (HERE / "v3_creatures.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    write_docs(out)
    print("wrote v3_creatures.json and v3 docs,", len(NEW), "new species")


def write_docs(out):
    G = "<!-- Generated by creatures/v3/build_v3_spec.py. DO NOT PULL into the build until the switch to Map v3. -->\n\n"
    # ---------- species
    L = [G, "# Map v3: coast and swamp species\n\n",
         "Kickoff list (`claude/map-v3-kickoff.md`), with research's tags from `claude/map-v3-factcheck.md`. Same model as Map v2 (`creatures/behavior.md`): notice range × speed × sight, the alert pause, herd alarm, bleeding, hit zones and the unaware bonus, 3 s warnings, acceleration.\n\n",
         "| Animal | Where | Size | Role | Notices / flees | Speed (0 → top) | Danger | HP |\n|---|---|---|---|---|---|---|---|\n"]
    for sid, r in out["new_species"].items():
        sp = r["speeds"]
        top = sp.get("run", sp.get("fly", sp.get("swim_away", sp.get("swim"))))
        dmg = "none" if not r["attack"] else f"{r['attack']['damage']}"
        L.append(f"| {r['name']} | {', '.join(r['regions'])} | {r['size_class']} ({r['true_size']}) | {r['role']} | {r['alert_m']} m / {str(r['flee_m']) + ' m' if r['flee_m'] else 'doesn’t flee'} | {top} m/s ({sp['accel_s']} s) | {dmg} | {r['hp'] if r['hp'] else '—'} |\n")
    for sid, r in out["new_species"].items():
        L.append(f"\n## {r['name']}\n\n*{r['tag']}.* Group {r['group'][0]}–{r['group'][1]}; {r['zones']}.\n\n")
        L.append(f"- **Social:** {r['social']}.\n- **Active:** {r['active']}.\n- **When it notices you:** {r['on_notice']}.\n- **Flight:** {r['flee']}.\n")
        if r.get("defend") and r["defend"] != "none":
            L.append(f"- **Defends:** {r['defend']}.\n")
        if r["attack"]:
            L.append(f"- **Attack:** {r['attack']['damage']} damage, every {r['attack']['cooldown_s']} s: {r['attack']['who']}.\n")
        for k, lab in (("warning", "Warning"), ("ambush_rule", "Ambush rule"), ("hunt", "Hunting")):
            if r.get(k):
                L.append(f"- **{lab}:** {r[k]}.\n")
        if r["drops"]:
            d = "; ".join(f"{k.replace('_', ' ')} {v[0] if isinstance(v, list) and v[0] == v[1] else (f'{v[0]}–{v[1]}' if isinstance(v, list) else v)}" for k, v in r["drops"].items())
            L.append(f"- **Drops:** {d}. **Material:** {r['materials']}.\n")
        L.append(f"- **Hit zones:** {r['hit_zones']}.\n- **Clips:** P1 {', '.join(r['anims']['P1'])}; P2 {', '.join(r['anims']['P2'])}" + (f"; P3 {', '.join(r['anims']['P3'])}" if r['anims']['P3'] else "") + ".\n")
        if r["combat"]:
            L.append("- **Combat clips:** " + "; ".join(f"`{c['clip']}` ({c['kind']}): {c['what']}" for c in r["combat"]) + ".\n")
    L.append("\n## New hit-zone families\n\n")
    for k, v in out["hit_zones_new"].items():
        L.append(f"- **{k}:** {v}.\n")
    L.append("\n## Map v2 animals that also live in the south\n\n")
    for k, v in out["v2_species_in_the_south"].items():
        L.append(f"- **{k.capitalize()}:** {', '.join(x.replace('_', ' ') for x in v)}.\n")
    L.append("\n## Optional extras from research's fact-check (need research's yes and art)\n\n")
    for o in out["optional_new"]:
        L.append(f"- **{o['name']}** ({o['where']}): {o['why']}.\n")
    (HERE / "coast-swamp-species.md").write_text("".join(L))

    # ---------- rules
    L = [G, "# Map v3: danger by region and act, the opening, migration and stealth\n\n",
         "v2's play-time phases are replaced by danger keyed to region and act (the vote's change). Everything else in v2's `opening.md` and `encounters.md` (warnings, the attacker cap, fire and torch rules, the director, crouch) carries over.\n\n",
         "## Danger by region\n\n| Region | Act | Danger | Density | Predator share max | Packs | Predators | Notes |\n|---|---|---|---|---|---|---|---|\n"]
    for r in out["regions"]:
        L.append(f"| {r['region']} | {r['act']} | {r['danger']} | {r['density']} | {int(r['predator_share_max'] * 100)}% | {r['packs']} | {r['predators']} | {r['notes'] or '—'} |\n")
    L.append(f"\n**First visit:** {out['first_visit_rule']}.\n\n**Wolves:** {out['wolf_rules']}.\n\n**Springs:** {out['springs']}.\n\n")
    L.append("## The opening, re-keyed\n\n")
    for k, title in (("coast_waking", "Coast: waking and the tutorial (systems design leads; this is the animal side)"), ("swamp_edge", "Swamp edge: the first predators"), ("beech_heart_arrival", "Beech Heart: arriving at the base")):
        L.append(f"### {title}\n\n")
        for x in out["opening"][k]:
            L.append(f"- {x}\n")
        L.append("\n")
    M = out["migration"]
    L.append(f"## Herd migration along the ladder\n\n- **Climate:** {M['climate_states']}.\n- **Corridors:** {', '.join(M['corridors'])}.\n\n| Species | Normal | Cold snap | Warm spell |\n|---|---|---|---|\n")
    for k, v in M["species"].items():
        L.append(f"| {k.replace('_', ' ')} | {v['normal']} | {v['cold_snap']} | {v['warm_spell']} |\n")
    L.append("\n")
    for x in M["how"]:
        L.append(f"- {x}\n")
    L.append("\n## Swamp fog and cane as stealth\n\n")
    for k, v in out["stealth"].items():
        L.append(f"- **{k.capitalize()}:** {v[0].upper() + v[1:]}.\n")
    L.append("\n## Animal materials by region (for systems design's tiers-and-materials job)\n\n| Region | Animal materials found there |\n|---|---|\n")
    for r in out["region_materials"]:
        L.append(f"| {r['region']} | {r['animal_materials']} |\n")
    (HERE / "v3-rules.md").write_text("".join(L))


if __name__ == "__main__":
    build()
