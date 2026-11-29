#!/usr/bin/env bash
# Rebuild every map layer from map/source. Run from anywhere: bash map/pipeline/run_all.sh
set -euo pipefail
P="$(cd "$(dirname "$0")" && pwd)"; M="$(dirname "$P")"
export WORK="${WORK:-$M/work}" SRC="${SRC:-$M/source}"
mkdir -p "$WORK" "$M/terrain" "$M/water" "$M/geology" "$M/vegetation" "$M/fauna"
python3 "$P/build_heightmap.py" "$SRC/chattooga_dem_clip.tif" "$WORK/base" "$M"
cp "$WORK/base/chattooga_height_lite_1025.png" "$WORK/base/meta.json" "$M/terrain/"
python3 "$P/build_water.py" "$WORK/water_tmp"
mv "$WORK/water_tmp/chattooga_height_carved_meters.exr" "$WORK/water_tmp/chattooga_height_carved_16bit.png" "$M/terrain/"
mv "$WORK/water_tmp/"* "$M/water/"
python3 "$P/build_escarpment.py" "$M"
python3 "$P/build_resources.py" "$M/geology" "$M/water/chattooga_streams.json"
python3 "$P/render_resources.py" "$M/geology"
python3 "$P/build_vegetation.py" "$M/vegetation"
python3 "$P/build_fauna.py" "$M/fauna"
python3 "$P/render_fauna.py" "$M/fauna"
python3 "$P/render_terrain.py" "$M"
echo "done"
