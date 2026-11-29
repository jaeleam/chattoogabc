# Chattooga Valley (Seven Sages): animal library

Joe's plan (Nov 29): build a library of animal spec sheets in one consistent style first, and send them to Tripo for 3D later. Each image is also kept in OpenArt, Personal Project, folder **Ice Age**.

## The house style (every sheet)
- A turnaround sheet, 16:9, made with GPT Image 2.6 Sunburst.
- **Three full-body views in one row, always in this order:** LEFT SIDE profile (facing the left edge), FRONT head-on, BACK from straight behind. Same scale and height in every view, not overlapping.
- **Plain flat light grey background** with a faint ground line. No scenery, text or labels.
- **Realistic natural-history illustration**, anatomically accurate, to match the valley vibe guide (`art/vibe/chattooga_valley_from_lookout.png`).
- **Neutral pose for rigging:** legs straight and vertical, head level, tail relaxed.
- **Flat, even lighting** with no cast shadows, so Tripo doesn't bake shadows in.
- **Late-autumn/winter coats**, to match the vibe guide's season.
- **Consistency:** make each new animal by image-to-image from the doe sheet, the style master.
- **For Tripo later:** the side view is Tripo's "left"; mirror it for "right". Four-legged animals rig in Tripo Studio with the "Other" type.

## Approved sheets
| Animal | File | Notes |
|---|---|---|
| White-tailed deer, doe | `art/animals/whitetail_doe_sheet.png` | Style master. No antlers. |
| White-tailed deer, buck | `art/animals/whitetail_buck_sheet.png` | Lean and athletic, slightly heavier neck and shoulders, symmetrical 8-point rack. Joe rejected a heavier "fat" version. |
| Elk, cow | `art/animals/elk_cow_sheet.png` | Tall and long-legged, dark brown neck and head, pale cream rump patch, no antlers. |
| Elk, bull | `art/animals/elk_bull_sheet.png` | Lean but powerful, shaggy dark rut mane, 6×6 rack sweeping back. |
| Mastodon, bull | `art/animals/mastodon_bull_sheet.png` | True mastodon (not mammoth): long, low body, flat back, short thick legs, long upturned tusks, shaggy reddish-brown coat. |
| Mastodon, cow | `art/animals/mastodon_cow_sheet.png` | About four-fifths of the bull's height, lighter build, slimmer head, short thin tusks. |
| Dire wolf | `art/animals/dire_wolf_sheet.png` | Lean, long-bodied big wolf, a little lower-legged with thicker bones, wider skull and fuller snout, broader shoulders. Not stocky. Took four tries: the image model swings between pudgy and stilt-legged, so make small targeted edits to the closest version. |

## Vibe guide
`art/vibe/chattooga_valley_from_lookout.png`: the view from the Lookout Mountain bluff east across the wide valley to the lower Taylor's Ridge line.
- **Realism rules:** the plateau side is much higher, the east ridges are rounded with no cliffs, the valley is several miles wide, and animals are at true scale. Mastodons, not mammoths.
