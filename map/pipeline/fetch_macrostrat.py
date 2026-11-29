"""Download Macrostrat geologic map tiles (zoom 12) over the map area -> source/macrostrat_raw.geojson.
Needs network access to tiles.macrostrat.org."""
import os, sys, json, subprocess, tempfile
import mercantile, mapbox_vector_tile
from shapely.geometry import shape, mapping
from shapely import transform
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import SRC
feats = []; tmp = tempfile.mkdtemp()
for t in mercantile.tiles(-85.65, 34.33, -85.12, 34.65, 12):
    fn = f'{tmp}/{t.z}_{t.x}_{t.y}.mvt'
    subprocess.run(['curl', '-s', '-m', '30', '-o', fn, f'https://tiles.macrostrat.org/carto/{t.z}/{t.x}/{t.y}.mvt'], check=True)
    b = mercantile.bounds(t)
    for lname, layer in mapbox_vector_tile.decode(open(fn, 'rb').read()).items():
        ext = layer.get('extent', 4096)
        for f in layer['features']:
            g = transform(shape(f['geometry']), lambda xy: [[b.west + x / ext * (b.east - b.west), b.south + y / ext * (b.north - b.south)] for x, y in xy])
            feats.append({'type': 'Feature', 'properties': {**f['properties'], '_layer': lname}, 'geometry': mapping(g)})
json.dump({'type': 'FeatureCollection', 'features': feats}, open(f'{SRC}/macrostrat_raw.geojson', 'w'))
print(len(feats), 'features')
