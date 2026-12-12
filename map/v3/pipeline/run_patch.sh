#!/bin/bash
# Map v3 test patch (coast -> Great Swamp -> Beech Heart). The game runs it since Dec 12. Needs Map v2's work files (run map/pipeline/run_all.sh first).
set -e
P="$(cd "$(dirname "$0")" && pwd)"; M="$(cd "$P/../.." && pwd)"
python3 "$P/build_patch_terrain.py" "$M"
python3 "$P/build_patch_water.py" "$M"
python3 "$P/build_patch_places.py" "$M"
python3 "$P/build_patch_ground.py" "$M"
python3 "$P/render_patch.py" "$M"
python3 "$P/build_patch_settlements.py" "$M"   # v1.1: beach act settlements
