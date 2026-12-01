# Lookout: texture rules and bluff placements (Map v2). DONE since 1a296bd; still current.
Asked several times, so it's written down here once.

## Texture rules (ground control map, `ground/chattooga_ground_control.png`; rules in `pipeline/build_ground.py`)
| Where | Slot |
|---|---|
| The bluff faces themselves (escarpment, slope > 45°) | 2 lichen_sandstone |
| A ~12 m band on the plateau along the cliff top | 2 lichen_sandstone |
| A few rock outcrops on the plateau (noise, plus steep spots) | 2 lichen_sandstone |
| Steep broken ground below and between the faces (> 40°, not a face) | 3 boulder_field |
| The rest of the escarpment slope | 6 beech_litter (leaves up the slope), with patches of 3 and 5 |
| Plateau top | 7 grass (savanna) / 0 needle duff under the pine clumps / 1 sandy patches / 4 seep moss by water |

Lichen covers **2.2%** of the map: true rock only.

## Bluff placements (for art's sandstone bluff-wall kit)
- **File:** `terrain/chattooga_bluff_faces.json`: ~70 runs, ~7.2 km of face, 6–70 m tall (median ~32 m).
- **Each point:** `top_xyz` (the lip), `bottom_y` (the foot), `height_m` and `outward_dir_xz`.
- **Placing the walls:** each wall faces `outward_dir_xz` and runs from `bottom_y` up to the lip. Put corner and end pieces
  where a run ends or turns; cliff-top edge pieces go along the lip.
- **Gaps:** the ways up and the hidden scramble are gaps in the runs; leave them open.
