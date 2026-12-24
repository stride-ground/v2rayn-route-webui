"""Generate web/favicon.ico for the project.

Pure stdlib: draws the route motif with 4x supersampling, encodes PNG frames
by hand and packs them into a Windows ICO. Re-run after changing the design:

    python -X utf8 scripts/make_icon.py
"""

import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "web" / "favicon.ico"

BG_TOP = (38, 89, 140)
BG_BOTTOM = (26, 63, 99)
WHITE = (242, 242, 242)
GREEN = (63, 191, 95)
ORANGE = (232, 156, 49)


def _lerp(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def _dist_seg(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    length_sq = dx * dx + dy * dy
    if length_sq == 0:
        return ((px - ax) ** 2 + (py - ay) ** 2) ** 0.5
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / length_sq))
    cx, cy = ax + t * dx, ay + t * dy
    return ((px - cx) ** 2 + (py - cy) ** 2) ** 0.5


def render(size):
    ss = 4
    n = size * ss
    buf = bytearray(n * n * 4)

    radius = 0.19          # rounded corner radius (fraction of size)
    line_w = 0.105         # route line half-width threshold scale
    node_r = 0.105         # node radius
    ax_, ay_ = 0.24, 0.50  # origin node
    jx_, jy_ = 0.46, 0.50  # junction
    cx_, cy_ = 0.78, 0.27  # upper endpoint (direct)
    dx_, dy_ = 0.78, 0.73  # lower endpoint (proxy)

    for y in range(n):
        fy = (y + 0.5) / n
        row = y * n * 4
        for x in range(n):
            fx = (x + 0.5) / n
            i = row + x * 4

            # rounded-rect coverage: distance to closest point in inner rect
            qx = min(max(fx, radius), 1 - radius)
            qy = min(max(fy, radius), 1 - radius)
            if (fx - qx) ** 2 + (fy - qy) ** 2 > radius * radius:
                continue  # transparent corner exterior

            r, g, b = _lerp(BG_TOP, BG_BOTTOM, fy)

            # route lines (white)
            lw = line_w
            d_line = min(
                _dist_seg(fx, fy, ax_, ay_, jx_, jy_),
                _dist_seg(fx, fy, jx_, jy_, cx_, cy_),
                _dist_seg(fx, fy, jx_, jy_, dx_, dy_),
            )
            if d_line <= lw:
                r, g, b = WHITE

            # nodes drawn over lines
            for (nx, ny, col) in ((ax_, ay_, WHITE), (cx_, cy_, GREEN), (dx_, dy_, ORANGE)):
                if ((fx - nx) ** 2 + (fy - ny) ** 2) ** 0.5 <= node_r:
                    r, g, b = col

            buf[i] = r
            buf[i + 1] = g
            buf[i + 2] = b
            buf[i + 3] = 255

    # box downsample ss x ss
    out = bytearray(size * size * 4)
    for y in range(size):
        for x in range(size):
            acc = [0, 0, 0, 0]
            for sy in range(ss):
                for sx in range(ss):
                    src = ((y * ss + sy) * n + (x * ss + sx)) * 4
                    for c in range(4):
                        acc[c] += buf[src + c]
            dst = (y * size + x) * 4
            div = ss * ss
            for c in range(4):
                out[dst + c] = acc[c] // div
    return bytes(out)


def encode_png(rgba, size):
    raw = bytearray()
    stride = size * 4
    for y in range(size):
        raw.append(0)  # filter: none
        start = y * stride
        raw += rgba[start:start + stride]

    def chunk(tag, payload):
        return (struct.pack(">I", len(payload)) + tag + payload
                + struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def build_ico(sizes=(16, 32, 48, 256)):
    frames = [(s, encode_png(render(s), s)) for s in sizes]
    header = struct.pack("<HHH", 0, 1, len(frames))
    entries = bytearray()
    data = bytearray()
    offset = 6 + 16 * len(frames)
    for s, png in frames:
        w = 0 if s >= 256 else s
        entries += struct.pack("<BBBBHHII", w, w, 0, 0, 1, 32, len(png), offset)
        data += png
        offset += len(png)
    return header + bytes(entries) + bytes(data)


def main():
    blob = build_ico()
    OUT.write_bytes(blob)
    # structural validation: header + each embedded PNG signature
    reserved, typ, count = struct.unpack("<HHH", blob[:6])
    assert reserved == 0 and typ == 1 and count == 4, "ICO header corrupt"
    for i in range(count):
        entry = blob[6 + i * 16: 6 + (i + 1) * 16]
        size_bytes, offset = struct.unpack("<II", entry[8:16])
        assert blob[offset:offset + 8] == b"\x89PNG\r\n\x1a\n", f"frame {i} not PNG"
    print(f"written {OUT} ({len(blob)} bytes, {count} frames)")


if __name__ == "__main__":
    main()
