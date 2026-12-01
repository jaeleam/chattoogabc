import sys; sys.path.insert(0, '/home/claude/chattoogabc/map/pipeline')
from paths import WORK
import numpy as np
from scipy import ndimage
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Ellipse, Polygon, FancyArrowPatch

H = np.load(f'{WORK}/carved.npy').astype(np.float32)[::8, ::8]; S = 16
def hs(A):
    gy, gx = np.gradient(A, S); sl = np.arctan(np.hypot(gx, gy) * 1.6); asp = np.arctan2(-gx, gy)
    return np.clip(np.sin(np.radians(40)) * np.cos(sl) + np.cos(np.radians(40)) * np.sin(sl) * np.cos(np.radians(315) - asp), 0, 1)
k = lambda km: int(km * 1000 / S)
# today's map, north kept north: x 0-3.4 kept, x 3.4-10.3 squeezed to 6.2 km; z 0-5.1 kept (southmost 0.8 km dropped)
A = H[:k(5.1)]
west = A[:, :k(3.4)]; east = ndimage.zoom(A[:, k(3.4):k(10.3)], (1, 6.2 / 6.9), order=1)
core = np.hstack([west, east]); h = hs(core)
W, HT = 9.6, 8.4
fig = plt.figure(figsize=(16, 11), dpi=105); ax = fig.add_axes([0.02, 0.05, 0.6, 0.9])
ax.set_xlim(0, W); ax.set_ylim(HT, 0); ax.set_aspect('equal')
# region tints on the real core (x, z boxes in new km)
img = np.zeros(h.shape + (3,)); hh = h[..., None]
def tint(x0, x1, z0, z1, c):
    r0, r1 = int((z0 - 1.9) / 5.1 * h.shape[0]), int((z1 - 1.9) / 5.1 * h.shape[0]); c0, c1 = int(x0 / 9.6 * h.shape[1]), int(x1 / 9.6 * h.shape[1])
    img[max(r0, 0):r1, c0:c1] = np.array(c) * (0.45 + 0.65 * hh[max(r0, 0):r1, c0:c1])
tint(0, 2.4, 1.9, 7.0, (0.80, 0.74, 0.55))      # plateau
tint(2.4, 2.9, 1.9, 7.0, (0.62, 0.58, 0.52))    # bluffs
tint(2.9, 5.0, 1.9, 5.4, (0.50, 0.68, 0.42))    # home
tint(5.0, 7.2, 1.9, 5.4, (0.62, 0.64, 0.45))    # ridge highways
tint(2.9, 7.2, 5.4, 7.0, (0.72, 0.78, 0.50))    # open valleys
tint(7.2, 8.9, 1.9, 7.0, (0.48, 0.62, 0.52))    # bottoms
tint(8.9, 9.6, 1.9, 7.0, (0.66, 0.52, 0.42))    # taylor's
ax.imshow(np.clip(img, 0, 1), extent=(0, W, 7.0, 1.9), aspect='auto')
rng = np.random.default_rng(5)
# frozen north (NW + N), with the ice wall on the north edge
ax.add_patch(Rectangle((0, 0), 6.2, 1.9, color=(0.86, 0.90, 0.93)))
ax.add_patch(Rectangle((0, 0), 6.2, 0.25, color=(0.97, 0.99, 1.0))); ax.plot([0, 6.2], [0.25, 0.25], color=(0.45, 0.6, 0.75), lw=3)
for _ in range(22): ax.add_patch(Circle((rng.uniform(0.2, 6.0), rng.uniform(0.5, 1.75)), rng.uniform(0.03, 0.09), color=(0.55, 0.72, 0.85)))
yb = np.linspace(0.25, 1.9, 80)
for i in range(5): ax.plot(1.25 + 0.12 * i + 0.04 * np.sin(yb * 5 + i * 1.7), yb, color=(0.4, 0.6, 0.82), lw=0.9)
for _ in range(55): ax.plot(*rng.uniform([0.1, 0.5], [6.1, 1.85]), marker='^', ms=3, color=(0.25, 0.4, 0.3), ls='')
# cold hollows (NE): ridges continuing north, spruce in the hollows
ax.add_patch(Rectangle((6.2, 0), 3.4, 1.9, color=(0.70, 0.76, 0.74)))
for zz in np.arange(0.2, 1.9, 0.38): ax.plot([6.2, 9.6], [zz, zz + 0.15], color=(0.45, 0.5, 0.48), lw=4, alpha=0.6)
for _ in range(45): ax.plot(*rng.uniform([6.3, 0.1], [9.5, 1.85]), marker='^', ms=3, color=(0.2, 0.35, 0.28), ls='')
ax.add_patch(Rectangle((6.2, 0), 3.4, 0.25, color=(0.97, 0.99, 1.0))); ax.plot([6.2, 9.6], [0.25, 0.25], color=(0.45, 0.6, 0.75), lw=3)
# south: plateau continues (real, bigger crop), Florida plain pocket beyond the sandhill rim, Taylor's continues
ax.add_patch(Rectangle((0, 7.0), 2.4, 1.4, color=(0.78, 0.72, 0.55))); ax.add_patch(Rectangle((2.4, 7.0), 0.5, 1.4, color=(0.62, 0.58, 0.52)))
ax.add_patch(Rectangle((2.9, 7.0), 6.0, 1.4, color=(0.93, 0.88, 0.72)))
ax.plot([2.9, 8.9], [7.05, 7.05], color=(0.85, 0.75, 0.5), lw=6)
for i in range(7): ax.add_patch(Ellipse((rng.uniform(3.3, 8.5), rng.uniform(7.3, 8.2)), rng.uniform(0.6, 1.2), 0.1, angle=rng.uniform(-15, 15), color=(0.98, 0.95, 0.85)))
for _ in range(12): ax.add_patch(Circle((rng.uniform(3.1, 8.7), rng.uniform(7.25, 8.25)), rng.uniform(0.03, 0.07), color=(0.2, 0.55, 0.75)))
for _ in range(55): ax.plot(*rng.uniform([3.0, 7.2], [8.8, 8.3]), marker='*', ms=3, color=(0.35, 0.5, 0.25), ls='')
ax.add_patch(Rectangle((8.9, 7.0), 0.7, 1.4, color=(0.66, 0.52, 0.42)))
# region labels (danger in brackets)
def lab(x, z, t, c='k'): ax.text(x, z, t, fontsize=9, weight='bold', color=c, ha='center', va='center', bbox=dict(fc='w', alpha=0.75, lw=0, pad=2))
lab(3.2, 0.75, 'FROZEN NORTH [5]\nendgame: glacier front, salt lick'); lab(7.9, 1.05, 'COLD HOLLOWS [4]\nlow road north')
lab(1.2, 3.0, 'LOOKOUT\nPLATEAU [4]\nhigh hub'); lab(3.95, 2.45, 'BEECH HEART [1]\nhome hub'); lab(6.1, 2.45, 'RIDGE\nHIGHWAYS [2-3]')
lab(8.05, 3.0, 'SUMMERVILLE\nBOTTOMS [3]\npeople'); lab(5.0, 6.55, 'OPEN VALLEYS [2]'); lab(5.9, 7.75, 'FLORIDA PLAIN pocket [3-4]: heat, springs, salt')
ax.text(9.25, 4.6, "TAYLOR'S RIDGE", rotation=90, fontsize=8, weight='bold', ha='center', va='center')
ax.text(2.65, 5.9, 'BLUFFS', rotation=90, fontsize=8, weight='bold', ha='center', va='center', color='w')
ax.text(0.1, 0.13, 'ICE WALL (impassable)', fontsize=8, weight='bold', color=(0.2, 0.35, 0.55))
# routes
def road(pts, col, lw=3, ls='-'):
    p = np.array(pts); ax.plot(p[:, 0], p[:, 1], color=col, lw=lw, ls=ls, alpha=0.9, solid_capstyle='round')
    ax.annotate('', xy=p[-1], xytext=p[-2], arrowprops=dict(arrowstyle='-|>', color=col, lw=lw))
road([(3.4, 4.9), (2.75, 4.5), (1.6, 3.8), (1.4, 2.3), (1.6, 1.4)], '#d2691e')                # west/up, then high road north
road([(3.6, 4.7), (5.0, 3.6), (6.6, 2.4), (7.6, 1.5), (6.2, 0.7), (4.2, 0.9)], '#1f6fb2')       # low road north, loops into the frozen north
road([(3.5, 5.1), (4.6, 6.1), (5.6, 7.0), (6.0, 7.6)], '#c9a227')                              # south road
road([(3.7, 5.0), (5.6, 4.6), (7.6, 4.7), (9.25, 4.4)], '#7a3e9d', 2.5)                        # east road -> Taylor's gaps (DLC beyond)
road([(6.4, 7.55), (8.1, 7.3), (8.0, 6.0)], '#c9a227', 2, '--')                               # loop: Florida -> river -> Bottoms
river_x = np.array([8.6, 8.3, 7.9, 8.2, 7.7, 8.0, 7.6, 7.9, 8.0]); river_z = np.linspace(1.9, 8.3, 9)
ax.plot(ndimage.gaussian_filter1d(np.interp(np.linspace(1.9, 8.3, 100), river_z, river_x), 3), np.linspace(1.9, 8.3, 100), color=(0.15, 0.35, 0.85), lw=2, alpha=0.7)
for oz in (0.94, 1.89, 3.37, 4.35): ax.plot(2.65, 1.9 + oz, marker='>', ms=9, color='orange', mec='k')
ax.plot(2.65, 1.9 + 3.68, marker='>', ms=8, color='red', mec='k')
ax.add_patch(Rectangle((1.0, 1.65), 1.0, 0.45, fill=False, ec='orange', lw=2)); ax.text(2.05, 1.88, 'Frost Gate', fontsize=7.5, va='center')
for z in (3.1, 5.0, 6.3): ax.plot(9.25, z, marker='D', ms=7, color='orange', mec='k')
ax.plot(5.6, 7.05, marker='D', ms=8, color='orange', mec='k'); ax.text(5.75, 7.2, 'sandhill gap', fontsize=7.5)
def mk(x, z, t, m='o', c='w', ms=9):
    ax.plot(x, z, marker=m, ms=ms, color=c, mec='k'); ax.text(x + 0.1, z, t, fontsize=7.5, va='center', bbox=dict(fc='w', alpha=0.7, lw=0, pad=1))
mk(3.41, 4.9, 'START: Great Beech', '*', 'gold', 17); mk(2.89, 4.82, '', 's', '#c0502a')
mk(1.81, 3.99, 'Sky-Iron Crater (soft iron)', 'X', '#555'); mk(4.5, 3.14, 'Mastodon Lick')
mk(9.25, 6.1, 'hematite', 'h', '#a33'); mk(4.4, 1.5, 'Salt Lick (Big Bone)', 'o', 'w'); mk(1.6, 6.4, 'Pigeon-Mtn-style deep caves (copper)', 'v', '#b87333')
mk(7.7, 4.3, 'cedar swamp (mini-biome)', 'o', '#2e6b4f'); mk(8.3, 0.75, 'hidden sage valley', 'p', '#c0502a')
mk(4.0, 7.8, 'blue spring', 'o', '#2a7fbf'); mk(5.4, 5.7, 'The Sink (cave below)', 'o', '#555')
ax.set_xlabel('km (west → east)'); ax.set_ylabel('km from the north edge')
ax.set_title('Map v3 (revised): a hub-and-spokes world, real north kept  ·  9.6 × 8.4 km ≈ 80 km²', fontsize=11)
tx = fig.add_axes([0.63, 0.05, 0.36, 0.9]); tx.axis('off')
txt = """HOW IT PLAYS (borrowed from Conan / Enshrouded / Dune)
★ Home hub: the Beech Heart, centre-west. Four ways out:
   ↑ WEST/UP   bluff ways up → Lookout Plateau (2nd hub, high)
   → EAST      ridge highways → Summerville Bottoms (people,
               trade) → Taylor's gaps (DLC east later)
   ↓ SOUTH     open valleys → sandhill gap → Florida pocket
   ↖ NORTH     two roads to the endgame:
               HIGH road over the plateau, through the Frost Gate
               LOW road up the Cold Hollows ridge-valleys
               (they meet in the Frozen North: a loop)
Loops: Florida → river → Bottoms; North high ↔ low road.

Like Enshrouded: a web, not a ladder. Home and the plateau
  are hubs; every region touches 2–4 others.
Like Conan: one river spine (Chattooga) you can follow; a
  hidden pocket (sage valley) and a far landmark (ice wall
  glints on the horizon from the plateau).
Like Dune: metals pull your base around the map:
  copper (deep caves, W) → soft iron (crater, plateau)
  → hematite (Taylor's, E) → north.
Mini-biomes inside regions: cedar swamp (Bottoms), burns
  and bogs (plateau), sinkhole cave (open valleys).

DANGER [1–5]  home 1 · open valleys 2 · ridges 2–3 ·
  Bottoms 3 (people) · Florida 3–4 (heat) · bluffs/plateau 4
  · Cold Hollows 4 · Frozen North 5
GATES  climbing (bluff), heat (south: water + salt),
  cold (north: tier 4–5 gear + musk-ox wool)

REAL NORTH STAYS NORTH  ~60% is today's real terrain,
  in place (start moves only by an offset).
  New: Frozen North + Cold Hollows (top 1.9 km),
  Florida pocket + plateau/Taylor's run-out (bottom 1.4 km).
  Squeezed: ~0.7 km of flats E-W, 0.8 km of south flats cut.

▶ way up (red = scramble)  ◆ gap  — roads  — river"""
tx.text(0, 1, txt, fontsize=8.6, va='top', family='DejaVu Sans')
fig.savefig('/home/claude/v3/map_v3b_layout.png'); print('ok')
