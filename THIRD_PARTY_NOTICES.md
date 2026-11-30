# Third-party notices

## Guitar tablature and local media

- **alphaTab 1.9.0** (`@coderline/alphatab`), unmodified UMD distribution,
  bundled under `src/mathmark/renderers/js/vendor/alphatab/`. MPL-2.0; the full
  license is in that folder. Source: <https://github.com/CoderLine/alphaTab/tree/v1.9.0>.
  The separate Bravura font is under SIL Open Font License 1.1 (included as
  `font/Bravura-OFL.txt`). The bundled SONiVOX SoundFont has its upstream license
  in `soundfont/LICENSE`. MathMark's score controls and synchronization adapter
  are separate files; the upstream engine is unchanged.
- **Video.js 10.7.0** (`@videojs/cdn`), Apache-2.0. The audio/video presets and
  their 168-module dependency closure are bundled unmodified under
  `src/mathmark/renderers/js/vendor/videojs/`. The upstream `LICENSE`, including
  its trademark notice, and the full Apache license are included. Source:
  <https://github.com/videojs/video.js>. There are no hosting, analytics or
  streaming-provider adapters in the selected presets.
- `installer/vendor_media.py` downloads the pinned npm tarballs, verifies their
  SHA-512 integrity and selects the runtime files. Each vendor folder has a
  `VENDORED.json` with source metadata and per-file SHA-256 hashes. Exported
  pages copy only the used packs and their license files.
- The original demonstration score, generated recording, clock video and
  related assets under `examples/data/media/` are CC0 1.0. They do not include
  recordings or scores from other artists.

## PGN Viewer (`@mliebelt/pgn-viewer`)

- **What:** the interactive chess board and move list shown for `chess` and `pgn` blocks in
  standalone HTML output.
- **Author:** mliebelt (Markus Liebelt) and contributors.
- **Version bundled:** 1.6.11, unmodified (`src/mathmark/renderers/js/pgn-viewer.js`).
- **Licence:** GNU General Public License v3.0 or later. Full text:
  `src/mathmark/renderers/js/pgn-viewer.LICENSE`.
- **Source code:** <https://github.com/mliebelt/pgn-viewer> (the same version is on npm as
  `@mliebelt/pgn-viewer@1.6.11`). The file is the upstream `lib/dist.js` build; it is not
  modified or minified again here.
- **Bundled components:** the upstream bundle includes its own dependencies (for example the
  Chessground board and chess.js) and piece sets. Their notices are in the upstream repository;
  the licence comment that the build keeps is in
  `src/mathmark/renderers/js/pgn-viewer.NOTICE.txt` (Font Awesome Free).

### What this means for generated HTML

A standalone HTML file made from a document with chess moves embeds this GPL code (inline, or
linked as `js/pgn-viewer.js` when CSS is not embedded). The page shows a credit line and carries a
comment naming the library, its licence and where to get the source. Distributing such a page
means distributing the library under the GPL. Pages with no chess moves, and every non-HTML
output, contain none of it. To publish without the library, set `viewer: false` on the blocks (or
`viewer=False` on `chess_plugin`): the boards are then static SVG with no third-party code.

## Code highlighting, plots, diagrams and 3D models

These libraries are bundled unmodified, except where noted, under
`src/mathmark/renderers/js/vendor/<name>/`, each folder with its licence file. They are copied into the
`js/` folder next to a page (or inlined, for Prism) only when the page uses them, and none of them is
fetched from the internet by MathMark. All are permissively licensed; the one LGPL component is kept as
a separate, unmodified file.

| Library | Version | Licence | Used for | Source |
| --- | --- | --- | --- | --- |
| Prism | 1.30.0 | MIT | colours in code blocks (`code_plugin`) | <https://github.com/PrismJS/prism> |
| Leaflet | 1.9.4 | BSD-2-Clause | local interactive `map` figures | <https://github.com/Leaflet/Leaflet/tree/v1.9.4> |
| function-plot | 1.26.0 | MIT | `plot` curves, `function-plot` fence | <https://github.com/mauriciopoppe/function-plot> |
| Vega | 6.4.0 | BSD-3-Clause | charts (`plot`, `vega-lite` fence) | <https://github.com/vega/vega> |
| Vega-Lite | 6.5.0 | BSD-3-Clause | same | <https://github.com/vega/vega-lite> |
| vega-embed | 7.4.0 | BSD-3-Clause | same | <https://github.com/vega/vega-embed> |
| plotly.js (cartesian and gl3d builds) | 4.3.0 | MIT | `plot` charts and surfaces, `plotly` fence | <https://github.com/plotly/plotly.js> |
| JSXGraph | 1.14.3 | MIT or LGPL-3.0-or-later (the MIT option is used) | `jsxgraph` fence, `plot` | <https://github.com/jsxgraph/jsxgraph> |
| Mermaid | 12.3.0 | MIT | `mermaid` fence | <https://github.com/mermaid-js/mermaid> |
| Online3DViewer | 0.18.0 | MIT | `model` fence | <https://github.com/kovacsv/Online3DViewer> |
| occt-import-js | 0.0.23 | LGPL-2.1 (OpenCascade Technology, with its own licence file) | STEP, IGES and BREP in the `model` fence | <https://github.com/kovacsv/occt-import-js> |

Notes:

- **Leaflet** is the unmodified npm `leaflet@1.9.4` distribution: `leaflet.js`,
  `leaflet.css`, its five PNG assets and `LICENSE`. Its npm tarball SHA-512 integrity
  was verified when vendored. Map tiles are separate content; none are downloaded
  or bundled from a public map service. Google Maps is an online Embed API integration,
  not a bundled library.

- **Online3DViewer** is bundled as `o3dv.min.js` with **one change**: the address it uses to load the
  occt-import-js worker, `https://cdn.jsdelivr.net/npm/occt-import-js@0.0.22/dist/`, is replaced by the
  folder `js/vendor/occt-import-js/` next to the page. The rest of the file is the upstream
  `build/engine/o3dv.min.js` from npm `online-3d-viewer@0.18.0`. For `.3dm`, `.ifc` and Draco-compressed
  glTF files it still loads rhino3dm, web-ifc and the Draco decoder from jsDelivr, as upstream does; those
  libraries are not bundled.
- **occt-import-js** (`occt-import-js.js`, `.wasm`, the worker and both licence texts) is shipped as
  separate, unmodified files in `js/vendor/occt-import-js/`. It is an Emscripten build of OpenCascade
  Technology; the corresponding source is at the repository above (npm `occt-import-js@0.0.23`).
- **Mermaid**, Vega and plotly.js are the upstream minified bundles from npm. The Plotly builds are
  `plotly.js-cartesian-dist-min` and `plotly.js-gl3d-dist-min`.
- **Prism** is the upstream `prism.js` core with the `components/*.min.js` languages, the themes and the
  line-numbers and line-highlight plugins, concatenated per page.
