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
