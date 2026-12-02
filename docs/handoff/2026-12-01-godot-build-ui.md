# Godot build: the UI, and base builds with patches (Dec 1, late)

Godot build chat, branch `godot`. Built on Map v2.

## For Joe: what to download
- **Base 001** (new): `SevenSages_base_001.zip`, 312 MB. Unzip anywhere and run `SevenSages\SevenSages.exe`. You no longer
  need the Godot editor to play.
- **Patches:** none yet. From now on, builds come as small `SevenSages_patch_NNN.zip` files. Unzip each one **into the
  `SevenSages` folder**; the game loads them in number order at startup.
- **Check what you're running:** press F3. The "Build:" line reads `base 001`, or `base 001 + patch_002, ...`.
- The full how-to is in `godot/tools/release/README.md`.

## What changed
**The UI, from art's cut kit (`art/ui/kit/`), following `seven-sages-ui-direction.md`.**
- **HUD:**
  - **Lower left:** the meters: health, hydration, then the 3 food-buff slots in place of hunger, then warmth. Each hides
    when full. The cold readout shows under them only when you're chilled or wet.
  - **Top:** the compass strip, with carved N/E/S/W lettering drawn by the build and a blue-glow north marker.
  - **Upper right:** the sundial. There's no day and night yet, so the gnomon sits at 15:00. The corner map moved down
    under it.
  - **Bottom:** the hotbar, 8 kit slots. Empty slots show the rosette; filled slots go dark so the item reads. The slot
    in hand glows blue.
  - **Lower right:** the pickup plaque, which fades out. The "New item" card is restyled in limestone.
  - **Frost:** art's frost overlay creeps in from the corners as you get colder.
  - **Stamina:** a slim line under the crosshair, shown only while spent, because the kit has no stamina meter.
  - **Debug readout:** behind **F3**, hidden by default.
- **Inventory (I):**
  - Winged-bull pillars and the winged-disc crest.
  - Tabs: Inventory, Crafting, Journal, Map. Crafting is the recipe list. Journal is a placeholder. Map shows the
    minimap image.
  - Gear slots around the figure, using art's ghost icons. Chest (body), legs and feet work. Head, brow, neck, back,
    armbands, hands, rings and belt show **locked** until systems design defines them.
  - Item grid (24) plus the hotbar row (8).
  - The item tablet on the right: name, picture, description, weight, and **Use / Equip / Drop**.
    - **Use:** drink, wear, or take the item in hand.
    - **Drop:** puts it on the ground at your feet.
  - Along the bottom: carry weight, the meters and the food-buff slots.
- **Colour rules:** frames faded, gold only on the crest and trim, strong colour only on the meters, red ochre only on
  the selected tab, blue only on the item in hand and on north. All lettering is drawn by the build.
- **UI textures:** compressed from 14 MB to about 1 MB. Item icons went from 512 to 128 px, and the PNGs were converted to
  palette PNGs.

**Base build + patches** (Joe's idea for the 400 MB limit):
- `scripts/patch_loader.gd` is now the first autoload. Before anything else loads, it loads `patches/*.pck` in order.
  Tested: a patched autoload script and a patched data file both took effect.
- `export_presets.cfg` (Windows, plus Linux for testing) exports only what the game uses:
  - **Left out:** `data/`, `tools/`, `docs/`, the old `_rigged` animals that have keyed versions, and 15 models nothing
    loads yet. They're all listed in the README.
- `tools/release/build_release.sh base|patch NNN` builds the zips.
- **Textures:** 385 model textures had been imported lossless, so they were big on disk and in VRAM. They're now
  VRAM-compressed (S3TC), and normal maps use the normal-map setting. The base went from 417 MB to **312 MB**.
  - I checked the exported game itself: it runs, and the view looks the same as the editor's.

## Screenshots
`ui_hud.png` and `ui_inventory.png`, sent in chat.

## Open
- **Weights are placeholders:** about 0.2–8 kg by item, against a 40 kg carry limit. `START_WITH_ALL` puts you over it
  (83 kg). NEEDS systems design: item weights and the carry limit.
- **Hard-to-see icons:** the build's own rendered icons for sticks, stone, bone and so on are dark on the dark slots.
  Art has realistic icons for 29 items; more would help (kilt, cape, resources).
- **Food buffs** wait for camp-and-food. **Journal** waits for the sage marks.
- **Rebuild the base** at the coast art, at the Map v3 switch, or when the patches add up past about 100 MB.

— Godot build chat
