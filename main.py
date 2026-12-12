#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M. -- "The 3 A.M. Barber".

v2: the broccoli has snuck out for a haircut. Its floret crown is half
wild, half freshly trimmed; a carrot barber stands on a jar with the
scissors open at the boundary, cut mini-florets falling onto the cape
and the shelf. Barber pole, mirror, striped cape, clock at 3:00, the
fridge bulb glowing against the dark, eggs asleep on the top shelf.

Standard library only. Draws with a small scanline rasterizer at 2x,
box-downsamples to 1024x1024 and writes /output/entry.png.
"""
import math
import os
import struct
import zlib

SS = 2                 # supersampling factor
W = H = 1024 * SS      # internal canvas

INK = (18, 38, 52)
NIGHT = (9, 17, 34)
WALL_TOP = (42, 102, 112)
WALL_BOT = (17, 56, 74)
SHELF = (226, 240, 236)
BULB = (255, 240, 190)
WHITE = (255, 255, 255)
CREAM = (255, 248, 228)
FLORET = (46, 148, 74)
FLORET_DK = (30, 112, 56)
FLORET_LT = (104, 196, 110)
CUT = (168, 226, 150)
STALK = (178, 224, 160)
STALK_DK = (132, 192, 118)
ORANGE = (246, 132, 46)
ORANGE_DK = (214, 96, 28)
LEAF = (58, 164, 86)
RED = (222, 64, 64)
PINK = (248, 156, 156)
GOLD = (238, 186, 84)
SILVER = (214, 228, 236)
GLASS = (188, 228, 232)
BLUE = (84, 150, 210)

canvas = [bytearray(W * 3) for _ in range(H)]


def _span(y, x0, x1, col, alpha=255):
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0))
    x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    row = canvas[y]
    if alpha >= 255:
        row[x0 * 3:(x1 + 1) * 3] = bytes(col) * (x1 - x0 + 1)
    else:
        a = alpha / 255.0
        ia = 1.0 - a
        r, g, b = col
        for x in range(x0, x1 + 1):
            i = x * 3
            row[i] = int(row[i] * ia + r * a)
            row[i + 1] = int(row[i + 1] * ia + g * a)
            row[i + 2] = int(row[i + 2] * ia + b * a)


def S(v):
    return v * SS


def rect(x0, y0, x1, y1, col, alpha=255):
    for y in range(int(S(y0)), int(S(y1)) + 1):
        _span(y, S(x0), S(x1), col, alpha)


def vgrad(x0, y0, x1, y1, top, bot, alpha=255):
    steps = max(1, int(S(y1) - S(y0)))
    for i in range(steps + 1):
        t = i / steps
        col = tuple(int(top[c] + (bot[c] - top[c]) * t) for c in range(3))
        _span(int(S(y0)) + i, S(x0), S(x1), col, alpha)


def ellipse(cx, cy, rx, ry, col, alpha=255):
    cy_s, ry_s = S(cy), S(ry)
    for y in range(int(cy_s - ry_s), int(cy_s + ry_s) + 1):
        t = (y - cy_s) / ry_s
        if abs(t) > 1:
            continue
        dx = S(rx) * math.sqrt(1 - t * t)
        _span(y, S(cx) - dx, S(cx) + dx, col, alpha)


def ring(cx, cy, rx, ry, width, col, alpha=255, a0=0.0, a1=360.0):
    steps = max(24, int(max(rx, ry) * 1.35))
    for i in range(steps + 1):
        ang = math.radians(a0 + (a1 - a0) * i / steps)
        ellipse(cx + rx * math.cos(ang), cy + ry * math.sin(ang),
                width / 2, width / 2, col, alpha)


def capsule(x0, y0, x1, y1, width, col, alpha=255):
    steps = max(8, int(math.hypot(x1 - x0, y1 - y0) * 0.85))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                width / 2, width / 2, col, alpha)


def poly(points, col, alpha=255):
    ys = [p[1] for p in points]
    for y in range(int(S(min(ys))), int(S(max(ys))) + 1):
        yy = y / SS
        xs = []
        n = len(points)
        for i in range(n):
            xa, ya = points[i]
            xb, yb = points[(i + 1) % n]
            if (ya <= yy < yb) or (yb <= yy < ya):
                xs.append(xa + (xb - xa) * (yy - ya) / (yb - ya))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(y, S(xs[i]), S(xs[i + 1]), col, alpha)


def poly_outline(points, width, col, alpha=255):
    n = len(points)
    for i in range(n):
        xa, ya = points[i]
        xb, yb = points[(i + 1) % n]
        capsule(xa, ya, xb, yb, width, col, alpha)


def rrect(x0, y0, x1, y1, r, col, alpha=255):
    rect(x0 + r, y0, x1 - r, y1, col, alpha)
    rect(x0, y0 + r, x1, y1 - r, col, alpha)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        ellipse(cx, cy, r, r, col, alpha)


def rrect_outline(x0, y0, x1, y1, r, width, col, alpha=255):
    capsule(x0 + r, y0, x1 - r, y0, width, col, alpha)
    capsule(x0 + r, y1, x1 - r, y1, width, col, alpha)
    capsule(x0, y0 + r, x0, y1 - r, width, col, alpha)
    capsule(x1, y0 + r, x1, y1 - r, width, col, alpha)
    ring(x0 + r, y0 + r, r, r, width, col, alpha, 180, 270)
    ring(x1 - r, y0 + r, r, r, width, col, alpha, 270, 360)
    ring(x1 - r, y1 - r, r, r, width, col, alpha, 0, 90)
    ring(x0 + r, y1 - r, r, r, width, col, alpha, 90, 180)


def sparkle(cx, cy, r, col=BULB, alpha=220):
    poly([(cx, cy - r), (cx + r * 0.28, cy - r * 0.28), (cx + r, cy),
          (cx + r * 0.28, cy + r * 0.28), (cx, cy + r),
          (cx - r * 0.28, cy + r * 0.28), (cx - r, cy),
          (cx - r * 0.28, cy - r * 0.28)], col, alpha)


def mini_floret(cx, cy, s=1.0):
    """A cut-off mini broccoli: pale stem, three green puffs."""
    poly([(cx - 7 * s, cy + 6 * s), (cx + 7 * s, cy + 6 * s),
          (cx + 4 * s, cy + 30 * s), (cx - 4 * s, cy + 30 * s)], STALK)
    for dx, dy, r in ((-16, 2, 17), (16, 2, 17), (0, -12, 20)):
        ellipse(cx + dx * s, cy + dy * s, (r + 4) * s, (r + 4) * s, INK)
    for dx, dy, r in ((-16, 2, 17), (16, 2, 17), (0, -12, 20)):
        ellipse(cx + dx * s, cy + dy * s, r * s, r * s, FLORET)
        ellipse(cx + (dx - 5) * s, cy + (dy - 6) * s,
                r * 0.45 * s, r * 0.45 * s, FLORET_LT)


def floret_cluster(circles):
    """Big broccoli crown: ink silhouette first, then green puffs."""
    for cx, cy, r in circles:
        ellipse(cx, cy, r + 8, r + 8, INK)
    for cx, cy, r in circles:
        ellipse(cx, cy, r, r, FLORET)
    for cx, cy, r in circles:
        ellipse(cx - r * 0.32, cy - r * 0.36, r * 0.52, r * 0.52, FLORET_LT)
        ellipse(cx + r * 0.30, cy + r * 0.34, r * 0.40, r * 0.40, FLORET_DK)
    for cx, cy, r in circles:
        for dx, dy in ((-0.45, 0.15), (0.1, -0.55), (0.5, 0.05),
                       (-0.1, 0.5), (0.35, -0.3)):
            ellipse(cx + dx * r, cy + dy * r, 5, 5, FLORET_DK, 120)


def draw():
    # ---- night kitchen + fridge interior ----
    rect(0, 0, 1024, 1024, NIGHT)
    vgrad(48, 36, 976, 988, WALL_TOP, WALL_BOT)
    rrect_outline(48, 36, 976, 988, 36, 10, (24, 70, 84))
    rect(944, 36, 976, 988, (8, 20, 38), 110)      # door edge, ajar dark

    # ---- fridge bulb + warm cone ----
    poly([(512, 112), (205, 720), (825, 720)], BULB, 40)
    ellipse(512, 100, 92, 92, BULB, 66)
    rrect(484, 48, 540, 76, 8, INK)
    ellipse(512, 100, 43, 43, (255, 250, 222))
    ring(512, 100, 43, 43, 6, INK)

    # ---- clock: 3:00, top right ----
    ellipse(862, 154, 60, 60, WHITE)
    ring(862, 154, 60, 60, 9, INK)
    for a in range(0, 360, 30):
        capsule(862 + 45 * math.cos(math.radians(a)),
                154 + 45 * math.sin(math.radians(a)),
                862 + 51 * math.cos(math.radians(a)),
                154 + 51 * math.sin(math.radians(a)), 6, INK)
    capsule(862, 154, 862, 112, 9, INK)           # minute hand up
    capsule(862, 154, 898, 154, 12, RED)          # hour hand at 3
    ellipse(862, 154, 8, 8, INK)

    # ---- top shelf: eggs asleep in their carton, top left ----
    rect(72, 272, 952, 290, SHELF)
    rect(72, 290, 952, 300, (70, 120, 124))
    for ex in (138, 208):
        ellipse(ex, 218, 38, 50, CREAM)
        ring(ex, 218, 38, 50, 6, INK)
        ring(ex - 13, 216, 9, 7, 5, INK, 255, 15, 165)
        ring(ex + 13, 216, 9, 7, 5, INK, 255, 15, 165)
        ellipse(ex, 234, 6, 8, INK)
    poly([(82, 272), (98, 236), (248, 236), (264, 272)], (196, 160, 120))
    poly_outline([(82, 272), (98, 236), (248, 236), (264, 272)], 7, INK)
    for zx, zy, zs in ((292, 196, 17), (324, 162, 24)):
        capsule(zx - zs / 2, zy - zs / 2, zx + zs / 2, zy - zs / 2, 6, BLUE)
        capsule(zx + zs / 2, zy - zs / 2, zx - zs / 2, zy + zs / 2, 6, BLUE)
        capsule(zx - zs / 2, zy + zs / 2, zx + zs / 2, zy + zs / 2, 6, BLUE)
    # dim jars sleeping on the top shelf, far right
    for jx, jw, jc in ((700, 62, (52, 110, 104)), (786, 54, (66, 96, 128))):
        rrect(jx - jw // 2, 196, jx + jw // 2, 272, 10, jc, 170)
        rect(jx - jw // 2, 196, jx + jw // 2, 212, jc, 220)

    # ---- mirror on the left wall, broccoli reflected ----
    ellipse(142, 478, 70, 124, GOLD)
    ring(142, 478, 70, 124, 8, INK)
    ellipse(142, 478, 56, 110, GLASS)
    ellipse(142, 440, 42, 40, FLORET, 200)
    ellipse(126, 424, 24, 22, FLORET_LT, 200)
    ellipse(142, 502, 26, 30, STALK, 210)
    ellipse(132, 498, 5, 7, INK)
    ellipse(152, 498, 5, 7, INK)
    ellipse(112, 420, 7, 16, WHITE, 90)            # glass shine

    # ---- barber pole, bottom left ----
    rrect(112, 646, 172, 892, 24, WHITE)
    for i, py in enumerate(range(656, 884, 44)):
        band = RED if i % 2 == 0 else BLUE
        poly([(112, py + 22), (172, py), (172, py + 22), (112, py + 44)], band)
    rrect_outline(112, 646, 172, 892, 24, 7, INK)
    ellipse(142, 640, 36, 20, GOLD)
    ring(142, 640, 36, 20, 6, INK)
    ellipse(142, 898, 40, 18, GOLD)
    ring(142, 898, 40, 18, 6, INK)

    # ---- main shelf floor ----
    rect(72, 906, 952, 926, SHELF)
    rect(72, 926, 952, 938, (70, 120, 124))
    ellipse(500, 912, 300, 24, (10, 40, 52), 110)   # chair shadow
    ellipse(832, 912, 120, 20, (10, 40, 52), 110)   # jar shadow

    # ---- barber chair behind the cape ----
    ellipse(352, 828, 44, 26, (150, 52, 60))        # armrests
    ellipse(648, 828, 44, 26, (150, 52, 60))
    ring(352, 828, 44, 26, 7, INK)
    ring(648, 828, 44, 26, 7, INK)
    rect(486, 868, 514, 922, SILVER)                # chrome pole
    capsule(420, 900, 580, 900, 13, SILVER)         # footrest
    ellipse(500, 928, 96, 20, (90, 110, 124))
    ring(500, 928, 96, 20, 6, INK)

    # ---- broccoli stalk + nervous face ----
    stalk = [(424, 548), (576, 548), (558, 724), (442, 724)]
    poly(stalk, STALK)
    poly_outline(stalk, 8, INK)
    capsule(462, 570, 458, 700, 16, STALK_DK, 120)
    # branch stems fanning from the stalk up into the crown
    for bx, by in ((356, 486), (428, 440), (500, 424), (566, 448)):
        capsule(500, 566, bx, by, 26, STALK)
    # eyes glancing right, toward the scissors
    for ex in (468, 536):
        ellipse(ex, 628, 27, 32, WHITE)
        ring(ex, 628, 27, 32, 6, INK)
        ellipse(ex + 13, 626, 11, 14, INK)
        ellipse(ex + 17, 620, 4, 5, WHITE)
    capsule(442, 582, 488, 572, 9, INK)             # raised brows
    capsule(512, 572, 558, 582, 9, INK)
    ellipse(502, 682, 15, 19, (110, 52, 48))        # small o mouth
    ellipse(502, 690, 9, 9, (240, 130, 140))
    ellipse(432, 668, 17, 10, PINK, 210)
    ellipse(572, 668, 17, 10, PINK, 210)
    # sweat drop flying off the stalk
    poly([(604, 596), (622, 630), (586, 630)], (140, 210, 245))
    ellipse(604, 628, 18, 16, (140, 210, 245))
    ring(604, 624, 17, 20, 5, INK, 255, 20, 340)

    # ---- striped barber cape ----
    cape = [(412, 706), (588, 706), (656, 882), (344, 882)]
    poly(cape, CREAM)
    for sx0, sx1 in ((452, 476), (524, 548)):
        poly([(sx0, 706), (sx1, 706), (sx1 + 12, 882), (sx0 - 12, 882)], RED)
    poly_outline(cape, 8, INK)
    rrect(434, 694, 566, 726, 15, WHITE)            # collar
    rrect_outline(434, 694, 566, 726, 15, 7, INK)
    mini_floret(428, 792, 0.8)                      # clippings on the cape
    mini_floret(586, 828, 0.7)
    ellipse(500, 806, 13, 11, FLORET)
    ellipse(462, 852, 11, 9, FLORET_LT)

    # ---- the crown: wild left, freshly trimmed right ----
    floret_cluster([(330, 452, 96), (404, 362, 108), (502, 330, 104),
                    (584, 368, 88), (300, 548, 72), (392, 520, 84),
                    (468, 500, 66), (552, 512, 58)])
    # trimmed side: shorter, paler, neat puffs
    for cx, cy, r in ((646, 428, 60), (664, 512, 54), (612, 556, 46)):
        ellipse(cx, cy, r + 8, r + 8, INK)
    for cx, cy, r in ((646, 428, 60), (664, 512, 54), (612, 556, 46)):
        ellipse(cx, cy, r, r, FLORET_LT)
        ellipse(cx - r * 0.3, cy - r * 0.34, r * 0.5, r * 0.5, CUT)
    # pale fresh-cut tips on the trimmed side
    for dy in (-40, -8, 26):
        ellipse(688, 462 + dy, 12, 12, CUT)

    # falling clippings + motion arcs by the scissors
    mini_floret(748, 348, 0.85)
    mini_floret(752, 500, 0.75)
    mini_floret(706, 586, 0.65)
    ring(712, 452, 56, 56, 6, WHITE, 150, 300, 385)

    # ---- carrot barber on his jar stool ----
    rrect(758, 798, 906, 906, 22, GLASS, 150)       # the jar he stands on
    rrect_outline(758, 798, 906, 906, 22, 8, INK)
    rect(758, 798, 906, 822, RED)
    capsule(786, 840, 786, 892, 30, FLORET_DK, 150)
    capsule(832, 836, 832, 896, 30, FLORET_DK, 150)
    capsule(876, 840, 876, 892, 28, FLORET_DK, 150)
    cx = 832
    for dx, top, lean in ((-64, 356, -26), (-24, 322, -8),
                          (16, 318, 6), (56, 348, 24)):
        base = cx + dx * 0.38
        leaf = [(base - 17, 484), (cx + dx + lean, top), (base + 17, 484)]
        poly(leaf, LEAF)
        poly_outline(leaf, 6, INK)
        capsule(cx, 478, cx + dx + lean, top + 26, 7, FLORET_DK, 160)
    body = [(cx - 68, 470), (cx + 68, 470), (cx + 20, 742), (cx, 802),
            (cx - 20, 742)]
    poly(body, ORANGE)
    poly_outline(body, 8, INK)
    for ly in (636, 692):
        capsule(cx - 34, ly, cx + 8, ly + 5, 8, ORANGE_DK)
    # white barber apron with a comb in the pocket
    apron = [(cx - 40, 626), (cx + 40, 626), (cx + 18, 758), (cx - 18, 758)]
    poly(apron, WHITE)
    poly_outline(apron, 7, INK)
    rrect(cx - 26, 700, cx + 26, 744, 8, GLASS)
    rrect_outline(cx - 26, 700, cx + 26, 744, 8, 5, INK)
    rect(cx + 8, 676, cx + 20, 716, INK)
    # face: proud wink, big grin
    ellipse(cx - 24, 540, 9, 13, INK)
    ring(cx + 26, 540, 15, 10, 7, INK, 255, 15, 165)
    ring(cx, 556, 24, 19, 8, INK, 255, 15, 165)
    ellipse(cx - 46, 568, 14, 9, PINK, 215)
    ellipse(cx + 46, 568, 14, 9, PINK, 215)
    # red bowtie
    poly([(cx, 606), (cx - 40, 588), (cx - 40, 624)], RED)
    poly([(cx, 606), (cx + 40, 588), (cx + 40, 624)], RED)
    poly_outline([(cx, 606), (cx - 40, 588), (cx - 40, 624)], 5, INK)
    poly_outline([(cx, 606), (cx + 40, 588), (cx + 40, 624)], 5, INK)
    ellipse(cx, 606, 11, 11, (176, 40, 48))
    # left arm reaching in with the scissors
    capsule(cx - 58, 612, 728, 492, 30, ORANGE)
    capsule(cx - 58, 612, 728, 492, 30, INK, 0)
    ellipse(724, 488, 19, 17, ORANGE)
    # right arm up, holding the comb
    capsule(cx + 58, 612, 916, 548, 30, ORANGE)
    ellipse(918, 544, 18, 16, ORANGE)
    rect(908, 466, 924, 552, INK)                   # comb spine
    for ty in range(472, 546, 15):
        rect(924, ty, 948, ty + 6, INK)

    # ---- the scissors, open at the trim line ----
    blade_a = [(712, 452), (606, 384), (648, 436)]
    blade_b = [(712, 452), (622, 528), (660, 456)]
    poly(blade_a, SILVER)
    poly(blade_b, SILVER)
    poly_outline(blade_a, 6, INK)
    poly_outline(blade_b, 6, INK)
    capsule(712, 452, 752, 420, 12, SILVER)         # handle shanks
    capsule(712, 452, 756, 484, 12, SILVER)
    ring(770, 412, 23, 18, 11, RED)                 # finger loops
    ring(774, 492, 23, 18, 11, RED)
    ellipse(712, 452, 11, 11, GOLD)                 # pivot screw
    ring(712, 452, 11, 11, 5, INK)
    sparkle(618, 374, 19)                           # snip glint

    # ---- clippings piled on the shelf ----
    for fx, fy, fs in ((300, 884, 0.9), (368, 892, 1.0), (440, 886, 0.85),
                       (516, 894, 0.95), (592, 888, 0.8), (656, 894, 0.7)):
        mini_floret(fx, fy, fs)
    for fx, fy in ((262, 902), (478, 904), (700, 902), (214, 896)):
        ellipse(fx, fy, 14, 10, FLORET)
        ellipse(fx - 4, fy - 4, 8, 6, FLORET_LT)

    # sparkles in the bulb glow
    for sx, sy, sr in ((262, 356, 17), (758, 300, 15), (512, 196, 14)):
        sparkle(sx, sy, sr)

    # ---- dim jars on the fridge floor ----
    for jx, jw, jc in ((170, 84, (36, 84, 96)), (330, 68, (52, 74, 104)),
                       (690, 72, (36, 88, 78)), (856, 86, (70, 72, 84))):
        rrect(jx - jw // 2, 948, jx + jw // 2, 982, 10, jc, 150)


def downsample():
    out = [bytearray(1024 * 3) for _ in range(1024)]
    for y in range(1024):
        r0, r1 = canvas[2 * y], canvas[2 * y + 1]
        orow = out[y]
        for x in range(1024):
            i, j = 6 * x, 3 * x
            orow[j] = (r0[i] + r0[i + 3] + r1[i] + r1[i + 3]) // 4
            orow[j + 1] = (r0[i + 1] + r0[i + 4] + r1[i + 1] + r1[i + 4]) // 4
            orow[j + 2] = (r0[i + 2] + r0[i + 5] + r1[i + 2] + r1[i + 5]) // 4
    return out


def write_png(path, rows):
    raw = b"".join(b"\x00" + bytes(r) for r in rows)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    draw()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path, downsample())
    print(f"{path} 1024x1024 {size} bytes")


if __name__ == "__main__":
    main()
