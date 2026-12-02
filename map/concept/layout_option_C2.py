"""Option C2: option C + Joe's canyon between South and North Lookout + the new tier sites (Dec 1 night). Paper only."""
src = open("/home/claude/v3/layout_options.py").read().split("# ---------------- A:")[0]
ns = {}; exec(src, ns)
render, blob, SOUTH, TAIL, COMMON_MARKS, SWAMP_ROUTES = ns['render'], ns['blob'], ns['SOUTH'], ns['TAIL'], ns['COMMON_MARKS'], ns['SWAMP_ROUTES']
C2 = SOUTH + [
 ('heart', [[(2.3, 2.5), (4.5, 2.35), (7.0, 2.6), (7.1, 4.4), (7.0, 6.05), (4.5, 6.1), (2.4, 6.0), (2.3, 4.2)]]),
 ('mesa', [[(0, 3.75), (1.2, 3.65), (2.35, 3.55), (2.4, 4.2), (2.4, 6.0), (1.4, 6.0), (0, 5.9)],            # South Lookout
           [(0, 0.95), (2.5, 1.0), (2.6, 2.4), (2.4, 3.05), (1.2, 3.15), (0, 3.2)],                          # North Lookout
           [(2.95, 1.0), (5.75, 0.95), (5.8, 2.45), (3.0, 2.35)],                                            # Pigeon Mesa
           [(6.45, 1.0), (7.5, 1.0), (7.5, 2.6), (6.5, 2.6)]]),                                              # East Mesa
 ('pass', [[(2.5, 1.0), (2.95, 1.0), (3.0, 2.35), (2.6, 2.4)],
           [(0.35, 3.25), (1.2, 3.18), (2.4, 3.08), (2.45, 3.55), (1.2, 3.62), (0.35, 3.7)]]),               # the canyon (the Gulf)
 ('cold', [[(5.75, 0.95), (6.45, 1.0), (6.5, 2.6), (5.8, 2.45)]]),                                           # the Narrows
 ('taylor', [[(7.5, 0.8), (8, 0.8), (8, 7.2), (7.1, 7.2), (7.0, 2.6), (7.5, 2.6)]]),
 ('north', [[(0, 0.25), (8, 0.25), (8, 1.0), (0, 0.95)]]),
] + TAIL
routes = SWAMP_ROUTES + [
 ([(3.4, 4.0), (2.75, 2.9), (2.8, 2.0), (2.8, 0.7)], '#b22222', 3, '-', 'Gorge pass (short, deadly)'),
 ([(6.6, 4.3), (6.3, 3.0), (6.1, 2.0), (6.2, 0.6)], '#1f6fb2', 3.5, '-', 'The Narrows: up the river canyon'),
 ([(3.0, 4.6), (2.0, 4.6), (1.2, 4.8), (1.0, 4.0)], '#777', 2, ':', 'way up South Lookout'),
 ([(2.6, 3.35), (1.6, 3.4), (0.6, 3.45)], '#6b4a9a', 3, '--', 'into the Gulf (dead end at the drop; DLC west later)')]
marks = COMMON_MARKS + [
 (0.42, 3.47, 'THE DROP', 'v', '#6b4a9a', 11),
 (1.45, 3.28, 'copper caves (T3)', 'v', '#b87333', 9), (5.9, 3.7, 'alt. copper: east hills (T3)', 'v', '#b87333', 8),
 (1.1, 1.9, 'Sky-Iron Crater: fallen soft iron (T4)', 'X', '#555', 10),
 (2.25, 4.9, 'hematite seams', 'h', '#a33', 8), (1.9, 3.72, '', 'h', '#a33', 8), (1.9, 3.02, '', 'h', '#a33', 8), (2.35, 2.3, '', 'h', '#a33', 8),
 (4.4, 0.55, 'star-nickel meteorite at the ice front (T5)', 'D', '#3aa0a0', 11),
 (7.75, 4.6, 'red ochre (trade)', 'o', '#c0502a', 7)]
labels = [(4.7, 4.0, 'BEECH HEART\nT2 finished + T3 copper'), (1.1, 4.9, 'SOUTH\nLOOKOUT\nT4'), (1.2, 1.55, 'NORTH\nLOOKOUT\nT4'),
          (4.4, 1.65, 'PIGEON\nMESA'), (7.0, 1.75, 'EAST\nMESA'), (6.12, 2.05, 'THE\nNARROWS'), (1.0, 3.95, 'THE GULF (canyon)'),
          (4.0, 0.8, 'FROZEN NORTH: T5'), (7.75, 5.4, "TAYLOR'S"), (1.4, 6.65, 'SWAMP: T2 begins'), (1.6, 8.2, 'COAST: T1')]
notes = """OPTION C2: C + JOE'S CANYON + THE NEW TIERS

THE GULF: a canyon between South and North Lookout, opening off the Beech
Heart and running west into the plateau. Real basis: the "gulfs" cut into
Lookout's east face (Chelsea, Lawrence, Neal Gulf). Cool cove forest,
seeps, cave mouths. Walls sealed (no new way up). It ends at THE DROP, a
dry pour-off cliff with a view west over the land beyond: a dead end now,
the DLC path west later (Wills Valley and Sand Mountain lie that way).

TIERS BY REGION
T1  Coast: shell, palmetto, pitch, beach stone tools.
T2  Begins in the swamp (cane, nets, crude pots); finished in the Beech
    Heart (chert, clay, furs, bow, pottery). First warmth needed here.
T3  Copper in the Beech Heart: caves in the Gulf's walls
    (or the eastern hills). A long, rich stay at the base.
T4  Iron in the mesas. First find the FALLEN soft iron at the Sky-Iron
    Crater (North Lookout) and make an iron pick. Only then can you mine
    the red HEMATITE seams on Lookout's flanks and the Gulf walls
    (seen early, unmineable with stone or copper); smelt to hard iron.
T5  The glacier: a second sky metal, "star nickel" (a high-nickel
    meteorite; optionally a pallasite with green olivine crystals), at
    the ice front. Alloy it with Lookout iron into STAR STEEL; plus the
    north's cold gear (musk-ox wool, mammoth hide, ivory).
Taylor's: red ochre for trade, otherwise a wall.

ROUTES NORTH (3, unchanged from C): the Narrows, the gorge, over the
mesas. The Gulf is a side pocket, not a route.
SIZES: Heart ~17, mesas ~17, Gulf ~1.2, Narrows ~1.3, North ~6.
COST (me): C's ~6-8 sessions + ~1 for the Gulf (carved from Lookout's
real gulf terrain, sealed like the bluff) and the tier sites."""
areas, land = render(C2, routes, marks, labels, 'Option C2: the basin, the Narrows and the Gulf (with the new tiers)', notes, '/home/claude/v3/map_v3_option_C2.png')
print({k: v for k, v in areas.items() if k not in ('sea', 'ice')})
