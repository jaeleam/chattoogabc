"""Lost sage caches (Joe, Nov 30): hidden stashes left by earlier sages. Their tech holds copper the player can recycle
(tier 3) before reaching the deep copper caves, plus lore and the odd rare item. Placed at hidden, earn-it spots.
Runs after build_poi. Output: map/geology/chattooga_sage_caches.json
Usage: python build_caches.py <map_dir>"""
import sys, os, json
import numpy as np

MAP = sys.argv[1]
poi = json.load(open(f'{MAP}/poi/chattooga_poi.json')); ground = json.load(open(f'{MAP}/ground/chattooga_ground.json'))
esc = json.load(open(f'{MAP}/terrain/chattooga_escarpment.json')); metals = json.load(open(f'{MAP}/geology/chattooga_metals.json'))
start = json.load(open(f'{MAP}/start/chattooga_start.json'))['spawn']['pos_xyz'] if os.path.exists(f'{MAP}/start/chattooga_start.json') else [3440, 63, 3000]
L = {l['name']: l['pos_xyz'] for l in poi['landmarks']}
def d(p): return round(float(np.hypot(p[0] - start[0], p[2] - start[2])))
scr = [r for r in esc['routes'] if 'scramble' in r['kind']]
shel = sorted(ground['rock_shelters'], key=lambda q: -d(q['pos_xyz']))
caches = []
RUIN = ('small sage ruin: a tumbled dry-stone wall closing off part of the overhang, a collapsed pole-and-bark roof, '
        'a soot-black ceiling, carved marks on the rock, and the cache in a stone-lined pit or niche')
def add(name, p, hide, contents, gate, setting=RUIN):
    caches.append({'name': name, 'pos_xyz': p, 'dist_from_start_m': d(p), 'hidden': hide, 'setting': setting, 'contents': contents, 'gate': gate})
add('Cache behind the falls', L.get('Pour-off Falls'), 'in the dry overhang behind the pour-off', ['copper awl', 'copper beads (recycle)', 'a sage\'s carved bone tablet (lore)'], 'find the falls; climb behind the water')
add('Rock City cache', L.get('Rock City'), 'deep in the lanes of the maze, under a leaning slab', ['copper blade fragment (recycle)', 'pigment kit (ochre, charcoal)'], 'reach the plateau; navigate the maze')
if scr: add('Scramble-top cache', scr[0]['top_xyz'], 'cairn at the top of the hidden scramble', ['copper fish hooks (recycle)', 'a map scratched on bark (marks a copper cave)'], 'find the hidden 5th way up')
add('Shelter cache', shel[0]['pos_xyz'], 'buried under the hearth of the farthest rock shelter', ['copper sheet scrap (recycle)', 'a cracked clay pot (pottery hint)'], 'dig at the hearth (digging stick)')
add('Sink ledge cache', L.get('The Sink'), 'on a ledge just above the water of the sinkhole pond', ['copper bracelet (recycle)', 'river-pearl string'], 'climb down the sinkhole rim')
add('Crater-rim cache', metals['soft_iron']['crater']['center_xyz'], 'stone-lined pit on the crater rim, left by a sage who studied the sky-iron', ['notes on cold-hammering iron (tier-4 recipe hint)', 'copper pin (recycle)'], 'reach the crater')
# more small ruins under the valley's limestone ledges, spread out (Joe: small ruins in the overhangs)
ledges = [p_ for p_ in poi['pois'] if p_['type'] == 'rock_ledge_shelter']
loot = [['copper needle (recycle)', 'bone flute'], ['copper scraper (recycle)', 'dried medicine bundle'], ['copper gorget fragment (recycle)', 'sage star chart scratched on slate']]
for i, items in enumerate(loot):
    far = [p_ for p_ in ledges if all(np.hypot(p_['pos_xyz'][0] - c['pos_xyz'][0], p_['pos_xyz'][2] - c['pos_xyz'][2]) > 1500 for c in caches)]
    if not far: break
    pk = far[len(far) // 2]
    add(f'Ledge ruin {i + 1}', pk['pos_xyz'], 'under a low limestone overhang', items, 'find it (no marker)')
json.dump({'coord_note': 'Godot X east, Z south, meters, NW corner origin',
           'what': 'Lost caches of earlier sages. Their tech holds copper to recycle (tier 3) before the deep copper caves; plus lore and recipe hints.',
           'caches': caches}, open(f'{MAP}/geology/chattooga_sage_caches.json', 'w'), indent=1)
print('caches', [(c['name'], c['dist_from_start_m']) for c in caches])
