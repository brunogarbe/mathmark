# The `map` fence

Maps use **Leaflet 1.9.4** (bundled) or **Google Maps Embed** (online).
The body is YAML or JSON; captions, `{#id}` and `[[#id]]` work as for other figures.
No raw HTML or executable JavaScript is required.

## Leaflet: coordinates, markers and GeoJSON

```map {#fig-sites}
center: {lat: -23.55, lon: -46.63}
basemap: osm
zoom: 13
markers:
  - position: {lat: -23.55, lon: -46.63}
    label: Sample station
caption: Fieldwork map
```

`leaflet` is the default. **Set `basemap: osm` to show the surrounding region,
including streets and place names.** This background requires internet access.
Omit `basemap` or set `basemap: none` for local overlays on a plain background,
without contacting a map service. Leaflet itself does not include geographic imagery.
It supports pan, zoom, a distance scale and plain-text popups.
Scroll-wheel zoom is disabled to avoid trapping document scrolling. Markers can be
focused with the keyboard; Enter or Space opens their label.

`geojson: data/survey.geojson` loads a local file into the page; `geojson:` may also
contain an inline object. Files must be inside the document folder and at most 5 MB.
Remote GeoJSON URLs are not fetched. GeoJSON uses **[longitude, latitude]**;
center and marker positions use named `lat` and `lon`.

Supported geometry: Point, LineString, Polygon, their multi-geometries, Feature,
FeatureCollection and GeometryCollection. Polygon rings must be closed.
Feature `name` or `label` becomes plain popup text; other properties are discarded.
Limits are 200 markers and 20000 GeoJSON positions. Leaflet's Web Mercator projection
accepts latitudes within approximately ±85.05112878 degrees.

| Property | Meaning |
| --- | --- |
| `engine` | `leaflet`, `google-embed`, `static`; `auto` selects Leaflet |
| `center` | `{lat: ..., lon: ...}`; inferred from Leaflet overlays when omitted |
| `zoom` | Integer 0–21; default 13 |
| `height` | Integer 200–1200 pixels; default 420 |
| `caption`, `title`, `alt` | Caption/title and accessible description |
| `poster` | Local PNG, JPEG or WebP, at most 5 MB, for static/print output |
| `markers` | List of `{position: {lat: ..., lon: ...}, label: "..."}` |
| `geojson` | Local path or inline GeoJSON |
| `fit_bounds` | Fit Leaflet to overlays; default true without an explicit center |

Engine precedence is block, CLI/Python, front matter (`engines: {map: leaflet}`),
then Leaflet. Use `--engine map=static` for blocks with no explicit engine.
The body's options override options in the fence info string.
Unsupported provider/feature combinations produce diagnostics.

## Basemaps and locality

The renderer and its geographic background are separate resources:

| Configuration | Behavior |
| --- | --- |
| No basemap | Local overlays only; no automatic external map requests |
| `basemap: osm` | OpenStreetMap public raster tiles, online, with attribution |
| Custom HTTPS `tiles` | The selected provider; attribution is mandatory |
| Local `tiles` | A supplied raster pyramid is copied next to the output page |
| `engine: google-embed` | Google's online iframe; no Leaflet resources |

Serve OSM maps over HTTP to send a valid Referer header. Follow the
[OSM tile policy](https://operations.osmfoundation.org/policies/tiles/):
MathMark provides no bulk downloading or offline-prefetch feature.

Custom tiles use:

```yaml
tiles:
  url: data/tiles/{z}/{x}/{y}.png
  attribution: Original locally supplied map
```

Local templates must end in `{z}/{x}/{y}.png`, `.jpg` or `.webp`. Matching files
inside the document folder are copied under content-hashed flat names, and the
template is rewritten. Move these assets with the HTML. Limits are 20 MB and
2000 local tiles. MathMark does not generate or download the pyramid.

Remote templates must use HTTPS and the same three placeholders, without embedded
username/password. Tile-loading failures leave overlays visible with a notice.

## Google Maps Embed

```map
engine: google-embed
mode: place
query: "Parque Ibirapuera, São Paulo, Brazil"
zoom: 14
caption: Ibirapuera Park
```

Configure `MATHMARK_GOOGLE_MAPS_API_KEY` before rendering:

```powershell
$env:MATHMARK_GOOGLE_MAPS_API_KEY = "YOUR_RESTRICTED_BROWSER_KEY"
uv run mathmark document.md -o output/map.html
```

Alternatively:

```python
from mathmark import render_mathmark

page = render_mathmark(source, google_maps_api_key="YOUR_RESTRICTED_BROWSER_KEY")
```

The Python value takes precedence; `""` disables environment key lookup.
`api_key` is intentionally not a document property. The browser key necessarily
appears in the generated iframe URL: restrict it to your intended websites and
the Maps Embed API. It is never added to other output formats, fallback text or
the public location link.

Google currently requires an enabled project and key with billing configured,
even though Embed usage is listed as available at no charge. Other APIs have
separate billing rules. See Google's [setup](https://developers.google.com/maps/documentation/embed/get-api-key),
[usage](https://developers.google.com/maps/documentation/embed/usage-and-billing)
and [security guidance](https://developers.google.com/maps/api-security-best-practices).
Use HTTP/HTTPS instead of `file:` for reliable referrer-based authorization.

| `mode` | Required properties | Optional properties |
| --- | --- | --- |
| `place` (default with query) | `query` | `center`, `zoom`, `maptype` |
| `view` | `center` | `zoom`, `maptype` |
| `search` | `query` | `center`, `zoom`, `maptype` |
| `directions` | `origin`, `destination` | `waypoints` (1–20 names), `travelmode`, `center`, `zoom`, `maptype` |
| `streetview` | `location: {lat: ..., lon: ...}` or `pano` | `heading`, `pitch`, `fov` |

`language` and `region` are passed to Google. `maptype` is `roadmap` or `satellite`.
`travelmode` is `driving`, `walking`, `bicycling`, `transit` or `flying`.
Street View uses heading -180–360, pitch -90–90 and field of view 10–100 degrees.
See the [provider parameter reference](https://developers.google.com/maps/documentation/embed/embedding-map).
Google Embed cannot display Leaflet's custom markers or GeoJSON.

Without a key, rendering keeps location details and a public link, while
`mathmark check` reports a `map-key` warning. Build-time rendering and validation
never contact Google. A configured iframe loads lazily in the reader's browser.

## Static and other output formats

| Output | Representation |
| --- | --- |
| HTML | Interactive map with a poster/schematic and coordinate summary for fallback/print |
| LaTeX | Poster with `graphicx`, or escaped location details and public URL |
| Typst | Poster or SVG schematic; text for a place with no coordinates |
| Markdown | Original map fence |
| Plain | Caption, locations, marker coordinates and public URL |

The generated SVG is an **overlay schematic, not a downloaded basemap**. It fits
all geometry independently of interactive zoom, outlines polygon rings and does
not correct dateline wrapping. Supply a suitable poster for publication-specific
cartographic styling. Maps do not automatically capture Google imagery.

The CLI exports assets automatically. Python callers use
`export_resources(env, output / "js")` for Leaflet and its initializer, and write
`env["visual_assets"]` entries next to the output for local tiles, SVGs or posters.

Source: `src/mathmark/plugins/visual/maps.py` and the visual plugin.
Example: [maps](../../examples/28_maps.md).
