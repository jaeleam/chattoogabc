"""Map v3 variants C and D: organic regions (domain-warped shapes), soft transition zones, routes. Paper concept only."""
import numpy as np
from scipy import ndimage
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.path import Path

W, HT, PX = 8.0, 10.0, 0.02          # km, 20 m pixels
nx, nz = int(W / PX), int(HT / PX)
X, Z = np.meshgrid(np.arange(nx) * PX, np.arange(nz) * PX)
def noise(seed, scale_km, amp):
    r = np.random.default_rng(seed).standard_normal((nz, nx))
    n = ndimage.gaussian_filter(r, scale_km / PX); return n / n.std() * amp
WX = noise(1, 0.35, 0.22) + noise(2, 0.12, 0.06); WZ = noise(3, 0.35, 0.22) + noise(4, 0.12, 0.06)
pts = np.column_stack([(X + WX).ravel(), (Z + WZ).ravel()])
def poly_mask(poly): return Path(poly).contains_points(pts).reshape(nz, nx)
def blob(cx, cz, rx, rz, n=24, seed=0):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False); j = 1 + 0.25 * np.random.default_rng(seed).standard_normal(n)
    return list(zip(cx + rx * j * np.cos(a), cz + rz * j * np.sin(a)))

COL = {'sea': (0.20, 0.40, 0.62), 'coast': (0.93, 0.87, 0.66), 'swamp': (0.25, 0.42, 0.33), 'heart': (0.42, 0.62, 0.32),
       'valley': (0.62, 0.68, 0.40), 'mesa': (0.78, 0.70, 0.50), 'pass': (0.55, 0.47, 0.40), 'taylor': (0.55, 0.40, 0.32),
       'cold': (0.62, 0.70, 0.68), 'north': (0.86, 0.90, 0.93), 'ice': (0.97, 0.99, 1.0)}
HGT = {'sea': -0.2, 'coast': 0.05, 'swamp': 0.0, 'heart': 0.25, 'valley': 0.35, 'mesa': 1.6, 'pass': 0.9, 'taylor': 1.2,
       'cold': 0.6, 'north': 0.5, 'ice': 2.5}
ROUGH = {'heart': 0.12, 'valley': 0.2, 'mesa': 0.08, 'taylor': 0.25, 'cold': 0.18, 'pass': 0.3, 'north': 0.08, 'coast': 0.05}

def render(spec, routes, marks, labels, title, notes, out):
    reg = np.full((nz, nx), '', dtype=object)
    for name, polys in spec:
        for p in polys: reg[poly_mask(p)] = name
    empty = reg == ''
    if empty.any():                                    # gaps between shapes take the nearest region
        _, (ir, ic) = ndimage.distance_transform_edt(empty, return_indices=True); reg[empty] = reg[ir[empty], ic[empty]]
    names = list(COL)
    oh = np.stack([(reg == n).astype(float) for n in names], -1)
    soft = np.stack([ndimage.gaussian_filter(oh[..., i], 5) for i in range(len(names))], -1)   # ~100 m transition blend
    rgb = soft @ np.array([COL[n] for n in names])
    hgt = ndimage.gaussian_filter((oh @ np.array([HGT[n] for n in names])), 4)
    for n, a in ROUGH.items(): hgt += (reg == n) * ndimage.gaussian_filter(noise(hash(n) % 999, 0.05, a), 1)
    hgt = ndimage.gaussian_filter(hgt, 1.2) * 120
    gy, gx = np.gradient(hgt, 20.0); sl = np.arctan(np.hypot(gx, gy) * 2); asp = np.arctan2(-gx, gy)
    shade = np.clip(np.sin(np.radians(40)) * np.cos(sl) + np.cos(np.radians(40)) * np.sin(sl) * np.cos(np.radians(315) - asp), 0, 1)
    img = np.clip(rgb * (0.55 + 0.6 * shade[..., None]), 0, 1)
    # transition zones: thin pale band on every region border
    edge = np.zeros((nz, nx), bool)
    for n in names: m = reg == n; edge |= m & ~ndimage.binary_erosion(m, iterations=1)
    img[ndimage.binary_dilation(edge, iterations=1)] = img[ndimage.binary_dilation(edge, iterations=1)] * 0.85 + 0.15
    fig = plt.figure(figsize=(16, 12), dpi=100); ax = fig.add_axes([0.02, 0.04, 0.52, 0.92])
    ax.imshow(img, extent=(0, W, HT, 0)); ax.set_xlim(0, W); ax.set_ylim(HT, 0)
    for pts_, col, lw, ls, lab in routes:
        p = np.array(pts_); ax.plot(p[:, 0], p[:, 1], color=col, lw=lw, ls=ls, alpha=0.95, solid_capstyle='round', label=lab)
        ax.annotate('', xy=p[-1], xytext=p[-2], arrowprops=dict(arrowstyle='-|>', color=col, lw=lw))
    for x, z, t, m, c, ms in marks:
        ax.plot(x, z, marker=m, ms=ms, color=c, mec='k')
        if t: ax.text(x + 0.12, z, t, fontsize=7.5, va='center', bbox=dict(fc='w', alpha=0.75, lw=0, pad=1))
    for x, z, t in labels: ax.text(x, z, t, fontsize=9, weight='bold', ha='center', va='center', color='w',
                                   bbox=dict(fc=(0, 0, 0), alpha=0.45, lw=0, pad=2))
    ax.legend(loc='lower left', fontsize=7.5, framealpha=0.85)
    ax.set_xlabel('km (west → east)'); ax.set_ylabel('km from the north edge'); ax.set_title(title, fontsize=11)
    tx = fig.add_axes([0.56, 0.04, 0.43, 0.92]); tx.axis('off'); tx.text(0, 1, notes, fontsize=8.8, va='top')
    fig.savefig(out); plt.close(fig)
    land = reg != 'sea'
    return {n: round(float((reg == n).sum() * PX * PX), 1) for n in names if (reg == n).any()}, round(float(land.sum() * PX * PX), 1)

# ======================= VARIANT C: "The Long Walk North" (Joe's path) =======================
coast_line = [(0, 9.1), (1.2, 9.35), (2.5, 9.0), (3.6, 9.45), (5.0, 9.2), (6.2, 9.55), (7.2, 9.3), (8, 9.4), (8, 10), (0, 10)]
C = [
 ('coast', [[(0, 7.4), (2.0, 7.7), (4.0, 7.3), (6.0, 7.8), (8, 7.5), (8, 9.6), (0, 9.6)]]),
 ('swamp', [[(0, 5.9), (1.6, 6.2), (3.3, 5.8), (5.0, 6.3), (6.8, 5.9), (8, 6.1), (8, 7.6), (6.0, 7.9), (4.0, 7.45), (2.0, 7.8), (0, 7.5)],
            ]),
 ('heart', [[(1.9, 2.9), (4.0, 2.7), (6.2, 3.0), (6.4, 4.5), (6.0, 6.0), (3.5, 6.0), (2.1, 6.2), (1.7, 4.6)]]),
 ('valley', [[(4.6, 0.9), (6.9, 0.9), (7.0, 3.2), (6.0, 3.1), (5.0, 2.8)]]),       # the overland route north (east long valley)
 ('mesa', [[(0, 3.6), (1.9, 3.8), (2.0, 5.6), (1.6, 7.2), (0, 7.0)],                # South Lookout mesa
           [(0, 1.0), (2.1, 1.1), (2.3, 2.6), (1.8, 3.25), (0, 3.15)],               # North Lookout mesa
           [(2.7, 1.2), (4.4, 1.15), (4.6, 2.2), (3.9, 2.75), (2.8, 2.6)]]),         # Pigeon mesa
 ('pass', [[(0, 3.15), (1.8, 3.25), (1.95, 3.8), (0, 3.6)], [(2.25, 1.2), (2.75, 1.2), (2.85, 2.7), (2.3, 2.6)]]),
 ('taylor', [[(7.0, 0.8), (8, 0.8), (8, 7.4), (7.2, 7.6), (6.9, 6.0), (7.0, 3.2)]]),
 ('north', [[(0, 0.25), (8, 0.25), (8, 1.05), (6.9, 0.95), (4.5, 1.0), (2.2, 1.1), (0, 1.0)]]),
 ('ice', [[(0, 0), (8, 0), (8, 0.28), (0, 0.28)]]),
 ('swamp', [blob(4.8, 4.9, 0.32, 0.22, seed=1), blob(5.7, 3.7, 0.28, 0.2, seed=2), blob(2.9, 3.9, 0.22, 0.28, seed=3), blob(5.9, 5.3, 0.3, 0.22, seed=4),
            blob(7.2, 8.4, 0.35, 0.25, seed=5), blob(1.3, 8.3, 0.3, 0.2, seed=6), blob(5.5, 1.9, 0.2, 0.15, seed=7)]),
 ('sea', [coast_line]),
]
C_routes = [
 ([(4.6, 9.2), (4.2, 8.2), (3.9, 7.6), (3.6, 6.6), (3.7, 5.6)], '#c9a227', 3, '-', 'swamp causeways (2 sand ridges + a river ford)'),
 ([(6.6, 9.1), (6.3, 7.8), (6.6, 6.7), (5.9, 5.6)], '#c9a227', 2, '--', None),
 ([(3.6, 4.6), (2.0, 4.2), (1.2, 3.9), (1.0, 3.3), (1.2, 2.4), (1.4, 1.0), (1.8, 0.6)], '#d2691e', 3, '-', 'West pass: over South Lookout, the gorge, North Lookout'),
 ([(3.9, 3.4), (3.2, 3.0), (2.55, 2.4), (2.6, 1.3), (3.2, 0.7)], '#b22222', 3, '-', 'Gorge pass between North Lookout and Pigeon (short, deadly)'),
 ([(4.6, 3.8), (5.6, 3.0), (6.0, 2.0), (5.8, 1.0), (5.0, 0.6)], '#1f6fb2', 3, '-', 'Overland route: the long east valley (safe-ish, slow)'),
]
C_marks = [(4.6, 9.2, 'START: the shore at the blue spring', '*', 'gold', 17), (3.9, 4.4, 'Great Beech (home)', 'P', '#4a7a2a', 11),
           (1.0, 5.6, 'copper deep caves', 'v', '#b87333', 9), (1.1, 2.2, 'Sky-Iron Crater', 'X', '#555', 9), (7.5, 4.8, 'hematite', 'h', '#a33', 9),
           (2.0, 0.6, 'salt lick', 'o', 'w', 8), (5.1, 2.0, 'Mastodon Lick', 'o', 'w', 8), (3.6, 7.0, 'drowned village (hostiles)', 's', '#7a2a2a', 8)]
C_labels = [(3.8, 8.4, 'FLORIDA COAST\n(start, danger 1-2)'), (1.4, 6.65, 'THE GREAT SWAMP (2-3)'), (4.3, 5.1, 'BEECH HEART\n(home, 1-2)'),
            (0.9, 5.0, 'SOUTH\nLOOKOUT\n(3)'), (1.0, 2.1, 'NORTH\nLOOKOUT\n(4)'), (3.6, 1.9, 'PIGEON\nMESA (4)'), (6.0, 1.6, 'LONG\nVALLEY (3)'),
            (7.55, 3.0, 'TAYLOR\'S\n(wall)'), (4.0, 0.6, 'FROZEN NORTH (5)')]
C_notes = """VARIANT C: "THE LONG WALK NORTH"  (Joe's path, as described)

1  FLORIDA COAST: the start, by the water. A shore with a blue
   spring, dunes and scrub. Easy: thirst and heat as the tutorial
   (like Conan's desert). Salt and shells.
2  THE GREAT SWAMP: a wide band blocking the way north. Crossed
   on 2 sand-ridge causeways or a river ford; gators, fog, a
   drowned village of hostiles. The first real gate.
3  BEECH HEART: the big home valley (~17 km²) where players
   live: beech forest, the Great Beech, Mastodon Lick, camps,
   scattered small swamps and sloughs (no longer one block).
4  THE PLATEAU, BROKEN UP: three mesas instead of one wide
   plateau. South Lookout (3), North Lookout (4) and Pigeon
   Mesa (4). Gorges between them are the DANGEROUS PASSES:
   - West pass: up South Lookout, through the gorge, over North
     Lookout (long, high, predators, Sky-Iron Crater on the way)
   - Gorge pass between North Lookout and Pigeon (short, deadly:
     rockfall, bear dens, a scramble)
5  OVERLAND ROUTE: the Long Valley on the east, between Pigeon
   Mesa and Taylor's. Open, slower, wolves and cold snaps.
6  FROZEN NORTH under the ice wall: the endgame.
   TAYLOR'S RIDGE: the east wall only (hematite on its flank).

FEEL: a journey (coast → swamp → home → passes → ice) with a big
hub in the middle and three ways north to choose from.
RISK: macro-linear again; the hub and three routes north are
what keep it from feeling like a corridor.
REUSE: the Beech Heart = today's inner valley and first ridges;
the mesas = today's Lookout cut in two + real Pigeon Mountain;
Taylor's = today's; the swamp = today's Bottoms, moved and widened.
NEW: the coast, the north, the passes."""

# ======================= VARIANT D: "The Delta and the Three Mesas" =======================
D = [
 ('coast', [[(0, 7.9), (1.5, 7.6), (3.0, 8.2), (4.0, 8.5), (3.6, 9.6), (0, 9.6)]]),        # start: SW coast
 ('swamp', [blob(4.7, 7.9, 1.3, 0.75, seed=11), blob(6.6, 8.2, 1.0, 0.8, seed=12), blob(3.2, 6.9, 0.9, 0.5, seed=13),   # a maze of swamps, not a band
            blob(6.4, 6.6, 0.55, 0.45, seed=14), blob(2.2, 5.3, 0.35, 0.3, seed=15), blob(5.1, 4.3, 0.35, 0.25, seed=16), blob(1.2, 6.6, 0.6, 0.4, seed=17)]),
 ('heart', [[(0.6, 3.2), (3.0, 3.3), (5.6, 3.4), (6.6, 4.4), (6.9, 6.0), (5.4, 6.6), (3.4, 6.2), (1.6, 6.2), (0.4, 5.2)]]),
 ('mesa', [[(0, 1.2), (2.0, 1.1), (2.4, 2.4), (1.6, 3.2), (0, 3.3)],                       # West mesa
           [(2.9, 1.0), (4.6, 0.95), (4.9, 2.2), (4.2, 3.0), (3.0, 2.8)],                   # Middle mesa
           [(5.4, 1.1), (7.2, 1.0), (7.3, 2.6), (6.3, 3.3), (5.4, 2.6)]]),                  # East mesa
 ('pass', [[(2.0, 1.1), (2.9, 1.0), (3.0, 2.8), (2.4, 2.6)], [(4.6, 0.95), (5.4, 1.1), (5.4, 2.6), (4.9, 2.4)]]),
 ('valley', [[(0, 3.3), (0.6, 3.2), (0.4, 5.2), (0, 5.4)]]),                                # the far-west overland strip
 ('taylor', [[(7.2, 1.0), (8, 1.0), (8, 9.6), (7.4, 9.0), (7.0, 6.2), (7.3, 3.0)]]),
 ('north', [[(0, 0.25), (8, 0.25), (8, 1.05), (5.0, 0.95), (2.5, 1.05), (0, 1.15)]]),
 ('ice', [[(0, 0), (8, 0), (8, 0.28), (0, 0.28)]]),
 ('coast', [blob(3.6, 7.6, 0.35, 0.2, seed=21), blob(5.2, 8.3, 0.4, 0.22, seed=22), blob(4.6, 7.0, 0.3, 0.2, seed=23), blob(6.3, 7.4, 0.3, 0.25, seed=24),
            blob(2.8, 6.4, 0.25, 0.18, seed=25), blob(5.8, 8.9, 0.35, 0.18, seed=26), blob(6.9, 8.4, 0.2, 0.3, seed=27), blob(4.0, 8.6, 0.3, 0.2, seed=28)]),
 ('swamp', [blob(2.0, 4.0, 0.3, 0.22, seed=31), blob(5.6, 4.2, 0.3, 0.22, seed=32), blob(4.6, 5.8, 0.28, 0.2, seed=33), blob(1.0, 5.6, 0.3, 0.25, seed=34)]),
 ('sea', [[(0, 9.0), (1.5, 9.3), (3.0, 9.1), (4.4, 9.5), (6.0, 9.4), (8, 9.7), (8, 10), (0, 10)]]),
]
D_routes = [
 ([(1.0, 9.0), (1.8, 8.0), (3.0, 7.7), (3.6, 7.6), (4.3, 7.1), (3.9, 6.3), (3.6, 5.4)], '#c9a227', 3, '-', 'through the swamp maze, island to island'),
 ([(3.6, 4.8), (2.7, 3.6), (2.6, 2.6), (2.5, 1.5), (2.6, 0.7)], '#d2691e', 3, '-', 'West gorge pass'),
 ([(4.2, 4.6), (4.9, 3.5), (5.1, 2.4), (5.0, 1.3), (5.2, 0.7)], '#b22222', 3, '-', 'East gorge pass (deadlier, shorter)'),
 ([(1.6, 4.6), (0.3, 4.4), (0.2, 3.0), (0.4, 1.5), (0.9, 0.7)], '#1f6fb2', 3, '-', 'Overland route: the far-west rim road'),
 ([(5.0, 2.0), (6.2, 1.9), (6.6, 1.2)], '#777', 2, ':', 'mesa-top trails'),
]
D_marks = [(1.0, 9.0, 'START: the beach camp', '*', 'gold', 17), (3.6, 5.0, 'Great Beech (home)', 'P', '#4a7a2a', 11),
           (3.9, 1.9, 'Sky-Iron Crater', 'X', '#555', 9), (1.1, 2.5, 'copper deep caves', 'v', '#b87333', 9), (7.6, 5.5, 'hematite', 'h', '#a33', 9),
           (6.4, 2.2, 'lost sage ruin', 'p', '#c0502a', 9), (4.0, 0.6, 'salt lick', 'o', 'w', 8), (6.0, 5.0, 'Mastodon Lick', 'o', 'w', 8)]
D_labels = [(1.6, 8.7, 'GULF COAST\n(start)'), (5.4, 7.9, 'THE SWAMP MAZE'), (3.5, 4.3, 'BEECH HEART (home)'),
            (1.0, 2.1, 'WEST\nMESA (3)'), (3.9, 1.6, 'MIDDLE\nMESA (4)'), (6.3, 2.0, 'EAST\nMESA (4)'), (7.65, 7.2, 'TAYLOR\'S\n(wall)'), (4.0, 0.62, 'FROZEN NORTH (5)')]
D_notes = """VARIANT D: "THE DELTA AND THE THREE MESAS"

1  GULF COAST start in the SW corner, at a beach camp.
2  THE SWAMP MAZE: not a band but a scatter of swamps and
   sloughs across the south half (a delta). Many ways through,
   most of them bad; the safe line is learned (or traded for).
   Small swamps carry on up into the Beech Heart.
3  BEECH HEART across the middle: the big home valley.
4  THREE MESAS in a row across the north (West, Middle, East),
   with two GORGE PASSES between them, the fast, dangerous
   ways north. The mesa tops are their own regions: Sky-Iron
   Crater on the Middle Mesa, a lost sage ruin on the East.
5  OVERLAND ROUTE: the far-west rim road round the West Mesa.
   Long, exposed, cold.
6  FROZEN NORTH across the top, under the ice wall.
   TAYLOR'S: the east wall, running down to the sea.

DIFFERENCE FROM C: the plateau is a WALL OF MESAS between home
and the north (you must go through or round it), not a western
strip. The swamp is a maze you navigate, not a band you cross.
The start is off to one side, so the first trip is diagonal.
LESS REAL: the mesas lie east-west, against the real north-south
grain of Lookout and Pigeon Mountain."""


# ======================= RECOMMENDED: C+ "The Long Walk North" =======================
coast2 = [(0, 9.4), (1.2, 9.6), (2.5, 9.3), (3.6, 9.7), (5.0, 9.45), (6.2, 9.75), (7.2, 9.5), (8, 9.6), (8, 10), (0, 10)]
CP = [
 ('coast', [[(0, 6.9), (2.0, 7.2), (4.0, 6.8), (6.0, 7.3), (8, 7.0), (8, 9.7), (0, 9.7)]]),
 ('swamp', [[(0, 5.4), (1.6, 5.7), (3.3, 5.3), (5.0, 5.8), (6.8, 5.4), (8, 5.6), (8, 7.1), (6.0, 7.4), (4.0, 6.95), (2.0, 7.3), (0, 7.0)]]),
 ('heart', [[(1.9, 2.8), (4.0, 2.6), (6.2, 2.9), (6.5, 4.4), (6.2, 5.6), (3.5, 5.5), (2.1, 5.7), (1.7, 4.4)]]),
 ('valley', [[(4.6, 0.9), (6.9, 0.9), (7.0, 3.1), (6.0, 3.0), (5.0, 2.7)]]),
 ('mesa', [[(0, 3.5), (1.9, 3.7), (2.0, 5.2), (1.6, 6.6), (0, 6.4)],
           [(0, 1.0), (2.1, 1.1), (2.3, 2.6), (1.8, 3.2), (0, 3.05)],
           [(2.7, 1.2), (4.4, 1.15), (4.6, 2.15), (3.9, 2.65), (2.8, 2.5)]]),
 ('pass', [[(0, 3.05), (1.8, 3.2), (1.95, 3.7), (0, 3.5)], [(2.25, 1.2), (2.75, 1.2), (2.85, 2.6), (2.3, 2.5)]]),
 ('taylor', [[(7.0, 0.8), (8, 0.8), (8, 7.0), (7.2, 7.2), (6.9, 5.8), (7.0, 3.1)]]),
 ('north', [[(0, 0.25), (8, 0.25), (8, 1.05), (6.9, 0.95), (4.5, 1.0), (2.2, 1.1), (0, 1.0)]]),
 ('ice', [[(0, 0), (8, 0), (8, 0.28), (0, 0.28)]]),
 ('coast', [blob(1.5, 6.3, 0.3, 0.18, seed=41), blob(2.9, 6.1, 0.25, 0.2, seed=42), blob(5.3, 6.4, 0.35, 0.2, seed=43), blob(6.6, 6.2, 0.25, 0.18, seed=44), blob(4.2, 5.9, 0.2, 0.15, seed=45)]),
 ('swamp', [blob(4.8, 4.6, 0.3, 0.2, seed=1), blob(5.7, 3.6, 0.25, 0.18, seed=2), blob(2.9, 3.8, 0.2, 0.25, seed=3), blob(6.6, 8.2, 0.35, 0.25, seed=5), blob(1.3, 8.0, 0.3, 0.2, seed=6), blob(5.5, 1.9, 0.2, 0.15, seed=7)]),
 ('sea', [coast2]),
]
CP_routes = [
 ([(4.6, 9.3), (4.3, 8.3), (3.9, 7.2), (3.6, 6.3), (3.7, 5.3)], '#c9a227', 3, '-', 'swamp crossings: 2 causeways + a river ford'),
 ([(6.6, 9.3), (6.4, 7.6), (6.7, 6.6), (5.9, 5.4)], '#c9a227', 2, '--', None),
 ([(1.4, 9.2), (1.1, 7.6), (1.9, 6.6), (2.6, 5.6)], '#c9a227', 2, '--', None),
 ([(3.6, 4.4), (2.0, 4.1), (1.2, 3.8), (1.0, 3.2), (1.2, 2.3), (1.4, 1.0), (1.8, 0.6)], '#d2691e', 3, '-', 'west pass over both Lookout mesas'),
 ([(3.9, 3.3), (3.2, 2.9), (2.55, 2.3), (2.6, 1.3), (3.2, 0.7)], '#b22222', 3, '-', 'gorge pass (short, deadly)'),
 ([(4.6, 3.7), (5.6, 2.9), (6.0, 2.0), (5.8, 1.0), (5.0, 0.6)], '#1f6fb2', 3, '-', 'overland route: the Long Valley'),
]
CP_marks = [(4.6, 9.3, 'START: shore + blue spring', '*', 'gold', 17), (3.9, 4.2, 'Great Beech: the base', 'P', '#4a7a2a', 12),
            (3.6, 6.6, 'drowned village (swamp boss camp)', 's', '#7a2a2a', 8), (1.0, 5.2, 'copper deep caves (T3)', 'v', '#b87333', 9),
            (1.1, 2.1, 'Sky-Iron Crater (T4)', 'X', '#555', 9), (7.5, 4.6, 'hematite + smelter (T5)', 'h', '#a33', 9),
            (2.0, 0.6, 'salt lick', 'o', 'w', 8), (5.1, 2.0, 'Mastodon Lick', 'o', 'w', 8), (4.2, 4.9, 'chert quarry + clay (T2)', 'D', '#888', 7)]
CP_labels = [(3.8, 8.2, 'FLORIDA COAST\ntutorial, 1 hr+ (T1)'), (1.3, 6.95, 'THE GREAT SWAMP\nfirst real test'), (4.3, 3.6, 'BEECH HEART\nthe base (T2)'),
             (0.9, 4.6, 'SOUTH\nLOOKOUT'), (1.0, 2.0, 'NORTH\nLOOKOUT'), (3.6, 1.85, 'PIGEON\nMESA'), (6.0, 1.55, 'LONG\nVALLEY'),
             (7.55, 3.0, "TAYLOR'S\n(wall)"), (4.0, 0.6, 'FROZEN NORTH (endgame)')]
CP_notes = """RECOMMENDED: C+ "THE LONG WALK NORTH"
~75 km² of land, 8 × 10 km, real north kept, ridges on the real grain.

ACT 1 · FLORIDA COAST (~20 km², 1 hr+, danger 1-2, tier 1)
  Wake at the shore by a blue spring. Water, shells, stone, fibre,
  fire, the gourd carrier, shell and stone tools, first hunts
  (tortoise, deer, birds). Thirst and heat teach the survival
  loop. Dunes, springs and sinkholes; small swamps at the edge.
  Ends when the player has the kit to cross the swamp.

ACT 2 · THE GREAT SWAMP (~9 km², the first real test, danger 3)
  A band across the map: 2 sand-ridge causeways + a river ford,
  dry islands, maze-like stretches. Gators, fog, a drowned village
  of hostiles (the first boss camp). Unlocks: torches and
  firebrands, cordage nets, cane spears, swamp clay -> first pots.

ACT 3 · BEECH HEART (~13 km², the base, danger 1-2, tier 2)
  The Great Beech: set up a serious base. Chert quarry, clay,
  furs, bow, pottery; settled camps, trade. The Mastodon Lick.
  Small swamps and sloughs scattered through it.
  Every later trip leaves from here and comes back:

ACT 4 · EXPEDITIONS FROM THE BASE
  West/up  South Lookout: copper deep caves (tier 3)
  North    North Lookout: Sky-Iron Crater, soft iron (tier 4)
  East     Taylor's flank: hematite + smelter (tier 5)
  Three ways north: the west pass (long, high), the gorge pass
  (short, deadly), the overland Long Valley (slow, wolves).

ACT 5 · FROZEN NORTH under the ice wall: the endgame.
  Needs tier 4-5 cold gear; musk ox, mammoth, the salt lick, and
  the end of the Sages' story."""
for spec, rt, mk, lb, title, notes, out in [
    (CP, CP_routes, CP_marks, CP_labels, 'Recommended: C+ "The Long Walk North"  ·  8 × 10 km', CP_notes, 'map_v3_recommended.png'),
    (C, C_routes, C_marks, C_labels, 'Variant C: "The Long Walk North"  ·  8 × 10 km', C_notes, 'map_v3c_long_walk.png'),
    (D, D_routes, D_marks, D_labels, 'Variant D: "The Delta and the Three Mesas"  ·  8 × 10 km', D_notes, 'map_v3d_delta_mesas.png')]:
    areas, land = render(spec, rt, mk, lb, title, notes, '/home/claude/v3/' + out)
    print(out, 'land km2', land, areas)
