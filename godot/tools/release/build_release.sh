#!/bin/bash
# Seven Sages releases: one big BASE build, then small PATCH packs with only what changed (Joe, Dec 1).
#
#   tools/release/build_release.sh base 001     # full Windows export: SevenSages.exe + SevenSages.pck, zipped
#   tools/release/build_release.sh patch 002    # only the files changed since the base and earlier patches
#
# Joe installs a base once (unzip anywhere), then unzips each patch into the same folder; patches land in
# patches/ and the game loads them at startup in number order (scripts/patch_loader.gd).
# Bases are rebuilt at big moments (the coast art, the Map v3 switch); a new base starts the patch list over.
# The packs Godot compares against are kept in $OUT/packs; the git commit of each is in $OUT/manifest.txt.
set -e
GD=${GD:-/home/claude/dl/godot/Godot_v4.7.2-stable_linux.x86_64}
PROJ=$(cd "$(dirname "$0")/../.." && pwd)
OUT=${OUT:-/home/claude/release}
KIND=$1; N=$2
[ -z "$KIND" ] || [ -z "$N" ] && { echo "usage: $0 base|patch NNN"; exit 1; }
mkdir -p "$OUT/packs"
cd "$PROJ"
if [ "$KIND" = base ]; then
  sed -i "s/^const BUILD := \".*\"/const BUILD := \"base $N\"/" scripts/patch_loader.gd
  rm -rf "$OUT/base_$N"; mkdir -p "$OUT/base_$N/SevenSages"
  "$GD" --headless --path . --export-release "Windows" "$OUT/base_$N/SevenSages/SevenSages.exe"
  cp "$OUT/base_$N/SevenSages/SevenSages.pck" "$OUT/packs/base_$N.pck"
  ( cd "$OUT/base_$N" && rm -f "../SevenSages_base_$N.zip" && zip -qr -9 "../SevenSages_base_$N.zip" SevenSages )
  echo "base_$N $(date -I) $(git -C /home/claude/chattoogabc rev-parse --short HEAD 2>/dev/null || echo -)" >> "$OUT/manifest.txt"
  echo "$N" > "$OUT/current_base"
  ls -la "$OUT/SevenSages_base_$N.zip"
else
  B=$(cat "$OUT/current_base")
  PREV="$OUT/packs/base_$B.pck"
  for p in $(ls "$OUT/packs" | grep "^b${B}_patch_" | sort -V); do PREV="$PREV,$OUT/packs/$p"; done
  rm -rf "$OUT/patch_$N"; mkdir -p "$OUT/patch_$N/patches"
  "$GD" --headless --path . --export-patch "Windows" "$OUT/patch_$N/patches/patch_$N.pck" --patches "$PREV"
  cp "$OUT/patch_$N/patches/patch_$N.pck" "$OUT/packs/b${B}_patch_$N.pck"
  ( cd "$OUT/patch_$N" && rm -f "../SevenSages_patch_$N.zip" && zip -qr -9 "../SevenSages_patch_$N.zip" patches )
  echo "patch_$N on base_$B $(date -I) $(git -C /home/claude/chattoogabc rev-parse --short HEAD 2>/dev/null || echo -)" >> "$OUT/manifest.txt"
  ls -la "$OUT/SevenSages_patch_$N.zip"
fi
