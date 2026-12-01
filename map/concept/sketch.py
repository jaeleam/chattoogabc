import sys; sys.path.insert(0, '/home/claude/chattoogabc/map/pipeline')
from paths import WORK
import numpy as np
from scipy import ndimage
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Ellipse

H = np.load(f'{WORK}/carved.npy').astype(np.float32)[::8, ::8]; S = 16
def hs(A):
    gy, gx = np.gradient(A, S); sl = np.arctan(np.hypot(gx, gy) * 1.6); asp = np.arctan2(-gx, gy)
    return np.clip(np.sin(np.radians(40)) * np.cos(sl) + np.cos(np.radians(40)) * np.sin(sl) * np.cos(np.radians(315) - asp), 0, 1)
R = np.rot90(H, -1)          # today's west edge becomes north
W = 5.9; kx = lambda km: int(km * 1000 / S)
def piece(a, b, out_km): return ndimage.zoom(R[kx(a):kx(b)], (out_km / (b - a), 1), order=1)
mid = np.vstack([piece(0, 2.6, 2.6), piece(2.6, 3.2, 0.6), piece(3.2, 6.8, 3.6), piece(6.8, 9.8, 2.0), piece(9.8, 10.7, 0.9)])
h = hs(mid)
fig = plt.figure(figsize=(13, 15.5), dpi=110); ax = fig.add_axes([0.03, 0.03, 0.5, 0.94])
ax.set_xlim(0, W); ax.set_ylim(13.3, 0); ax.set_aspect('equal')
tints = [(1.8, 4.4, (0.80, 0.74, 0.55)), (4.4, 5.0, (0.62, 0.58, 0.52)), (5.0, 8.6, (0.55, 0.66, 0.45)), (8.6, 10.6, (0.68, 0.74, 0.48)), (10.6, 11.5, (0.66, 0.52, 0.42))]
img = np.zeros(h.shape + (3,))
for a, b, c in tints:
    r0, r1 = int((a - 1.8) / 9.7 * h.shape[0]), int((b - 1.8) / 9.7 * h.shape[0]); img[r0:r1] = np.array(c) * (0.45 + 0.65 * h[r0:r1, ..., None])
ax.imshow(np.clip(img, 0, 1), extent=(0, W, 11.5, 1.8), aspect='auto')
rng = np.random.default_rng(3)
# band 5
ax.add_patch(Rectangle((0, 0), W, 1.8, color=(0.86, 0.90, 0.93)))
ax.add_patch(Rectangle((0, 0), W, 0.22, color=(0.97, 0.99, 1.0))); ax.plot([0, W], [0.22, 0.22], color=(0.45, 0.6, 0.75), lw=3)
for _ in range(26): ax.add_patch(Circle((rng.uniform(0.2, 5.7), rng.uniform(0.45, 1.7)), rng.uniform(0.03, 0.09), color=(0.55, 0.72, 0.85)))
yb = np.linspace(0.22, 1.8, 80)
for i in range(5): ax.plot(3.05 + 0.13 * i + 0.11 * np.sin(yb * 9 + i * 1.7), yb, color=(0.4, 0.6, 0.82), lw=0.9)
for _ in range(60): ax.plot(*rng.uniform([0.1, 0.5], [5.8, 1.75]), marker='^', ms=3, color=(0.25, 0.4, 0.3), ls='')
# band 1
ax.add_patch(Rectangle((0, 11.5), W, 1.8, color=(0.93, 0.88, 0.72)))
for i in range(9): ax.add_patch(Ellipse((rng.uniform(0.3, 5.6), rng.uniform(11.75, 12.9)), rng.uniform(0.6, 1.4), 0.12, angle=rng.uniform(-15, 15), color=(0.98, 0.95, 0.85)))
for _ in range(14): ax.add_patch(Circle((rng.uniform(0.2, 5.7), rng.uniform(11.7, 12.95)), rng.uniform(0.03, 0.07), color=(0.2, 0.55, 0.75)))
for _ in range(70): ax.plot(*rng.uniform([0.1, 11.6], [5.8, 12.95]), marker='*', ms=3, color=(0.35, 0.5, 0.25), ls='')
ax.add_patch(Rectangle((0, 13.0), W, 0.3, color=(0.55, 0.68, 0.5))); ax.add_patch(Rectangle((0, 13.18), W, 0.12, color=(0.3, 0.5, 0.7)))
for y in (1.8, 4.4, 5.0, 8.6, 10.6, 11.5): ax.axhline(y, color='k', lw=0.6, ls='--', alpha=0.5)
# crossings
for oz in (0.94, 1.89, 3.37, 4.35): ax.plot(W - oz, 4.45, marker='v', ms=9, color='orange', mec='k')
ax.plot(W - 3.68, 4.45, marker='v', ms=8, color='red', mec='k')
for e in (1.2, 3.0, 4.7): ax.plot(e, 11.05, marker='D', ms=8, color='orange', mec='k')
ax.add_patch(Rectangle((3.15, 1.62), 0.7, 0.36, fill=False, ec='orange', lw=2))
ys = np.linspace(0.22, 13.2, 200); xs = 3.4 + 0.25 * np.sin(ys * 2.1) + np.where(ys > 8.6, -(ys - 8.6) * 0.08, 0)
ax.plot(xs, ys, color=(0.15, 0.35, 0.85), lw=2, alpha=0.8)
def mk(oldx, oldz, label, mark='o', col='w'):
    y = 1.8 + oldx if oldx <= 6.8 else (8.6 + (oldx - 6.8) * 2 / 3 if oldx <= 9.8 else 10.6 + (oldx - 9.8)); x = W - oldz
    ax.plot(x, y, marker=mark, ms=9 if mark != '*' else 16, color=col, mec='k'); ax.text(x + 0.1, y, label, fontsize=8, va='center', bbox=dict(fc='w', alpha=0.7, lw=0, pad=1))
mk(3.41, 3.0, 'START: Great Beech', '*', 'gold'); mk(2.89, 2.92, '1st sage mark', 's', '#c0502a'); mk(1.81, 2.09, 'Sky-Iron Crater', 'X', '#555')
mk(2.14, 4.21, 'Pour-off Falls'); mk(4.69, 1.24, 'Mastodon Lick'); mk(8.31, 2.15, 'Summerville Bottoms'); mk(10.18, 4.24, 'Lightning Pine')
ax.plot(1.2, 0.9, marker='o', ms=9, color='w', mec='k'); ax.text(1.3, 0.9, 'Salt lick (Big Bone Lick-style)', fontsize=8, va='center', bbox=dict(fc='w', alpha=0.7, lw=0, pad=1))
ax.plot(4.6, 12.3, marker='o', ms=9, color='w', mec='k'); ax.text(4.0, 12.12, 'Blue spring', fontsize=8, va='center', bbox=dict(fc='w', alpha=0.7, lw=0, pad=1))
ax.text(0.1, 0.12, 'ICE WALL (impassable)', fontsize=9, weight='bold', color=(0.2, 0.35, 0.55))
ax.text(3.9, 1.8, 'Frost Gate', fontsize=8, va='center', bbox=dict(fc='orange', alpha=0.6, lw=0, pad=1))
ax.text(0.1, 13.24, 'the lowered Gulf (south edge)', fontsize=8, color='w', va='center')
ax.set_xticks(range(0, 6)); ax.set_xlabel('km (west → east)'); ax.set_ylabel('km from the north edge')
ax.set_title('Seven Sages Map v3 concept: 5.9 × 13.3 km ≈ 78 km²  (bands 2–4 = today\'s map turned 90°)', fontsize=10.5)
tx = fig.add_axes([0.55, 0.03, 0.43, 0.94]); tx.axis('off'); tx.set_ylim(13.3, 0); tx.set_xlim(0, 1)
bands = [(0, 1.8, '5  FROZEN NORTH: "Under the Glacier Wall"', '1.8 km × 5.9 ≈ 11 km²  ·  danger 5  ·  endgame, tier 4–5 cold gear\ntundra, spruce parkland, outwash braided rivers, kettle ponds, loess;\nsalt lick: mammoth, musk ox, caribou, stag-moose\nNEW terrain (stylized, or a real analog DEM)'),
         (1.8, 4.4, '4  CUMBERLAND PLATEAU: Lookout', '2.6 km ≈ 15 km²  ·  danger 4  ·  tiers 3–4\njack pine burns, bogs, Sky-Iron Crater (soft iron), copper caves\nREUSED: today\'s plateau. North edge = the Frost Gate\n(a canyon road north + the cold weather line)'),
         (4.4, 5.0, '   Bluff line + boulder field (3↔4)', 'today\'s 5 ways up + hidden scramble, shelters, sage caches'),
         (5.0, 8.6, '3  RIDGE & VALLEY: the Beech Heart (HOME)', '3.6 km ≈ 21 km²  ·  danger 1–2  ·  tiers 1–2\nGreat Beech start, Mastodon Lick, inner valley, first ridges\nREUSED as-is (the 30-min opening is untouched)'),
         (8.6, 10.6, '2  OPEN VALLEYS: Summerville Bottoms', '2.0 km ≈ 12 km²  ·  danger 2–3 (people)  ·  tier 2–3\nbroad flats, swamp, biggest camps + hostiles, clay, fishing\nREUSED, squeezed 3.0 → 2.0 km'),
         (10.6, 11.5, "   Taylor's Ridge (1↔2)", '0.9 km  ·  3 gaps (◆) + the river\'s water gap  ·  hematite (tier 5 ore)'),
         (11.5, 13.3, '1  FLORIDA PLAIN: "The Lost Gulf Coast"', '1.8 km ≈ 11 km²  ·  danger 3  ·  tier 2–3 side region\nsand ridges, dunes, blue springs + sinkholes, scrub, palmetto;\nheat + thirst; tortoise, glyptodont, gator, capybara\nsalt + shells: what you carry north. NEW terrain')]
for a, b, t, d in bands:
    tx.add_patch(Rectangle((0, a + 0.03), 1, b - a - 0.06, color=(0.95, 0.95, 0.95)))
    tx.text(0.02, a + 0.12, t, fontsize=10, weight='bold', va='top'); tx.text(0.02, a + 0.45 if b - a > 1 else a + 0.35, d, fontsize=8.2, va='top')
tx.text(0.02, 13.25, '▼ way up (red = hidden scramble)   ◆ gap   — spine river (meltwater → Gulf)   ★ start', fontsize=8)
fig.savefig('/home/claude/v3/map_v3_layout.png'); print('ok')
