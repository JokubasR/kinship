# Offline geography

[The map layers](../lineage/basemap.json) use [Natural Earth vector data v5.1.2](https://github.com/nvkelso/natural-earth-vector/tree/v5.1.2/geojson). Natural Earth places its map data in the [public domain](https://www.naturalearthdata.com/about/terms-of-use/). The file contains only reference geography and five city labels. Keep all research locations in the private case.

| Layer | Source and preparation |
| --- | --- |
| `world.land` | [Countries, 1:110 million](https://www.naturalearthdata.com/downloads/110m-cultural-vectors/110m-admin-0-countries/). Exterior rings rounded to three decimal places. |
| `lithuania.land` and `outline` | [Countries, 1:10 million](https://www.naturalearthdata.com/downloads/10m-cultural-vectors/10m-admin-0-countries/). The outline repeats Lithuania’s rings for highlighting. |
| `lithuania.rivers` and `lakes` | [Rivers and lake centerlines](https://www.naturalearthdata.com/downloads/10m-physical-vectors/10m-rivers-lake-centerlines/) and [lakes and reservoirs](https://www.naturalearthdata.com/downloads/10m-physical-vectors/10m-lakes/) at 1:10 million. |
| `lithuania.cities` | Lithuanian points from [Populated Places, simple edition](https://www.naturalearthdata.com/downloads/10m-cultural-vectors/10m-populated-places/), with the spelling of Panevėžys corrected. |

Each path uses `[longitude, latitude]` in degrees. City points add a third field for the label. Regional geometry is clipped to 14–34° E and 51–59° N and rounded to four decimal places. The conversion omits polygon holes, consecutive duplicate vertices and collapsed rings.

These generalized modern borders provide orientation only. Check the jurisdiction and spelling in sources from the event’s time before identifying a historical place.
