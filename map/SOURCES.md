# Sources

| Layer | Source | License | File in `source/` |
|---|---|---|---|
| Elevation | USGS 3D Elevation Program, 1/3 arc-second (~10 m) DEM, tile n35w086 (2026-06-09), clipped to -85.62, -85.15, 34.36, 34.62 (NAD83) | Public domain (USGS) | `chattooga_dem_clip.tif` |
| Rivers, creeks, marshes | USGS National Hydrography Dataset, high resolution, subbasins 03150105 (Upper Coosa, holds the Chattooga River) and 03150103 (Oostanaula) | Public domain (USGS) | `NHD_H_03150105_HU8_GPKG.gpkg`, `NHD_H_03150103_HU8_GPKG.gpkg` |
| Backdrop elevation | USGS 3D Elevation Program, 1 arc-second (~30 m) DEM tiles n35w086 and n35w085 | Public domain (USGS) | `USGS_1_n35w086.tif`, `USGS_1_n35w085.tif` |
| Geology | Macrostrat geologic map tiles, zoom 12 (`pipeline/fetch_macrostrat.py`) | CC-BY 4.0 — credit Macrostrat | `macrostrat_raw.geojson` |
| Vegetation | Rules from published pollen and plant-fossil records (below) | — | — |

## Processing notes
- Elevation reprojected to UTM zone 16N (EPSG:26916) at 10 m before rotating and condensing.
- The NHD release's own stream-order field is empty, so stream order is computed from the NHDFlow network (Strahler) and shifted down 2 because the high-resolution network inflates it. Kept: order ≥ 3 after the shift, or named and order ≥ 2 and perennial. Farm ponds (FType 390), reservoirs (436) and canals/ditches were dropped; marshes (466) kept.
- Extra swamp ground: low (< 1.2 m above the nearest bigger stream), flat (< 2.5°) land within 260 m of it, in patches of at least ~0.6 ha.
- The National Wetlands Inventory was skipped; it maps modern wetlands after drainage and farm ponds.

## Vegetation basis (~12,500 years ago; revised Nov 29 with the research chat)
- Delcourt, Delcourt & Spiker (1983). A 12,000-year record of forest history from Cahaba Pond, St. Clair County, Alabama. *Ecology* 64:874–887. Ridge and Valley, ~105 miles SW. Fagus–Ostrya zone 12,000–10,200 radiocarbon BP (~13,900–11,900 calendar years, approximate): mesic broadleaf deciduous forest dominated by beech; Atlantic white cedar inland. White pine and hemlock reached central Alabama ~10,000 BP. Abstract: https://www.osti.gov/biblio/5777243
- Watts, W. A. (1975). Vegetation record for the last 20,000 years from a small marsh on Lookout Mountain, NW Georgia. *GSA Bulletin* 86:287. Pigeon Marsh: oak-rich even in the full glacial, later beech. Exact 12,500 levels poorly dated; Ballard (2015, Univ. of Tennessee) found high ridgetop fire activity 16,500–14,500 cal BP below a major hiatus.
- Zone geometry was built on the full-glacial rules below and kept; only zone names and plant lists changed. The openings share (13%) is a game guess that grazing and fire kept some ground open.
- Older full-glacial records, now used only for the optional flashback biome:
- Watts, W. A. (1970). The full-glacial vegetation of northwestern Georgia. *Ecology* 51. Bob Black Pond and a second pond in Bartow County, sinkholes in Knox Dolomite: pine-dominated pollen with jack pine and spruce needles, small amounts of oak and hophornbeam, herbs; northern-type aquatic flora.
- Watts, W. A. (1973). The vegetation record of a mid-Wisconsin interstadial in northwest Georgia. *Quaternary Research* 3. Green Pond, Bartow County.
- Regional syntheses (e.g. Delcourt & Delcourt 1984; the ORNL QEN North America atlas) describe the southern Appalachian foothills as a mosaic of open pine forest with some spruce and prairie grassland. In Georgia, conifer forest began giving way to deciduous forest late in the glacial period, which supports a few oak groves in the warmest sheltered spots.

## Fauna basis
- Ladds Quarry, Bartow County, GA: late Pleistocene cave-fill fauna with caribou, a large extinct chipmunk, jaguar (also from Kingston Saltpeter Cave nearby), alligator and giant tortoise. The cold- and warm-climate animals probably lived there at different times; the warm ones are left out of the map. (georgiasfossils.com, section 20P; Ray 1965)
- Caribou in NW Georgia caves (Yarbrough Cave) and the southernmost record at Bell Cave, Colbert County, Alabama (Canadian Journal of Zoology, 1989).
- Vero tapir from Walker County, GA, next to this map; a cold-tolerant species.
- Southern Appalachian cave faunas in Tennessee (Guy Wilson, Baker Bluff, Wolf River caves): dire wolf denning and gnawing deer bones, short-faced bear, jaguar, flat-headed peccary heavily using caves, mastodon.
- Mastodons turn up in spring deposits (e.g. Boney Spring, Missouri); feeding at springs fits that.
- Southeastern megafauna died out around 12,600 years ago, right at the snapshot. Keeping them common is a deliberate game choice (Joe, Nov 29).
- Group sizes and activity times lean on living relatives and are gameplay estimates, not fossil evidence.

## v2 proportions (Nov 29)
- Rotate 32° and crop the rotated 10 m grid to rows 1690–3400, cols 1150–3580 (just west of the plateau canyons to ~1.5 km past Taylor's crest).
- Heights: (real − 180.5 m) ÷ 1.15 on the Lookout side, ÷ 1.25 elsewhere, blended over ~1.5 km at the escarpment foot.
- X warp: per-cell weight 1 + 2.4·r, where r = ruggedness (real slope smoothed 1 km north–south and 50 m west–east; 0 at ≤ 4°, 1 at ≥ 14°).
  Each row is resampled so cumulative weight maps to game X; one global scale sets the median Lookout-brow→Taylor's-crest distance to 6.9 km.
  The warp is smoothed over 400 m north–south so ridges stay straight. Z is a uniform ÷ 2.9.
- Crests: a grey opening ("top cut") along X and Z shaves every crest narrower than 20 m to a 20 m walkable top (ridge highways);
  a third of the larger crest segments (random, seeded) are cut to ~70 m tops (sanctuaries). Side slopes are untouched by this method.
- Taylor's Ridge east of the crest and the plateau west of the canyons are kept for views but are outside the playable polygon.
- Escarpment plugging: leaks found by a walkability search are closed with extra bluff at the leak, or with a ledge across a creek hollow at
  its steepest point; the check runs inside the playable area at 50°. Long gaps (> 1.8 km) between ways up get the least-steep climb in the gap.

## Escarpment (gamified from real terrain)
- Ways up: least-cost climbs (cost rises steeply with slope) from the valley floor to the plateau rim; the 4 cheapest, at least 900 m apart, are kept and graded to ≤ 28°.
- Bluff: wherever the ground falls hard beyond the plateau rim, terrain more than 1.5 m below the local brow is lowered by 16 m, easing back to the real slope over the next ~70 m of drop. That puts a continuous cliff on the real brow line. Corridors are left out, with a 20 m eased edge.
- Check: with a 45° walkable limit, the plateau connects to the valley only through the corridors.

## Springs, licks, trails
- Springs: USGS NHD SpringSeep points, plus inferred karst springs at stream heads on limestone/dolomite (spaced ≥ 700 m).
- Mineral licks and trails are gamified: licks on clay ground near springs; trails are least-cost paths (slope, dense forest, marsh and water add cost) linking each spring, lick and grazing ground to its two cheapest neighbours plus a spanning tree.

## People (camp placement)
- Southeastern Clovis-era finds cluster near stone sources, especially where major rivers, physiographic boundaries and stone sources meet (Miller, PIDBA analysis, American Antiquity). Here: the Chattooga River, the Lookout escarpment foot, and the Fort Payne / Armuchee chert.
- Site density is higher at shoals and tributary confluences (O'Steen, Oconee drainage). Fords and creek mouths score high.
- Band–macroband model: a few aggregation camps where bands met (Anderson). Hence 3 big camps, more small ones.
- Limestone bluff shelters above tributaries were used seasonally (Dust Cave, Alabama).
- Earliest firm evidence of people in the Southeast: Page-Ladson, Florida, ~14,550 years ago, with mastodon butchery. By the ~12,500-year snapshot (Clovis era) people are well established across the Southeast, so settled camps are well supported.
- Heat-treating chert in a fire makes it easier to flake; Fort Payne chert gets more lustrous when heated.
- Camp sizes, structures and activities are gameplay estimates.
