# Base builds and patches

Joe's idea (Dec 1), to stay under the 400 MB chat limit: ship **one big base build**, then **small patches** with only what
changed.

## For Joe: installing
1. **Base:** unzip `SevenSages_base_NNN.zip` anywhere. It makes a `SevenSages` folder with `SevenSages.exe` and
   `SevenSages.pck`. Run the exe; you don't need the Godot editor.
2. **Patches:** unzip each `SevenSages_patch_NNN.zip` **into that same `SevenSages` folder**. Each one adds
   `patches/patch_NNN.pck`. Keep all of them; the game loads them at startup in number order, newest last.
3. **A new base** (at big moments: the coast art, the Map v3 switch) replaces everything: unzip it to a fresh folder,
   or delete the old `patches` folder. Patches only work on the base they were made for.
4. **Check what you're running:** F3 shows the readout; its "Build:" line reads like `base 001 + patch_002, patch_003`.

Each build note says exactly which base and which patches you need.

## For the build chat: making them
```
tools/release/build_release.sh base 001     # full Windows export, zipped
tools/release/build_release.sh patch 002    # only files changed since the base and the earlier patches
```
- Output goes to `/home/claude/release/` (outside the project). `packs/` keeps every exported pack, because a patch is
  worked out by comparing against them (Godot's `--export-patch ... --patches base.pck,patch_a.pck,...`).
  `manifest.txt` records each pack's date and git commit, so a lost base can be re-exported from its commit.
- Patch numbers keep counting across bases (base 001, patches 002–009; base 010, ...), so a number is never reused.
- `scripts/patch_loader.gd` is the **first autoload** and must stay first and self-contained: it loads
  `patches/*.pck` before `GS` and the main scene load, so patched scripts and data take effect.
- **Big edits make big patches.** Re-importing every texture or re-baking the terrain changes everything, so do that at a base.
  Rebuild the base when patches add up past about 100 MB.

## Keeping the base under 400 MB
- `export_presets.cfg` exports only what the game loads: it excludes `data/`, `data_prev/`, `tools/`, `docs/`, the old
  `*_rigged` animals that have keyed versions, and models nothing loads yet (felled beech, buried caches, the rolled
  bedroll, the lidded basket, embers, the sapling stump, the cordage coil, the hand drill, the spear bundle, the old wooden
  spear, the small and large survivors, the old spear hand, the doe walk test). They stay in the repo for later; take a
  line out of `exclude_filter` when the game starts using one.
- Data files the game reads directly (`*.json`, `*.bin`, `*.bits`) are added by `include_filter`.
- Textures go in as the imported, compressed versions (S3TC for 3D, lossless for UI). The UI kit is already shrunk:
  item icons 512 → 128 px, palette PNGs, about 1 MB in all.
