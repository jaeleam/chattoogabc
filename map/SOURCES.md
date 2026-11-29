# Sources

| Layer | Source | License | File in `source/` |
|---|---|---|---|
| Elevation | USGS 3D Elevation Program, 1/3 arc-second (~10 m) DEM, tile n35w086 (2026-06-09), clipped to -85.62, -85.15, 34.36, 34.62 (NAD83) | Public domain (USGS) | `chattooga_dem_clip.tif` |
| Rivers, creeks, marshes | USGS National Hydrography Dataset, high resolution, subbasins 03150105 (Upper Coosa, holds the Chattooga River) and 03150103 (Oostanaula) | Public domain (USGS) | `NHD_H_03150105_HU8_GPKG.gpkg`, `NHD_H_03150103_HU8_GPKG.gpkg` |
| Geology | Macrostrat geologic map tiles, zoom 12 (`pipeline/fetch_macrostrat.py`) | CC-BY 4.0 — credit Macrostrat | `macrostrat_raw.geojson` |
| Vegetation | Rules from published pollen and plant-fossil records (below) | — | — |

## Processing notes
- Elevation reprojected to UTM zone 16N (EPSG:26916) at 10 m before rotating and condensing.
- The NHD release's own stream-order field is empty, so stream order is computed from the NHDFlow network (Strahler) and shifted down 2 because the high-resolution network inflates it. Kept: order ≥ 3 after the shift, or named and order ≥ 2 and perennial. Farm ponds (FType 390), reservoirs (436) and canals/ditches were dropped; marshes (466) kept.
- Extra swamp ground: low (< 1.2 m above the nearest bigger stream), flat (< 2.5°) land within 260 m of it, in patches of at least ~0.6 ha.
- The National Wetlands Inventory was skipped; it maps modern wetlands after drainage and farm ponds.

## Vegetation basis (~15,000 years ago)
- Watts, W. A. (1970). The full-glacial vegetation of northwestern Georgia. *Ecology* 51. Bob Black Pond and a second pond in Bartow County, sinkholes in Knox Dolomite: pine-dominated pollen with jack pine and spruce needles, small amounts of oak and hophornbeam, herbs; northern-type aquatic flora.
- Watts, W. A. (1973). The vegetation record of a mid-Wisconsin interstadial in northwest Georgia. *Quaternary Research* 3. Green Pond, Bartow County.
- Regional syntheses (e.g. Delcourt & Delcourt 1984; the ORNL QEN North America atlas) describe the southern Appalachian foothills as a mosaic of open pine forest with some spruce and prairie grassland. In Georgia, conifer forest began giving way to deciduous forest late in the glacial period, which supports a few oak groves in the warmest sheltered spots.

## Fauna basis
- Ladds Quarry, Bartow County, GA: late Pleistocene cave-fill fauna with caribou, a large extinct chipmunk, jaguar (also from Kingston Saltpeter Cave nearby), alligator and giant tortoise. The cold- and warm-climate animals probably lived there at different times; the warm ones are left out for ~15,000 years ago. (georgiasfossils.com, section 20P; Ray 1965)
- Caribou in NW Georgia caves (Yarbrough Cave) and the southernmost record at Bell Cave, Colbert County, Alabama (Canadian Journal of Zoology, 1989).
- Vero tapir from Walker County, GA, next to this map; a cold-tolerant species.
- Southern Appalachian cave faunas in Tennessee (Guy Wilson, Baker Bluff, Wolf River caves): dire wolf denning and gnawing deer bones, short-faced bear, jaguar, flat-headed peccary heavily using caves, mastodon.
- Mastodons browsed conifers including spruce and jack pine and turn up in spring deposits in open spruce–pine parkland (e.g. Boney Spring, Missouri); feeding at springs fits that.
- Group sizes and activity times lean on living relatives and are gameplay estimates, not fossil evidence.

## Escarpment (gamified from real terrain)
- Ways up: least-cost climbs (cost rises steeply with slope) from the valley floor to the plateau rim; the 4 cheapest, at least 900 m apart, are kept and graded to ≤ 28°.
- Bluff: wherever the ground falls hard beyond the plateau rim, terrain more than 1.5 m below the local brow is lowered by 16 m, easing back to the real slope over the next ~70 m of drop. That puts a continuous cliff on the real brow line. Corridors are left out, with a 20 m eased edge.
- Check: with a 45° walkable limit, the plateau connects to the valley only through the corridors.

## Springs, licks, trails
- Springs: USGS NHD SpringSeep points, plus inferred karst springs at stream heads on limestone/dolomite (spaced ≥ 700 m).
- Mineral licks and trails are gamified: licks on clay ground near springs; trails are least-cost paths (slope, dense forest, marsh and water add cost) linking each spring, lick and grazing ground to its two cheapest neighbours plus a spanning tree.
