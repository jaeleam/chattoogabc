#!/usr/bin/env bash
# Copies the map-data layers (repo folder map/) into this project's data/ folder,
# where Godot can read them. Run from the repo root or from godot/:
#   git lfs pull            # once, so the EXRs and PNGs are real files, not LFS pointers
#   bash godot/tools/sync_map_data.sh
# Then rebuild the terrain:
#   godot --headless --path godot --script res://tools/build_map.gd -- --height=res://data/terrain/chattooga_height_carved_meters.exr
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"   # godot/
src="$here/../map"
dst="$here/data"
[ -d "$src" ] || { echo "No map/ folder next to godot/ (check out the godot or map-data branch)"; exit 1; }
if head -c 40 "$src/terrain/chattooga_height_carved_meters.exr" | grep -q "git-lfs"; then
  echo "map/ files are still LFS pointers: run 'git lfs pull' first"; exit 1
fi
mkdir -p "$dst"
for layer in terrain water geology vegetation fauna backdrop people; do  # all map-data layers
  [ -d "$src/$layer" ] && cp -r "$src/$layer" "$dst/"
done
cp "$src/README.md" "$dst/MAP_DATA_README.md"
echo "Copied map layers into $dst"
