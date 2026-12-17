#!/usr/bin/env python3
"""Renders the Wren app and tray icons with the standard library only.

Run from the repository root: python3 tool/generate_wren_icons.py
"""

import math
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# A small bird in flight, wing raised, in a 100 x 100 box.
BIRD = [
    ('M', (87, 34)),
    ('C', (81, 31), (77, 28), (71, 28)),
    ('C', (65, 28), (61, 32), (59, 37)),
    ('C', (51, 31), (41, 20), (26, 10)),
    ('C', (30, 25), (38, 39), (47, 49)),
    ('C', (39, 53), (28, 57), (11, 58)),
    ('C', (19, 62), (24, 65), (27, 67)),
    ('C', (21, 71), (17, 77), (15, 85)),
    ('C', (29, 79), (44, 73), (55, 67)),
    ('C', (66, 61), (73, 53), (77, 44)),
    ('C', (80, 39), (83, 36), (87, 34)),
]
EYE = (70.5, 34.5, 2.2)

WARM_TOP = (255, 184, 77)
WARM_BOTTOM = (240, 106, 74)
STOPPED = (138, 143, 152)
SAFE_MODE = (214, 69, 65)


def flatten(path, steps=24):
    points = []
    current = None
    for command in path:
        if command[0] == 'M':
            current = command[1]
            points.append(current)
            continue
        c1, c2, end = command[1:]
        for i in range(1, steps + 1):
            t = i / steps
            u = 1 - t
            x = (u ** 3 * current[0] + 3 * u * u * t * c1[0]
                 + 3 * u * t * t * c2[0] + t ** 3 * end[0])
            y = (u ** 3 * current[1] + 3 * u * u * t * c1[1]
                 + 3 * u * t * t * c2[1] + t ** 3 * end[1])
            points.append((x, y))
        current = end
    return points


def circle(cx, cy, r, steps=48):
    return [(cx + r * math.cos(2 * math.pi * i / steps),
             cy + r * math.sin(2 * math.pi * i / steps)) for i in range(steps)]


def superellipse(inset, n=5.0, steps=256):
    half = 50 - inset
    points = []
    for i in range(steps):
        a = 2 * math.pi * i / steps
        c, s = math.cos(a), math.sin(a)
        x = math.copysign(abs(c) ** (2 / n), c) * half + 50
        y = math.copysign(abs(s) ** (2 / n), s) * half + 50
        points.append((x, y))
    return points


def coverage(size, polygons, transform, sub=8):
    """Even-odd coverage of [polygons], each a list of points in box units."""
    scale, dx, dy = transform
    edges = []
    for polygon in polygons:
        pts = [(x * scale + dx, y * scale + dy) for x, y in polygon]
        for i in range(len(pts)):
            a, b = pts[i], pts[(i + 1) % len(pts)]
            if a[1] != b[1]:
                edges.append((a, b))
    cov = [0.0] * (size * size)
    weight = 1.0 / sub
    for row in range(size * sub):
        y = (row + 0.5) / sub
        xs = []
        for (x0, y0), (x1, y1) in edges:
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        base = (row // sub) * size
        for i in range(0, len(xs) - 1, 2):
            left = max(0.0, xs[i])
            right = min(float(size), xs[i + 1])
            if right <= left:
                continue
            first, last = int(left), int(right)
            if first == last:
                cov[base + first] += (right - left) * weight
                continue
            cov[base + first] += (first + 1 - left) * weight
            for px in range(first + 1, min(last, size)):
                cov[base + px] += weight
            if last < size:
                cov[base + last] += (right - last) * weight
    return [min(1.0, c) for c in cov]


def bird_polygons(with_eye):
    polygons = [flatten(BIRD)]
    if with_eye:
        polygons.append(circle(*EYE))
    return polygons


def blend(dst, src_rgb, alpha):
    r, g, b, a = dst
    out_a = alpha + a * (1 - alpha)
    if out_a == 0:
        return (0, 0, 0, 0)
    mix = [(s * alpha + d * a * (1 - alpha)) / out_a
           for s, d in zip(src_rgb, (r, g, b))]
    return (mix[0], mix[1], mix[2], out_a)


def render_app(size):
    plate = coverage(size, [superellipse(4)], (size / 100, 0, 0))
    bird_scale = size / 100 * 0.78
    offset = size * 0.11
    bird = coverage(size, bird_polygons(True), (bird_scale, offset, offset))
    pixels = []
    for y in range(size):
        t = y / max(1, size - 1)
        top = [WARM_TOP[i] + (WARM_BOTTOM[i] - WARM_TOP[i]) * t for i in range(3)]
        for x in range(size):
            i = y * size + x
            px = (top[0], top[1], top[2], plate[i])
            if bird[i] > 0:
                px = blend(px, (255, 255, 255), bird[i] * plate[i])
            pixels.append(px)
    return pixels


def render_glyph(size, color, with_eye=False):
    scale = size / 100 * 1.06
    offset = -size * 0.03
    bird = coverage(size, bird_polygons(with_eye), (scale, offset, offset))
    return [(color[0], color[1], color[2], c) for c in bird]


def png_bytes(size, pixels):
    raw = bytearray()
    for y in range(size):
        raw.append(0)
        for x in range(size):
            r, g, b, a = pixels[y * size + x]
            raw += bytes((round(r), round(g), round(b), round(a * 255)))

    def chunk(kind, data):
        body = kind + data
        return (struct.pack('>I', len(data)) + body
                + struct.pack('>I', zlib.crc32(body) & 0xFFFFFFFF))

    header = struct.pack('>IIBBBBB', size, size, 8, 6, 0, 0, 0)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', header)
            + chunk(b'IDAT', zlib.compress(bytes(raw), 9)) + chunk(b'IEND', b''))


def ico_bytes(images):
    header = struct.pack('<HHH', 0, 1, len(images))
    directory = b''
    data = b''
    offset = 6 + 16 * len(images)
    for size, png in images:
        dim = 0 if size >= 256 else size
        directory += struct.pack('<BBBBHHII', dim, dim, 0, 0, 1, 32, len(png),
                                 offset + len(data))
        data += png
    return header + directory + data


def write(path, content):
    target = ROOT / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(content)
    print(f'wrote {path} ({len(content)} bytes)')


def main():
    app_sizes = [16, 20, 24, 32, 40, 48, 64, 128, 256]
    app = {size: png_bytes(size, render_app(size)) for size in app_sizes}
    app_ico = ico_bytes([(size, app[size]) for size in app_sizes])
    write('windows/runner/resources/app_icon.ico', app_ico)
    write('assets/images/icon.ico', app_ico)
    write('assets/images/icon.png', png_bytes(512, render_app(512)))

    tray_sizes = [16, 20, 24, 32, 40, 48, 64]
    tray_colors = {
        1: STOPPED,
        2: WARM_BOTTOM,
        3: WARM_BOTTOM,
        4: SAFE_MODE,
    }
    for status, color in tray_colors.items():
        images = [(s, png_bytes(s, render_glyph(s, color))) for s in tray_sizes]
        write(f'assets/images/tray/windows/status_{status}.ico', ico_bytes(images))


if __name__ == '__main__':
    main()
