"""Previews of the v3 test patch: an annotated map and a low oblique view looking north from the sea. DO NOT PULL."""
import sys, json, numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, LightSource
MAP = sys.argv[1]; WORK = f'{MAP}/work/v3'; OUT = f'{MAP}/v3'
H = np.load(f'{WORK}/patch_carved.npy').astype(float); Wt = np.load(f'{WORK}/patch_wsurf.npy').astype(float)
reg = np.array(__import__('PIL.Image', fromlist=['x']).open(f'{OUT}/poi/v3_regions.png'))
d = 4; h = H[::d, ::d]; w = Wt[::d, ::d]; S = 2 * d
gy, gx = np.gradient(h, S); sl = np.arctan(np.hypot(gx, gy) * 2); asp = np.arctan2(-gx, gy)
hs = np.clip(np.sin(np.radians(40)) * np.cos(sl) + np.cos(np.radians(40)) * np.sin(sl) * np.cos(np.radians(315) - asp), 0, 1)
tint = {1: (0.88, 0.82, 0.60), 2: (0.40, 0.50, 0.36), 3: (0.46, 0.62, 0.34), 4: (0.70, 0.64, 0.50), 0: (0.2, 0.4, 0.7)}
Wt4 = np.load(f'{WORK}/patch_w.npy').astype(float)[:, ::d, ::d]          # soft region weights: wide blends, no hard lines
sea_d = np.load(f'{WORK}/patch_sea.npy')[::d, ::d]
mesa_w = np.load(f'{WORK}/patch_mesa_w.npy')[::d, ::d] if __import__('os').path.exists(f'{WORK}/patch_mesa_w.npy') else (reg == 4).astype(float)
heart_w = Wt4[0] * (1 - mesa_w); rgb = (heart_w[..., None] * tint[3] + (Wt4[0] * mesa_w)[..., None] * tint[4] + Wt4[1][..., None] * tint[2] + (Wt4[2] + Wt4[3])[..., None] * tint[1])
rgb[sea_d] = tint[0]
img = np.clip(rgb * (0.4 + 0.75 * hs[..., None]), 0, 1)
wet = w > -5; img[wet] = np.array([0.12, 0.36, 0.72]) * (0.8 + 0.25 * hs[wet, None])
cw = np.load(f'{WORK}/patch_causeways.npy')[::d, ::d]; img[cw] = [0.98, 0.9, 0.55]
fig = plt.figure(figsize=(15, 9.4), dpi=110); ax = fig.add_axes([0.03, 0.05, 0.56, 0.9])
ax.imshow(img, extent=(0, 8, 10, 2.6))
T = json.load(open(f'{OUT}/start/v3_coast_tutorial.json')); J = json.load(open(f'{OUT}/water/v3_crossings_and_deep_water.json'))
L = json.load(open(f'{OUT}/poi/v3_landmarks.json'))['landmarks']; B = json.load(open(f'{OUT}/fauna/v3_burrows.json'))['burrows']
for b in B: ax.plot(b['pos_xyz'][0] / 1000, b['pos_xyz'][2] / 1000, '.', color='#6b4a2a', ms=3)
for c in T['chapters']:
    x, z = c['pos_xyz'][0] / 1000, c['pos_xyz'][2] / 1000
    ax.plot(x, z, 'o', ms=15, color='white', mec='k'); ax.text(x, z, str(c['n']), ha='center', va='center', fontsize=9, weight='bold')
s0 = T['starts']['act3_start_at_base']['pos_xyz']; ax.plot(s0[0] / 1000, s0[2] / 1000, 'P', ms=14, color='#3d7a1f', mec='k')
ax.text(s0[0] / 1000 + 0.12, s0[2] / 1000, 'Great Beech: the base', fontsize=8.5, bbox=dict(fc='w', alpha=0.8, lw=0, pad=1))
ax.plot(J['ford_xz'][0] / 1000, J['ford_xz'][1] / 1000, 'D', color='orange', mec='k', ms=9); ax.text(J['ford_xz'][0] / 1000 - 0.45, J['ford_xz'][1] / 1000 - 0.12, 'the ford', fontsize=8.5, bbox=dict(fc='w', alpha=0.8, lw=0, pad=1))
bp = J['boardwalk_pool']['center_xz']; ax.plot(bp[0] / 1000, bp[1] / 1000, 'o', mfc='none', mec='red', ms=12, mew=2.5)
for g in J['gator_water_candidates'][:6]: ax.plot(g['center_xz'][0] / 1000, g['center_xz'][1] / 1000, 'o', mfc='none', mec='red', ms=8, mew=1.5)
for lm in L: ax.plot(lm['pos_xyz'][0] / 1000, lm['pos_xyz'][2] / 1000, 'h' if lm['kind'] == 'shelter' else 's', ms=9, color='#c9a227', mec='k')
CF = json.load(open(f'{WORK}/patch_coast_features.json'))
for q in CF['sinkholes']: ax.plot(q['x'] / 1000, q['z'] / 1000, 'o', ms=6, mfc='#2a7fbf' if 'pond_water_y' in q else '#8a7a60', mec='k')
for q in CF['pine_islands']: ax.plot(q['x'] / 1000, q['z'] / 1000, '^', ms=7, color='#2f5d2a', mec='k')
for x, z, t in [(1.2, 3.6, 'SOUTH LOOKOUT\n(mesa)'), (5.2, 3.3, 'BEECH HEART'), (1.6, 6.3, 'THE GREAT SWAMP'), (5.9, 6.3, 'THE GREAT SWAMP'),
                (1.4, 8.3, 'COAST: scrub ridges'), (5.8, 8.2, 'COAST: wet prairie'), (4.0, 9.7, 'THE SEA')]:
    ax.text(x, z, t, fontsize=9.5, weight='bold', ha='center', color='w', bbox=dict(fc='k', alpha=0.45, lw=0, pad=2))
ax.text(1.62, 7.75, 'west\ncauseway', fontsize=7.5, ha='center'); ax.text(4.25, 6.95, 'middle\ncauseway', fontsize=7.5)
ax.set_xlabel('km (X, east)'); ax.set_ylabel('km (Z, south) in the v3 frame'); ax.set_title('Map v3 test patch v1: coast → Great Swamp → Beech Heart (2 m grid, real terrain)')
# close-up of the coast tutorial ground
ax2 = fig.add_axes([0.6, 0.36, 0.38, 0.58])
x0, x1, z0, z1 = 2.6, 5.0, 7.0, 9.5
r0, r1, c0, c1 = int((z0 - 2.6) * 500), int((z1 - 2.6) * 500), int(x0 * 500), int(x1 * 500)
hh = H[r0:r1, c0:c1]; ww = Wt[r0:r1, c0:c1]
gy2, gx2 = np.gradient(hh, 2.0); sl2 = np.arctan(np.hypot(gx2, gy2) * 3); asp2 = np.arctan2(-gx2, gy2)
hs2 = np.clip(np.sin(np.radians(40)) * np.cos(sl2) + np.cos(np.radians(40)) * np.sin(sl2) * np.cos(np.radians(315) - asp2), 0, 1)
rg2 = np.kron(reg, np.ones((4, 4), np.uint8))[r0:r1, c0:c1]
rgb2 = np.zeros(hh.shape + (3,))
for k, c in tint.items(): rgb2[rg2[:hh.shape[0], :hh.shape[1]] == k] = c
im2 = np.clip(rgb2 * (0.4 + 0.75 * hs2[..., None]), 0, 1); wt2 = ww > -5; im2[wt2] = np.array([0.12, 0.36, 0.72]) * (0.8 + 0.25 * hs2[wt2, None])
ax2.imshow(im2, extent=(x0, x1, z1, z0))
for b in B: ax2.plot(b['pos_xyz'][0] / 1000, b['pos_xyz'][2] / 1000, '.', color='#6b4a2a', ms=5)
for c in T['chapters']:
    x, z = c['pos_xyz'][0] / 1000, c['pos_xyz'][2] / 1000
    ax2.plot(x, z, 'o', ms=17, color='white', mec='k'); ax2.text(x, z, str(c['n']), ha='center', va='center', fontsize=10, weight='bold')
ax2.plot(bp[0] / 1000, bp[1] / 1000, 'o', mfc='none', mec='red', ms=16, mew=2.5)
for lm in L: ax2.plot(lm['pos_xyz'][0] / 1000, lm['pos_xyz'][2] / 1000, 'h' if lm['kind'] == 'shelter' else 's', ms=11, color='#c9a227', mec='k')
ax2.set_xlim(x0, x1); ax2.set_ylim(z1, z0); ax2.set_title('close-up: the coast tutorial (all within ~1.1 km of the spring)', fontsize=9.5)
txt = ('Five tutorial chapters (white), metres from the spring: ' + ', '.join(f"{c['n']} {c['dist_from_spring_m']}" for c in T['chapters']) + '.\n'
       'Red rings: marked deep water (thick = the boardwalk pool). Sand lines: the two causeways.\n'
       'Orange diamond: the ford on the river. Gold hexagon: the glyptodont shell shelter;\ngold square: the glyptodont grazing ground. Brown dots: tortoise burrows (' + str(len(B)) + ').\nSmall circles: sinkholes (blue = pond). Green triangles: pine islands in the prairie.')
fig.text(0.6, 0.08, txt, fontsize=9.2, va='bottom')
fig.savefig(f'{OUT}/v3_test_patch_preview.png'); print('ok')
