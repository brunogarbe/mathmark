"""Rebuild the original teaching datasets and robot model using only the standard library."""

from __future__ import annotations

import base64
import csv
import json
import math
import struct
import zlib
from pathlib import Path
from statistics import mean

DATA = Path(__file__).resolve().parent / "data"


def write_csv(name: str, fields: list[str], rows: list[list[float]]) -> None:
    with (DATA / name).open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(fields)
        writer.writerows(rows)


def datasets() -> None:
    errors = [0.04, -0.02, 0.03, -0.04, 0.01, 0.02]
    rows = []
    for index, error in enumerate(errors):
        length = 0.2 + index * 0.1
        ideal = 2 * math.pi * math.sqrt(length / 9.81)
        measured = round(10 * ideal + error, 3)
        rows.append([round(length, 2), measured, (measured / 10) ** 2, ideal**2])
    xbar = mean(row[0] for row in rows)
    ybar = mean(row[2] for row in rows)
    slope = sum((row[0] - xbar) * (row[2] - ybar) for row in rows) / sum(
        (row[0] - xbar) ** 2 for row in rows
    )
    intercept = ybar - slope * xbar
    for row in rows:
        row.append(row[2] - (slope * row[0] + intercept))
    write_csv(
        "pendulum-study.csv",
        ["length_m", "ten_periods_s", "measured_t2", "ideal_t2", "residual_t2"],
        rows,
    )
    write_csv(
        "control-response.csv",
        ["time_s", "open_loop", "feedback", "prefilter"],
        [
            [
                i / 20,
                1 - math.exp(-i / 40),
                2 / 3 * (1 - math.exp(-1.5 * i / 20)),
                1 - math.exp(-1.5 * i / 20),
            ]
            for i in range(121)
        ],
    )
    # Deliberately invented annual returns; these are not a market history.
    risky = [-0.20, 0.15, 0.08, -0.10, 0.18, 0.06]
    defensive = [0.03, 0.02, -0.05, 0.04, 0.025, 0.03]
    balances = [10000.0] * 3
    paths = [[0, *balances]]
    for year, (risky_return, defensive_return) in enumerate(zip(risky, defensive, strict=True), 1):
        for index, rate in enumerate(
            [risky_return, defensive_return, 0.5 * risky_return + 0.5 * defensive_return]
        ):
            balances[index] *= 1 + rate
        paths.append([year, *(round(value, 2) for value in balances)])
    write_csv("portfolio-paths.csv", ["year", "risky", "defensive", "rebalanced_mix"], paths)


FACES = [
    (0, 2, 1),
    (0, 3, 2),
    (4, 5, 6),
    (4, 6, 7),
    (0, 1, 5),
    (0, 5, 4),
    (3, 7, 6),
    (3, 6, 2),
    (0, 4, 7),
    (0, 7, 3),
    (1, 2, 6),
    (1, 6, 5),
]


def box(low: tuple, high: tuple) -> list[tuple]:
    x, y, z = low
    a, b, c = high
    return [(x, y, z), (a, y, z), (a, b, z), (x, b, z), (x, y, c), (a, y, c), (a, b, c), (x, b, c)]


def poster(parts: list[tuple[list[tuple], list[float]]]) -> None:
    """Draw an orthographic thumbnail from the same model geometry, without a graphics package."""
    width, height = 720, 460
    pixels = bytearray([246, 248, 252] * width * height)
    triangles = []
    for vertices, color in parts:
        projected = [
            (190 + 155 * (x - 0.65 * z), 360 - 155 * (y + 0.3 * z)) for x, y, z in vertices
        ]
        for index, face in enumerate(FACES):
            points = [projected[i] for i in face]
            depth = (
                sum(0.65 * vertices[i][0] - 0.3 * vertices[i][1] + vertices[i][2] for i in face) / 3
            )
            shade = [0.72, 0.88, 1.0][(index // 2) % 3]
            rgb = tuple(round(255 * value * shade) for value in color[:3])
            triangles.append((depth, points, rgb))
    for _, points, rgb in sorted(triangles):
        for py in range(
            max(0, int(min(p[1] for p in points))), min(height, int(max(p[1] for p in points)) + 1)
        ):
            crossings = []
            for a, b in zip(points, points[1:] + points[:1], strict=True):
                if (a[1] <= py + 0.5 < b[1]) or (b[1] <= py + 0.5 < a[1]):
                    crossings.append(a[0] + (py + 0.5 - a[1]) * (b[0] - a[0]) / (b[1] - a[1]))
            if len(crossings) >= 2:
                for px in range(
                    max(0, math.ceil(min(crossings))), min(width, math.ceil(max(crossings)))
                ):
                    offset = (py * width + px) * 3
                    pixels[offset : offset + 3] = bytes(rgb)

    def chunk(kind: bytes, payload: bytes) -> bytes:
        checksum = zlib.crc32(kind + payload) & 0xFFFFFFFF
        return struct.pack(">I", len(payload)) + kind + payload + struct.pack(">I", checksum)

    scanlines = b"".join(b"\0" + pixels[y * width * 3 : (y + 1) * width * 3] for y in range(height))
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(scanlines))
    png += chunk(b"IEND", b"")
    (DATA / "teaching-robot.png").write_bytes(png)


def robot() -> None:
    geometry = [
        box((-0.45, 0, -0.45), (0.45, 0.2, 0.45)),
        box((0, -0.08, -0.13), (2, 0.08, 0.13)),
        box((0, -0.3, -0.2), (0.3, 0.3, 0.2)),
    ]
    colors = [[0.18, 0.28, 0.43, 1], [0.12, 0.60, 0.74, 1], [0.96, 0.61, 0.18, 1]]
    blob = bytearray()
    views, accessors, meshes = [], [], []
    for index, vertices in enumerate(geometry):
        positions = [vertices[i] for face in FACES for i in face]
        offset = len(blob)
        blob.extend(
            struct.pack("<" + "f" * len(positions) * 3, *(v for point in positions for v in point))
        )
        views.append(
            {"buffer": 0, "byteOffset": offset, "byteLength": len(blob) - offset, "target": 34962}
        )
        accessors.append(
            {
                "bufferView": index,
                "componentType": 5126,
                "count": len(positions),
                "type": "VEC3",
                "min": [min(p[k] for p in positions) for k in range(3)],
                "max": [max(p[k] for p in positions) for k in range(3)],
            }
        )
        meshes.append({"primitives": [{"attributes": {"POSITION": index}, "material": index}]})
    angle = math.pi / 6
    model = {
        "asset": {"version": "2.0", "generator": "MathMark original teaching model"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [
            {"name": "World", "children": [1, 2]},
            {"name": "Base", "mesh": 0},
            {
                "name": "Shoulder",
                "translation": [0, 0.2, 0],
                "rotation": [0, 0, math.sin(angle / 2), math.cos(angle / 2)],
                "children": [3, 4],
            },
            {"name": "Boom", "mesh": 1},
            {"name": "Tool", "mesh": 2, "translation": [2, 0, 0]},
        ],
        "meshes": meshes,
        "materials": [
            {
                "pbrMetallicRoughness": {
                    "baseColorFactor": color,
                    "metallicFactor": 0,
                    "roughnessFactor": 0.7,
                },
                "doubleSided": True,
            }
            for color in colors
        ],
        "buffers": [
            {
                "byteLength": len(blob),
                "uri": "data:application/octet-stream;base64,"
                + base64.b64encode(blob).decode("ascii"),
            }
        ],
        "bufferViews": views,
        "accessors": accessors,
    }
    (DATA / "teaching-robot.gltf").write_text(json.dumps(model, indent=2) + "\n", encoding="utf-8")
    world_parts = [(geometry[0], colors[0])]
    for index in (1, 2):
        vertices = [(x + (2 if index == 2 else 0), y, z) for x, y, z in geometry[index]]
        vertices = [
            (
                x * math.cos(angle) - y * math.sin(angle),
                0.2 + x * math.sin(angle) + y * math.cos(angle),
                z,
            )
            for x, y, z in vertices
        ]
        world_parts.append((vertices, colors[index]))
    poster(world_parts)


if __name__ == "__main__":
    DATA.mkdir(exist_ok=True)
    datasets()
    robot()
    print(f"Rebuilt three teaching datasets, the glTF robot and its PNG poster in {DATA}")
