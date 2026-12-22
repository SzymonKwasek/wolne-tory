"""Draw the app icons (pool lanes seen from above) as PNG files.

Pure Python (zlib + struct), so no image library is needed. Run once:
    python tools/make_icons.py
Writes site/icons/icon-192.png, icon-512.png and apple-touch-icon.png (180).

The picture is full-bleed (no rounded corners, no transparency): phones cut
their own shape (circle, rounded square). Everything important stays inside
the middle 80%, the "safe zone" for maskable icons.
"""

import struct
import zlib
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "site" / "icons"
WATER = (24, 95, 165)       # #185fa5, same as the site's accent
LANE = (133, 183, 235)      # lighter blue: water between ropes
ROPE = (255, 255, 255)
FLOAT = (239, 159, 39)      # orange floats on the ropes


def draw(size: int) -> list[list[tuple]]:
    px = [[WATER] * size for _ in range(size)]
    s = size / 100  # draw on a 0..100 grid, scaled
    # Pool basin inside the safe zone: x 18..82, y 18..82
    x0, x1, y0, y1 = int(18 * s), int(82 * s), int(18 * s), int(82 * s)
    for y in range(y0, y1):
        for x in range(x0, x1):
            px[y][x] = LANE
    # 3 lane ropes -> 4 lanes; floats every few units along each rope
    for i in range(1, 4):
        ry = y0 + (y1 - y0) * i // 4
        half = max(1, int(1.2 * s))
        for y in range(ry - half, ry + half + 1):
            for x in range(x0, x1):
                px[y][x] = ROPE
        for fx in range(int(22 * s), x1 - int(2 * s), int(8 * s)):
            r = max(2, int(2.2 * s))
            for y in range(ry - r, ry + r + 1):
                for x in range(fx - r, fx + r + 1):
                    if (x - fx) ** 2 + (y - ry) ** 2 <= r * r:
                        px[y][x] = FLOAT
    return px


def write_png(path: Path, px: list[list[tuple]]) -> None:
    h, w = len(px), len(px[0])
    # Each row starts with filter byte 0 ("none"), then RGB bytes.
    raw = b"".join(b"\x00" + bytes(c for p in row for c in p) for row in px)

    def chunk(kind: bytes, data: bytes) -> bytes:
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))  # 8-bit RGB
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    path.write_bytes(png)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, size in [("icon-192.png", 192), ("icon-512.png", 512), ("apple-touch-icon.png", 180)]:
        write_png(OUT / name, draw(size))
        print("wrote", OUT / name)
