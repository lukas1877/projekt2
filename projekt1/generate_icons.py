"""Generate small PNG PWA icons using only Python's standard library."""
import math
import struct
import zlib

BG = (22, 59, 45, 255)
FG = (255, 255, 255, 255)


def segment_distance(x, y, a, b):
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(x - (ax + t * dx), y - (ay + t * dy))


def png(size, path):
    scale = 2
    high = size * scale
    radius = 116 / 512 * high
    stroke = 34 / 512 * high / 2
    path_segments = [
        ((94, 340), (194, 240)), ((194, 240), (272, 301)), ((272, 301), (417, 137)),
        ((343, 137), (418, 137)), ((418, 137), (418, 212)),
    ]
    segments = [tuple((px / 512 * high, py / 512 * high) for px, py in pair) for pair in path_segments]
    high_pixels = bytearray(high * high * 4)
    for y in range(high):
        for x in range(high):
            dx = min(x + .5, high - x - .5)
            dy = min(y + .5, high - y - .5)
            if dx >= radius or dy >= radius or math.hypot(radius - dx, radius - dy) <= radius:
                color = BG
                px, py = x + .5, y + .5
                if any(segment_distance(px, py, a, b) <= stroke for a, b in segments):
                    color = FG
                offset = (y * high + x) * 4
                high_pixels[offset:offset + 4] = bytes(color)
    pixels = bytearray(size * size * 4)
    for y in range(size):
        for x in range(size):
            sums = [0, 0, 0, 0]
            for oy in range(scale):
                for ox in range(scale):
                    p = ((y * scale + oy) * high + (x * scale + ox)) * 4
                    for channel in range(4):
                        sums[channel] += high_pixels[p + channel]
            out = (y * size + x) * 4
            pixels[out:out + 4] = bytes(v // (scale * scale) for v in sums)
    raw = b"".join(b"\0" + pixels[y * size * 4:(y + 1) * size * 4] for y in range(size))
    def chunk(kind, data):
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xffffffff)
    with open(path, "wb") as image:
        image.write(b"\x89PNG\r\n\x1a\n")
        image.write(chunk(b"IHDR", struct.pack(">2I5B", size, size, 8, 6, 0, 0, 0)))
        image.write(chunk(b"IDAT", zlib.compress(raw, 9)))
        image.write(chunk(b"IEND", b""))


if __name__ == "__main__":
    png(192, "icon-192.png")
    png(512, "icon-512.png")
