#!/usr/bin/env python3
"""Caught Red-Handed: The Guilty Cat.

Draws a single 1000x1000 PNG procedurally using only the Python standard
library (own PNG encoder via zlib/struct, supersampled 2x for anti-aliasing)
and writes it to /output/entry.png.
"""
import math
import os
import struct
import zlib

OUT_W = 1000
OUT_H = 1000
SS = 2                      # supersampling factor
W = OUT_W * SS
H = OUT_H * SS

# ---------------------------------------------------------------- palette
INK      = (74, 44, 32)     # warm dark-brown outline
WALL_TOP = (252, 231, 199)
WALL_BOT = (247, 205, 160)
WOOD     = (176, 116, 72)
WOOD_D   = (146, 90, 52)
WOOD_L   = (198, 140, 92)
RUG      = (64, 138, 138)
RUG_D    = (47, 108, 110)
CREAM    = (255, 248, 232)
ORANGE   = (243, 146, 55)
ORANGE_L = (250, 176, 92)
ORANGE_D = (203, 105, 32)
STRIPE   = (178, 84, 26)
WHITE_FUR= (255, 244, 224)
PINK     = (244, 140, 140)
PINK_D   = (222, 105, 112)
TEAL     = (38, 140, 150)
TEAL_D   = (27, 105, 116)
TEAL_L   = (96, 186, 192)
COFFEE   = (92, 52, 28)
COFFEE_L = (133, 82, 44)
COFFEE_XL= (170, 116, 70)
BLACK    = (38, 30, 28)
STEAM    = (235, 228, 218)
SUN      = (255, 205, 84)
SKY      = (174, 222, 235)
LEAF     = (92, 160, 92)

buf = bytearray(W * H * 3)


def _span(y, x0, x1, color):
    if y < 0 or y >= H:
        return
    if x0 < 0:
        x0 = 0
    if x1 >= W:
        x1 = W - 1
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    n = x1 - x0 + 1
    buf[i:i + n * 3] = bytes(color) * n


def S(v):
    return v * SS


def rect(x, y, w, h, color):
    x0, y0 = int(S(x)), int(S(y))
    x1, y1 = int(S(x + w)) - 1, int(S(y + h)) - 1
    for yy in range(y0, y1 + 1):
        _span(yy, x0, x1, color)


def ellipse(cx, cy, rx, ry, color, angle=0.0):
    cx, cy, rx, ry = S(cx), S(cy), S(rx), S(ry)
    if angle == 0.0:
        y0, y1 = int(cy - ry), int(cy + ry)
        for yy in range(y0, y1 + 1):
            t = (yy - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            _span(yy, int(cx - dx), int(cx + dx), color)
    else:
        a = math.radians(angle)
        ca, sa = math.cos(a), math.sin(a)
        ext = math.sqrt((rx * ca) ** 2 + (ry * sa) ** 2)
        exty = math.sqrt((rx * sa) ** 2 + (ry * ca) ** 2)
        # quadratic in x for each row: A x^2 + B x + C = 1
        A = (ca / rx) ** 2 + (sa / ry) ** 2
        for yy in range(int(cy - exty), int(cy + exty) + 1):
            dy = yy - cy
            B = 2 * dy * ca * sa * (1 / rx ** 2 - 1 / ry ** 2)
            C = dy * dy * ((sa / rx) ** 2 + (ca / ry) ** 2) - 1
            disc = B * B - 4 * A * C
            if disc < 0:
                continue
            sq = math.sqrt(disc)
            _span(yy, int(cx + (-B - sq) / (2 * A)),
                  int(cx + (-B + sq) / (2 * A)), color)


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def polygon(points, color):
    pts = [(S(x), S(y)) for x, y in points]
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            if (y0 <= yy < y1) or (y1 <= yy < y0):
                xs.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(yy, int(xs[i]), int(xs[i + 1]), color)


def rounded_rect(x, y, w, h, r, color):
    rect(x + r, y, w - 2 * r, h, color)
    rect(x, y + r, w, h - 2 * r, color)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        circle(cx, cy, r, color)


def line(x0, y0, x1, y1, width, color):
    dist = math.hypot(x1 - x0, y1 - y0)
    steps = max(2, int(dist * SS / max(1.0, width * SS * 0.35)))
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, width / 2, color)


def polyline(points, width, color):
    for i in range(len(points) - 1):
        line(points[i][0], points[i][1], points[i + 1][0],
             points[i + 1][1], width, color)


def bezier(p0, p1, p2, p3, width, color):
    prev = p0
    for i in range(1, 61):
        t = i / 60
        mt = 1 - t
        x = (mt ** 3 * p0[0] + 3 * mt * mt * t * p1[0] +
             3 * mt * t * t * p2[0] + t ** 3 * p3[0])
        y = (mt ** 3 * p0[1] + 3 * mt * mt * t * p1[1] +
             3 * mt * t * t * p2[1] + t ** 3 * p3[1])
        line(prev[0], prev[1], x, y, width, color)
        prev = (x, y)


def arc(cx, cy, rx, ry, a0, a1, width, color):
    steps = max(8, int(abs(a1 - a0) * max(rx, ry) / 6))
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], width, color)
        prev = p


# ------------------------------------------------------------------- font
# 5x7 bitmap glyphs (only what the captions need, plus a few spares)
FONT = {
    'A': [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    'D': ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    'E': ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    'F': ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    'H': ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    'I': [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    'M': ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    'O': [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    'R': ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    'S': [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    'W': ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    ',': [".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."],
    '.': [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    '?': [".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."],
    ' ': ["....."] * 7,
}


def text_width(s, scale, spacing):
    return len(s) * (5 * scale + spacing) - spacing


def draw_text(s, cx, y, scale, color, spacing=None):
    if spacing is None:
        spacing = scale + 2
    x = cx - text_width(s, scale, spacing) / 2
    for ch in s:
        glyph = FONT[ch]
        for row in range(7):
            for col in range(5):
                if glyph[row][col] == '#':
                    # rounded block per font pixel -> bold, friendly type
                    px = x + col * scale + scale / 2
                    py = y + row * scale + scale / 2
                    circle(px, py, scale * 0.78, color)
        x += 5 * scale + spacing


# ------------------------------------------------------------------ scene
def background():
    # wall gradient
    for yy in range(int(S(735))):
        t = yy / S(735)
        c = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                  for i in range(3))
        _span(yy, 0, W - 1, c)
    # window (top right) with morning sun
    rounded_rect(712, 52, 248, 300, 18, INK)
    rounded_rect(722, 62, 228, 280, 12, SKY)
    circle(878, 140, 44, SUN)
    circle(878, 140, 58, (255, 224, 140))
    circle(878, 140, 44, SUN)
    ellipse(790, 130, 62, 24, CREAM)
    ellipse(838, 112, 48, 20, CREAM)
    ellipse(798, 318, 74, 24, LEAF)
    ellipse(902, 326, 46, 18, (74, 140, 80))
    rect(828, 62, 12, 280, INK)
    rect(722, 196, 228, 12, INK)
    # picture frame on the wall (left, behind bubble partly)
    rounded_rect(60, 250, 150, 118, 10, WOOD_D)
    rounded_rect(72, 262, 126, 94, 6, (250, 240, 214))
    circle(112, 300, 20, SUN)
    polygon([(72, 356), (130, 300), (168, 340), (198, 312), (198, 356)],
            LEAF)
    # baseboard + wooden table/floor
    rect(0, 712, 1000, 26, CREAM)
    rect(0, 712, 1000, 6, WOOD_D)
    rect(0, 738, 1000, 262, WOOD)
    for i, yy in enumerate(range(782, 1000, 52)):
        rect(0, yy, 1000, 5, WOOD_D)
        rect(0, yy + 5, 1000, 3, WOOD_L)
    for xx in (140, 430, 700, 920):
        rect(xx, 738, 4, 44, WOOD_D)
    for xx in (280, 570, 830):
        rect(xx, 834, 4, 52, WOOD_D)
    # rug under the cat
    ellipse(400, 888, 345, 72, RUG_D)
    ellipse(400, 884, 330, 66, RUG)
    ellipse(400, 884, 268, 48, (86, 162, 158))
    ellipse(400, 884, 205, 34, RUG)


def paw_print(cx, cy, scale, angle, color):
    ellipse(cx, cy, 17 * scale, 13 * scale, color, angle)
    for dx, dy in ((-20, -13), (-7, -19), (7, -19), (20, -13)):
        a = math.radians(angle)
        x = cx + (dx * math.cos(a) - dy * math.sin(a)) * scale
        y = cy + (dx * math.sin(a) + dy * math.cos(a)) * scale
        ellipse(x, y, 6.5 * scale, 8.5 * scale, color, angle)


def coffee_spill():
    # big puddle flowing from the mug toward the viewer
    for cx, cy, rx, ry in ((812, 858, 178, 58), (700, 886, 128, 44),
                           (905, 898, 105, 40), (782, 820, 110, 34),
                           (640, 856, 62, 26)):
        ellipse(cx, cy, rx, ry, COFFEE)
    for cx, cy, rx, ry in ((800, 848, 130, 38), (712, 878, 82, 26)):
        ellipse(cx, cy, rx, ry, COFFEE_L)
    ellipse(768, 840, 62, 16, COFFEE_XL)
    ellipse(880, 884, 40, 12, COFFEE_XL)
    # splash droplets + crown spikes
    for cx, cy, r in ((612, 826, 11), (585, 862, 8), (660, 812, 7),
                      (962, 838, 12), (946, 792, 8), (700, 922, 9),
                      (845, 928, 7), (560, 905, 6)):
        circle(cx, cy, r, COFFEE)
    for x0, y0, x1, y1 in ((905, 812, 930, 772), (858, 800, 862, 756),
                           (660, 830, 632, 796)):
        line(x0, y0, x1, y1, 9, COFFEE)
        circle(x1, y1, 8, COFFEE)


def mug():
    # soft shadow
    ellipse(778, 812, 138, 26, WOOD_D)
    # handle, flipped up in the air
    arc(766, 656, 56, 46, 180, 385, 30, INK)
    arc(766, 656, 56, 46, 180, 385, 19, TEAL)
    # tipped body: base toward the cat, mouth toward the puddle
    polygon([(672, 638), (856, 684), (842, 806), (666, 766)], INK)
    polygon([(679, 647), (848, 690), (835, 798), (673, 758)], TEAL)
    polygon([(679, 647), (756, 666), (750, 780), (673, 758)], TEAL_L)
    # decorative stripe + little heart-ish dot pattern
    polygon([(706, 656), (734, 664), (728, 776), (700, 768)], CREAM)
    for cx, cy in ((786, 712), (812, 740), (782, 760)):
        circle(cx, cy, 9, CREAM)
    # base of the mug (facing the cat)
    ellipse(674, 704, 27, 62, INK, -12)
    ellipse(674, 704, 20, 54, TEAL_D, -12)
    ellipse(672, 704, 12, 39, TEAL, -12)
    # open mouth with the last of the coffee pouring out
    ellipse(846, 744, 32, 60, INK, -12)
    ellipse(846, 744, 25, 52, CREAM, -12)
    ellipse(848, 744, 18, 44, COFFEE, -12)
    bezier((856, 784), (868, 814), (860, 832), (848, 850), 20, COFFEE)
    bezier((836, 790), (820, 818), (812, 834), (806, 848), 13, COFFEE_L)


def cat():
    # drop shadow on the rug
    ellipse(398, 902, 252, 42, RUG_D)
    # tail wrapped neatly around the front, tip pointing at the evidence
    bezier((196, 800), (150, 905), (430, 945), (618, 892), 62, INK)
    bezier((196, 800), (150, 905), (430, 945), (618, 892), 48, ORANGE)
    for t in (0.55, 0.72, 0.88):
        mt = 1 - t
        x = (mt ** 3 * 196 + 3 * mt * mt * t * 150 +
             3 * mt * t * t * 430 + t ** 3 * 618)
        y = (mt ** 3 * 800 + 3 * mt * mt * t * 905 +
             3 * mt * t * t * 945 + t ** 3 * 892)
        line(x - 4, y - 24, x + 4, y + 24, 15, STRIPE)
    circle(618, 892, 25, ORANGE_L)
    # haunches + torso (sitting bolt upright, far too stiff)
    ellipse(382, 728, 238, 192, INK)
    ellipse(382, 724, 228, 183, ORANGE)
    ellipse(382, 648, 182, 216, INK)
    ellipse(382, 644, 172, 207, ORANGE)
    ellipse(382, 676, 112, 158, WHITE_FUR)          # chest / belly
    ellipse(300, 600, 66, 120, ORANGE_L)            # soft side light
    ellipse(382, 676, 112, 158, WHITE_FUR)
    # body stripes
    for x, y, a in ((196, 668, -24), (190, 724, -14), (566, 690, 20),
                    (572, 746, 12)):
        line(x - 26, y - 10, x + 26, y + 10, 15, STRIPE)
    # left front leg planted straight down
    line(302, 716, 302, 856, 72, INK)
    line(302, 716, 302, 856, 58, ORANGE)
    ellipse(302, 872, 52, 30, INK)
    ellipse(302, 870, 46, 25, ORANGE_L)
    for dx in (-18, 0, 18):
        line(302 + dx, 856, 302 + dx, 876, 5, INK)
    # right paw raised in the universal "who, me?" gesture
    line(512, 668, 598, 592, 74, INK)
    line(512, 668, 598, 592, 60, ORANGE)
    line(598, 592, 612, 506, 68, INK)
    line(598, 592, 612, 506, 54, ORANGE)
    ellipse(618, 466, 58, 64, INK)
    ellipse(618, 466, 51, 57, ORANGE_L)
    # paw pads -- one of them stained with coffee. Case closed.
    ellipse(618, 488, 26, 21, PINK)
    ellipse(618, 488, 26, 21, COFFEE)               # coffee-stained pad
    ellipse(610, 481, 12, 9, COFFEE_L)
    for dx, dy in ((-30, -34), (-10, -44), (11, -44), (30, -33)):
        ellipse(618 + dx, 466 + dy, 11, 14, PINK_D)
    circle(648, 512, 7, COFFEE)                     # drip on the wrist
    # ears, flattened sideways in alarm
    polygon([(262, 400), (142, 238), (398, 278)], INK)
    polygon([(502, 400), (624, 238), (366, 278)], INK)
    polygon([(268, 384), (168, 264), (380, 294)], ORANGE)
    polygon([(496, 384), (598, 264), (384, 294)], ORANGE)
    polygon([(272, 364), (200, 286), (342, 310)], PINK)
    polygon([(492, 364), (566, 286), (422, 310)], PINK)
    # head
    ellipse(382, 438, 212, 182, INK)
    ellipse(382, 434, 202, 173, ORANGE)
    ellipse(300, 372, 110, 76, ORANGE_L)            # forehead light
    ellipse(382, 434, 202, 173, ORANGE)
    # forehead + cheek stripes
    for x in (330, 382, 434):
        line(x, 278, x + (x - 382) // 6, 322, 14, STRIPE)
    for x, y, dx in ((196, 470, 44), (202, 516, 40), (568, 470, -44),
                     (562, 516, -40)):
        line(x, y, x + dx, y + 8, 12, STRIPE)
    # muzzle
    ellipse(330, 532, 74, 52, WHITE_FUR)
    ellipse(436, 532, 74, 52, WHITE_FUR)
    ellipse(382, 566, 58, 38, WHITE_FUR)
    # blush
    ellipse(238, 512, 34, 18, (250, 178, 150))
    ellipse(528, 512, 34, 18, (250, 178, 150))
    # raised, worried brows
    line(246, 356, 348, 330, 15, INK)
    line(420, 330, 522, 358, 15, INK)
    # eyes: head innocent, pupils sliding sideways toward the mug
    for cx in (300, 464):
        ellipse(cx, 428, 47, 54, INK)
        ellipse(cx, 428, 41, 48, (255, 255, 255))
        ellipse(cx + 24, 438, 21, 27, BLACK)        # side-eye pupils
        circle(cx + 31, 426, 8, (255, 255, 255))
        circle(cx + 17, 450, 4, (255, 255, 255))
        arc(cx, 420, 44, 50, 195, 345, 9, INK)      # upper lid line
    # nose + tiny whistling mouth (nothing to see here)
    polygon([(362, 498), (402, 498), (382, 522)], PINK_D)
    ellipse(382, 500, 22, 12, PINK)
    ellipse(340, 548, 17, 20, INK)
    ellipse(340, 548, 11, 14, (120, 62, 52))
    arc(382, 528, 44, 30, 25, 130, 7, INK)          # wobbly mouth line
    # whiskers
    for x0, y0, x1, y1 in ((268, 516, 150, 492), (266, 542, 146, 544),
                           (272, 566, 164, 596), (496, 516, 572, 498),
                           (498, 542, 576, 544), (492, 566, 568, 590)):
        line(x0, y0, x1, y1, 5, (255, 250, 238))


def speech_bubble():
    polygon([(268, 168), (356, 168), (318, 262)], INK)
    polygon([(276, 160), (348, 160), (318, 246)], CREAM)
    rounded_rect(48, 40, 486, 138, 42, INK)
    rounded_rect(56, 48, 470, 122, 36, CREAM)
    draw_text("WHO, ME?", 291, 86, 9, INK)


def caption():
    rect(0, 936, 1000, 64, INK)
    rect(0, 936, 1000, 5, SUN)
    draw_text("I WAS FRAMED.", 500, 950, 6, CREAM)


def render():
    background()
    coffee_spill()
    mug()
    cat()
    for x, top in ((662, 648), (908, 640)):
        bezier((x, 806), (x - 36, 748), (x + 36, 700), (x - 8, top),
               10, (222, 214, 206))
    paw_print(566, 914, 0.82, -16, COFFEE)
    paw_print(468, 926, 0.76, 14, COFFEE_L)
    paw_print(376, 914, 0.7, -8, COFFEE)
    speech_bubble()
    caption()
    # box downscale SS x SS -> OUT_W x OUT_H (anti-aliasing)
    out = bytearray(OUT_W * OUT_H * 3)
    for oy in range(OUT_H):
        row0 = (oy * SS) * W * 3
        row1 = (oy * SS + 1) * W * 3
        o = oy * OUT_W * 3
        for ox in range(OUT_W):
            i0 = row0 + ox * SS * 3
            i1 = row1 + ox * SS * 3
            out[o] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            out[o + 1] = (buf[i0 + 1] + buf[i0 + 4] +
                          buf[i1 + 1] + buf[i1 + 4]) >> 2
            out[o + 2] = (buf[i0 + 2] + buf[i0 + 5] +
                          buf[i1 + 2] + buf[i1 + 5]) >> 2
            o += 3
    return bytes(out)


def write_png(path, pixels):
    raw = bytearray()
    stride = OUT_W * 3
    for y in range(OUT_H):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", OUT_W, OUT_H, 8, 2,
                                         0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    pixels = render()
    override = os.environ.get("ENTRY_OUTPUT")
    if override:
        os.makedirs(os.path.dirname(os.path.abspath(override)),
                    exist_ok=True)
        write_png(override, pixels)
        return
    try:
        os.makedirs("/output", exist_ok=True)
        write_png("/output/entry.png", pixels)
    except OSError:
        # local fallback when /output is not writable (e.g. dev machine)
        os.makedirs("output", exist_ok=True)
        write_png(os.path.join("output", "entry.png"), pixels)


if __name__ == "__main__":
    main()
