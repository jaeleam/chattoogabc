"""Creature design data for Seven Sages (Chattooga County, ~12,500 years ago, fall).

One source of truth: edit the tables here, then run
    python3 creatures/tools/build_creature_spec.py
It writes creatures/chattooga_creatures.json for the build chat. The docs in creatures/*.md
explain the same numbers; keep them in step when you change something here.

Species ids match map-data's map/fauna/chattooga_fauna.json. Zone weights, group sizes and
true sizes stay in that file; this one adds behaviour, spawn rules, animations and drops.

Units: metres, seconds, m/s. Damage and hit points use the build's weapon scale
(godot/scripts/items.gd): hammerstone 6, hafted hammerstone 10, wooden spear 14, digging stick 4;
player health 100.
"""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]

# --------------------------------------------------------------------------------------------
# 1. Encounters: how often you see something, and where it is put so you can see it
# --------------------------------------------------------------------------------------------
ENCOUNTERS = {
    "target_seconds_between_sightings": [120, 180],
    "sighting": {
        "what_counts": "an animal or flock on screen, at least 16 px tall at 1080p, with a clear ray from the camera to its head, chest or rump, for 1.2 s within any 3 s; or 10+ birds of a flock in view",
        "min_px_tall_1080p": 16,
        "min_visible_s": 1.2,
        "rays": ["head", "chest", "rump"],
        "note": "16 px at the default 75 deg vertical FOV is about (animal height x 52) metres away. Track 'seconds since last sighting' and 'sightings in the last 10 min' on a debug HUD so Joe can tune by playing.",
    },
    "readable_distance_factor": 50,
    "sight_class_by_zone": {
        "grass_openings": "open", "pine_savanna": "open", "marsh": "open",
        "parkland": "semi", "talus_woodland": "semi", "rocky_barrens": "semi",
        "closed_forest": "closed", "hardwood_groves": "closed", "bottomland_thicket": "closed",
    },
    "max_staged_distance_by_sight_class": {"open": 140, "semi": 60, "closed": 40},
    "balance_fixes_nov30": {
        "why": "Joe's playtest: valley 1 sighting in 10 min, plateau 11 with dire wolves killing him",
        "director_tries": "12 placement tries, not 6; try anchors and grass_openings cells inside the cone first",
        "three_rays": "a spot is visible if any of 3 rays (head, chest, rump) is clear, for placement and for counting sightings; the build checks the chest only, which tree trunks near the player block",
        "crossing_check": "before staging a crossing, check that the crossing point 40-60 m ahead is visible; try the other side if not",
        "working_flush": "while the player stays within 60 m of one spot for 60 s (gathering, crafting, building), roll a flush or a visible small-game spawn as if 45 m had been walked",
        "predator_cap_ambient": "the region's predator share applies to ambient spawns too, not only staged ones: at most 1 predator group within 400 m of the player in danger 2-3 regions, 2 in danger 4",
        "dusk_species_daytime": "until day and night exist, dusk/night species count x0.6 (night-only x0.35)",
    },
    "arrival_and_stalking_dec1": {
        "why": "Joe's playtest (Dec 1): staged animals at 48-51 m were inside a walker's notice range (a doe notices a walker at 60 m), so they saw him on arrival and ran; he couldn't get within throwing range of turkeys at all",
        "arrival_grace": "every staged or ambient-spawned animal arrives unaware (grazing, foraging or walking) and can't notice the player for its first 8 s, unless the player hits it, throws something that lands within 10 m of it, or comes within 10 m",
        "stage_outside_notice": "the director places prey at no less than the player's current notice range for that species + 5 m (alert_m x the player's speed factor x sight), where that's still inside the readable distance; otherwise it uses the grace. A walking player then sees a deer that hasn't seen him",
        "flee_scales_too": "the flee distance scales by the same factors as the notice range (flee_m x speed x sight x cover), but never below 4 m. Before, a fixed flee_m larger than the crouched notice range (turkey 25 m vs 14-18 m) made animals bolt the moment they noticed, with no stare",
        "notice_first": "an animal only flees after it has noticed the player (the alert stare comes first), except on a hit, a nearby landing, or the player inside 6 m",
        "wary_walk_off": "after the alert stare, an animal that's inside notice range but outside its scaled flee distance walks away at a walk, watching, rather than bolting; it bolts if the player moves faster than a crouch-walk toward it or comes inside the flee distance. That's a second chance for a stalker",
        "wind_if_added": "if the build adds wind: the player upwind of an animal x1.4 (it smells you), downwind x0.8",
        "giants_calm": "in the calm phase and within 1,200 m of the start, mastodons and sloths appear only at their staged spot (the Blowing Spring lick), never by ambient spawn or the director. Anywhere, the director never stages a giant closer than its display distance + 20 m (mastodon 55 m+, bull 60 m+). In the calm phase their display lasts 6 s and they charge only inside 10 m",
        "debug": "show the nearest animal's state (unaware, grace, alert, wary, flee) and its current notice and flee distances on the debug readout, so the stalk can be tuned by playing",
    },
    "threat_phases": {
        "note": "agreed with systems design's opening (b4369c4). The opening rules end at 35 min or the first sleep, whichever is later",
        "phases": [
            {"name": "calm", "play_min": [0, 25], "rules": "no predators staged or spawned anywhere (systems design asked for none within 1,200 m; none at all is simpler and stricter). The director stages prey only and nudges after 60 s. Predators show only as signs: a fresh deer kill with tracks at a bone scatter, a gray fox on a ledge"},
            {"name": "first wolves", "play_min": [25, 35], "rules": "the staged gentle pair (opening, minute 25-35). Nothing else predatory"},
            {"name": "introduction", "play_min": [35, 60], "rules": "starts at 35 min or the first sleep, whichever is later. Predator spawns x0.5, at most 1 predator group near the player, no jaguar, no short-faced bear. Predators don't start a fight unless the player is under 40 health, sprinting away within 40 m of them, carrying fresh meat, or hits one"},
            {"name": "wild", "play_min": [60, None], "rules": "the full behaviour rules with the attack tuning. Standing limits all game: dire wolf packs of 2-3 within 2 km of the Great Beech (4-8 only beyond); no jaguar ambush within 1 km of the spawn"},
        ],
        "first_hour_valley": "for the first 60 min no dire wolf pack of 4+ and no short-faced bear in the Inner Valley, Ridge & Valley or Summerville Bottoms (regions 3-5): plateau, bluffs and far edges only",
        "forced_crossings": "prey only, always",
    },
    "predator_attack_tuning": {
        "telegraph": "every attack (except the jaguar's ambush) is preceded by at least 3 s of warning, a sound and a visible tell: wolves growl and bluff-rush (stopping 4-6 m short), bears huff and rear, peccaries clack, the jaguar lashes its tail and snarls when spotted, mastodons trumpet, the sloth rears",
        "attacker_cap": "at most 2 pack members bite at once; the rest circle at 8-12 m",
        "standing_your_ground": "facing a pack with a weapon raised, a lit torch, or within 12 m of a lit fire: they hold at 8-12 m and don't close",
        "break_off": "a pack backs off 60 m when one wolf takes 20+ damage in one hit or drops under 50%, and comes back at most once",
        "daytime": "until day and night exist (and by day once they do), dire wolves don't start an attack on a player over 50% health unless provoked or at a carcass or carrying fresh meat",
        "plateau": "the plateau's dire wolf boost is x1.0 until the wild phase (was x1.5)",
        "first_wolves": "the opening pair (minute 25-35): two dire wolves, scaled to 0.85 (young), with gray-wolf rules (gray wolves aren't built; Joe said no stand-in models, and these are dire wolves). A howl from their side 20-40 s before they show. They show in the open, crossing broadside 60-90 m off, never behind the player: at 150-200 m a dire wolf is about 5 px tall and doesn't read. They follow at 40-60 m and leave if the player holds a lit torch or stays within 12 m of fire. They come in only if the player is under 40 health, sprints away within 40 m of them, carries fresh meat, or hits one; then one at a time, with a 3 s growl first, and both leave once one is hurt",
    },
    "ambient": {
        "ring_m": [60, 320],
        "forward_share": 0.65,
        "forward_cone_deg": 120,
        "max_large_groups": 10,
        "spawn_out_of_view": "spawn only where the camera can't see the spot (outside the view or blocked by terrain or trees), unless it is 180 m or more away",
        "despawn_m": 400,
        "despawn_only_when_unseen_s": 10,
        "seen_groups_persist_to_m": 500,
        "anchor_snap_chance": 0.7,
        "anchor_snap_radius_m": 120,
        "spawn_tick_s": 2.0,
        "empty_pool_fallback": "if the zone gives no species, use the region's list instead of skipping the attempt",
    "unbuilt_species": "caribou, gray wolf, black bear and tapir stay out of spawns until their real models are rigged (Joe: no stand-ins)",
    },
    "water": {
        "springs": "read every feature of type 'spring' from chattooga_fauna.json (map-data cfa33d0: the 7 real GNIS springs plus Beech Spring, each named). Don't hard-code positions",
        "spring_hub_radius_m": 200,
        "spring_hub_weight": {"grazers_and_browsers_dawn_dusk": 1.3, "jaguar_night": 1.3},
        "hub_applies_to": "the ambient layer only; the director ignores hubs and places by the player's heading",
        "cap_per_spring": "at most 2 groups within 250 m of a spring (its resident plus one), and only one of them a large herd (elk or mastodons)",
        "paired_springs": "springs closer than 800 m share one hub and one cap: Gamble + Hair (621 m) and Blowing + Beech (627 m). One resident between them, at one spring at dawn and the other at dusk",
        "residents": "one resident group per hub, 6 in all: Blowing/Beech (deer; from 10 min a mastodon family at the Blowing Spring lick, 740 m from the spawn, as the opening's 'giants on the horizon'; no other herd here in the first 20 min), Gamble/Hair (elk), Hemphill (deer), Knox (mastodon family: lick 350 m away), Perennial (deer or elk), Marble (elk). A player who goes back finds animals there",
        "drink_anywhere": "drinking also uses any stream, ford (8 now) or slough within 150 m, so animals aren't pulled to the 8 springs to drink",
        "anchor_one_group": "each anchor (spring, ford, lick, grazing ground, den) hosts one group at a time; a second spawn snaps to the next-nearest anchor or stays where it rolled",
        "start_spring": "Beech Spring keeps the safe-start rule: prey only for the first 20 minutes",
        "licks": "mineral licks stay anchors wherever map-data puts them (the Blowing Spring lick is 184 m from the spring and counts toward its cap)",
    },
    "spacing": {
        "min_between_groups_m": 120,
        "director_no_repeat": "don't stage within 150 m of an existing group, or within 150 m of the last staged spot in the past 3 minutes",
    },
    "director": {
        "nudge_after_s": 75,
        "force_after_s": 140,
        "min_gap_s": 40,
        "heading": "average velocity over the last 8 s; the camera's forward if standing still",
        "cone_deg": 35,
        "placement_tries": 6,
        "line_of_sight": "ray from the camera to the animal's chest height clear of terrain and trunks",
        "fallback": "crossing: the group enters from 70-90 deg to the side, 60-80 m out and out of view, and walks across the player's path 40-60 m ahead",
        "activity_mix_in_active_hours": {"graze_forage_or_drink": 0.6, "crossing": 0.3, "bedded": 0.1},
        "activity_mix_off_hours": {"bedded": 0.7, "graze_forage_or_drink": 0.3},
        "off_hours_weight": 0.35,
        "repeat_species_weight": 0.3,
        "min_distance_rule": "never closer than the species' flee distance + 5 m (prey) or 40 m (predators, except jaguar glimpses)",
    },
    "flush": {
        "roll_every_m_walked": 45,
        "chance_by_zone": {
            "grass_openings": 0.35, "bottomland_thicket": 0.35, "parkland": 0.30, "pine_savanna": 0.30,
            "hardwood_groves": 0.25, "closed_forest": 0.15, "marsh": 0.10, "rocky_barrens": 0.10, "talus_woodland": 0.10,
        },
        "where": "8-20 m ahead, within 50 deg of heading, hidden in grass or litter until the player is inside its flee distance",
        "min_gap_s": 30,
        "species": ["cottontail", "wild_turkey", "passenger_pigeon", "gray_fox", "beautiful_armadillo"],
    },
    "sky": {
        "pigeon_flyover_every_s": [180, 360],
        "zones": ["parkland", "hardwood_groves", "closed_forest"],
        "flock_birds": [100, 300],
        "height_m": [40, 80],
        "season": "fall (the whole game for now)",
        "render": "one MultiMesh or GPU particles flock, not separate animals",
    },
    "nature_events": {
        "every_s": [600, 900],
        "list": [
            {"id": "wolves_run_deer", "where": "grass_openings or parkland edge", "what": "a dire wolf pack chases a deer or elk across an opening 80-140 m ahead; a kill leaves a carcass"},
            {"id": "elk_rut", "where": "grazing_ground", "what": "bulls bugle and spar at the edge of a herd (fall rut)"},
            {"id": "mastodons_at_water", "where": "spring or mineral_lick, Mastodon Lick landmark", "what": "a family group drinks and dusts; the matriarch watches the player"},
            {"id": "bear_on_carcass", "where": "bone_scatter POI", "what": "a short-faced bear feeds on a carcass; wolves or a fox wait at 40-60 m"},
            {"id": "pigeon_megaflock", "where": "beech (parkland, hardwood_groves)", "what": "a flock of thousands passes over for 20-40 s; the light dims"},
            {"id": "beaver_at_dam", "where": "beaver_dam POI at dusk", "what": "a giant beaver works the dam, tail-slaps and dives when it sees you"},
            {"id": "caribou_pass", "where": "game trails through ridge gaps, cold months", "what": "a caribou herd files along a trail (only once the caribou model is built)"},
        ],
    },
    "predators": {
        "cooldown_after_predator_s": 240,
        "apex_cooldown_s": 900,
        "apex_species": ["short_faced_bear"],
        "no_apex_before_play_s": 3600,
        "safe_start": "keep map-data's rule: no predators within 700 m of the spawn for the first 20 minutes",
        "near_camps": "no predator spawns within 300 m of a people camp (chattooga_camps.json)",
        "crest_multiplier": {"within_m_of_ridgeline": 40, "predator_weight": 0.3, "deer_turkey_weight": 1.2},
    },
    "noise": {
        "player_speed_multiplier": {"still": 0.6, "walk": 1.0, "jog": 1.6, "sprint": 2.2, "crouch_still": 0.35, "crouch_walk": 0.5},
        "crouch_cover": "crouched in tall grass, sedge, canebrake or brush (grass cards, canebrake POIs, deadfall), notice range x0.7 more",
        "crouch_examples": "a grazing doe (alert 60 m) notices a walking player at 60 m in beech forest; crouch-walking 30 m; crouch-walking through grass cover 21 m: inside throwing range (15-20 m) only by crouching through cover",
        "crouch_predators": "crouch cuts predators' notice range the same way (a dire wolf's 100 m becomes 50 m)",
        "throw_noise": "a throw makes no noise of its own; where it lands does. A spear or stone landing within 10 m of an animal alerts it and its group (stones on rock: 15 m). A hit alerts the target's group at once",
        "sight_multiplier_by_class": {"open": 1.3, "semi": 1.0, "closed": 0.7},
        "detection": "an animal notices the player inside alert_m x speed multiplier x sight multiplier; wind and smell can come later",
    },
}

# Danger 1-5 is map-data's (map/poi/chattooga_poi.json -> regions).
REGIONS = {
    "1": {"name": "Lookout Plateau", "danger": 4, "density": 0.8, "predator_share_max": 0.35,
          "boost": {"short_faced_bear": 1.5, "dire_wolf": 1.5, "caribou": 2.0, "elk": 1.2},
          "cut": {"wild_turkey": 0.5, "cottontail": 0.7},
          "note": "cold, open jack pine savanna: long sight lines, fewer but bigger animals"},
    "2": {"name": "Lookout Bluffs & Boulder Field", "danger": 4, "density": 0.6, "predator_share_max": 0.35,
          "boost": {"jaguar": 2.0, "gray_fox": 2.0, "flat_headed_peccary": 1.5, "black_bear": 1.5},
          "cut": {"elk": 0.3, "caribou": 0.3, "mastodon": 0.5},
          "note": "dens and ambush cover; spawn predators at den, rock_ledge_shelter and cave anchors. Boulder tops over 1.5 m are an escape from wolves"},
    "3": {"name": "Inner Valley", "danger": 2, "density": 1.3, "predator_share_max": 0.10,
          "boost": {"elk": 1.5, "white_tailed_deer": 1.2, "mastodon": 1.5, "wild_turkey": 1.2, "cottontail": 1.5},
          "cut": {},
          "note": "the showcase valley: grazing herds in view of the Lookout wall; mastodons at Mastodon Lick"},
    "4": {"name": "Ridge & Valley", "danger": 2, "density": 1.0, "predator_share_max": 0.15,
          "boost": {"passenger_pigeon": 1.3, "ground_sloth": 1.3, "white_tailed_deer": 1.1},
          "cut": {},
          "note": "crests are sanctuaries (predators x0.3 within 40 m of a ridgeline); sloths at giant beeches"},
    "5": {"name": "Summerville Bottoms", "danger": 3, "density": 1.0, "predator_share_max": 0.25,
          "boost": {"tapir": 2.0, "giant_beaver": 2.0, "jaguar": 2.0},
          "cut": {"dire_wolf": 0.5, "elk": 0.5, "caribou": 0.3},
          "note": "short sight lines: staged distance 30-70 m; jaguar ambush at sloughs and fords"},
    "6": {"name": "Taylor's Ridge", "danger": 2, "density": 0.8, "predator_share_max": 0.10,
          "boost": {"white_tailed_deer": 1.2, "wild_turkey": 1.2, "gray_fox": 1.3},
          "cut": {},
          "note": "a crest highway: few predators, deer and turkey along the top"},
}

# --------------------------------------------------------------------------------------------
# 2. Animation clip families. Clip names are the ones the build will look for.
# --------------------------------------------------------------------------------------------
CLIP_INFO = {
    "idle": "loop; standing, breathing, ear and tail flicks",
    "walk": "loop, in place; authored at the species' walk speed",
    "run": "loop, in place; authored at the species' run speed",
    "death": "one-shot; collapse and settle (the carcass stays as this last frame)",
    "graze": "loop; head down eating (forage for omnivores, peck for birds)",
    "alert": "one-shot into a held loop; head up, staring at the player",
    "hit": "one-shot, short; flinch from a hit",
    "attack": "one-shot; the species' main strike",
    "bedded": "loop; lying down, head up",
    "fly": "loop; flapping flight",
    "takeoff": "one-shot; ground to air",
}

# --------------------------------------------------------------------------------------------
# 3. Species. Ids match chattooga_fauna.json. 'models' come from there.
# --------------------------------------------------------------------------------------------
S = {}

S["white_tailed_deer"] = dict(
    social="family groups of does and fawns; bucks alone or in pairs, following does in the fall rut",
    role="prey", active="dawn/dusk; beds in thickets and edges at midday",
    render_cap=6, speeds={"walk": 1.3, "run": 12.0},
    alert_m=60, flee_m=30, alert_hold_s=[2, 4],
    on_notice="head up, tail flag, foot stamp, snort; the group freezes and stares",
    flee="bound away 150-250 m to cover, then stop and look back once (a second sighting) before going on",
    defend="buck in rut, cornered within 10 m: one antler charge",
    attack={"damage": 12, "cooldown_s": 3, "who": "buck only, rut, cornered"},
    hp={"doe": 45, "buck": 55},
    bedded="bedded deer notice at half range and flush at 15 m",
    anchors=["grazing_ground", "burned_glade", "spring", "canebrake"],
    staged_max_m=60, flushable=False,
    anim_family="cervid",
    anims={"P1": ["idle", "walk", "run", "death"], "P2": ["graze", "alert", "hit", "bedded"],
           "P3": ["stamp_snort (alert flourish)", "attack (buck antler charge)", "look_back (stop mid-flee and turn head)"]},
)
S["elk"] = dict(
    social="herds led by an old cow; in fall a rutting bull holds a harem and bugles",
    role="prey (bulls defend in rut)", active="dawn/dusk; day in the open on the plateau",
    render_cap=12, speeds={"walk": 1.4, "run": 11.0},
    alert_m=80, flee_m=45, alert_hold_s=[2, 5],
    on_notice="lead cow barks; the herd bunches and faces the player",
    flee="the herd runs 300 m as one, following the lead cow, then regroups and grazes again",
    defend="rut bull: bugles and thrashes brush at 50 m; charges if the player stays inside 25 m during the display; breaks off after one hit or 30 m",
    attack={"damage": 25, "cooldown_s": 4, "who": "bull, rut"},
    hp={"cow": 90, "bull": 120},
    bedded="",
    anchors=["grazing_ground", "spring", "burned_glade"],
    staged_max_m=90, flushable=False,
    anim_family="cervid",
    anims={"P1": ["idle", "walk", "run", "death"], "P2": ["graze", "alert", "hit", "attack (bull charge)"],
           "P3": ["bugle (head up, mouth open, 3 s)", "thrash (antlers in brush)", "spar (two bulls, paired clip)", "bedded"]},
)
S["caribou"] = dict(
    social="large herds; seasonal, pouring through the ridge gaps along trails in the cold months",
    role="prey", active="day",
    render_cap=15, speeds={"walk": 1.4, "run": 11.0},
    alert_m=70, flee_m=25, alert_hold_s=[3, 6],
    on_notice="curious: one or two walk toward the player to 40 m to look, then rear and bound off",
    flee="the herd runs 200 m and turns to look again",
    defend="none", attack=None,
    hp={"any": 70},
    bedded="",
    anchors=["trail", "grazing_ground"],
    staged_max_m=85, flushable=False,
    anim_family="cervid",
    anims={"P1": ["idle", "walk", "run", "death"], "P2": ["graze", "alert", "hit"],
           "P3": ["approach_look (curious walk with head high)", "rear_and_bound (alarm)"]},
    not_built=True,
)
S["mastodon"] = dict(
    social="family groups of cows and calves led by a matriarch; bulls alone",
    role="neutral giant (defensive)", active="day",
    render_cap=8, speeds={"walk": 1.6, "run": 6.5},
    alert_m=60, flee_m=0, alert_hold_s=[3, 8],
    on_notice="the matriarch turns to face the player, ears spread, trunk up and smelling; the rest keep feeding",
    flee="does not flee; walks away slowly if the player keeps out of range",
    defend="family: trumpets and shakes its head at 35 m; charges if the player comes inside 20 m. Bull: display at 40 m, charge at 25 m. A charge runs 25 m or until the player is 40 m off. Trunks and trees: thick trunks block a charge",
    attack={"damage": 45, "cooldown_s": 5, "who": "cow (family); bull hits 60", "knockback": True},
    hp={"cow": 450, "bull": 600},
    bedded="",
    anchors=["mineral_lick", "spring", "landmark: Mastodon Lick"],
    staged_max_m=150, flushable=False,
    anim_family="proboscidean",
    anims={"P1": ["idle", "walk", "run (charge)", "death"], "P2": ["graze (browse with trunk)", "alert (ears out, trunk up)", "attack (tusk sweep)", "hit"],
           "P3": ["trumpet_display (head shake)", "drink (trunk to mouth)", "dust (throw dirt over back)"]},
)
S["flat_headed_peccary"] = dict(
    social="noisy herds; bed together in caves and rocky barrens by day",
    role="defensive prey", active="dusk/night; bedded in caves and ledges by day",
    render_cap=12, speeds={"walk": 1.2, "run": 7.0},
    alert_m=35, flee_m=15, alert_hold_s=[1, 2],
    on_notice="grunting stops; clacking teeth; heads up",
    flee="most scatter in several directions and regroup 100 m off",
    defend="1-3 animals bluff-charge, stopping 3 m short. A real charge if a herd member is hit or the player comes inside 6 m: up to 3 attack at once",
    attack={"damage": 10, "cooldown_s": 2, "who": "up to 3 herd members"},
    hp={"any": 40},
    bedded="bedded herds in caves: entering a cave with peccaries in it triggers the charge",
    anchors=["den", "rock_ledge_shelter", "cave"],
    staged_max_m=45, flushable=False,
    anim_family="suid",
    anims={"P1": ["idle", "walk", "run", "death"], "P2": ["graze (root)", "alert", "attack (charge and bite)", "hit"],
           "P3": ["bluff_charge (stop short, clack)", "bedded"]},
)
S["tapir"] = dict(
    social="alone or a mother and calf", role="shy prey", active="night",
    render_cap=2, speeds={"walk": 1.2, "run": 6.0},
    alert_m=50, flee_m=30, alert_hold_s=[1, 2],
    on_notice="nose up, whistles",
    flee="crashes through thicket to the nearest water, swims and sinks out of sight for 30-60 s",
    defend="cornered with no way to water: shoves and bites once",
    attack={"damage": 8, "cooldown_s": 3, "who": "cornered only"},
    hp={"any": 90},
    bedded="",
    anchors=["slough", "marsh edge", "ford"],
    staged_max_m=50, flushable=False,
    anim_family="tapir",
    anims={"P1": ["idle", "walk", "run", "death"], "P2": ["graze (browse)", "alert", "hit", "swim"],
           "P3": ["submerge", "attack (shove)"]},
    not_built=True,
)
S["ground_sloth"] = dict(
    social="alone", role="neutral giant (defensive)", active="day",
    render_cap=1, speeds={"walk": 0.9, "run": 2.0},
    alert_m=30, flee_m=0, alert_hold_s=[2, 4],
    on_notice="drops from browsing upright, turns its head slowly",
    flee="ambles away at walking pace; too slow to run",
    defend="inside 6 m: rears onto its hind legs and spreads its claws (2 s warning); swipes at 3 m",
    attack={"damage": 30, "cooldown_s": 3, "who": "defensive only"},
    hp={"any": 220},
    bedded="",
    anchors=["giant_beech", "hardwood grove"],
    staged_max_m=75, flushable=False,
    anim_family="sloth",
    anims={"P1": ["idle", "walk", "death", "browse_upright (signature: on hind legs pulling branches)"], "P2": ["alert", "rear_up (warning)", "attack (claw swipe)", "hit"],
           "P3": ["run (shuffle)", "sit_feed"]},
)
S["giant_beaver"] = dict(
    social="alone or a family of up to 3", role="prey", active="dusk/night, at water",
    render_cap=3, speeds={"walk": 1.0, "run": 3.0, "swim": 2.0},
    alert_m=40, flee_m=25, alert_hold_s=[1, 2],
    on_notice="stops chewing; sits up",
    flee="runs for the water, tail-slaps (loud; alerts animals nearby) and dives; surfaces 30 m away after 30-60 s",
    defend="caught on land more than 15 m from water and cornered: bites",
    attack={"damage": 12, "cooldown_s": 2, "who": "cornered on land"},
    hp={"any": 50},
    bedded="",
    anchors=["beaver_dam", "slough", "marsh"],
    staged_max_m=35, flushable=False,
    anim_family="rodent",
    anims={"P1": ["idle", "walk", "swim", "death"], "P2": ["graze (gnaw)", "alert (sit up)", "hit", "run"],
           "P3": ["tail_slap_dive", "attack (bite)"]},
)
S["wolf"] = dict(
    social="small packs of 2-4", role="wary predator, scavenger", active="dusk/night",
    render_cap=4, speeds={"walk": 1.5, "run": 10.0},
    alert_m=90, flee_m=0, alert_hold_s=[2, 4],
    on_notice="stops and watches, then shadows the player at 60-100 m for up to 2 minutes, slipping in and out of view",
    flee="backs off 20 m if the player sprints at it; leaves when one wolf is under half health",
    defend="",
    attack={"damage": 8, "cooldown_s": 2.0, "who": "only with 3+ wolves and the player under 40% health, or at a carcass at night; at most 2 bite at once"},
    hp={"any": 45},
    fire="keeps 12 m from a lit torch or a lit fire",
    bedded="",
    anchors=["den", "trail"],
    staged_max_m=45, flushable=False,
    anim_family="canid",
    anims={"P1": ["idle", "walk", "run", "death"], "P2": ["alert", "attack (bite)", "hit", "trot (shadowing)"],
           "P3": ["howl", "eat (at carcass)", "sneak (low walk)"]},
    not_built=True,
)
S["dire_wolf"] = dict(
    social="packs of 4-8 with a lead wolf", role="predator", active="dusk/night",
    render_cap=8, speeds={"walk": 1.5, "run": 9.0},
    alert_m=100, flee_m=0, alert_hold_s=[2, 4],
    on_notice="the pack drops low and stalks to 40 m",
    flee="backs off 60 m when one wolf takes 20+ damage in a hit or drops under 50% (comes back at most once); leaves when two are down or the lead wolf dies",
    defend="",
    attack={"damage": 10, "cooldown_s": 2.0, "who": "only after a 3 s+ warning (stalk, growl, bluff rush); a pack of 4+ in the open at dusk or night, or a weakened player; at most 2 bite at once, the rest circle"},
    hp={"any": 70},
    fire="keeps 12 m from a lit torch or a lit fire, and waits beyond it",
    escape="can't climb boulders taller than 1.5 m: a boulder top is safe",
    bedded="",
    anchors=["grazing_ground", "den"],
    staged_max_m=50, flushable=False,
    anim_family="canid",
    anims={"P1": ["idle", "walk", "run", "death"], "P2": ["sneak (stalk, low)", "attack (bite)", "hit", "alert"],
           "P3": ["howl", "eat (at carcass)", "circle (trot around the player)"]},
)
S["jaguar"] = dict(
    social="alone", role="ambush predator", active="night",
    render_cap=1, speeds={"walk": 1.3, "run": 12.0, "run_burst_s": 3, "run_after_burst": 6.0},
    alert_m=60, flee_m=0, alert_hold_s=[1, 2],
    on_notice="never shows itself in the open: stalks from cover within 30 m of water, in groves or on rock ledges",
    flee="if the player looks at it (in view, within 30 m, for 1.5 s), it slinks away 60% of the time and charges 40% of the time if inside 15 m",
    defend="",
    attack={"damage": 40, "cooldown_s": 1.5, "who": "pounces from 12 m or less when the player hasn't looked its way (within 60 deg) for 2 s; knocks down, then bites for 15 every 1.5 s until hit; any hit breaks the hold; retreats below 50% health"},
    hp={"any": 90},
    bedded="",
    anchors=["slough", "ford", "spring", "rock_ledge_shelter", "den"],
    staged_max_m=45, flushable=False,
    anim_family="felid",
    anims={"P1": ["idle", "walk", "run", "death"], "P2": ["sneak (crouched stalk)", "pounce (attack)", "hit", "alert"],
           "P3": ["bite_hold (on the player)", "slink_away", "drink"]},
    glimpse="director may stage a jaguar only as a glimpse: slinking away at 30-45 m, never as an attack",
)
S["short_faced_bear"] = dict(
    social="alone; very rare", role="apex predator and scavenger", active="any",
    render_cap=1, speeds={"walk": 1.8, "run": 9.0},
    alert_m=50, flee_m=0, alert_hold_s=[3, 6],
    on_notice="investigates: walks toward the player to 50 m and stands to smell; leaves if the player backs away",
    flee="does not flee; leaves after an exchange if under 40% health",
    defend="at a carcass: rears and roars at 30 m; attacks if the player stays inside 20 m for 10 s. Surprised inside 15 m: charges at once",
    attack={"damage": 35, "cooldown_s": 2, "who": "swipe 35, bite 45"},
    hp={"any": 300},
    smell="smells carcasses and carried fresh meat from 400 m and comes to them; drives wolves off a carcass",
    bedded="",
    anchors=["bone_scatter", "carcass", "trail"],
    staged_max_m=100, flushable=False,
    anim_family="ursid",
    anims={"P1": ["idle", "walk", "run", "death"], "P2": ["rear_roar (display)", "attack (swipe)", "hit", "eat (at carcass)"],
           "P3": ["sniff (head up, standing)", "bite (attack 2)"]},
)
S["black_bear"] = dict(
    social="alone, or a sow with 1-2 cubs", role="omnivore, avoids people", active="any; feeding hard on beech and oak mast in fall",
    render_cap=3, speeds={"walk": 1.4, "run": 8.0},
    alert_m=50, flee_m=25, alert_hold_s=[2, 3],
    on_notice="stands up to look and smell",
    flee="walks off, then runs; cubs climb a tree and the sow stays at its foot",
    defend="sow with cubs: bluff charge at 20 m, stopping 5 m short; a real attack if the player comes within 8 m of the cubs",
    attack={"damage": 20, "cooldown_s": 2, "who": "sow with cubs, or cornered"},
    hp={"any": 130},
    camp="raids camp food at night",
    bedded="",
    anchors=["giant_beech", "den", "cave"],
    staged_max_m=45, flushable=False,
    anim_family="ursid",
    anims={"P1": ["idle", "walk", "run", "death"], "P2": ["graze (forage)", "stand_look (alert)", "attack (swipe)", "hit"],
           "P3": ["bluff_charge", "climb (cubs)"]},
    not_built=True,
)
S["wild_turkey"] = dict(
    social="fall flocks", role="prey", active="day; roosts in trees near water at night",
    render_cap=12, speeds={"walk": 1.0, "run": 7.0, "fly": 12.0},
    alert_m=40, flee_m=25, alert_hold_s=[1, 3],
    on_notice="heads up, 'putt' alarm calls",
    flee="runs; any bird inside 12 m, or chased, flies up into the trees 30-60 m away",
    defend="none", attack=None,
    hp={"any": 8},
    bedded="roosting flocks at dawn are an easy approach",
    anchors=["giant_beech", "oak (mast)", "grazing_ground"],
    staged_max_m=50, flushable=True,
    anim_family="bird_ground",
    anims={"P1": ["idle", "walk", "run", "death"], "P2": ["graze (scratch and peck)", "alert (head up)", "takeoff", "fly"],
           "P3": ["land", "roost (perched)", "gobble"]},
)
S["passenger_pigeon"] = dict(
    social="flocks of hundreds to thousands, following the beech mast in fall", role="prey", active="day",
    render_cap=300, speeds={"walk": 0.5, "fly": 15.0},
    alert_m=40, flee_m=30, alert_hold_s=[0, 1],
    on_notice="the nearest birds stop feeding",
    flee="the whole ground flock rises at once with a roar of wings and lands again 100-200 m on",
    defend="none", attack=None,
    hp={"any": 2},
    bedded="",
    anchors=["giant_beech", "beech forest"],
    staged_max_m=120, flushable=True,
    anim_family="bird_flock",
    anims={"P1": ["fly (loop)", "takeoff", "graze (peck)"], "P2": ["land", "death"], "P3": ["perch"]},
    render_note="flocks as MultiMesh or particles with vertex-animated flapping; one rigged bird only for close-ups and kills",
)
S["gray_fox"] = dict(
    social="alone or a pair", role="small predator, scavenger (no threat)", active="dusk/night",
    render_cap=2, speeds={"walk": 1.2, "run": 9.0},
    alert_m=45, flee_m=20, alert_hold_s=[2, 5],
    on_notice="curious: watches from a rock or ledge at 30-50 m",
    flee="runs to its den, or climbs a tree if one is within 10 m",
    defend="cornered: bites",
    attack={"damage": 4, "cooldown_s": 1.5, "who": "cornered only"},
    hp={"any": 15},
    camp="steals scraps from camp",
    bedded="",
    anchors=["rock_ledge_shelter", "den", "ledge_overlook"],
    staged_max_m=30, flushable=True,
    anim_family="canid",
    anims={"P1": ["idle", "walk", "run", "death"], "P2": ["sit_watch (alert)", "hit", "climb (up a trunk)"],
           "P3": ["pounce_mouse", "attack (bite)"]},
)
S["cottontail"] = dict(
    social="alone or 2-3 nearby", role="prey", active="dawn/dusk",
    render_cap=3, speeds={"walk": 0.8, "run": 8.0},
    alert_m=25, flee_m=6, alert_hold_s=[0, 0],
    on_notice="freezes flat and still (hard to see) instead of running",
    flee="bolts at 6 m, or if looked at for 2 s within 10 m: zig-zags 20-40 m to cover",
    defend="none", attack=None,
    hp={"any": 5},
    bedded="",
    anchors=["grass edge", "canebrake", "deadfall_tangle"],
    staged_max_m=20, flushable=True,
    anim_family="small",
    anims={"P1": ["idle", "hop (walk)", "run (bound)", "death"], "P2": ["graze (nibble)", "freeze (alert)"], "P3": []},
    snare="the tier 2 snare on game trails catches cottontails",
)
S["beautiful_armadillo"] = dict(
    social="alone or 2", role="harmless", active="night",
    render_cap=2, speeds={"walk": 0.6, "run": 4.0},
    alert_m=25, flee_m=12, alert_hold_s=[0, 0],
    on_notice="poor eyes: it notices a walking player only at 12 m (25 m if the player jogs)",
    flee="jumps straight up when startled (its signature), then scuttles to a thicket or burrow",
    defend="none", attack=None,
    hp={"any": 20},
    armour="its shell takes 60% damage from hits that land on the back",
    bedded="",
    anchors=["grass edge", "bottomland"],
    staged_max_m=25, flushable=True,
    anim_family="small",
    anims={"P1": ["idle", "walk", "run", "death"], "P2": ["graze (dig, nose down)", "startle_jump"], "P3": ["hit"]},
)

# Time from standing (or walking) to top run speed when an animal bolts or charges, linear.
# Systems design asked for ~0.6 s on the deer (fe99cb9) so the first moment of a bolt is catchable.
ACCEL_S = {
    "white_tailed_deer": 0.6, "elk": 0.8, "caribou": 0.8, "mastodon": 1.5, "flat_headed_peccary": 0.5,
    "tapir": 0.8, "ground_sloth": 1.0, "giant_beaver": 0.6, "wolf": 0.5, "dire_wolf": 0.5,
    "jaguar": 0.3, "short_faced_bear": 0.8, "black_bear": 0.7, "wild_turkey": 0.4,
    "passenger_pigeon": 0.3, "gray_fox": 0.4, "cottontail": 0.3, "beautiful_armadillo": 0.3,
}
ACCEL_NOTE = ("Flee and charge acceleration: run speed ramps linearly from 0 to top speed over accel_s (systems design's ask, fe99cb9). "
              "A deer bolting at 20 m covers about 9 m in the ~1.05 s a full throw (28 m/s) takes to reach it, so it's about 29 m off when the spear lands. "
              "Small game (cottontail 0.3 s, turkey 0.4 s, pigeons) stays hard to hit once it bolts, on purpose. The armadillo's 0.3 s starts after its 0.5 s startle jump. "
              "Big animals are slow to get going (elk 0.8 s, mastodon 1.5 s), which also gives a player a moment to dodge a charge. Applies from a standstill or a walk; an animal already running keeps its speed")

# --------------------------------------------------------------------------------------------
# 4. Drops. Item ids are proposals for systems design; counts are per animal.
# --------------------------------------------------------------------------------------------
ITEMS = {
    "meat": "raw meat portion (~0.5 kg); spoils; cook, dry or smoke",
    "fat": "fat/tallow portion; torches, waterproofing, cooking",
    "hide_small": "raw small hide (fox, cottontail, beaver)",
    "hide_medium": "raw medium hide (deer, peccary, wolf, tapir)",
    "hide_large": "raw large hide (elk, caribou, bear, jaguar)",
    "hide_huge": "raw huge hide (mastodon, sloth): thick, for shields, tents and soles",
    "fur_wolf": "wolf pelt, grizzled grey: the tier 2 wolf-fur hat",
    "fur_bear": "bear pelt, heavy and shaggy: the tier 2 fur mantle",
    "fur_jaguar": "jaguar pelt: a prize mantle or rug",
    "fur_fox": "fox pelt: trim, ear flaps, small mittens",
    "fur_beaver": "beaver pelt: dense and warm; foot-wraps and linings",
    "fur_rabbit": "rabbit skin: strips twisted into a rabbit-skin blanket",
    "fur_caribou": "caribou winter hide with hair: the warmest sleeping fur",
    "sinew": "sinew bundle (backstrap and leg tendons): sewing thread, bowstring, hafting, snares",
    "bone": "bone pieces: needles, awls, gorge hooks, spit fittings",
    "long_bone": "long leg bone: marrow, fleshers, larger tools",
    "antler": "antler: billet, pressure flaker, atlatl hook",
    "feathers": "flight feathers: arrow and dart fletching",
    "bladder": "bladder or stomach: the leather drink pouch",
    "teeth_claws": "teeth and claws: ornaments and trophies",
    "beaver_incisor": "giant beaver incisor: a ready-made chisel or gouge",
    "tusk_ivory": "mastodon tusk ivory: later tiers (ornament, points, handles)",
    "shell_plates": "armadillo shell: a bowl, or scutes for ornament",
}

DROPS = {
    "white_tailed_deer": {"meat": [8, 12], "fat": [1, 1], "hide_medium": [1, 1], "sinew": [2, 2], "bone": [3, 4], "long_bone": [2, 2], "bladder": [1, 1], "antler": "2 (bucks)"},
    "elk": {"meat": [20, 28], "fat": [2, 3], "hide_large": [1, 1], "sinew": [3, 4], "bone": [5, 6], "long_bone": [2, 2], "bladder": [1, 1], "teeth_claws": "2 canine 'ivories'", "antler": "4 (bulls)"},
    "caribou": {"meat": [14, 18], "fat": [2, 2], "fur_caribou": [1, 1], "sinew": [3, 3], "bone": [4, 4], "long_bone": [2, 2], "antler": [2, 2]},
    "mastodon": {"meat": [80, 120], "fat": [10, 15], "hide_huge": [2, 3], "sinew": [6, 8], "bone": [10, 12], "long_bone": [4, 4], "tusk_ivory": [2, 2]},
    "flat_headed_peccary": {"meat": [5, 7], "fat": [1, 1], "hide_medium": [1, 1], "sinew": [1, 1], "bone": [2, 2], "teeth_claws": "2 tusks"},
    "tapir": {"meat": [14, 18], "fat": [2, 2], "hide_medium": [1, 2], "sinew": [2, 2], "bone": [4, 4], "long_bone": [2, 2]},
    "ground_sloth": {"meat": [40, 60], "fat": [4, 6], "hide_huge": [1, 1], "sinew": [4, 4], "bone": [8, 8], "long_bone": [4, 4], "teeth_claws": "3 great claws"},
    "giant_beaver": {"meat": [6, 8], "fat": [2, 3], "fur_beaver": [1, 1], "bone": [2, 2], "beaver_incisor": [2, 2]},
    "wolf": {"meat": [4, 5], "fur_wolf": [1, 1], "sinew": [1, 1], "bone": [2, 2], "teeth_claws": "4 fangs"},
    "dire_wolf": {"meat": [5, 7], "fur_wolf": [1, 1], "sinew": [2, 2], "bone": [3, 3], "teeth_claws": "4 fangs"},
    "jaguar": {"meat": [6, 8], "fur_jaguar": [1, 1], "sinew": [2, 2], "bone": [3, 3], "teeth_claws": "fangs 4, claws 8"},
    "short_faced_bear": {"meat": [40, 50], "fat": [8, 10], "fur_bear": [1, 1], "hide_large": [1, 1], "sinew": [4, 4], "bone": [8, 8], "long_bone": [4, 4], "teeth_claws": "fangs 4, claws 10 (a trophy)"},
    "black_bear": {"meat": [16, 22], "fat": [6, 8], "fur_bear": [1, 1], "sinew": [2, 3], "bone": [4, 4], "long_bone": [2, 2], "teeth_claws": "claws 10"},
    "wild_turkey": {"meat": [3, 4], "feathers": [8, 12], "bone": [1, 2]},
    "passenger_pigeon": {"meat": [1, 1], "feathers": [1, 2]},
    "gray_fox": {"meat": [1, 2], "fur_fox": [1, 1], "bone": [1, 1]},
    "cottontail": {"meat": [1, 2], "fur_rabbit": [1, 1], "bone": [1, 1]},
    "beautiful_armadillo": {"meat": [3, 4], "fat": [1, 1], "shell_plates": [1, 1], "bone": [1, 1]},
}

SIZE_CLASS = {
    "small": ["cottontail", "passenger_pigeon", "wild_turkey", "gray_fox", "beautiful_armadillo"],
    "medium": ["white_tailed_deer", "flat_headed_peccary", "giant_beaver", "wolf", "dire_wolf", "jaguar"],
    "large": ["elk", "caribou", "tapir", "black_bear"],
    "megafauna": ["mastodon", "ground_sloth", "short_faced_bear"],
}
HARVEST = {
    "small": {"tool_tier1": "by hand (pluck or skin small game), hammerstone to crack bones", "time_s": 3, "scent_m": 0},
    "medium": {"tool": "a sharp chert edge (flake or butchering knife) to skin; hammerstone alone gives meat and bone but a ruined hide", "time_s": 8, "scent_m": 250},
    "large": {"tool": "chert butchering knife; hide scraper later at camp", "time_s": 12, "scent_m": 400},
    "megafauna": {"tool": "chert knife and axe; butcher in place in stages, take what you can carry", "time_s": 20, "scent_m": 600},
}

# --------------------------------------------------------------------------------------------
# 5. Materials per species (for systems design): what the carcass gives as a covering
# --------------------------------------------------------------------------------------------
# covering: pelt = kept with the hair on (fur); hide = de-haired into leather; shell; feathers
MATERIALS = {
    "white_tailed_deer": {"covering": "hide", "antler": "bucks", "feathers": False, "key": "sinew, bone, bladder: the tier 2 workhorse"},
    "elk": {"covering": "hide", "antler": "bulls", "feathers": False, "key": "big hide for tents; canine ivories"},
    "caribou": {"covering": "pelt", "antler": "both sexes", "feathers": False, "key": "warmest sleeping fur"},
    "mastodon": {"covering": "hide", "antler": False, "feathers": False, "key": "thick hide, tusk ivory, a lot of meat and fat"},
    "flat_headed_peccary": {"covering": "hide", "antler": False, "feathers": False, "key": "tusks"},
    "tapir": {"covering": "hide", "antler": False, "feathers": False, "key": "thick hide"},
    "ground_sloth": {"covering": "hide", "antler": False, "feathers": False, "key": "great claws"},
    "giant_beaver": {"covering": "pelt", "antler": False, "feathers": False, "key": "incisors (chisels), fat"},
    "wolf": {"covering": "pelt", "antler": False, "feathers": False, "key": "wolf fur (hat)"},
    "dire_wolf": {"covering": "pelt", "antler": False, "feathers": False, "key": "wolf fur (hat)"},
    "jaguar": {"covering": "pelt", "antler": False, "feathers": False, "key": "prize pelt"},
    "short_faced_bear": {"covering": "pelt", "antler": False, "feathers": False, "key": "bear fur (mantle), claws, fat"},
    "black_bear": {"covering": "pelt", "antler": False, "feathers": False, "key": "bear fur (mantle), fat"},
    "wild_turkey": {"covering": "feathers", "antler": False, "feathers": True, "key": "fletching"},
    "passenger_pigeon": {"covering": "feathers", "antler": False, "feathers": True, "key": "food in bulk"},
    "gray_fox": {"covering": "pelt", "antler": False, "feathers": False, "key": "trim fur"},
    "cottontail": {"covering": "pelt", "antler": False, "feathers": False, "key": "rabbit skins (blanket strips)"},
    "beautiful_armadillo": {"covering": "shell", "antler": False, "feathers": False, "key": "shell bowl"},
}

# --------------------------------------------------------------------------------------------
# 6. Hunting rules (Joe, Nov 30): a tier 1 spear can kill a deer, hard not instant; small game in tier 1
# --------------------------------------------------------------------------------------------
HUNTING = {
    "hit_zones": {
        "vital": {"where": "heart and lungs, just behind the front leg", "damage_x": 2.0},
        "head_neck": {"damage_x": 1.5},
        "body": {"damage_x": 1.0},
        "leg": {"damage_x": 0.6, "effect": "limps: run speed x0.6 for the rest of its life (systems design's rule, adopted)"},
    },
    "bleed": {"per_10_damage_hp_s": 1.0, "lasts_s": 20, "stuck_spear": "the 20 s clock is paused while a spear is stuck in the wound: it keeps the wound open", "trail": "a blood decal every 3 m while bleeding; wounded prey run 150-250 m, then stop and stand or bed down"},
    "deer_with_a_tier1_spear": [
        "A doe has 45 hp; a wooden spear does 14 (thrown damage is systems design's number; these use 14).",
        "Vital hit: 28 damage, then 2.8 hp/s for 20 s = dead in about 6 s, 50-80 m away. One good throw from cover, then a short track.",
        "Body hit: 14 damage, then 1.4 hp/s for 20 s = 42 total. The doe survives on 3 hp and beds down after 150-250 m. Follow the blood and finish it.",
        "Leg hit: 8 damage and it limps for good (x0.6 speed): you can catch it in thick cover.",
        "What makes it hard: getting inside throwing range (deer notice you at 60 m and run at 30 m), and the alert pause is your only window. Approach from cover, walk don't jog, and catch them grazing or bedded.",
        "Bucks have 55 hp: a vital hit still kills, a body hit needs two.",
    ],
    "tier1_methods": {
        "thrown_spear": "every animal; the main tier 1 hunting weapon once throwing is in (systems design)",
        "thrown_stone": "any stone pickup, 6 damage, short range: kills cottontails and pigeons, stuns turkeys for 2 s",
        "proposed_rabbit_stick": "for systems design: a curved throwing stick (tier 1, 1 sapling or branch). Spins flat, 8 damage, wide hit; the classic small-game tool",
        "proposed_deadfall": "for systems design: a figure-4 deadfall (sticks and a flat stone), no cordage needed. Set on a game trail, it catches a cottontail or armadillo overnight. The tier 2 snare replaces it",
        "by_hand": "armadillos can be grabbed if you reach one before it bolts; fish in shallow spring runs can be grabbed or pinned",
    },
    "turkey_hunting": [
        "Stalking works with the scaled flee: crouch-walking through grass, a turkey notices at about 18 m in the open and 14 m in semi-open woods, and stares 1-3 s. A stone or spear thrown from 15-20 m while it's unaware or staring hits.",
        "Stones are the turkey weapon: a full stone (8) kills an alert turkey with a body hit (8 hp); unaware, a half-charge stone is enough (x1.5).",
        "Roost ambush: at dusk and dawn, flocks roost in trees near water. A roosting turkey notices at x0.5 and only flies down at first light, so a crouched approach under the roost works.",
        "Flush shots: a flushed turkey climbs slowly for about 1 s; a stone or spear within 10 m can take it then.",
        "Turkeys are the hard small game on purpose, but every one of these works. Cottontails and gopher tortoises are the easy first hunts.",
    ],
    "tier1_targets": ["cottontail", "wild turkey", "passenger pigeon", "beautiful armadillo", "giant beaver (on land)", "white-tailed deer (hard)", "fish (shallows)"],
}

# --------------------------------------------------------------------------------------------
# 7. Hit zones, awareness, stuck spears, field skinning (answers to systems design f4d0684)
# --------------------------------------------------------------------------------------------
# Shapes are given in body units so they fit any model once it's scaled to true size:
#   H = shoulder height (hips for the sloth; standing height for birds), L = torso length
#   (front of chest to rump, no head or tail). x runs from the front of the chest (0) back to the
#   rump (1); y is height above the ground in H.
HIT_ZONE_FAMILIES = {
    "quadruped": {
        "vitals": "sphere; centre x 0.30 (just behind the front leg), y 0.65; radius per family below",
        "head_neck": "capsule from the top front of the chest (x 0, y 0.9) along the neck to the nose; radius per family",
        "body": "box over the torso: x 0 to 1, y 0.5 to 1.0, full width",
        "legs": "4 capsules from the body's underside (y 0.5) to the feet; radius per family",
    },
    "radii_in_H": {
        "cervid": {"vitals": 0.13, "head_neck": 0.09, "legs": 0.05},
        "suid": {"vitals": 0.15, "head_neck": 0.14, "legs": 0.07},
        "canid": {"vitals": 0.12, "head_neck": 0.12, "legs": 0.06},
        "felid": {"vitals": 0.12, "head_neck": 0.13, "legs": 0.07},
        "ursid": {"vitals": 0.14, "head_neck": 0.14, "legs": 0.09},
        "proboscidean": {"vitals": 0.10, "head_neck": 0.20, "legs": 0.12},
        "sloth": {"vitals": 0.12, "head_neck": 0.12, "legs": 0.09},
        "rodent": {"vitals": 0.16, "head_neck": 0.16, "legs": 0.08},
        "armadillo": {"vitals": 0.16, "head_neck": 0.14, "legs": 0.07},
    },
    "bird_large": "turkey: head sphere (radius 0.06 H at the head) x1.5; vitals sphere at the breast (radius 0.12 H) x2; body ellipsoid x1; legs capsules x0.6",
    "tiny": "animals under 10 hp (cottontail, pigeon): head and body only, no legs or vitals. Any hit kills a pigeon; a stone at any charge kills a cottontail",
    "priority": "where shapes overlap, the hit counts as vitals, then head and neck, then legs, then body",
    "attach": "at import, parent each shape to the skeleton bone nearest its centre in the rest pose (BoneAttachment3D), so it follows the animation. Don't go by bone names: Tripo's names differ between animals (limb chains are numbered differently, and many bones are just 'bone_21')",
    "debug": "a debug toggle that draws the shapes, so Joe and the build can check them on each model",
    "overrides": {
        "mastodon": "head x0.5, not x1.5: a thick skull and tusks. Vitals stay x2",
        "beautiful_armadillo": "a shell zone over the top half of the body: x0.6 from spears and stones; blunt melee (hammerstone, hafted hammerstone) does full damage, so clubbing works",
        "ground_sloth": "H is hip height; the shapes follow the bones when it browses upright, so the vitals face the player when it rears",
    },
}
HIT_ZONE_FAMILY_OF = {
    "white_tailed_deer": "cervid", "elk": "cervid", "caribou": "cervid", "mastodon": "proboscidean",
    "flat_headed_peccary": "suid", "tapir": "suid", "ground_sloth": "sloth", "giant_beaver": "rodent",
    "wolf": "canid", "dire_wolf": "canid", "gray_fox": "canid", "jaguar": "felid",
    "short_faced_bear": "ursid", "black_bear": "ursid", "wild_turkey": "bird_large",
    "passenger_pigeon": "tiny", "cottontail": "tiny", "beautiful_armadillo": "armadillo",
}
AWARENESS = {
    "fits": "Yes, the unaware x1.5 rule fits, with these states counted as unaware",
    "unaware": ["rest and bedded (until it flushes)", "graze, forage, drink", "wander and travel", "the armadillo inside its short sight range until it notices"],
    "aware": ["alert (the stare-and-stamp pause; this is when most throws happen, so they get x1.0)", "flee and look-back", "defend, display, charge, attack", "predators stalking or shadowing the player (they're hunting you)", "the cottontail's freeze (its alert)", "wounded animals, for the rest of their life", "any animal for 60 s after it last fled or was alarmed"],
    "herd": "shared alarm: once one member is aware, the whole group is within 0.5 s",
    "timing": "use the target's state at the moment the projectile hits, not at release",
    "one_hit": "the bonus applies only to the hit that lands while unaware; that hit makes the animal aware",
}
STUCK_SPEAR = {
    "attach": "parent the spear to the bone nearest the hit point (the same nearest-bone rule as the hit zones), keeping the hit position and angle; 25-35% of its length buried",
    "effects": ["while stuck, the bleed clock is paused (the wound stays open)", "medium animals run at x0.85 while dragging a spear; large and megafauna don't slow", "the stuck spear marks which animal in a herd is wounded"],
    "falling_out": "each 50 m a medium or large animal runs through brush or forest, 25% chance the spear falls out: it lies on the blood trail as a clue, and the bleed clock resumes. Small game is pinned and dies anyway",
    "max": "up to 3 spears per animal",
    "persistence": "an animal carrying the player's spear doesn't despawn while the player is within 800 m, and its blood decals last 10 minutes. If it leaves the simulation alive anyway, the spear drops at its last position (systems design's rule)",
    "death": "the spear stays in the carcass and comes out as the first butchering step (or lies by it, per systems design)",
}
SKINNING = {
    "confirmed": "Yes: the hide scraper is the field skinning edge for small and medium kills",
    "speed": "butchering a medium kill with the scraper takes x1.25 the time (10 s for a deer); the knife is x1.0. Times are systems design's 3/8/12/20 s (b4369c4), adopted",
    "large": "large needs the knife, megafauna the knife and flint axe, as systems design's table says. Systems design: please rename 'huge' to 'megafauna' to match this spec",
}

# Small game asked for by Joe ("rabbits and the like"). New animals need animal research to confirm
# and art to build: proposals only, routed through the production manager.
SMALL_GAME_CANDIDATES = [
    {"id": "gray_squirrel", "name": "Gray squirrel", "where": "beech and oak forest (parkland, hardwood groves)", "tier1": "thrown stone or rabbit stick", "drops": "meat 1, small pelt", "why": "the most common small game in a beech-oak forest; constant movement helps sightings"},
    {"id": "ruffed_grouse", "name": "Ruffed grouse", "where": "closed and mixed forest, plateau", "tier1": "thrown stick or stone at a flush", "drops": "meat 1, feathers 4", "why": "a loud flush underfoot; plateau forests"},
    {"id": "raccoon", "name": "Raccoon", "where": "creeks, bottomland, sloughs", "tier1": "spear; trees itself when chased", "drops": "meat 2, pelt (ringed tail)", "why": "night camp raider; fur for hats and trim"},
    {"id": "muskrat", "name": "Muskrat", "where": "marsh, sloughs, Summerville Bottoms", "tier1": "spear at the bank; deadfall", "drops": "meat 1, small dense pelt", "why": "small fur source in the swamp region"},
    {"id": "box_turtle", "name": "Eastern box turtle", "where": "forest floor and edges", "tier1": "pick up by hand", "drops": "meat 1, shell (bowl, rattle)", "why": "the easiest food in the game; a shell container"},
    {"id": "waterfowl", "name": "Waterfowl (wood duck, mallard, Canada goose)", "where": "marsh, sloughs, the river (map-data already lists waterfowl for the Bottoms)", "tier1": "thrown stick at a take-off; tier 2 arrows", "drops": "meat 1-3, feathers 6-10, down", "why": "map-data's Summerville Bottoms plan already includes them"},
]

# Fish. Species are proposals from the upper Coosa drainage for animal research to confirm.
FISH = [
    {"id": "brook_trout", "name": "Brook trout", "water": "cold plateau creeks and spring runs (order 1-2); late-glacial cold water", "size_m": 0.25, "meat": 1, "tier1": "grab or pin in shallow runs", "tier2": "pole and gorge hook"},
    {"id": "redhorse", "name": "Redhorse sucker", "water": "river and creek runs; schools at springs and fords", "size_m": 0.5, "meat": 2, "tier1": "spear in riffles at fords", "tier2": "pole, weir"},
    {"id": "redeye_bass", "name": "Redeye (Coosa) bass", "water": "rocky creek pools", "size_m": 0.3, "meat": 1, "tier1": "spear in pools", "tier2": "pole and gorge hook"},
    {"id": "redbreast_sunfish", "name": "Redbreast sunfish", "water": "creeks, slow pools", "size_m": 0.18, "meat": 1, "tier1": "grab in shallows", "tier2": "pole"},
    {"id": "channel_catfish", "name": "Channel catfish", "water": "the river's deep pools and backwaters", "size_m": 0.6, "meat": 3, "tier1": "no (deep water)", "tier2": "pole with bait at night"},
    {"id": "bullhead", "name": "Brown bullhead", "water": "sloughs and marsh", "size_m": 0.3, "meat": 1, "tier1": "grab in the mud at low water", "tier2": "pole"},
    {"id": "longnose_gar", "name": "Longnose gar", "water": "sloughs and river backwaters (Summerville Bottoms)", "size_m": 1.0, "meat": 3, "tier1": "spear when it basks at the surface", "tier2": "pole", "extra": "hard diamond scales: arrow points and ornaments"},
    {"id": "american_eel", "name": "American eel", "water": "the river and larger creeks, under rocks", "size_m": 0.8, "meat": 3, "tier1": "grab under rocks at night", "tier2": "pole, eel pot"},
]
FISH_RULES = {
    "where": "fish spawn in water from map-data's streams (by stream order), swamps and sloughs; most around fords, spring runs, pools below falls (Pour-off Falls) and sloughs",
    "behaviour": "visible as shapes in clear creeks; scatter if the player comes within 5 m at a jog or 3 m at a walk, then settle back after 10-20 s. Bottom fish (catfish, bullhead, eel) are only out at night or in murky water",
    "drops": "meat 1-3 portions, small bones (gorge hooks, needles); gar also gives scales",
    "art": "simple swim-loop and flop clips; fish can be vertex-animated (no rig)",
}

# --------------------------------------------------------------------------------------------
# 8. Combat clips: attacks and hit reactions per animal (for art). Times in seconds;
#    "hit" is when the damage lands, reach in metres from the animal's front.
# --------------------------------------------------------------------------------------------
COMBAT_CLIPS = {
    "white_tailed_deer": [
        ("hit", "react", "0.4 s flinch and sidestep"),
        ("hit_vital", "react", "0.6 s: the 'mule kick' (hind legs kick up, then it bolts); tells the player it was a heart or lung hit"),
        ("limp_walk / limp_run", "loop", "for leg hits (x0.6 speed for life)"),
        ("attack_antler", "attack", "buck only: 1.2 s head-down lunge, hit at 0.7, reach 1.8"),
    ],
    "elk": [
        ("hit", "react", "0.5 s flinch"), ("hit_vital", "react", "0.6 s hunch and stagger"),
        ("limp_walk / limp_run", "loop", "leg hits"),
        ("display_bugle", "warning", "bull: 2.5 s bugle and antler thrash before a charge"),
        ("attack_antler", "attack", "bull: 1.4 s charge-and-hook, hit at 0.8, reach 2.2"),
    ],
    "mastodon": [
        ("display_trumpet", "warning", "2.0 s: ears out, trunk up, head shake"),
        ("attack_tusk", "attack", "1.6 s tusk sweep, hit at 0.9, reach 3.5, knocks the player down"),
        ("hit", "react", "0.6 s head toss"),
    ],
    "flat_headed_peccary": [
        ("bluff_charge", "warning", "1.0 s rush that stops short, teeth clacking"),
        ("attack_bite", "attack", "0.6 s lunge and bite, hit at 0.3, reach 1.0"),
        ("hit", "react", "0.4 s squeal and flinch"),
    ],
    "ground_sloth": [
        ("rear_up", "warning", "2.0 s onto its hind legs, claws spread (holds as a loop)"),
        ("attack_swipe", "attack", "from upright: 1.2 s claw swipe, hit at 0.7, reach 2.5"),
        ("hit", "react", "0.6 s"),
    ],
    "giant_beaver": [("attack_bite", "attack", "0.7 s, hit at 0.35, reach 0.8"), ("hit", "react", "0.4 s")],
    "dire_wolf": [
        ("growl", "warning", "1.5 s loop: head low, hackles up, lips back"),
        ("bluff_rush", "warning", "1.0 s rush that stops 4-6 m short"),
        ("attack_bite", "attack", "0.6 s lunge and bite, hit at 0.3, reach 1.6"),
        ("attack_leap", "attack", "1.0 s leap that opens a fight, hit at 0.55, reach 4"),
        ("hit", "react", "0.4 s yelp and flinch"),
        ("hit_heavy", "react", "0.8 s stagger back; plays when the pack breaks off"),
        ("circle", "loop", "trot sideways around the player at 8-12 m"),
    ],
    "gray_fox": [("attack_bite", "attack", "0.5 s, hit at 0.25, reach 0.6"), ("hit", "react", "0.3 s")],
    "jaguar": [
        ("snarl", "warning", "1.0 s when the player spots it; then it slinks off or charges"),
        ("pounce", "attack", "1.0 s leap from up to 12 m, hit at 0.6, knocks the player down"),
        ("bite_hold", "loop", "on the downed player, 15 damage every 1.5 s"),
        ("hit", "react", "0.5 s; any hit breaks the hold"),
    ],
    "short_faced_bear": [
        ("rear_roar", "warning", "2.0 s standing roar"),
        ("bluff_charge", "warning", "1.5 s charge that stops 5 m short"),
        ("attack_swipe", "attack", "1.0 s, hit at 0.5, reach 2.2"),
        ("attack_bite", "attack", "1.2 s, hit at 0.7, reach 1.8"),
        ("hit", "react", "0.6 s"), ("hit_heavy", "react", "1.0 s rears back"),
    ],
    "black_bear": [
        ("bluff_charge", "warning", "1.2 s charge with a jaw pop, stops 5 m short"),
        ("attack_swipe", "attack", "0.9 s, hit at 0.45, reach 1.8"), ("hit", "react", "0.5 s"),
    ],
    "wolf": [
        ("growl", "warning", "as the dire wolf"), ("attack_bite", "attack", "0.6 s, hit at 0.3, reach 1.4"),
        ("hit", "react", "0.4 s"), ("circle", "loop", "as the dire wolf"),
    ],
    "tapir": [("attack_shove", "attack", "0.8 s, hit at 0.4, reach 1.2"), ("hit", "react", "0.5 s")],
    "caribou": [("hit", "react", "0.4 s"), ("limp_walk / limp_run", "loop", "leg hits")],
    "wild_turkey": [("hit", "react", "0.3 s wing-flap flinch"), ("death_flap", "death", "1.5 s of wing flapping on the ground")],
    "passenger_pigeon": [("death", "death", "a short tumble")],
    "cottontail": [("death_kick", "death", "0.8 s of kicks")],
    "beautiful_armadillo": [("startle_jump", "react", "also its hit reaction: jumps straight up"), ("hit", "react", "0.3 s")],
}
COMBAT_ORDER = [
    ("dire_wolf", "it's what kills Joe; the warning clips are what make the danger readable"),
    ("white_tailed_deer", "the tier 1 hunt: hit, mule kick, limp"),
    ("flat_headed_peccary", "first animal that fights back"),
    ("cottontail", "the first hunt"), ("wild_turkey", "the first hunt"),
    ("elk", "rut bull charge"), ("mastodon", "readable 'don't crowd it'"),
    ("short_faced_bear", "apex, from 60 min"), ("jaguar", "from 45 min"),
    ("ground_sloth", ""), ("giant_beaver", ""), ("gray_fox", ""), ("beautiful_armadillo", ""), ("passenger_pigeon", ""),
    ("wolf", "once built"), ("black_bear", "once built"), ("caribou", "once built"), ("tapir", "once built"),
]

# --------------------------------------------------------------------------------------------
# 9. The first 30 minutes: the animal side (systems design leads the whole opening)
# --------------------------------------------------------------------------------------------
OPENING = [
    {"min": "0-1", "player": "spawns at the Great Beech facing west",
     "animals": "A turkey flock (4-6) scratches beech mast 35-45 m off: life in view from the first second"},
    {"min": "1-2", "player": "walks to Beech Spring (systems design's first goal)",
     "animals": "Staged: a doe and a young deer (a doe scaled 0.6 until art makes a fawn) drinking at Beech Spring, unaware, 50-65 m off as the player arrives (a doe is 16 px tall at about 66 m, the readable limit; systems design's 60-80 m is too far at the far end). They lift their heads, stare, stamp and trot into the beech"},
    {"min": "2-13", "player": "water, gathering, tools, fire",
     "animals": "Prey-only director nudging at 60 s; working flushes while the player gathers; a pigeon flyover at about 3 min"},
    {"min": "10-20", "player": "",
     "animals": "A mastodon family at the Blowing Spring lick, about 740 m north, seen from rising ground: a reason to look past the valley (for systems design to point at if it wants)"},
    {"min": "16-20", "player": "two throwing spears made at the fire; goal: hunt something small",
     "animals": "Staged flush, if the player hasn't hunted yet: a cottontail (or turkey) bolts 15-25 m ahead within 150 m of the fire. If it gets away, another within 2 min, up to 3"},
    {"min": "~20-25", "player": "",
     "animals": "Predator signs only: a fresh deer kill with wolf tracks at a bone scatter on the route out; a gray fox watching from a ledge"},
    {"min": "25-35", "player": "first danger, readable",
     "animals": "The gentle wolf pair: two young dire wolves with gray-wolf rules. A howl 20-40 s first, then they cross open ground broadside 60-90 m off, follow at 40-60 m, and leave at a torch or fire. They come in only if the player is weak (under 40), sprints away from them, carries fresh meat or hits one: one at a time, with a 3 s growl"},
    {"min": "35-60", "player": "",
     "animals": "Introduction phase (from 35 min or the first sleep, whichever is later): predators x0.5, one group at most, no jaguar or short-faced bear"},
    {"min": "60+", "player": "",
     "animals": "The wild phase: full rules. Packs stay 2-3 within 2 km of the Great Beech; the valley floor gets packs of 4+ and the short-faced bear only after the first hour"},
]

ANIM_PRIORITY = [
    # wave, species, why
    (1, "white_tailed_deer", "the most common animal in every region; doe and buck"),
    (1, "wild_turkey", "flocks and flushes; the avian rig"),
    (1, "cottontail", "the most frequent flush"),
    (1, "elk", "herds in the valley and on the plateau; cow and bull"),
    (1, "passenger_pigeon", "flyovers: fly loop and takeoff only; can be vertex-animated"),
    (2, "dire_wolf", "the first real threat; needs attack for combat"),
    (2, "flat_headed_peccary", "common, and the first animal that charges"),
    (2, "mastodon", "the showcase animal; cow and bull"),
    (2, "gray_fox", "dusk sightings and flushes"),
    (3, "beautiful_armadillo", "night flushes"),
    (3, "giant_beaver", "Summerville Bottoms; needs swim"),
    (3, "ground_sloth", "rare; the upright browse is its look"),
    (3, "jaguar", "rare by design (ambush)"),
    (3, "short_faced_bear", "apex, very rare"),
    (4, "black_bear", "once rigged"),
    (4, "wolf", "once built"),
    (4, "caribou", "once built; cold-month event"),
    (4, "tapir", "once built"),
]


def build():
    fauna_ids = [
        "white_tailed_deer", "elk", "caribou", "mastodon", "flat_headed_peccary", "tapir", "ground_sloth",
        "giant_beaver", "wolf", "dire_wolf", "jaguar", "short_faced_bear", "black_bear", "wild_turkey",
        "passenger_pigeon", "gray_fox", "cottontail", "beautiful_armadillo",
    ]
    assert set(S) == set(fauna_ids), set(S) ^ set(fauna_ids)
    assert set(DROPS) == set(fauna_ids)
    assert set(MATERIALS) == set(fauna_ids)
    assert set(ACCEL_S) == set(fauna_ids)
    assert sorted(sum(SIZE_CLASS.values(), [])) == sorted(fauna_ids)
    assert sorted(s for _, s, _ in ANIM_PRIORITY) == sorted(fauna_ids)
    assert set(COMBAT_CLIPS) == set(fauna_ids) and sorted(a for a, _ in COMBAT_ORDER) == sorted(fauna_ids)
    for d in DROPS.values():
        for k in d:
            assert k in ITEMS, k
    size_of = {s: c for c, ss in SIZE_CLASS.items() for s in ss}
    wave_of = {s: w for w, s, _ in ANIM_PRIORITY}
    species = {}
    for sid in fauna_ids:
        rec = dict(S[sid])
        rec["size_class"] = size_of[sid]
        rec["speeds"] = dict(rec["speeds"], accel_s=ACCEL_S[sid])
        rec["materials"] = MATERIALS[sid]
        rec["hit_zone_family"] = HIT_ZONE_FAMILY_OF[sid]
        rec["drops"] = DROPS[sid]
        rec["harvest"] = HARVEST[size_of[sid]]
        rec["anim_wave"] = wave_of[sid]
        species[sid] = rec
    out = {
        "about": "Seven Sages creature design: encounters, behaviour, animations and drops. Species ids match map/fauna/chattooga_fauna.json, which keeps zone weights, group sizes and true sizes. Generated by creatures/tools/build_creature_spec.py; edit there.",
        "date": "2026-11-30",
        "units": "metres, seconds, m/s; damage and hp on the build's weapon scale (spear 14, hafted hammerstone 10, hammerstone 6, digging stick 4; player health 100)",
        "encounters": ENCOUNTERS,
        "regions": REGIONS,
        "accel_note": ACCEL_NOTE,
        "clip_info": CLIP_INFO,
        "animation_priority": [{"wave": w, "species": s, "why": why} for w, s, why in ANIM_PRIORITY],
        "opening_first_30_min": OPENING,
        "combat_clips": {sid: [{"clip": c, "kind": k, "what": w} for c, k, w in v] for sid, v in COMBAT_CLIPS.items()},
        "combat_clip_order": [{"species": a, "why": b} for a, b in COMBAT_ORDER],
        "hunting": HUNTING,
        "hit_zones": HIT_ZONE_FAMILIES,
        "awareness": AWARENESS,
        "stuck_spear": STUCK_SPEAR,
        "field_skinning": SKINNING,
        "small_game_candidates": SMALL_GAME_CANDIDATES,
        "fish": {"rules": FISH_RULES, "species": FISH},
        "items": ITEMS,
        "species": species,
    }
    (ROOT / "chattooga_creatures.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    print("wrote", ROOT / "chattooga_creatures.json", len(species), "species")
    write_docs(out)


NAMES = {
    "white_tailed_deer": "White-tailed deer", "elk": "Elk", "caribou": "Caribou", "mastodon": "Mastodon",
    "flat_headed_peccary": "Flat-headed peccary", "tapir": "Vero tapir", "ground_sloth": "Jefferson's ground sloth",
    "giant_beaver": "Giant beaver", "wolf": "Gray wolf", "dire_wolf": "Dire wolf", "jaguar": "Jaguar",
    "short_faced_bear": "Short-faced bear", "black_bear": "Black bear", "wild_turkey": "Wild turkey",
    "passenger_pigeon": "Passenger pigeon", "gray_fox": "Gray fox", "cottontail": "Cottontail",
    "beautiful_armadillo": "Beautiful armadillo",
}
GEN = "<!-- Generated by creatures/tools/build_creature_spec.py from the same data as chattooga_creatures.json. Edit the script, not this file. -->\n\n"


def _hp(h):
    return ", ".join(f"{k} {v}" if k != "any" else str(v) for k, v in h.items())


DANGER = {
    "white_tailed_deer": "rare: rut buck, cornered (12)", "elk": "rut bull charge (25)", "caribou": "none",
    "mastodon": "charge if crowded (45; bull 60)", "flat_headed_peccary": "herd charge (10 each, up to 3)",
    "tapir": "cornered shove (8)", "ground_sloth": "claw swipe within 3 m (30)", "giant_beaver": "cornered bite (12)",
    "wolf": "only if you're weak or at a kill (8)", "dire_wolf": "pack attack after a warning (10 each, 2 at once)", "jaguar": "ambush pounce (40, then 15s)",
    "short_faced_bear": "apex (swipe 35, bite 45)", "black_bear": "sow with cubs (20)", "wild_turkey": "none",
    "passenger_pigeon": "none", "gray_fox": "cornered bite (4)", "cottontail": "none", "beautiful_armadillo": "none",
}


def write_docs(out):
    sp = out["species"]
    # ---------------- behavior.md
    L = [GEN, "# Behaviour sheet\n\n",
         "How each animal acts in play. Group sizes and zone weights stay in map-data's `map/fauna/chattooga_fauna.json`; "
         "every number here is also in `creatures/chattooga_creatures.json` under `species`.\n\n",
         "## How every animal works\n\n",
         "- **States:** rest or bedded → graze or forage → wander → **alert** → flee, defend or attack → dead. Predators add stalk, and scavengers add feed.\n",
         "- **Noticing the player:** inside `alert_m × speed × sight`. Speed: still 0.6, walk 1.0, jog 1.6, sprint 2.2; crouched still 0.35, crouch-walking 0.5, and ×0.7 more when crouched in grass, cane or brush. Sight: open ground 1.3, semi-open 1.0, closed forest 0.7.\n",
         "- **The alert pause matters most for sightings.** Prey stop and stare for the listed seconds before they run. Right now they bolt the instant you're inside 30 m, so you rarely see them at all.\n",
         "- **Acceleration:** " + out["accel_note"] + ".\n",
         "- **Herds share alarm:** when one member goes on alert, the whole group follows within 0.5 s and flees together after its leader.\n",
         "- **Fire:** wolves and dire wolves keep off a lit torch and a campfire (see their rows). The jaguar and the short-faced bear ignore fire.\n",
         "- **Hit zones:** vital (heart and lungs, behind the front leg) ×2, head and neck ×1.5, body ×1, leg ×0.5 and slowed.\n",
         "- **Wounds:** a hit animal bleeds 1 hp/s for every 10 damage, for 20 s, leaving a blood trail (a decal every 3 m). Wounded prey run 150–250 m, then stop or bed down, so tracking pays. Details in `hunting.md`.\n",
         "- **Hit points** are on the build's weapon scale: wooden spear 14, hafted hammerstone 10, hammerstone 6. Joe: a tier 1 spear **can** kill a deer, but it should be hard; a vital hit plus a short track does it. Elk and bigger should wait for tier 2 points, darts and arrows.\n\n",
         "## At a glance\n\n",
         "| Animal | Social | Role | Active | Notices / flees (walk) | Run m/s (0 → top in) | Danger to player | HP |\n|---|---|---|---|---|---|---|---|\n"]
    for sid, r in sp.items():
        fl = f"{r['flee_m']} m" if r["flee_m"] else "doesn't flee"
        L.append(f"| {NAMES[sid]}{' *(not built)*' if r.get('not_built') else ''} | {r['social'].split(';')[0].split(' led by')[0].split(', following')[0]} | {r['role']} | {r['active'].split(';')[0]} | {r['alert_m']} m / {fl} | {r['speeds'].get('run', r['speeds'].get('fly', ''))} ({r['speeds']['accel_s']} s) | {DANGER[sid]} | {_hp(r['hp'])} |\n")
    L.append("\nPlayer speeds for comparison: walk 1.4, jog 3.25, sprint 6 m/s. Wolves, dire wolves, jaguars and bears are faster than a sprint, so the answer to a predator is cover, fire, a boulder top, or a fight, not running.\n\n## Each animal\n\n")
    for sid, r in sp.items():
        L.append(f"### {NAMES[sid]}{' (not built yet)' if r.get('not_built') else ''}\n")
        L.append(f"- **Social:** {r['social']}. Show at most {r['render_cap']} at once.\n")
        L.append(f"- **Active:** {r['active']}.\n")
        L.append(f"- **When it notices you** ({r['alert_m']} m at a walk, holds {r['alert_hold_s'][0]}–{r['alert_hold_s'][1]} s): {r['on_notice']}.\n")
        L.append(f"- **Flight:** {r['flee']}.\n")
        if r.get("defend"):
            L.append(f"- **Defends:** {r['defend']}.\n")
        if r["attack"]:
            L.append(f"- **Attack:** {r['attack']['damage']} damage, every {r['attack']['cooldown_s']} s: {r['attack']['who']}.\n")
        for k, lab in (("fire", "Fire"), ("escape", "Escape"), ("smell", "Smell"), ("camp", "Camp"), ("armour", "Armour"), ("bedded", "Bedded"), ("glimpse", "Director"), ("snare", "Snare"), ("render_note", "Rendering")):
            if r.get(k):
                L.append(f"- **{lab}:** {r[k]}.\n")
        L.append(f"- **Spawns at:** {', '.join(r['anchors'])}.\n\n")
    (ROOT / "behavior.md").write_text("".join(L))

    # ---------------- animations.md
    L = [GEN, "# Animation move list (for art)\n\n",
         "Ordered so the animals Joe sees most get moving first. **P1** stops the gliding T-pose; **P2** makes them behave; **P3** is flavour.\n\n",
         "## Rules for every clip\n\n",
         "- **In place, no root motion.** The game moves the animal; the clip only moves the legs. Author walk and run at the speed in the table so the build can match playback rate to ground speed.\n",
         "- **Same clip names on every animal** (below), so one animal script drives them all.\n",
         "- **Two models, one set of clips** where the rig matches: doe and buck, elk cow and bull, mastodon cow and bull. If the Tripo rigs differ, retarget rather than re-key.\n",
         "- **Families share timing.** Key the doe first, then adapt to elk (and caribou later). Key the dire wolf, then the fox and gray wolf. Key the short-faced bear, then the black bear.\n",
         "- **Death** ends on a pose that works as the carcass you butcher (lying on its side).\n\n",
         "| Clip | What |\n|---|---|\n"]
    for k, v in out["clip_info"].items():
        L.append(f"| `{k}` | {v} |\n")
    L.append("\n## Order of work\n\n")
    for wave in (1, 2, 3, 4):
        title = {1: "Wave 1: the most-seen animals (P1 first, then P2)", 2: "Wave 2: first threats and the showcase giant", 3: "Wave 3: rarer animals", 4: "Wave 4: once modelled and rigged"}[wave]
        L.append(f"### {title}\n\n| Animal | Walk / run m/s | P1 | P2 | P3 | Why now |\n|---|---|---|---|---|---|\n")
        for e in out["animation_priority"]:
            if e["wave"] != wave:
                continue
            r = sp[e["species"]]
            spd = " / ".join(str(r["speeds"][k]) for k in ("walk", "run", "fly", "swim") if k in r["speeds"])
            L.append(f"| {NAMES[e['species']]} | {spd} | {', '.join(r['anims']['P1'])} | {', '.join(r['anims']['P2'])} | {', '.join(r['anims']['P3']) or '—'} | {e['why']} |\n")
        L.append("\n")
    L.append("Suggested order inside a wave: every animal's P1, then every animal's P2. Wave 1 P1 is 27 clips across 7 models (deer and elk have two models each); with P2 it's about 50.\n\n")
    L.append("## Combat clips: attacks and hit reactions\n\n"
             "Every animal also needs `hit` and `death` (above). These are the fight clips, in order of need. **Warning** clips are what make a predator readable before it bites (rule: 3 s+ of visible warning before any attack except the jaguar's ambush). Times are for the build to sync damage: *hit at* is when the damage lands.\n\n"
             "| # | Animal | Clip | Kind | What | Why now |\n|---|---|---|---|---|---|\n")
    for i, e in enumerate(out["combat_clip_order"], 1):
        rows = out["combat_clips"][e["species"]]
        for j, c in enumerate(rows):
            L.append(f"| {i if j == 0 else ''} | {NAMES[e['species']] if j == 0 else ''} | `{c['clip']}` | {c['kind']} | {c['what']} | {e['why'] if j == 0 else ''} |\n")
    L.append("\n**For the survivor (art, via the production manager):** knocked down (mastodon tusk, jaguar pounce), get up, and a block-hit reaction.\n\n")
    L.append("**Note for Joe:** art reported Tripo has only a quadruped walk preset, and it broke on the wolf and bear. Hand-keying in Blender or buying an animal animation pack is still an open choice. This list works for either: a pack needs clips mapped to these names.\n")
    (ROOT / "animations.md").write_text("".join(L))

    # ---------------- hunting.md
    L = [GEN, "# Hunting and harvesting\n\n",
         "What each animal gives when butchered, what tool it takes, and how that feeds tier 2 (fur, hides, sinew, bone). "
         "**Recipes and exact costs belong to systems design;** the item ids here are proposals to build those recipes on.\n\n",
         "## The loop\n\n",
         "1. **Kill or find.** A kill leaves a carcass where the death clip ends. Wounded prey bleed and leave a trail.\n",
         "2. **Butcher in place.** Hold the use key over the carcass; time grows with size (below). Butchering is loud and smells: it can pull scavengers in from the listed range (wolves, foxes, and the short-faced bear from up to 600 m). That's the risk of a big kill.\n",
         "3. **Choose what to carry.** A large carcass gives more than you can carry; what's left stays for 10 minutes, then is left to scavengers and becomes a bone scatter.\n",
         "4. **Process at camp.** Raw hides spoil in about a day of game time unless scraped (tier 2 chert scraper) and worked at the tanning station into leather, or kept as fur (hair on). Meat spoils unless cooked, dried or smoked on the rack.\n\n",
         "**Hide quality:** 1–2 hits leave a good hide; more hits, or a kill with blunt tools only, leave a poor one (fewer usable pieces). It rewards clean hunting with points and darts.\n\n",
         "## Size class and materials (for systems design)\n\n"
         "**Pelt** = kept with the hair on (fur). **Hide** = hair scraped off and tanned into leather. Any pelt can also be scraped into leather.\n\n"
         "| Animal | Size | Covering | Antler | Feathers | Key material |\n|---|---|---|---|---|---|\n"]
    size_of = {x: c for c, ss in SIZE_CLASS.items() for x in ss}
    for sid, r in sp.items():
        m = r["materials"]
        L.append(f"| {NAMES[sid]}{' *(not built)*' if r.get('not_built') else ''} | {size_of[sid]} | {m['covering']} | {m['antler'] or '—'} | {'yes' if m['feathers'] else '—'} | {m['key']} |\n")
    H = out["hunting"]
    L += ["\n## Tier 1 hunting (Joe, Nov 30)\n\n",
          "Small game must be huntable in tier 1, and a wooden spear can kill a deer: hard, not instant. Spears will be throwable (systems design is speccing the throw).\n\n",
          "**Hit zones:** " + "; ".join(f"{k.replace('_', ' and ')} ×{v['damage_x']}" + (f" ({v['effect']})" if v.get('effect') else "") for k, v in H["hit_zones"].items()) + ".\n\n",
          f"**Bleeding:** {H['bleed']['per_10_damage_hp_s']} hp/s for every 10 damage, for {H['bleed']['lasts_s']} s. {H['bleed']['trail'][0].upper() + H['bleed']['trail'][1:]}.\n\n",
          "**A deer with a tier 1 spear:**\n\n"] + [f"- {x}\n" for x in H["deer_with_a_tier1_spear"]] + [
          "\n**Tier 1 methods:**\n\n"] + [f"- **{k.replace('_', ' ').replace('proposed ', 'proposed: ').capitalize()}:** {v}.\n" for k, v in H["tier1_methods"].items()] + [
          "\n**Tier 1 targets:** " + ", ".join(t.replace('_', ' ') for t in H["tier1_targets"]) + ".\n\n",
          "**Turkeys, the hard small game, and how to get them:**\n\n"] + [f"- {x}\n" for x in H["turkey_hunting"]] + ["\n",
          "## More small game (proposals for animal research and art)\n\n",
          "Joe asked for rabbits *and the like*. The cottontail is built; these would round out tier 1 hunting. Animal research should confirm each for ~12,500 years ago, and art would need to build them. They go through the production manager.\n\n",
          "| Animal | Where | Tier 1 way to get it | Drops | Why |\n|---|---|---|---|---|\n"]
    for c in out["small_game_candidates"]:
        L.append(f"| {c['name']} | {c['where']} | {c['tier1']} | {c['drops']} | {c['why']} |\n")
    F = out["fish"]
    L += ["\n## Fish\n\n",
          "Proposed species for the upper Coosa drainage (the Chattooga River and its creeks), for animal research to confirm. Fishing poles and gorge hooks are tier 2; tier 1 is grabbing and spearing in shallow water.\n\n",
          f"- **Where:** {F['rules']['where']}.\n- **Behaviour:** {F['rules']['behaviour']}.\n- **Drops:** {F['rules']['drops']}.\n- **Art:** {F['rules']['art']}.\n\n",
          "| Fish | Water | Length m | Meat | Tier 1 | Tier 2 |\n|---|---|---|---|---|---|\n"]
    for f in F["species"]:
        L.append(f"| {f['name']} | {f['water']}{'; ' + f['extra'] if f.get('extra') else ''} | {f['size_m']} | {f['meat']} | {f['tier1']} | {f['tier2']} |\n")
    L += ["\n## Tools by carcass size\n\n| Size | Animals | Tool | Butcher time | Scent draws scavengers from |\n|---|---|---|---|---|\n"]
    for c, ss in SIZE_CLASS.items():
        h = HARVEST[c]
        tool = h.get("tool_tier1") or h.get("tool")
        L.append(f"| {c} | {', '.join(NAMES[s] for s in ss)} | {tool} | {h['time_s']} s | {str(h['scent_m']) + ' m' if h['scent_m'] else '—'} |\n")
    L.append("\n**Tier 1 → tier 2 bridge:** with tier 1 tools only you get small game whole and meat and bone from bigger kills, but no usable hides. A sharp chert flake (struck with the hammerstone) is what opens up skinning. Whether that flake is its own item or the tier 2 butchering knife is systems design's call.\n\n")
    L.append("## Drops per animal\n\n| Animal | Meat | Hide / fur | Sinew | Bone | Other |\n|---|---|---|---|---|---|\n")

    def q(v):
        return f"{v[0]}–{v[1]}" if isinstance(v, list) and v[0] != v[1] else (str(v[0]) if isinstance(v, list) else v)
    for sid, r in sp.items():
        d = r["drops"]
        hide = "; ".join(f"{k.replace('_', ' ')} {q(v)}" for k, v in d.items() if k.startswith(("hide", "fur")))
        lab = {"teeth_claws": "trophies:", "antler": "antler", "tusk_ivory": "tusk ivory", "beaver_incisor": "incisors", "shell_plates": "shell"}
        other = "; ".join(f"{lab.get(k, k.replace('_', ' '))} {q(v)}" for k, v in d.items() if not k.startswith(("hide", "fur", "meat", "sinew", "bone")) and k != "long_bone")
        bone = q(d["bone"]) if "bone" in d else "—"
        if "long_bone" in d:
            bone += f" + {q(d['long_bone'])} long"
        L.append(f"| {NAMES[sid]} | {q(d.get('meat', ['—', '—']))} | {hide or '—'} | {q(d['sinew']) if 'sinew' in d else '—'} | {bone} | {other or '—'} |\n")
    L.append("\nMeat is in portions of about 0.5 kg. Megafauna yields are game numbers (a real mastodon is tons of meat).\n\n## Where tier 2 materials come from\n\n")
    T2 = [
        ("Wolf-fur hat", "fur_wolf", "gray wolf or dire wolf (the dire wolf is the early, dangerous source until gray wolves are built)"),
        ("Fur mantle (chest)", "fur_bear", "black bear or short-faced bear; elk or caribou fur as a lesser stand-in is systems design's call"),
        ("Hide vest, loincloth-kilt, bracers, thongs", "hide_medium / hide_large → leather", "deer first (common, early), then elk"),
        ("Fur and hide calf and foot wraps", "fur_beaver, fur_rabbit, hide scraps", "beaver and cottontail"),
        ("Fur tents (3 sizes), fur sleeping bag", "hide_large, fur_caribou, fur_bear", "elk hides for the frame cover; caribou or bear fur for warmth"),
        ("Hide backpack, leather drink pouch", "hide_medium, bladder", "deer"),
        ("Flint needle sewing kit (bone needle, awl, sinew)", "bone, sinew", "deer, turkey (fine bones)"),
        ("Knapping kit (antler billet, pressure flaker)", "antler", "buck deer, bull elk, caribou"),
        ("Atlatl (antler hook) and darts", "antler, feathers, sinew", "deer/elk antler; turkey fletching"),
        ("Bow and arrows, quiver", "sinew (string), feathers, hide", "deer sinew, turkey feathers"),
        ("Snare", "sinew (or plant fibre)", "deer"),
        ("Fishing pole (bone gorge hook)", "bone", "any"),
        ("Cooking spit (wood and bone)", "long_bone", "deer, elk"),
        ("Torches, waterproofing", "fat", "bear, beaver, mastodon"),
    ]
    L.append("| Tier 2 item | Needs | Best early source |\n|---|---|---|\n")
    for a, b, c in T2:
        L.append(f"| {a} | {b} | {c} |\n")
    L.append("\nThe deer is the backbone of tier 2: hide, sinew, bone, antler and bladder from one common, safe animal. That's one reason it stays the most common spawn.\n\n## Item ids\n\n| Id | What |\n|---|---|\n")
    for k, v in out["items"].items():
        L.append(f"| `{k}` | {v} |\n")
    (ROOT / "hunting.md").write_text("".join(L))

    # ---------------- opening.md
    TP = out["encounters"]["threat_phases"]["phases"]
    PA = out["encounters"]["predator_attack_tuning"]
    L = [GEN, "# The first 30 minutes: the animal side\n\n",
         "Joe's playtest: *\"I spawn in and don't know what to do, then animals pop up everywhere and kill me.\"* Systems design leads the opening (`docs/systems/opening-30min.md`, systems-design b4369c4: goals, prompts, recipes). This is what the animals do, agreed with that spec. Times are play time in minutes.\n\n",
         "| Time | The player (systems design's plan leads) | The animals |\n|---|---|---|\n"]
    for o in out["opening_first_30_min"]:
        L.append(f"| {o['min']} | {o['player'] or '—'} | {o['animals']} |\n")
    L.append("\n## Threat phases\n\nDanger ramps with play time; the opening rules end at 35 min or the first sleep, whichever is later.\n\n| Phase | Play time | Rules |\n|---|---|---|\n")
    for ph in TP:
        a, b = ph["play_min"]
        L.append(f"| {ph['name']} | {a}{'–' + str(b) if b else '+'} min | {ph['rules']} |\n")
    L.append("\n## Predators that warn before they bite\n\n")
    for k, v in PA.items():
        L.append(f"- **{k.replace('_', ' ').capitalize()}:** {v[0].upper() + v[1:]}.\n")
    TPD = out["encounters"]["threat_phases"]
    L.append(f"- **First hour, valley floor:** {TPD['first_hour_valley'][0].upper() + TPD['first_hour_valley'][1:]}.\n- **Forced crossings:** {TPD['forced_crossings']}.\n")
    L.append("\nDire wolf bite is now 10 every 2 s (was 14 every 1.5 s), with at most 2 biting. Two wolves do about 10 damage a second, or 5 with a block: about 20 s to stop them, run for a boulder top or reach fire, instead of 2–3 s.\n")
    (ROOT / "opening.md").write_text("".join(L))

    # ---------------- stalking.md
    E = out["encounters"]
    A = E["arrival_and_stalking_dec1"]
    nz = E["noise"]["player_speed_multiplier"]
    sight = E["noise"]["sight_multiplier_by_class"]
    L = [GEN, "# Arrival, stalking and notice distances (Dec 1)\n\n", f"**Why:** {A['why']}.\n\n## Rules\n\n"]
    for k in ("arrival_grace", "stage_outside_notice", "flee_scales_too", "notice_first", "wary_walk_off", "giants_calm", "wind_if_added", "debug"):
        L.append(f"- **{k.replace('_', ' ').capitalize()}:** {A[k][0].upper() + A[k][1:]}.\n")
    L.append("\n## The numbers: where each animal notices you, and where it bolts\n\n"
             "Notice / flee distance in metres = base × your movement × sight (open 1.3, semi-open 1.0, closed 0.7) × cover (×0.7 crouched in grass, cane or brush). Throwing range: full damage to 25 m, best inside 20 m.\n\n"
             "| Animal (base notice / flee) | Walking, open | Walking, woods | Crouch-walk, woods | Crouch-walk in grass, open | Crouch-walk in brush, woods | Crouched still in cover, woods |\n|---|---|---|---|---|---|---|\n")
    cases = [(nz["walk"], sight["open"], 1.0), (nz["walk"], sight["semi"], 1.0), (nz["crouch_walk"], sight["semi"], 1.0),
             (nz["crouch_walk"], sight["open"], 0.7), (nz["crouch_walk"], sight["semi"], 0.7), (nz["crouch_still"], sight["semi"], 0.7)]
    for sid in ("white_tailed_deer", "wild_turkey", "elk", "cottontail", "flat_headed_peccary", "gray_fox"):
        r = sp[sid]
        cells = []
        for m, sg, cv in cases:
            f = m * sg * cv
            cells.append(f"{r['alert_m'] * f:.0f} / {r['flee_m'] * f:.0f}")
        L.append(f"| {NAMES[sid]} ({r['alert_m']} / {r['flee_m']}) | " + " | ".join(cells) + " |\n")
    L.append("\n**Reading it:** a walker is noticed well outside throwing range by every animal. A careful crouch through cover gets inside it: a deer notices a grass-crouching player at about 27 m in the open and 21 m in brushy woods, then stares 2–4 s, so a throw from 20–25 m lands while it's still unaware or staring. A turkey notices at about 18 m in open grass and 14 m in brush, which puts stones and the spear in range. Cottontails freeze rather than flee (their flee distance is small), so they're the easy first hunt.\n")
    (ROOT / "stalking.md").write_text("".join(L))

    # ---------------- hit-zones.md
    Z = out["hit_zones"]
    L = [GEN, "# Hit zones, awareness, stuck spears and field skinning\n\n",
         "Answers to systems design's tier 1 hunting spec (`docs/systems/hunting-tier1.md`, systems-design f4d0684). "
         "Its multipliers are adopted as-is: vitals ×2, head and neck ×1.5, body ×1, legs ×0.6 with a permanent limp, and unaware ×1.5.\n\n",
         "## 1. Hit-zone shapes\n\n",
         "Shapes are in body units, so they fit any model once it's scaled to true size. **H** = shoulder height (hips for the sloth), **L** = torso length (front of the chest to the rump, no head or tail). Along the body, x runs from the front of the chest (0) to the rump (1); y is height in H.\n\n",
         "**Four-legged animals:**\n\n"]
    for k, v in Z["quadruped"].items():
        L.append(f"- **{k.replace('_', ' and ')}:** {v}.\n")
    L.append("\n| Family | Animals | Vitals radius | Head and neck radius | Leg radius |\n|---|---|---|---|---|\n")
    fam_members = {}
    for sid, fam in HIT_ZONE_FAMILY_OF.items():
        fam_members.setdefault(fam, []).append(NAMES[sid])
    for fam, r in Z["radii_in_H"].items():
        L.append(f"| {fam} | {', '.join(fam_members.get(fam, []))} | {r['vitals']} H | {r['head_neck']} H | {r['legs']} H |\n")
    L.append(f"\n**Turkey:** {Z['bird_large'].split(': ', 1)[1]}.\n\n**Tiny animals:** {Z['tiny']}.\n\n**Overrides:**\n\n")
    for sid, v in Z["overrides"].items():
        L.append(f"- **{NAMES[sid]}:** {v}.\n")
    L.append(f"\n**Overlaps:** {Z['priority']}.\n\n**Attaching:** {Z['attach']}.\n\n**Checking:** {Z['debug']}.\n\n")
    A = out["awareness"]
    L.append(f"## 2. The unaware ×1.5 rule\n\n**{A['fits']}:**\n\n")
    L.append("| Unaware (×1.5) | Aware (×1.0) |\n|---|---|\n")
    ua, aw = A["unaware"], A["aware"]
    for i in range(max(len(ua), len(aw))):
        L.append(f"| {ua[i] if i < len(ua) else ''} | {aw[i] if i < len(aw) else ''} |\n")
    L.append(f"\n- **Herds:** {A['herd']}.\n- **Timing:** {A['timing']}.\n- **One hit:** {A['one_hit']}.\n\n")
    T = out["stuck_spear"]
    L.append("## 3. Spears stuck in fleeing animals\n\n")
    L.append(f"- **Attach:** {T['attach']}.\n")
    for e in T["effects"]:
        L.append(f"- {e[0].upper() + e[1:]}.\n")
    L.append(f"- **Falling out:** {T['falling_out']}.\n- **Most:** {T['max']}.\n- **Not losing it:** {T['persistence']}.\n- **On death:** {T['death']}.\n\n")
    K = out["field_skinning"]
    L.append(f"## 4. The hide scraper as the field skinning edge\n\n**{K['confirmed']}.** {K['speed'][0].upper() + K['speed'][1:]}. {K['large'][0].upper() + K['large'][1:]}.\n\n")
    L.append("## 5. One correction to systems design's deer table\n\n"
             "Bleeding lasts **20 s** in this spec, not until death. Every throw row in their table still works out the same: with the spear stuck, the clock pauses anyway. "
             "The one that changes is **\"Thrust, alerted: dies in about 22 s\"**. A thrust doesn't leave a spear in, so the bleed stops at 20 s: 31 − 28 = **3 hp left**. "
             "The doe beds down 150–250 m off, and you have to follow the blood and finish it. That fits \"hard, not instant\".\n")
    (ROOT / "hit-zones.md").write_text("".join(L))
    print("wrote behavior.md, animations.md, hunting.md")


if __name__ == "__main__":
    build()
