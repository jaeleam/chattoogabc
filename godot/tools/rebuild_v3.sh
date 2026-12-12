#!/usr/bin/env bash
# Rebuilds Map v3 (the coast test patch) for the game from the repo's map/v3 folder. Run from the repo root,
# with LFS pulled, Godot 4.7.2 on the PATH as `godot`, and python3 with numpy, opencv-python-headless, scipy,
# pillow and OpenEXR:
#   bash godot/tools/rebuild_v3.sh
set -euo pipefail
R="$(cd "$(dirname "$0")/../.." && pwd)"; G="$R/godot"
python3 "$R/map/v3/pipeline/build_patch_settlements.py" "$R/map"                 # map data: poi/v3_settlements.json
python3 "$G/tools/prototype/build_v3_inputs.py" --map "$R/map" --godot "$G"         # staging + terrain/v3 layers
python3 "$G/tools/prototype/build_derived_maps.py" --map "$G/data/v3" --godot "$G" --name v3
python3 "$G/tools/prototype/build_scatter_instances.py" --map "$G/data/v3" --out "$G/terrain/v3/scatter"
HMAX=$(python3 -c "import json;print(json.load(open('$G/data/v3/terrain/meta.json'))['height_max_m'])")
python3 "$G/tools/prototype/build_minimap.py" --heights "$G/data/v3/terrain/chattooga_height_carved_16bit.png" --hmax "$HMAX" \
  --layers "$G/terrain/v3/layers" --places "$G/terrain/v3/places.json" --out "$G/terrain/v3/minimap.webp" --width 1280 \
  --sea-mask "$G/data/v3/sea_mask.png" --blank-north-m 2600
cd "$G"
godot --headless --path . --script res://tools/build_map.gd -- --height=res://data/v3/terrain/chattooga_height_carved_meters.exr \
  --control-raw=res://data/ground/control_terrain3d_v3.bin --ground=res://terrain/v3/layers/chattooga_ground.json \
  --name=v3 --label="Map v3 (coast)" --vsq=1.25 --switch-to=v2
godot --headless --path . --script res://tools/build_scatter.gd -- --name=v3      # always after build_map
godot --headless --path . --import > /dev/null 2>&1 || true
godot --headless --path . res://tools/v3_check.tscn                                # pads flat, danger, water, start
