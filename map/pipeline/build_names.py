"""Place names on the map (PM brief Nov 30: GNIS names as PLACEHOLDERS only; they won't be in the final build).
Sources, all real modern names:
- USGS GNIS Domestic Names for Georgia, if present: map/source/DomesticNames_GA.txt (pipe-delimited, from
  DomesticNames_GA_Text.zip). Ridges, gaps, valleys, summits, springs, caves, falls, cliffs, flats, swamps, towns.
- Always: named streams (NHD flowlines), named waterbodies and springs (NHD), and the modern towns used for orientation.
Output: map/names/chattooga_names.json (+ a preview). Usage: python build_names.py <map_dir>"""
import sys, os, json, glob, warnings
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import WORK, SRC
import numpy as np
import pyogrio
import mapxform as M
warnings.filterwarnings('ignore')

MAP = sys.argv[1]; OUT = f'{MAP}/names'; os.makedirs(OUT, exist_ok=True)
S = M.SPACING
H = np.load(f'{WORK}/carved.npy'); GH, GW = H.shape
inside = np.load(f'{WORK}/inside.npy')
names = []
def add(name, kind, lon, lat, source, extra=None):
    r, c = M.lonlat_to_game_px(np.array([lon]), np.array([lat])); r, c = float(r[0]), float(c[0])
    if not (0 <= r < GH and 0 <= c < GW): return
    ri, ci = int(r), int(c)
    names.append({'name': name, 'kind': kind, 'pos_xyz': [round(c * S, 1), round(float(H[ri, ci]), 2), round(r * S, 1)],
                  'inside_playable': bool(inside[ri, ci]), 'lonlat': [round(lon, 5), round(lat, 5)], 'source': source, **(extra or {})})

# ---------- GNIS (optional, needs the file) ----------
KEEP = {'Ridge', 'Gap', 'Valley', 'Summit', 'Spring', 'Cave', 'Falls', 'Cliff', 'Flat', 'Swamp', 'Bench', 'Slope', 'Arch',
        'Basin', 'Bend', 'Range', 'Plain', 'Island', 'Stream', 'Populated Place', 'Pillar', 'Crater', 'Area'}   # no lakes/reservoirs: modern ponds were removed from the terrain
gfiles = glob.glob(f'{SRC}/DomesticNames_GA*.txt') + glob.glob(f'{SRC}/*/DomesticNames_GA*.txt')
n_gnis = 0
if gfiles:
    import pandas as pd
    df = pd.read_csv(gfiles[0], sep='|', dtype=str, encoding='utf-8', on_bad_lines='skip')
    cols = {c.lower(): c for c in df.columns}
    fn, fc = cols.get('feature_name'), cols.get('feature_class')
    la, lo = cols.get('prim_lat_dec') or cols.get('prim_lat_dec'.upper()), cols.get('prim_long_dec')
    for _, r in df.iterrows():
        if r[fc] not in KEEP: continue
        try: lat, lon = float(r[la]), float(r[lo])
        except (TypeError, ValueError): continue
        if not (34.30 < lat < 34.70 and -85.70 < lon < -85.10): continue
        before = len(names); add(r[fn], r[fc], lon, lat, 'USGS GNIS')
        n_gnis += len(names) - before

# ---------- NHD names (always available) ----------
seen = set()
for gp in sorted(glob.glob(f'{SRC}/NHD_H_*_GPKG.gpkg')):
    fl = pyogrio.read_dataframe(gp, layer='NHDFlowline', columns=['gnis_name'])
    fl = fl[fl.gnis_name.notna()].to_crs(4326)
    for nm, grp in fl.groupby('gnis_name'):
        if ('stream', nm) in seen: continue
        g = grp.geometry.union_all() if hasattr(grp.geometry, 'union_all') else grp.geometry.unary_union
        p = g.interpolate(0.5, normalized=True) if hasattr(g, 'interpolate') else g.representative_point()
        before = len(names); add(nm, 'Stream', p.x, p.y, 'USGS NHD')
        if len(names) > before: seen.add(('stream', nm))
    for layer, kind in [('NHDPoint', 'Spring')]:          # NHD waterbodies here are modern ponds/reservoirs: skipped
        try: wb = pyogrio.read_dataframe(gp, layer=layer, columns=['gnis_name'])
        except Exception: continue
        wb = wb[wb.gnis_name.notna()].to_crs(4326)
        for nm, grp in wb.groupby('gnis_name'):
            if (kind, nm) in seen: continue
            p = grp.geometry.iloc[0].representative_point()
            before = len(names); add(nm, kind, p.x, p.y, 'USGS NHD')
            if len(names) > before: seen.add((kind, nm))
TOWNS = {'Summerville': (34.4807, -85.3477), 'Trion': (34.5434, -85.3105), 'Lyerly': (34.4037, -85.4044), 'Menlo': (34.4834, -85.4794),
         'Chelsea': (34.5180, -85.4260), 'Teloga': (34.5600, -85.4330), 'Pennville': (34.5090, -85.3300)}
if not any(n['kind'] == 'Populated Place' for n in names):
    for t, (lat, lon) in TOWNS.items(): add(t, 'Populated Place', lon, lat, 'approximate (modern town, orientation only)')

# the two border features' GNIS points fall off the map: anchor them on it
gbrow = np.load(f'{WORK}/gbrow.npy'); gcrest = np.load(f'{WORK}/gcrest.npy')
def anchor(nm, kind, r, c):
    if any(n['name'] == nm and n['inside_playable'] for n in names): return
    names.append({'name': nm, 'kind': kind, 'pos_xyz': [round(c * S, 1), round(float(H[r, c]), 2), round(r * S, 1)],
                  'inside_playable': bool(inside[r, c]), 'source': 'anchor (feature spans the map; GNIS point lies off it)'})
for zf in (0.3, 0.7):
    r = int(GH * zf)
    anchor('Lookout Mountain', 'Ridge', r, int(gbrow[r] - 300 / S))
    anchor('Taylor Ridge', 'Ridge', r, int(gcrest[r]))
    names[-1]['name'] = 'Taylor Ridge'
json.dump({'coord_note': 'Godot X east, Z south, meters, NW corner origin',
           'placeholder_note': 'PLACEHOLDERS ONLY (PM, Nov 30): real modern names for orientation while building and testing. They will not be in the final build; lore will name places for ~12,500 years ago.',
           'gnis_loaded': bool(gfiles), 'counts': {k: sum(1 for n in names if n['kind'] == k) for k in sorted({n['kind'] for n in names})},
           'names': names}, open(f'{OUT}/chattooga_names.json', 'w'), indent=1)
print('names', len(names), '| GNIS file', bool(gfiles), n_gnis, '|', {k: sum(1 for n in names if n['kind'] == k) for k in sorted({n['kind'] for n in names})})
