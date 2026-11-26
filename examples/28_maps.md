---
title: "A Field Notebook on a Map"
subtitle: "Local geographic overlays and Google Maps"
lang: en
abstract: >
  Explore an original survey layout over OpenStreetMap, retain an offline
  static overview, and configure an online Google map when needed.
---

# Put observations in context

These positions form an **invented teaching survey**, not a record of people or
a real boundary. Markers and GeoJSON are embedded in the HTML, and Leaflet loads
from local files. OpenStreetMap supplies the streets and place names around the
survey in central São Paulo; this background needs an internet connection.

```map {#fig-survey}
engine: leaflet
basemap: osm
geojson: data/map-survey.geojson
zoom: 15
fit_bounds: true
markers:
  - position: {lat: -23.553, lon: -46.638}
    label: Station A - start
  - position: {lat: -23.546, lon: -46.629}
    label: Station B - compare observations
caption: Illustrative survey in central São Paulo over OpenStreetMap
alt: Streets of central São Paulo with two stations, a walking transect and an invented boundary
```

Pan or zoom [[#fig-survey]], then click a marker or boundary to read its label.
The scale is not a route-distance service. Keyboard users can focus a station
and press Enter to open its label.

**Coordinate checkpoint:** marker positions use named latitude and longitude;
GeoJSON arrays use longitude first. Swapping them can create a valid coordinate
in the wrong part of the world, so range checking alone is not enough.

# Retain a static representation

This separate schematic works offline. It shows the survey geometry without
streets or place names; it is not a geographic background map.

```map {#fig-static}
engine: static
geojson: data/map-survey.geojson
markers:
  - position: {lat: -23.553, lon: -46.638}
    label: Station A
  - position: {lat: -23.546, lon: -46.629}
    label: Station B
caption: Local overlay schematic for a static or printed document
```

[[#fig-static]] fits the supplied geometry rather than a particular interactive
camera. The numbers correspond to its coordinate list. Typst uses the SVG;
LaTeX uses location details unless a local PNG/JPEG/WebP `poster` is provided.

# Choose when the background should be online

The first map uses `basemap: osm` to display the surrounding region. Set
`basemap: none` for an interactive view containing only your local overlays.
The library stays local, but the OpenStreetMap background needs internet access.
Attribution is automatic. Follow the
[tile policy](https://operations.osmfoundation.org/policies/tiles/); MathMark does
not bulk download or prefetch the public tiles.

Serve the rendered page over HTTP, then open the local URL (opening the HTML as
a `file:` URL can prevent the tile service from receiving the required referrer):

```powershell
uv run mathmark examples/28_maps.md -o output/28_maps.html
uv run python -m http.server 8000 --directory output --bind 127.0.0.1
```

Open `http://127.0.0.1:8000/28_maps.html`.

An existing local pyramid can instead use this configuration:

```yaml
tiles:
  url: data/tiles/{z}/{x}/{y}.png
  attribution: Your locally supplied map source
```

This is configuration, not a tile directory shipped with this example. Its
matching images would be copied next to the output under rewritten names.

# A Google location and an optional iframe

This block starts static so the full example works without Google credentials:

```map {#fig-google}
engine: static
mode: place
query: "Parque Ibirapuera, São Paulo, Brazil"
caption: Google place-link fallback - enable google-embed for the online map
```

The public link in [[#fig-google]] contains no API key. Change that block's
engine to `google-embed`, configure a restricted browser key, then render:

```powershell
$env:MATHMARK_GOOGLE_MAPS_API_KEY = "YOUR_RESTRICTED_BROWSER_KEY"
uv run mathmark examples/28_maps.md -o output/28_maps.html
uv run python -m http.server 8000 --directory output --bind 127.0.0.1
```

Open `http://127.0.0.1:8000/28_maps.html`. Google needs an enabled Maps Embed API
project, a key and network access. The key appears in the iframe URL and must be
restricted to the intended website/API; an environment variable does not hide it
from readers. See [setup](https://developers.google.com/maps/documentation/embed/get-api-key)
and [Embed modes](https://developers.google.com/maps/documentation/embed/embedding-map).

**Try it:** compare a local Leaflet view with Google `mode: view` at the same
center. Add GeoJSON to the Google block and run `mathmark check`: the diagnostic
should explain that custom overlays require Leaflet rather than dropping them.
