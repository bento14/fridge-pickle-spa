#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M. -- "Pickle Spa Night".

The pickles have turned their own jar into a spa tub: cucumber slices on
their eyes, a towel turban, a tiny drink, steam rising, a rubber duck on
the rim and a carrot attendant with a tray of fresh slices -- while the
milk and eggs sleep on the shelf above and the clock says 3:00.

Standard library only. Draws with a small scanline rasterizer at 2x,
box-downsamples to 1024x1024 and writes /output/entry.png.
"""
import math
import os
import struct
import zlib

SS = 2                 # supersampling factor
W = H = 1024 * SS      # internal canvas

INK = (23, 48, 66)
DARK = (13, 27, 48)
WALL_TOP = (196, 232, 224)
WALL_BOT = (104, 172, 172)
SHELF = (244, 251, 247)
BULB = (255, 243, 196)
BRINE_TOP = (126, 205, 168)
BRINE_BOT = (46, 140, 108)
PICKLE = (88, 179, 104)
PICKLE_DK = (52, 138, 76)
PICKLE_LT = (150, 216, 140)
CUC_RIM = (46, 145, 82)
CUC_IN = (217, 242, 192)
WHITE = (255, 255, 255)
CREAM = (255, 248, 230)
PINK = (248, 150, 150)
ORANGE = (245, 130, 48)
ORANGE_DK = (214, 96, 30)
GREEN_TOP = (62, 160, 84)
YELLOW = (252, 200, 60)
RED = (224, 72, 72)
BLUE = (84, 150, 210)
GLASS = (205, 238, 240)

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
    cy, ry = S(cy), S(ry)
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = S(rx) * math.sqrt(1 - t * t)
        _span(y, S(cx) - dx, S(cx) + dx, col, alpha)


def ring(cx, cy, rx, ry, width, col, alpha=255, a0=0.0, a1=360.0):
    # stroke an elliptical arc by stamping small discs along it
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


def face(cx, cy, scale=1.0, cucumbers=True, mouth="smile"):
    """Relaxed spa face: cucumber slices over the eyes, blissful mouth."""
    ex = 30 * scale
    if cucumbers:
        for sx in (cx - ex, cx + ex):
            ellipse(sx, cy, 27 * scale, 27 * scale, CUC_RIM)
            ring(sx, cy, 27 * scale, 27 * scale, 5 * scale, INK)
            ellipse(sx, cy, 21 * scale, 21 * scale, CUC_IN)
            for dx, dy in ((-8, -5), (8, -5), (0, 8)):
                ellipse(sx + dx * scale, cy + dy * scale,
                        4.5 * scale, 6 * scale, (170, 220, 150))
    else:  # closed happy eyes
        ring(cx - ex, cy, 16 * scale, 12 * scale, 6 * scale, INK, 255, 15, 165)
        ring(cx + ex, cy, 16 * scale, 12 * scale, 6 * scale, INK, 255, 15, 165)
    ellipse(cx - 52 * scale, cy + 34 * scale, 15 * scale, 9 * scale, PINK, 200)
    ellipse(cx + 52 * scale, cy + 34 * scale, 15 * scale, 9 * scale, PINK, 200)
    if mouth == "open":
        ellipse(cx, cy + 40 * scale, 17 * scale, 13 * scale, (120, 50, 50))
        ellipse(cx, cy + 46 * scale, 11 * scale, 7 * scale, (240, 130, 140))
    else:
        ring(cx, cy + 26 * scale, 18 * scale, 15 * scale, 6.5 * scale,
             INK, 255, 20, 160)


def steam(cx, cy, h=110, alpha=170):
    pts = []
    for i in range(41):
        t = i / 40
        pts.append((cx + 26 * math.sin(t * math.pi * 2.2), cy - h * t))
    for i in range(len(pts) - 1):
        capsule(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                15 - 7 * i / len(pts), WHITE, alpha)


def sparkle(cx, cy, r, col=BULB, alpha=230):
    poly([(cx, cy - r), (cx + r * 0.28, cy - r * 0.28), (cx + r, cy),
          (cx + r * 0.28, cy + r * 0.28), (cx, cy + r),
          (cx - r * 0.28, cy + r * 0.28), (cx - r, cy),
          (cx - r * 0.28, cy - r * 0.28)], col, alpha)


def pickle(cx, top, bottom, w=118, col=PICKLE):
    """Upright pickle body: capsule with bumps and a lighter belly."""
    capsule(cx, top + w / 2, cx, bottom - w / 2, w + 15, INK)
    capsule(cx, top + w / 2, cx, bottom - w / 2, w, col)
    capsule(cx - w * 0.16, top + w * 0.62, cx - w * 0.16, bottom - w * 0.7,
            w * 0.42, PICKLE_LT, 110)
    for dx, dy in ((-0.34, 0.30), (0.36, 0.42), (-0.30, 0.58), (0.30, 0.72)):
        ellipse(cx + dx * w, top + dy * (bottom - top), 7, 7, PICKLE_DK, 160)


def draw():
    # ---- dark kitchen + fridge interior ----
    rect(0, 0, 1024, 1024, DARK)
    vgrad(56, 40, 968, 984, WALL_TOP, WALL_BOT)
    rrect_outline(56, 40, 968, 984, 36, 10, (90, 140, 150))
    # door edge on the right, slightly ajar darkness
    rect(940, 40, 968, 984, (20, 40, 64), 90)

    # ---- fridge bulb + light cone ----
    poly([(512, 118), (250, 560), (774, 560)], BULB, 46)
    ellipse(512, 104, 86, 86, BULB, 70)
    ellipse(512, 104, 44, 44, BULB)
    rrect(486, 52, 538, 78, 8, INK)
    ellipse(512, 104, 44, 44, (255, 250, 220))
    ring(512, 104, 44, 44, 6, INK)

    # ---- clock: 3:00 ----
    ellipse(152, 168, 58, 58, WHITE)
    ring(152, 168, 58, 58, 9, INK)
    for a in range(0, 360, 30):
        capsule(152 + 44 * math.cos(math.radians(a)),
                168 + 44 * math.sin(math.radians(a)),
                152 + 50 * math.cos(math.radians(a)),
                168 + 50 * math.sin(math.radians(a)), 6, INK)
    capsule(152, 168, 152, 128, 9, INK)          # minute hand up
    capsule(152, 168, 186, 168, 11, RED)         # hour hand at 3
    ellipse(152, 168, 8, 8, INK)

    # ---- top shelf with sleepers ----
    rect(72, 300, 952, 318, SHELF)
    rect(72, 318, 952, 328, (120, 175, 170))
    # milk carton asleep
    poly([(268, 300), (268, 196), (306, 158), (344, 196), (344, 300)], WHITE)
    poly([(268, 196), (306, 158), (344, 196)], BLUE)
    poly_outline([(268, 300), (268, 196), (306, 158), (344, 196), (344, 300)],
                 7, INK)
    rect(268, 252, 344, 300, BLUE, 200)
    ring(288, 228, 11, 8, 5, INK, 255, 15, 165)
    ring(324, 228, 11, 8, 5, INK, 255, 15, 165)
    ellipse(306, 248, 7, 9, INK)
    # cheese wedge asleep
    poly([(420, 300), (560, 300), (560, 214)], (250, 196, 70))
    poly_outline([(420, 300), (560, 300), (560, 214)], 7, INK)
    for hx, hy, hr in ((505, 272, 17), (548, 240, 12), (462, 288, 10)):
        ellipse(hx, hy, hr, hr, (232, 168, 44))
    ring(520, 262, 12, 9, 5, (140, 95, 20), 255, 15, 165)
    # egg carton with three sleeping eggs
    for i, ex in enumerate((724, 800, 876)):
        ellipse(ex, 238, 40, 52, CREAM)
        ring(ex, 238, 40, 52, 6, INK)
        ring(ex - 14, 236, 9, 7, 5, INK, 255, 15, 165)
        ring(ex + 14, 236, 9, 7, 5, INK, 255, 15, 165)
        ellipse(ex, 256, 6, 8, INK)
    poly([(668, 300), (688, 256), (912, 256), (932, 300)], (196, 160, 120))
    poly_outline([(668, 300), (688, 256), (912, 256), (932, 300)], 7, INK)
    # sleepy Zzz over the shelf
    for zx, zy, zs in ((368, 168, 16), (398, 138, 22), (640, 150, 18),
                       (676, 116, 26)):
        capsule(zx - zs / 2, zy - zs / 2, zx + zs / 2, zy - zs / 2, 6, BLUE)
        capsule(zx + zs / 2, zy - zs / 2, zx - zs / 2, zy + zs / 2, 6, BLUE)
        capsule(zx - zs / 2, zy + zs / 2, zx + zs / 2, zy + zs / 2, 6, BLUE)

    # ---- main shelf surface ----
    rect(72, 856, 952, 876, SHELF)
    rect(72, 876, 952, 888, (120, 175, 170))
    ellipse(512, 862, 300, 26, (70, 130, 130), 90)   # jar shadow

    # folded towels, left of the jar
    for i, (ty, tc) in enumerate(((800, (250, 170, 190)),
                                  (762, WHITE), (724, (150, 210, 235)))):
        rrect(104, ty, 252, ty + 44, 16, tc)
        rrect_outline(104, ty, 252, ty + 44, 16, 6, INK)
        rect(104, ty + 30, 252, ty + 38, tc)
    # jar lid leaning against the towels
    ellipse(178, 706, 62, 24, RED)
    ring(178, 706, 62, 24, 7, INK)
    ellipse(178, 699, 40, 14, (240, 110, 110))

    # ---- the pickle spa jar (hot tub) ----
    jar_x0, jar_x1, rim_y, jar_bot = 282, 742, 548, 856
    # pickle lower bodies seen through the brine
    vgrad(jar_x0 + 8, rim_y + 26, jar_x1 - 8, jar_bot - 8,
          BRINE_TOP, BRINE_BOT)
    for cx in (398, 512, 626):
        capsule(cx, rim_y + 60, cx, jar_bot - 70, 104, PICKLE_DK, 150)
    # bubbles in the brine
    for bx, by, br in ((340, 640, 13), (366, 720, 9), (452, 668, 11),
                       (470, 780, 14), (560, 640, 9), (586, 748, 12),
                       (676, 676, 13), (700, 790, 9), (512, 812, 10),
                       (404, 806, 8), (640, 824, 8)):
        ring(bx, by, br, br, 5, WHITE, 170)
    # glass walls + shine
    rrect_outline(jar_x0, rim_y, jar_x1, jar_bot, 42, 11, INK)
    capsule(jar_x0 + 34, rim_y + 70, jar_x0 + 34, jar_bot - 90, 20, WHITE, 110)
    capsule(jar_x1 - 30, rim_y + 90, jar_x1 - 30, jar_bot - 130, 12, WHITE, 80)
    # brine surface foam
    for fx in range(310, 730, 34):
        ellipse(fx, rim_y + 30, 26, 15, WHITE, 235)
    ellipse(512, rim_y + 34, 222, 20, WHITE, 235)

    # ---- three spa pickles above the rim ----
    pickle(398, 392, 620, 122)
    pickle(512, 352, 620, 132)
    pickle(626, 392, 620, 122)
    # arms draped over the rim
    capsule(352, 520, 318, 580, 34, PICKLE)
    capsule(318, 580, 330, 606, 30, PICKLE)
    capsule(672, 520, 706, 580, 34, PICKLE)
    capsule(706, 580, 694, 606, 30, PICKLE)
    # towel turban on the left pickle
    ellipse(398, 398, 72, 44, WHITE)
    ring(398, 398, 72, 44, 7, INK)
    ellipse(398, 362, 30, 24, WHITE)
    ring(398, 362, 30, 24, 6, INK)
    capsule(340, 412, 456, 388, 7, (190, 215, 225))
    # faces (cucumber slices on eyes)
    face(398, 472, 1.0)
    face(512, 442, 1.12, mouth="open")
    face(626, 472, 1.0)
    # centre pickle's tiny drink
    capsule(574, 506, 648, 458, 27, PICKLE)
    poly([(634, 408), (692, 408), (680, 474), (646, 474)], (255, 214, 120))
    poly_outline([(634, 408), (692, 408), (680, 474), (646, 474)], 6, INK)
    capsule(668, 412, 698, 354, 11, RED)
    ellipse(692, 408, 20, 20, (252, 226, 92))
    ring(692, 408, 20, 20, 5, (220, 180, 40))
    ellipse(656, 466, 17, 15, PICKLE)

    # front rim of the tub + foam, over the pickle bodies
    capsule(jar_x0 + 6, rim_y + 4, jar_x1 - 6, rim_y + 4, 17, GLASS)
    capsule(jar_x0 + 6, rim_y - 5, jar_x1 - 6, rim_y - 5, 6, INK)
    capsule(jar_x0 + 6, rim_y + 13, jar_x1 - 6, rim_y + 13, 6, INK)
    for fx in range(322, 720, 38):
        ellipse(fx, rim_y + 32, 24, 12, WHITE, 225)

    # steam curls
    steam(398, 348, 40, 140)
    steam(512, 320, 44, 140)
    steam(626, 348, 40, 140)

    # rubber duck on the rim, left corner
    ellipse(300, 528, 46, 34, YELLOW)
    ellipse(268, 492, 28, 28, YELLOW)
    ring(300, 528, 46, 34, 6, INK)
    poly([(244, 492), (214, 502), (244, 514)], ORANGE)
    ellipse(262, 486, 6, 8, INK)
    ring(312, 526, 24, 15, 6, (220, 165, 35), 255, 200, 340)

    # towel draped over the rim, right side
    rrect(300, 556, 378, 700, 14, (250, 170, 190))
    rrect_outline(300, 556, 378, 700, 14, 6, INK)
    rect(300, 648, 378, 664, WHITE)
    capsule(326, 566, 326, 688, 6, (232, 140, 165))
    capsule(352, 566, 352, 688, 6, (232, 140, 165))

    # ---- carrot attendant with a tray of cucumber slices ----
    cx = 848
    for dx, ang in ((-26, -0.5), (0, 0.0), (26, 0.5)):
        capsule(cx, 548, cx + dx * 1.7, 440, 24, GREEN_TOP)
    poly([(cx - 52, 540), (cx + 52, 540), (cx + 14, 800), (cx, 856),
          (cx - 14, 800)], ORANGE)
    poly_outline([(cx - 52, 540), (cx + 52, 540), (cx + 14, 800),
                  (cx, 856), (cx - 14, 800)], 7, INK)
    for ly in (612, 668, 724):
        capsule(cx - 30 + (ly - 612) // 8, ly, cx + 6, ly + 4, 7, ORANGE_DK)
    # towel around the waist
    rrect(cx - 46, 700, cx + 46, 762, 12, WHITE)
    rrect_outline(cx - 46, 700, cx + 46, 762, 12, 6, INK)
    # face: one eye winking at the viewer, big smile
    ellipse(cx - 20, 586, 8, 11, INK)
    ring(cx + 22, 586, 13, 9, 6, INK, 255, 15, 165)
    ring(cx, 600, 20, 16, 7, INK, 255, 15, 165)
    ellipse(cx - 38, 612, 13, 8, PINK, 210)
    ellipse(cx + 38, 612, 13, 8, PINK, 210)
    # arm holding the tray out toward the jar
    capsule(cx - 44, 640, 756, 606, 26, ORANGE)
    ellipse(752, 604, 17, 15, ORANGE)
    ellipse(742, 588, 74, 16, (190, 205, 215))
    ring(742, 588, 74, 16, 6, INK)
    for sx in (706, 742, 778):
        ellipse(sx, 572, 24, 24, CUC_RIM)
        ellipse(sx, 572, 18, 18, CUC_IN)
    capsule(cx + 46, 648, cx + 76, 712, 26, ORANGE)

    # sparkles in the bulb glow
    for sx, sy, sr in ((238, 392, 20), (788, 392, 17), (512, 210, 15),
                       (150, 520, 14), (900, 500, 15)):
        sparkle(sx, sy, sr)

    # ---- below the shelf: dim jars on the fridge floor ----
    for jx, jw, jc in ((150, 86, (90, 140, 160)), (300, 70, (120, 110, 150)),
                       (700, 76, (90, 150, 130)), (850, 88, (140, 120, 110))):
        rrect(jx - jw // 2, 916, jx + jw // 2, 978, 12, jc, 130)
        rect(jx - jw // 2, 916, jx + jw // 2, 934, jc, 180)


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
