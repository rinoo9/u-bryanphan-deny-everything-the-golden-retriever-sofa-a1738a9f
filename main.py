#!/usr/bin/env python3
"""Editorial cartoon: a golden retriever denies everything.

Pure standard library. A tiny rasterizer draws the scene into an RGB
framebuffer and a hand-rolled PNG encoder (zlib + CRC) writes it out.
Deterministic: same bytes on every run.
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024
BUF = bytearray(W * H * 3)

# Palette
INK = (58, 40, 30)
WALL_TOP = (246, 231, 199)
WALL_BOT = (238, 210, 166)
FLOOR = (176, 124, 84)
FLOOR_LINE = (146, 98, 62)
SOFA = (38, 122, 128)
SOFA_DARK = (27, 92, 99)
SOFA_LIGHT = (63, 148, 152)
CUSHION = (224, 122, 74)
CUSHION_DARK = (190, 94, 52)
STUFFING = (252, 250, 244)
STUFFING_SHADE = (214, 208, 194)
GOLD = (232, 168, 76)
GOLD_DARK = (196, 128, 48)
GOLD_LIGHT = (246, 200, 116)
CREAM = (252, 238, 205)
PINK = (226, 138, 138)
WHITE = (255, 255, 255)
BUBBLE = (255, 253, 247)
CAPTION_BG = (43, 36, 32)
RED = (190, 58, 48)


def px(x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        BUF[i] = color[0]
        BUF[i + 1] = color[1]
        BUF[i + 2] = color[2]


def rect(x0, y0, x1, y1, color):
    x0 = max(0, x0)
    y0 = max(0, y0)
    x1 = min(W - 1, x1)
    y1 = min(H - 1, y1)
    row = bytes(color) * (x1 - x0 + 1)
    for y in range(y0, y1 + 1):
        i = (y * W + x0) * 3
        BUF[i:i + len(row)] = row


def ellipse(cx, cy, rx, ry, color):
    for y in range(cy - ry, cy + ry + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = int(rx * math.sqrt(1 - t * t))
        rect(cx - dx, y, cx + dx, y, color)


def ellipse_outlined(cx, cy, rx, ry, fill, outline=INK, width=5):
    ellipse(cx, cy, rx, ry, outline)
    ellipse(cx, cy, rx - width, ry - width, fill)


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def rounded_rect(x0, y0, x1, y1, r, color):
    rect(x0 + r, y0, x1 - r, y1, color)
    rect(x0, y0 + r, x1, y1 - r, color)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, color)


def rounded_rect_outlined(x0, y0, x1, y1, r, fill, outline=INK, width=5):
    rounded_rect(x0, y0, x1, y1, r, outline)
    rounded_rect(x0 + width, y0 + width, x1 - width, y1 - width,
                 max(1, r - width), fill)


def poly(points, color):
    ys = [p[1] for p in points]
    y0 = max(0, min(ys))
    y1 = min(H - 1, max(ys))
    n = len(points)
    for y in range(y0, y1 + 1):
        nodes = []
        for i in range(n):
            x1, yy1 = points[i]
            x2, yy2 = points[(i + 1) % n]
            if (yy1 <= y < yy2) or (yy2 <= y < yy1):
                nodes.append(int(x1 + (y - yy1) * (x2 - x1) / (yy2 - yy1)))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            rect(nodes[i], y, nodes[i + 1], y, color)


def line(x1, y1, x2, y2, width, color):
    steps = max(abs(x2 - x1), abs(y2 - y1), 1)
    r = max(1, width // 2)
    for s in range(steps + 1):
        x = int(x1 + (x2 - x1) * s / steps)
        y = int(y1 + (y2 - y1) * s / steps)
        circle(x, y, r, color)


def poly_outlined(points, fill, outline=INK, width=6):
    poly(points, fill)
    n = len(points)
    for i in range(n):
        x1, y1 = points[i]
        x2, y2 = points[(i + 1) % n]
        line(x1, y1, x2, y2, width, outline)


def puff(cx, cy, r):
    """A cloud of cushion stuffing."""
    blobs = [(0, 0, r), (-r, r // 3, r * 2 // 3), (r, r // 3, r * 2 // 3),
             (-r // 2, -r // 2, r * 2 // 3), (r // 2, -r // 2, r * 2 // 3)]
    for dx, dy, rr in blobs:
        circle(cx + dx, cy + dy + 3, rr, STUFFING_SHADE)
    for dx, dy, rr in blobs:
        circle(cx + dx, cy + dy, rr, STUFFING)


# --- Tiny 5x7 bitmap font -------------------------------------------------
FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "X": ["#...#", ".#.#.", "..#..", "..#..", "..#..", ".#.#.", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    ".": [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    ":": [".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."],
    "'": ["..#..", "..#..", ".#...", ".....", ".....", ".....", "....."],
    " ": [".....", ".....", ".....", ".....", ".....", ".....", "....."],
}


def text_width(s, scale):
    return len(s) * 6 * scale - scale


def draw_text(cx, y, s, scale, color):
    x = cx - text_width(s, scale) // 2
    for ch in s:
        glyph = FONT.get(ch, FONT[" "])
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "#":
                    rect(x + gx * scale, y + gy * scale,
                         x + gx * scale + scale - 1,
                         y + gy * scale + scale - 1, color)
        x += 6 * scale


def draw_scene():
    # Wall with a soft vertical gradient, then the floor.
    for y in range(0, 800):
        t = y / 800
        c = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                  for i in range(3))
        rect(0, y, W - 1, y, c)
    rect(0, 800, W - 1, H - 1, FLOOR)
    for i in range(6):
        line(0, 830 + i * 34, W - 1, 818 + i * 34, 3, FLOOR_LINE)
    rect(0, 792, W - 1, 802, INK)

    # A crooked picture frame: the only other witness.
    poly_outlined([(78, 96), (286, 74), (302, 252), (94, 274)],
                  (250, 244, 224), INK, 7)
    poly([(112, 238), (176, 140), (224, 204), (252, 166), (278, 232)],
         (140, 178, 150))
    circle(238, 118, 20, (244, 196, 84))

    # Rug under the sofa.
    ellipse_outlined(512, 884, 430, 78, (172, 70, 62), INK, 5)
    ellipse(512, 884, 360, 56, (196, 96, 82))

    # Sofa: back, seat, arms, legs.
    rounded_rect_outlined(120, 392, 904, 690, 70, SOFA, INK, 7)
    rounded_rect(150, 420, 500, 640, 48, SOFA_LIGHT)
    rounded_rect(524, 420, 874, 640, 48, SOFA_DARK)
    line(512, 430, 512, 640, 6, INK)
    rounded_rect_outlined(96, 636, 928, 790, 46, SOFA, INK, 7)
    rounded_rect(126, 656, 492, 762, 34, SOFA_LIGHT)
    rounded_rect(532, 656, 898, 762, 34, SOFA_DARK)
    rounded_rect_outlined(66, 540, 196, 806, 58, SOFA_DARK, INK, 7)
    rounded_rect_outlined(828, 540, 958, 806, 58, SOFA_DARK, INK, 7)
    rect(150, 800, 186, 856, INK)
    rect(838, 800, 874, 856, INK)

    # The victim: a torn orange cushion on the right seat.
    poly_outlined([(612, 596), (806, 566), (838, 736), (640, 766)],
                  CUSHION, INK, 7)
    poly([(612, 596), (806, 566), (820, 640), (626, 668)], CUSHION_DARK)
    # The rip, gaping dark, stuffing bursting out.
    poly([(676, 624), (736, 606), (782, 656), (748, 716),
          (690, 722), (656, 674)], (70, 38, 30))
    puff(716, 656, 34)
    puff(664, 706, 24)
    puff(776, 700, 22)
    puff(724, 760, 26)
    puff(640, 782, 18)
    puff(806, 786, 16)
    # Loose threads.
    line(676, 624, 646, 596, 4, WHITE)
    line(782, 656, 816, 632, 4, WHITE)
    line(748, 716, 780, 744, 4, WHITE)

    # Tail, wagging innocently behind the left arm.
    line(238, 700, 150, 612, 44, INK)
    line(238, 700, 150, 612, 32, GOLD)
    line(176, 640, 138, 596, 30, GOLD_LIGHT)

    # Dog body, sitting upright and formal.
    ellipse_outlined(408, 632, 168, 196, GOLD, INK, 7)
    ellipse(408, 676, 104, 138, CREAM)
    # Hind paws on the seat.
    ellipse_outlined(292, 796, 72, 34, GOLD, INK, 6)
    ellipse_outlined(524, 796, 72, 34, GOLD, INK, 6)
    for tx in (268, 296, 324, 500, 528, 556):
        line(tx, 778, tx, 800, 5, INK)

    # Left front leg planted down, very composed.
    line(330, 620, 316, 772, 58, INK)
    line(330, 620, 316, 772, 44, GOLD)
    ellipse_outlined(316, 788, 46, 28, GOLD_LIGHT, INK, 6)

    # Right front leg raised in solemn denial.
    line(492, 596, 612, 452, 60, INK)
    line(492, 596, 612, 452, 46, GOLD)
    ellipse_outlined(630, 428, 52, 62, GOLD_LIGHT, INK, 6)
    ellipse(630, 448, 24, 18, PINK)
    for tx, ty in ((598, 398), (630, 388), (662, 398)):
        ellipse(tx, ty, 12, 15, PINK)

    # Head.
    ellipse_outlined(408, 372, 158, 142, GOLD, INK, 7)
    # Floppy ears.
    ellipse_outlined(272, 392, 52, 116, GOLD_DARK, INK, 6)
    ellipse_outlined(544, 392, 52, 116, GOLD_DARK, INK, 6)
    ellipse(278, 410, 28, 84, GOLD)
    ellipse(538, 410, 28, 84, GOLD)
    # Forehead highlight.
    ellipse(408, 300, 96, 52, GOLD_LIGHT)
    # Muzzle.
    ellipse_outlined(408, 448, 96, 66, CREAM, INK, 6)
    ellipse_outlined(408, 414, 34, 24, INK, INK, 3)
    ellipse(396, 406, 11, 7, (120, 104, 96))
    line(408, 438, 408, 466, 6, INK)
    # Mouth open mid-denial, stuffing still in it.
    ellipse_outlined(408, 492, 44, 26, (110, 44, 40), INK, 5)
    ellipse(408, 504, 28, 12, PINK)
    puff(368, 486, 16)
    puff(452, 478, 13)
    # Eyes glancing sideways, away from the cushion. Raised brows.
    ellipse_outlined(344, 356, 27, 31, WHITE, INK, 5)
    ellipse_outlined(472, 356, 27, 31, WHITE, INK, 5)
    circle(330, 360, 12, INK)
    circle(458, 360, 12, INK)
    circle(326, 354, 4, WHITE)
    circle(454, 354, 4, WHITE)
    line(312, 306, 368, 292, 9, INK)
    line(504, 306, 448, 292, 9, INK)
    # Blush of a dog who has never seen a cushion.
    ellipse(306, 430, 26, 14, PINK)
    ellipse(510, 430, 26, 14, PINK)
    # Stuffing worn as a hat.
    puff(408, 232, 30)
    puff(348, 252, 18)
    puff(468, 250, 17)
    puff(300, 560, 15)
    # A tell-tale trail of stuffing leads across the rug to the sofa.
    puff(700, 862, 15)
    puff(612, 888, 12)
    puff(520, 864, 10)

    # Speech bubble.
    poly_outlined([(624, 268), (692, 356), (576, 330)], BUBBLE, INK, 6)
    rounded_rect_outlined(556, 58, 982, 282, 44, BUBBLE, INK, 7)
    draw_text(769, 88, "I HAVE NEVER", 5, INK)
    draw_text(769, 144, "SEEN THAT", 5, INK)
    draw_text(769, 200, "CUSHION.", 5, RED)

    # Caption band.
    rect(0, 928, W - 1, H - 1, CAPTION_BG)
    rect(0, 928, W - 1, 934, RED)
    draw_text(512, 950, "EXHIBIT A: THE CUSHION.", 5, WHITE)
    draw_text(512, 990, "THE SUSPECT: UNAWARE.", 4, (246, 214, 150))


def png_bytes():
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw.extend(BUF[y * stride:(y + 1) * stride])

    def chunk(tag, data):
        body = tag + data
        return (struct.pack(">I", len(data)) + body +
                struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def main():
    draw_scene()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(png_bytes())
    os.chmod(path, 0o644)


if __name__ == "__main__":
    main()
