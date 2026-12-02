"""Map v3 layout options A/B/C after Joe's review (Dec 1 night). Paper only. Reuses the organic-region renderer."""
import importlib.util, numpy as np
spec_ = importlib.util.spec_from_file_location('v', '/home/claude/v3/variants.py')
src = open('/home/claude/v3/variants.py').read().split("for spec, rt, mk, lb, title, notes, out in [")[0]
ns = {}; exec(src, ns)
render, blob = ns['render'], ns['blob']
coast2 = [(0, 9.25), (1.2, 9.4), (2.5, 9.2), (3.6, 9.45), (5.0, 9.3), (6.2, 9.5), (7.2, 9.3), (8, 9.4), (8, 10), (0, 10)]
SOUTH = [  # as built in test patch v1
 ('coast', [[(0, 7.2), (2.0, 7.35), (4.0, 7.15), (6.0, 7.4), (8, 7.2), (8, 9.6), (0, 9.6)]]),
 ('swamp', [[(0, 5.95), (1.6, 6.1), (3.3, 5.9), (5.0, 6.15), (6.8, 5.95), (8, 6.05), (8, 7.25), (6.0, 7.45), (4.0, 7.2), (2.0, 7.4), (0, 7.25)]]),
]
TAIL = [('ice', [[(0, 0), (8, 0), (8, 0.28), (0, 0.28)]]),
        ('swamp', [blob(1.3, 6.6, 0.3, 0.18, seed=1), blob(5.4, 6.7, 0.35, 0.2, seed=2)]),
        ('sea', [coast2])]
COMMON_MARKS = [(3.5, 8.55, 'START: waking spring', '*', 'gold', 15), (3.42, 4.2, 'Great Beech (base)', 'P', '#4a7a2a', 11),
                (3.95, 7.6, 'trade camp', 's', '#7a2a2a', 7)]
SWAMP_ROUTES = [([(3.6, 8.4), (3.85, 7.3), (4.1, 6.3), (3.8, 5.6)], '#c9a227', 2.5, '-', 'swamp crossings (2 causeways + ford)')]

# ---------------- A: one heart, a wall of mesas ----------------
A = SOUTH + [
 ('heart', [[(2.3, 2.5), (4.5, 2.35), (7.0, 2.6), (7.1, 4.4), (7.0, 6.05), (4.5, 6.1), (2.4, 6.0), (2.3, 4.2)]]),
 ('mesa', [[(0, 2.6), (2.3, 2.5), (2.4, 4.2), (2.4, 6.0), (1.4, 6.0), (0, 5.9)],              # West Lookout: the heart's west wall
           [(0, 0.95), (2.5, 1.0), (2.6, 2.4), (2.3, 2.55), (0, 2.6)],                           # North Lookout
           [(2.95, 1.0), (4.85, 0.95), (4.9, 2.3), (4.5, 2.4), (3.0, 2.35)],                     # Pigeon Mesa
           [(5.25, 1.0), (7.0, 1.0), (7.05, 2.55), (5.3, 2.4)]]),                                # East Mesa
 ('pass', [[(2.5, 1.0), (2.95, 1.0), (3.0, 2.35), (2.6, 2.4)], [(4.85, 0.95), (5.25, 1.0), (5.3, 2.4), (4.9, 2.3)]]),
 ('cold', [[(7.0, 1.0), (7.45, 1.0), (7.5, 2.6), (7.05, 2.6)]]),
 ('taylor', [[(7.45, 0.8), (8, 0.8), (8, 7.2), (7.1, 7.2), (7.05, 2.6), (7.5, 2.6)]]),
 ('north', [[(0, 0.25), (8, 0.25), (8, 1.0), (0, 0.95)]]),
] + TAIL
A_routes = SWAMP_ROUTES + [
 ([(3.4, 4.0), (2.55, 3.4), (2.75, 2.0), (2.8, 0.7)], '#b22222', 3, '-', 'West gorge (between North Lookout and Pigeon)'),
 ([(4.6, 3.6), (5.0, 2.6), (5.05, 1.6), (5.1, 0.7)], '#d2691e', 3, '-', 'East gorge (between Pigeon and East Mesa)'),
 ([(6.0, 3.8), (7.2, 2.9), (7.25, 1.6), (6.8, 0.6)], '#1f6fb2', 3, '-', "Taylor's Col (the overland way: long, cold, open)"),
 ([(3.0, 4.6), (2.0, 4.4), (1.2, 3.2), (1.2, 1.8), (1.4, 0.6)], '#777', 2, ':', 'over the mesas (ways up the bluff)')]
A_marks = COMMON_MARKS + [(1.0, 4.9, 'copper caves (T3)', 'v', '#b87333', 9), (1.1, 1.8, 'Sky-Iron Crater (T4)', 'X', '#555', 9),
                          (7.7, 4.6, 'hematite + smelter (T5)', 'h', '#a33', 9), (5.6, 3.2, 'Mastodon Lick', 'o', 'w', 8)]
A_labels = [(4.7, 4.0, 'BEECH HEART\none home basin (~17 km²)'), (1.1, 4.3, 'WEST\nLOOKOUT'), (1.2, 1.7, 'NORTH\nLOOKOUT'),
            (3.9, 1.65, 'PIGEON\nMESA'), (6.15, 1.75, 'EAST\nMESA'), (4.0, 0.6, 'FROZEN NORTH'), (7.6, 5.4, "TAYLOR'S")]
A_notes = """OPTION A: "ONE HEART, A WALL OF MESAS"

One ridge-and-valley band, the Beech Heart, now a single basin (~17 km²).
Its smooth west floor (camps, Great Beech) and its rugged eastern hills
(elk, chert, the Mastodon Lick) are one region with two moods, not two regions.

The mesas become ONE escarpment that wraps the basin: West Lookout is the
west wall (the bluff you see from home: rock shelters, the first way up,
copper caves T3); it turns the corner and runs east as a chain of three
mesas, North Lookout (Sky-Iron Crater, T4), Pigeon and East Mesa, between
the heart and the Frozen North. The side mesa stops being "off to the side":
it's the start of the wall.

ROUTES NORTH (4): West gorge (short, deadly), East gorge (medium), Taylor's
Col (the overland way: long, open, cold, around the wall's east end), or
up the bluff and across the mesa tops (slow, high, predators).
SIZES: Heart ~17, mesas ~20 (with the wall), Frozen North ~6, Taylor's ~6.
COST (me): low-medium. The patch stays; the wall reuses today's Lookout
plus real Pigeon Mountain, turned to run east-west along the north
(against the real grain, so the north wall is a stretch); ~5-7 sessions.
BUILD: no change to the patch; the north is new terrain either way."""

# ---------------- B: two valleys, clearly different ----------------
B = SOUTH + [
 ('heart', [[(2.3, 2.9), (4.5, 2.8), (5.6, 3.0), (6.4, 3.6), (6.9, 6.05), (4.5, 6.1), (2.4, 6.0), (2.3, 4.2)]]),
 ('valley', [[(5.2, 0.95), (7.1, 0.95), (7.15, 3.6), (6.4, 3.6), (5.6, 3.0), (5.4, 2.3)]]),           # the Long Valley: cold, open
 ('mesa', [[(0, 2.9), (2.3, 2.9), (2.4, 4.2), (2.4, 6.0), (1.4, 6.0), (0, 5.9)],
           [(0, 0.95), (2.4, 1.0), (2.5, 2.8), (0, 2.9)], [(2.85, 1.0), (5.0, 0.95), (5.2, 2.3), (4.5, 2.8), (2.9, 2.7)]]),
 ('pass', [[(2.4, 1.0), (2.85, 1.0), (2.9, 2.7), (2.5, 2.8)]]),
 ('taylor', [[(7.1, 0.8), (8, 0.8), (8, 7.2), (7.05, 7.2), (6.9, 6.05), (7.15, 3.6)]]),
 ('north', [[(0, 0.25), (8, 0.25), (8, 0.95), (0, 0.95)]]),
] + TAIL
B_routes = SWAMP_ROUTES + [
 ([(3.4, 4.0), (2.55, 3.4), (2.65, 2.0), (2.7, 0.7)], '#b22222', 3, '-', 'Gorge pass (short, deadly)'),
 ([(5.2, 4.2), (6.2, 3.2), (6.2, 2.0), (6.1, 0.7)], '#1f6fb2', 3.5, '-', 'The Long Valley (the overland way north)'),
 ([(3.0, 4.6), (2.0, 4.4), (1.2, 3.2), (1.2, 1.8), (1.4, 0.6)], '#777', 2, ':', 'over the mesas')]
B_marks = COMMON_MARKS + [(1.0, 4.9, 'copper caves (T3)', 'v', '#b87333', 9), (1.2, 1.8, 'Sky-Iron Crater (T4)', 'X', '#555', 9),
                          (7.6, 4.6, 'hematite (T5)', 'h', '#a33', 9), (6.25, 1.7, 'caribou crossing', 'o', 'w', 8)]
B_labels = [(4.6, 4.3, 'BEECH HEART\nwarm, wooded home (~15 km²)'), (6.25, 2.4, 'LONG VALLEY\ncold, open'), (1.1, 4.3, 'SOUTH\nLOOKOUT'),
            (1.2, 1.7, 'NORTH\nLOOKOUT'), (3.9, 1.7, 'PIGEON\nMESA'), (4.0, 0.6, 'FROZEN NORTH'), (7.6, 5.4, "TAYLOR'S")]
B_notes = """OPTION B: "WARM HEART, COLD CORRIDOR"

Keep two lowland regions, but make them nothing alike:
BEECH HEART (~15 km²): warm, wooded, sheltered. Beech and hickory, camps,
trade, home. Danger 1-2, tier 2.
THE LONG VALLEY (~5 km²): a narrow, open, wind-scoured corridor heading
north along Taylor's foot. Grass, sedge and the first spruce; few trees,
long sightlines, cold snaps, elk and caribou migrating, wolf packs following.
It's the slow, safe-ish overland road north, not a second home: no camps,
no base-worthy ground, just a way through. Danger 3, cold 15-25.

SOUTH LOOKOUT keeps its spot with a stated job: the bluff you see from home,
the first climb, rock shelters and the copper caves (tier 3). North Lookout
and Pigeon Mesa close the north; one gorge between them.

ROUTES NORTH (3): the Long Valley (slow, open), the gorge (short, deadly),
over the mesas (high, slow).
SIZES: Heart ~15, Long Valley ~5, mesas ~16, Taylor's ~6, North ~6.
COST (me): low. The patch is unchanged; the Long Valley re-dresses the
real ridges north-east of the heart (open ground, cold, spruce); ~4-5 sessions.
RISK: still two lowland valleys from one terrain; the look must carry it."""

# ---------------- C: the basin and the Narrows ----------------
C = SOUTH + [
 ('heart', [[(2.3, 2.5), (4.5, 2.35), (7.0, 2.6), (7.1, 4.4), (7.0, 6.05), (4.5, 6.1), (2.4, 6.0), (2.3, 4.2)]]),
 ('mesa', [[(0, 2.6), (2.3, 2.5), (2.4, 4.2), (2.4, 6.0), (1.4, 6.0), (0, 5.9)],
           [(0, 0.95), (2.5, 1.0), (2.6, 2.4), (2.3, 2.55), (0, 2.6)],
           [(2.95, 1.0), (5.75, 0.95), (5.8, 2.45), (3.0, 2.35)],
           [(6.45, 1.0), (7.5, 1.0), (7.5, 2.6), (6.5, 2.6)]]),
 ('pass', [[(2.5, 1.0), (2.95, 1.0), (3.0, 2.35), (2.6, 2.4)]]),
 ('cold', [[(5.75, 0.95), (6.45, 1.0), (6.5, 2.6), (5.8, 2.45)]]),                                  # the Narrows: the river's canyon
 ('taylor', [[(7.5, 0.8), (8, 0.8), (8, 7.2), (7.1, 7.2), (7.0, 2.6), (7.5, 2.6)]]),
 ('north', [[(0, 0.25), (8, 0.25), (8, 1.0), (0, 0.95)]]),
] + TAIL
C_routes = SWAMP_ROUTES + [
 ([(3.4, 4.0), (2.55, 3.4), (2.75, 2.0), (2.8, 0.7)], '#b22222', 3, '-', 'Gorge pass (short, deadly)'),
 ([(6.6, 4.3), (6.3, 3.0), (6.1, 2.0), (6.2, 0.6)], '#1f6fb2', 3.5, '-', 'The Narrows: up the river canyon (wade, fords, floods)'),
 ([(3.0, 4.6), (2.0, 4.4), (1.2, 3.2), (1.2, 1.8), (1.4, 0.6)], '#777', 2, ':', 'over the mesas')]
C_marks = COMMON_MARKS + [(1.0, 4.9, 'copper caves (T3)', 'v', '#b87333', 9), (1.1, 1.8, 'Sky-Iron Crater (T4)', 'X', '#555', 9),
                          (7.7, 4.6, 'hematite (T5)', 'h', '#a33', 9), (6.12, 1.2, 'ice wall in view', 'o', 'w', 8)]
C_labels = [(4.7, 4.0, 'BEECH HEART\none basin (~17 km²)'), (1.1, 4.3, 'WEST\nLOOKOUT'), (1.2, 1.7, 'NORTH\nLOOKOUT'),
            (4.4, 1.65, 'PIGEON\nMESA'), (7.0, 1.75, 'EAST\nMESA'), (6.12, 2.05, 'THE\nNARROWS'), (4.0, 0.6, 'FROZEN NORTH'), (7.75, 5.4, "TAYLOR'S")]
C_notes = """OPTION C: "THE BASIN AND THE NARROWS" (map data's pick)

Like A, one home basin (~17 km²) ringed by a single escarpment: West Lookout
on the west (the bluff you see from home, copper caves T3), turning to run
along the north as North Lookout, Pigeon Mesa and East Mesa.

The difference: the overland way north isn't a second valley but THE NARROWS,
the canyon where the meltwater river cuts through the mesa wall. You walk up
the river: ford after ford, gravel bars, cliffs both sides, cold air
draining down from the ice, and the ice wall framed at the far end. It's
the compass river's own road (follow the water north). Floods after
warm spells close it for a while (a timing choice, like the herds).

ROUTES NORTH (3): the Narrows (river road: wet, cold, fords), the gorge
(short, deadly), over the mesas (high, slow). Taylor's stays a wall.
SIZES: Heart ~17, mesas ~19, the Narrows ~1.5, Taylor's ~5, North ~6.
COST (me): medium, ~6-8 sessions: the wall as in A, plus one canyon carved
through it with the river, fords and gravel bars (the stream tools already
do this). BUILD: the Narrows needs swimming and wading (already built).
WHY: one lowland region (no repeat), a mesa with an obvious job (it's the
basin's wall), and every route north is a different kind of trip."""

for spec, rt, mk, lb, title, notes, out in [
    (A, A_routes, A_marks, A_labels, 'Option A: "One heart, a wall of mesas"', A_notes, 'map_v3_option_A.png'),
    (B, B_routes, B_marks, B_labels, 'Option B: "Warm heart, cold corridor"', B_notes, 'map_v3_option_B.png'),
    (C, C_routes, C_marks, C_labels, 'Option C: "The basin and the Narrows" (pick)', C_notes, 'map_v3_option_C.png')]:
    areas, land = render(spec, rt, mk, lb, title, notes, '/home/claude/v3/' + out)
    print(out, 'land', land, {k: v for k, v in areas.items() if k not in ('sea', 'ice')})
