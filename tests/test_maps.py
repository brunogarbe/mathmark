"""Map specifications, provider isolation, portable assets and renderer fallbacks."""

from __future__ import annotations

import base64
import json
import re
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
import yaml

from mathmark import render_mathmark
from mathmark.check import check_source
from mathmark.cli import main
from mathmark.plugins.visual.maps import MapError, google_url, parse_map
from mathmark.resources import export_resources

FENCE = chr(96) * 3
FRONT = "---\ntitle: Maps\n---\n\n"
CENTER = {"lat": -23.55, "lon": -46.63}
PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/l9sAAAAASUVORK5CYII="
)


@pytest.fixture(autouse=True)
def no_real_api_key(monkeypatch):
    monkeypatch.delenv("MATHMARK_GOOGLE_MAPS_API_KEY", raising=False)


def document(body: dict, info: str = "") -> str:
    return FRONT + f"{FENCE}map {info}\n{yaml.safe_dump(body)}{FENCE}\n"


def payload(out: str) -> dict:
    match = re.search(r'class="mm-spec">(.*?)</script>', out, re.S)
    assert match
    return json.loads(match[1].replace("<\\/", "</"))


def test_local_leaflet_map_registers_only_its_pack_and_resolves_xrefs():
    env = {}
    source = document({"center": CENTER, "caption": "My map"}, "{#fig-map}") + "\nSee [[#fig-map]]."
    out = render_mathmark(source, env=env)
    assert payload(out)["engine"] == "leaflet"
    assert payload(out)["config"]["center"] == CENTER
    assert env["mm_page"]["packs"] == ["leaflet"]
    assert "Local map schematic (no basemap)" in out
    assert "Figure 1 (My map)" in out
    assert "tiles" not in payload(out)["config"]
    assert check_source(source) == []


@pytest.mark.parametrize(
    "field,value",
    [
        ("center", {"lat": 91, "lon": 0}),
        ("center", {"lat": 0, "lon": -181}),
        ("center", [10, 20]),
        ("center", {"lat": True, "lon": 0}),
        ("center", {"lat": float("nan"), "lon": 0}),
        ("center", {"lat": 10**400, "lon": 0}),
        ("zoom", 22),
        ("zoom", 2.5),
        ("zoom", True),
        ("height", 100),
        ("mode", ["view"]),
        ("basemap", []),
        ("fit_bounds", "maybe"),
        ("markers", {}),
        ("engine", ["leaflet"]),
        ("api_key", "must-not-be-in-markdown"),
    ],
)
def test_bad_map_fields_are_line_numbered_diagnostics(field, value):
    diagnostics = check_source(document({"center": CENTER, field: value}))
    assert any(d.code == "map" and d.line == 5 and d.severity == "error" for d in diagnostics)


def test_markers_and_geojson_are_inlined_and_labels_cannot_inject_html(tmp_path):
    geometry = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {"name": "<img src=x onerror=alert(1)>"},
                "geometry": {
                    "type": "LineString",
                    "coordinates": [[-46.63, -23.55], [-46.62, -23.54]],
                },
            }
        ],
    }
    (tmp_path / "route.geojson").write_text(json.dumps(geometry), encoding="utf-8")
    source = document(
        {
            "geojson": "route.geojson",
            "markers": [
                {"position": CENTER, "label": "</script><script>alert(1)</script>"},
            ],
        }
    )
    out = render_mathmark(source, base_dir=tmp_path)
    cfg = payload(out)["config"]
    assert cfg["geojson"] == geometry
    assert cfg["fit_bounds"] is True
    assert "</script><script>alert(1)</script>" not in out
    without_scripts = re.sub(r"<script\b[^>]*>.*?</script>", "", out, flags=re.S)
    assert "<img src=x" not in without_scripts  # Label data is never an HTML element.
    # The layer bootstrap inserts label strings with textContent, never as markup.
    script = Path("src/mathmark/renderers/js/mm-visuals.js").read_text()
    assert "node.textContent = value" in script


@pytest.mark.parametrize(
    "geometry",
    [
        {"type": "Point", "coordinates": [0, float("inf")]},
        {"type": "LineString", "coordinates": [[0, 0]]},
        {"type": "Polygon", "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 1]]]},
        {"type": "FeatureCollection", "features": [{"type": "Point", "coordinates": [0, 0]}]},
        {"type": "Point", "coordinates": [0, 89]},
        {"type": "Feature", "properties": [], "geometry": {"type": "Point", "coordinates": [0, 0]}},
        {"type": "Feature", "geometry": {"type": "Feature", "geometry": None}},
    ],
)
def test_invalid_geojson_is_rejected(geometry):
    with pytest.raises(MapError):
        parse_map({"center": CENTER, "geojson": geometry}, None, "leaflet")


@pytest.mark.parametrize(
    "name", ["../outside.geojson", "/tmp/nonexistent.geojson", "https://example.org/a.json"]
)
def test_geojson_paths_cannot_escape_or_fetch_remote_content(tmp_path, name):
    with pytest.raises(MapError):
        parse_map({"center": CENTER, "geojson": name}, tmp_path, "leaflet")


def test_google_key_is_runtime_configuration_and_never_in_non_html_outputs(monkeypatch):
    key = 'test-key<&"secret'
    monkeypatch.setenv("MATHMARK_GOOGLE_MAPS_API_KEY", key)
    source = document({"engine": "google-embed", "query": "Park & lake"})
    out = render_mathmark(source, google_maps_api_key="explicit-test-key")
    assert "explicit-test-key" in out and "test-key%3C" not in out
    assert 'class="mm-map-embed"' in out
    assert 'referrerpolicy="strict-origin-when-cross-origin"' in out
    assert "leaflet.js" not in out
    assert "Park &amp; lake" in out
    for fmt in ("plain", "markdown", "latex", "typst"):
        rendered = render_mathmark(source, output_format=fmt, google_maps_api_key=key)
        assert key not in rendered and "secret" not in rendered
        assert "Park" in rendered


def test_google_without_key_has_a_fallback_and_actionable_diagnostic():
    source = document({"engine": "google-embed", "query": "Ibirapuera"})
    out = render_mathmark(source)
    assert "<iframe" not in out and "Open location in Google Maps" in out
    assert any(d.code == "map-key" and d.line == 5 for d in check_source(source))
    env = {}
    render_mathmark(source, env=env, google_maps_api_key="")
    assert any(code == "map-key" for code, _, _ in env["mm_warnings"])


@pytest.mark.parametrize(
    "body,mode,expected",
    [
        ({"query": "A & B"}, "place", {"q": ["A & B"]}),
        ({"center": CENTER}, "view", {"center": ["-23.55,-46.63"]}),
        ({"mode": "search", "query": "Museums"}, "search", {"q": ["Museums"]}),
        (
            {
                "mode": "directions",
                "origin": "A",
                "destination": "B",
                "waypoints": ["C", "D"],
                "travelmode": "walking",
            },
            "directions",
            {"origin": ["A"], "destination": ["B"], "waypoints": ["C|D"], "mode": ["walking"]},
        ),
        (
            {"mode": "streetview", "location": CENTER, "heading": 90, "fov": 80},
            "streetview",
            {"location": ["-23.55,-46.63"], "heading": ["90.0"], "fov": ["80.0"]},
        ),
    ],
)
def test_google_modes_build_encoded_provider_urls(body, mode, expected):
    spec = parse_map(body, None, "google-embed")
    parsed = urlsplit(google_url(spec, "test-key"))
    assert parsed.hostname == "www.google.com"
    assert parsed.path == "/maps/embed/v1/" + mode
    assert parse_qs(parsed.query).items() >= expected.items()


@pytest.mark.parametrize(
    "body,engine",
    [
        ({"query": "Park"}, "leaflet"),
        ({"center": CENTER, "markers": []}, "google-embed"),
        ({"mode": "directions", "origin": "A"}, "google-embed"),
        ({"mode": "streetview", "center": CENTER, "pano": "abc"}, "google-embed"),
        ({"center": CENTER, "mode": "view", "query": "Ignored?"}, "google-embed"),
        ({"center": CENTER}, "unknown-engine"),
    ],
)
def test_provider_capabilities_do_not_silently_drop_features(body, engine):
    with pytest.raises(MapError):
        parse_map(body, None, engine)


def test_engine_precedence_front_matter_api_and_block():
    source = document({"center": CENTER}).replace(
        "title: Maps", "title: Maps\nengines: {map: static}"
    )
    assert "data-mm-engine" not in render_mathmark(source)
    assert payload(render_mathmark(source, engines={"map": "leaflet"}))["engine"] == "leaflet"
    source = document({"center": CENTER, "engine": "static"})
    assert "data-mm-engine" not in render_mathmark(source, engines={"map": "leaflet"})


def test_local_tiles_are_exported_flat_and_relocated_with_the_page(tmp_path):
    folder = tmp_path / "tiles" / "0" / "0"
    folder.mkdir(parents=True)
    (folder / "0.png").write_bytes(PNG)
    source = document(
        {
            "center": CENTER,
            "zoom": 0,
            "tiles": {"url": "tiles/{z}/{x}/{y}.png", "attribution": "Original tile"},
        }
    )
    input_path = tmp_path / "map.md"
    input_path.write_text(source, encoding="utf-8")
    output_path = tmp_path / "out" / "map.html"
    output_path.parent.mkdir()
    assert main([str(input_path), "-o", str(output_path)]) == 0
    cfg = payload(output_path.read_text())
    tile_name = cfg["config"]["tiles"]["url"].format(z=0, x=0, y=0)
    assert (output_path.parent / tile_name).read_bytes() == PNG
    assert (output_path.parent / "js/vendor/leaflet/leaflet.js").is_file()
    assert (output_path.parent / "js/vendor/leaflet/LICENSE").is_file()


@pytest.mark.parametrize(
    "url",
    [
        "javascript:alert(1)/{z}/{x}/{y}",
        "data:image/png;base64,{z}/{x}/{y}",
        "//evil.example/{z}/{x}/{y}.png",
        "https://user:pass@example.org/{z}/{x}/{y}.png",
        "https://{z}.example.org/{x}/{y}.png",
        "https://[invalid/{z}/{x}/{y}.png",
        "../tiles/{z}/{x}/{y}.png",
    ],
)
def test_invalid_tile_sources_are_rejected(tmp_path, url):
    with pytest.raises(MapError):
        parse_map(
            {"center": CENTER, "tiles": {"url": url, "attribution": "Credit"}}, tmp_path, "leaflet"
        )


def test_osm_tiles_are_opt_in_and_have_attribution():
    cfg = parse_map({"center": CENTER, "basemap": "osm"}, None, "leaflet").data
    assert cfg["tiles"]["url"] == "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
    assert cfg["tiles"]["attribution"] == "OpenStreetMap contributors"


def test_posters_export_in_latex_and_typst_and_static_svg_in_typst(tmp_path):
    (tmp_path / "poster.png").write_bytes(PNG)
    for fmt in ("latex", "typst"):
        env = {}
        out = render_mathmark(
            document({"center": CENTER, "poster": "poster.png"}, "{#fig-map}"),
            output_format=fmt,
            base_dir=tmp_path,
            env=env,
        )
        assert any(content == PNG for content in env["visual_assets"].values())
        assert "figure" in out and "fig-map" in out
        if fmt == "latex":
            assert r"\usepackage{graphicx}" in out
    env = {}
    out = render_mathmark(document({"center": CENTER}), output_format="typst", env=env)
    assert ".svg" in out and any("<svg" in value for value in env["visual_assets"].values())


def test_latex_map_details_escape_commands():
    source = document({"engine": "static", "query": r"\end{verbatim}\input{secret}"})
    out = render_mathmark(source, output_format="latex")
    assert r"\input{secret}" not in out
    assert r"\textbackslash{}input" in out


def test_leaflet_resources_are_only_exported_when_needed(tmp_path):
    env = {}
    render_mathmark(document({"center": CENTER}), env=env)
    written = export_resources(env, tmp_path)
    assert any(p.name == "leaflet.css" for p in written)
    assert any(p.name == "layers.png" for p in written)
    assert all("google" not in str(p) for p in written)
    other = {}
    render_mathmark("No maps.", env=other)
    assert not export_resources(other, tmp_path / "unused")
