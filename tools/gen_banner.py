"""Draws docs/banner.svg (pixel art on a 320x96 grid, shaded with ordered Bayer dithering) and
the README badges in docs/badges/, which are local so that no outside service has to be up.

Run from the repository root: python tools/gen_banner.py [preview.png]
The SVG is made of crisp-edged rectangles only, so it needs no font and never blurs.
"""
import math, pathlib, struct, sys, zlib

W, H, SCALE = 320, 96, 4
# one or two lines under the title
CODENAME = ["0.2 It's Not Too Late", "(Don't Sorrow)"]
# file name: label, value, value color
BADGES = {
    "version": ("version", "0.2", "#c4101f"),
    "platform": ("platform", "Windows x64", "#1f7a70"),
    "blood": ("Blood", "0.0.25", "#8c1c30"),
    "cef": ("CEF", "156", "#2f5fa8"),
    "license": ("license", "MIT", "#55555f"),
}
ALT = "Vanadium 0.2, It's Not Too Late (Don't Sorrow)"

BG = "#0b0809"
LETTER = ["#ffe3de", "#ffaaa4", "#f4424c", "#c4101f", "#870a16"]  # top to bottom
GLOW = [BG, "#33070c", "#560a12", "#7e0d19", "#ab1222", "#e0202f", "#ff6a6d"]
TEXT = "#ffb6b0"

BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]

# The small font: monospace, 7 rows high.
SMALL = {
    "0": [".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    ".": [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    "'": ["..#..", "..#..", ".#...", ".....", ".....", ".....", "....."],
    " ": ["....."] * 7,
    "2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    "(": ["...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."],
    ")": [".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."],
    "D": ["###..", "#..#.", "#...#", "#...#", "#...#", "#..#.", "###.."],
    "I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "N": ["#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "a": [".....", ".....", ".###.", "....#", ".####", "#...#", ".####"],
    "s": [".....", ".....", ".####", "#....", ".###.", "....#", "####."],
    "t": [".#...", ".#...", "###..", ".#...", ".#...", ".#..#", "..##."],
    "w": [".....", ".....", "#...#", "#...#", "#.#.#", "#.#.#", ".#.#."],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "i": ["..#..", ".....", ".##..", "..#..", "..#..", "..#..", ".###."],
    "n": [".....", ".....", "#.##.", "##..#", "#...#", "#...#", "#...#"],
    "d": ["....#", "....#", ".##.#", "#..##", "#...#", "#..##", ".##.#"],
    "o": [".....", ".....", ".###.", "#...#", "#...#", "#...#", ".###."],
    "u": [".....", ".....", "#...#", "#...#", "#...#", "#..##", ".##.#"],
    "r": [".....", ".....", "#.##.", "##..#", "#....", "#....", "#...."],
    "e": [".....", ".....", ".###.", "#...#", "#####", "#....", ".###."],
}

canvas = [[BG] * W for _ in range(H)]


def put(x, y, color):
    if 0 <= x < W and 0 <= y < H:
        canvas[y][x] = color


def dither(ramp, level, x, y):
    """The color at `level` (0..len-1, fractions allowed) as seen at pixel x, y."""
    level = max(0.0, min(level, len(ramp) - 1.0))
    low = int(level)
    if level - low > (BAYER[y % 4][x % 4] + 0.5) / 16:
        low += 1
    return ramp[low]


# --- The glow: a swell of light rising towards the right edge ---

for y in range(H):
    for x in range(190, W):
        rise = min(1.0, max(0.0, (x - 214) / 82))
        rise = rise * rise * (3 - 2 * rise)
        crest = 76 - 8 * math.exp(-((x - 290) / 28) ** 2)
        if y <= crest:
            value = max(0.0, 1 - (crest - y) / (8 + 62 * rise)) ** 1.7
        else:
            value = max(0.0, 1 - (y - crest) / 9) ** 1.4
        put(x, y, dither(GLOW, value * rise * 6.2, x, y))


# --- The title: letters built from strokes, then shaded top to bottom ---

CAP, XTOP, BASE, STEM = 16, 28, 58, 8


def box(x0, y0, x1, y1):
    return lambda x, y: x0 <= x < x1 and y0 <= y < y1


def polygon(points):
    def test(x, y):
        hit = False
        for (x1, y1), (x2, y2) in zip(points, points[1:] + points[:1]):
            if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
                hit = not hit
        return hit
    return test


def ring(cx, cy, rx, ry, half=None):
    """An elliptical stroke STEM wide; `half` keeps only the top or the bottom."""
    def test(x, y):
        if half == "top" and y > cy or half == "bottom" and y < cy:
            return False
        outer = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1
        inner = ((x - cx) / (rx - STEM)) ** 2 + ((y - cy) / (ry - STEM + 1)) ** 2 <= 1
        return outer and not inner
    return test


def bowl(x, width):
    return ring(x + width / 2, (XTOP + BASE) / 2, width / 2, (BASE - XTOP) / 2)


def arch(x, width):
    """The shoulder and right leg of an n, starting from a stem at x."""
    cy = XTOP + 12
    return [ring(x + width / 2, cy, width / 2, 12, "top"), box(x + width - STEM, cy, x + width, BASE)]


def letters():
    x = 16
    # V
    yield [polygon([(x, CAP), (x + 10, CAP), (x + 18, BASE - 12), (x + 26, CAP), (x + 36, CAP),
                    (x + 23, BASE), (x + 13, BASE)])]
    x += 38
    for ch in "anadium":
        if ch == "a":
            yield [bowl(x, 26), box(x + 18, XTOP, x + 26, BASE)]
            x += 30
        elif ch == "n":
            yield [box(x, XTOP, x + STEM, BASE)] + arch(x, 25)
            x += 29
        elif ch == "d":
            yield [bowl(x, 26), box(x + 18, CAP, x + 26, BASE)]
            x += 30
        elif ch == "i":
            yield [box(x, XTOP, x + STEM, BASE), box(x, CAP, x + STEM, CAP + 8)]
            x += 12
        elif ch == "u":
            cy = BASE - 12
            yield [box(x, XTOP, x + STEM, cy), ring(x + 12.5, cy, 12.5, 12, "bottom"),
                   box(x + 17, XTOP, x + 25, BASE)]
            x += 29
        elif ch == "m":
            yield [box(x, XTOP, x + STEM, BASE)] + arch(x, 24) + arch(x + 16, 24)


for shapes in letters():
    for y in range(H):
        for x in range(W):
            if any(s(x + 0.5, y + 0.5) for s in shapes):
                # Lighter at the top, with a slight lean so the light seems to come from the right.
                level = (y - CAP) / (BASE - CAP) * 4.3 - (x % 40) / 90
                put(x, y, dither(LETTER, level, x, y))


# --- The codename ---

for line, words in enumerate(CODENAME):
    x = 18
    for ch in words:
        for r, row in enumerate(SMALL[ch]):
            for c, bit in enumerate(row):
                if bit == "#":
                    for dy in range(2):
                        for dx in range(2):
                            put(x + c * 2 + dx, 62 + line * 16 + r * 2 + dy, TEXT)
        x += 12


def svg():
    paths = {}
    for y, row in enumerate(canvas):
        x = 0
        while x < W:
            end = x + 1
            while end < W and row[end] == row[x]:
                end += 1
            if row[x] != BG:
                paths.setdefault(row[x], []).append("M%d %dh%dv1h-%dz" % (x, y, end - x, end - x))
            x = end
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" '
           'shape-rendering="crispEdges" role="img" aria-label="%s">' % (W * SCALE, H * SCALE, W, H, ALT),
           '<rect width="%d" height="%d" fill="%s"/>' % (W, H, BG)]
    out += ['<path fill="%s" d="%s"/>' % (c, "".join(d)) for c, d in paths.items()]
    return "\n".join(out) + "\n</svg>\n"


def png():
    """The same grid, scaled up by repeating pixels."""
    raw = b""
    for row in canvas:
        line = b"\0" + b"".join(bytes.fromhex(c[1:]) * SCALE for c in row)
        raw += line * SCALE

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))

    header = struct.pack(">IIBBBBB", W * SCALE, H * SCALE, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")


def badge(label, value, color):
    """A flat two-part badge. textLength pins the text width whatever font the reader has."""
    text = [sum(3 if c in " .il" else 7 for c in t) for t in (label, value)]
    left, right = text[0] + 14, text[1] + 14
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="20" role="img" aria-label="%s: %s">\n'
        '<rect width="%d" height="20" fill="#1a1416"/><rect x="%d" width="%d" height="20" fill="%s"/>\n'
        '<g fill="#fff" font-family="Verdana,DejaVu Sans,sans-serif" font-size="11" text-anchor="middle">\n'
        '<text x="%g" y="14" textLength="%d">%s</text><text x="%g" y="14" textLength="%d">%s</text>\n'
        "</g>\n</svg>\n"
    ) % (left + right, label, value, left, left, right, color,
         left / 2, text[0], label, left + right / 2, text[1], value)


pathlib.Path("docs/badges").mkdir(exist_ok=True)
for name, parts in BADGES.items():
    pathlib.Path("docs/badges/%s.svg" % name).write_text(badge(*parts), encoding="utf-8", newline="\n")
pathlib.Path("docs/banner.svg").write_text(svg(), encoding="utf-8", newline="\n")
if len(sys.argv) > 1:
    pathlib.Path(sys.argv[1]).write_bytes(png())
print("docs/banner.svg: %d bytes" % pathlib.Path("docs/banner.svg").stat().st_size)
