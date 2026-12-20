#!/usr/bin/env python3
"""World's Worst Guard Dog: The Snack Heist.

Pure-stdlib wordless cartoon: a proud guard dog boosts a raccoon up to a
cookie jar on the kitchen counter. Drawn with a tiny supersampled rasterizer
(scanline polygons / ellipses / thick strokes) and written as a 1024x1024 PNG
to /output/entry.png. No third-party packages, no text anywhere in the image.
"""
import math
import os
import struct
import zlib

S = 2                      # supersampling factor
W = H = 1024
SW, SH = W * S, H * S
buf = bytearray(SW * SH * 3)

INK = (43, 32, 40)         # cartoon outline


def _span(y, x0, x1, color, alpha):
    if y < 0 or y >= SH:
        return
    x0 = max(0, int(x0)); x1 = min(SW - 1, int(x1))
    if x1 < x0:
        return
    base = (y * SW + x0) * 3
    n = x1 - x0 + 1
    if alpha >= 1.0:
        buf[base:base + n * 3] = bytes(color) * n
    else:
        r, g, b = color
        ia = 1.0 - alpha
        for i in range(base, base + n * 3, 3):
            buf[i] = int(buf[i] * ia + r * alpha)
            buf[i + 1] = int(buf[i + 1] * ia + g * alpha)
            buf[i + 2] = int(buf[i + 2] * ia + b * alpha)


def poly(points, color, alpha=1.0):
    pts = [(x * S, y * S) for x, y in points]
    ys = [p[1] for p in pts]
    y0, y1 = int(min(ys)), int(max(ys))
    edges = [(pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts))]
    for y in range(y0, y1 + 1):
        yc = y + 0.5
        xs = []
        for (ax, ay), (bx, by) in edges:
            if (ay <= yc < by) or (by <= yc < ay):
                xs.append(ax + (yc - ay) * (bx - ax) / (by - ay))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(y, xs[i], xs[i + 1], color, alpha)


def ellipse(cx, cy, rx, ry, color, rot=0.0, alpha=1.0):
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    pts = []
    for i in range(72):
        t = 2 * math.pi * i / 72
        ex, ey = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
    poly(pts, color, alpha)


def ell_o(cx, cy, rx, ry, color, rot=0.0, ow=7):
    ellipse(cx, cy, rx + ow, ry + ow, INK, rot)
    ellipse(cx, cy, rx, ry, color, rot)


def rrect(x0, y0, x1, y1, r, color, alpha=1.0):
    pts = []
    for cx, cy, start in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0),
                          (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for i in range(13):
            t = math.radians(start + 90 * i / 12)
            pts.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    poly(pts, color, alpha)


def rrect_o(x0, y0, x1, y1, r, color, ow=7):
    rrect(x0 - ow, y0 - ow, x1 + ow, y1 + ow, r + ow, INK)
    rrect(x0, y0, x1, y1, r, color)


def line(p0, p1, width, color, alpha=1.0):
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    d = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / d * width / 2, dx / d * width / 2
    poly([(p0[0] + nx, p0[1] + ny), (p1[0] + nx, p1[1] + ny),
          (p1[0] - nx, p1[1] - ny), (p0[0] - nx, p0[1] - ny)], color, alpha)
    ellipse(p0[0], p0[1], width / 2, width / 2, color, alpha=alpha)
    ellipse(p1[0], p1[1], width / 2, width / 2, color, alpha=alpha)


def stroke(points, width, color, alpha=1.0):
    for i in range(len(points) - 1):
        line(points[i], points[i + 1], width, color, alpha)


def arc(cx, cy, rx, ry, a0, a1, width, color, alpha=1.0):
    pts = []
    steps = max(8, int(abs(a1 - a0) / 6))
    for i in range(steps + 1):
        t = math.radians(a0 + (a1 - a0) * i / steps)
        pts.append((cx + rx * math.cos(t), cy + ry * math.sin(t)))
    stroke(pts, width, color, alpha)


def star(cx, cy, r, color, rot=-90):
    pts = []
    for i in range(10):
        t = math.radians(rot + 36 * i)
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(t), cy + rr * math.sin(t)))
    poly(pts, color)


def cookie(cx, cy, r, rot=0):
    ell_o(cx, cy, r, r * 0.94, (205, 140, 74), rot, ow=5)
    for dx, dy in ((-0.4, -0.25), (0.25, -0.45), (0.45, 0.2),
                   (-0.15, 0.35), (0.05, -0.05)):
        ellipse(cx + dx * r, cy + dy * r, r * 0.13, r * 0.13, (92, 52, 30))


def draw():
    # ---- kitchen backdrop -------------------------------------------------
    rrect(-10, -10, 1034, 880, 1, (255, 226, 188))          # warm wall
    ellipse(500, 470, 500, 445, (255, 242, 210))              # spotlight
    for x in range(64, 1024, 128):                            # faint tiles
        line((x, 0), (x, 860), 3, (244, 205, 160))
    for y in range(64, 860, 128):
        line((0, y), (1024, y), 3, (244, 205, 160))
    rrect(-10, 858, 1034, 1034, 1, (198, 134, 84))            # floor
    for y in (905, 955, 1005):
        line((0, y), (1024, y), 5, (168, 108, 64))
    for x in (120, 380, 640, 900):
        line((x, 858), (x - 60, 1024), 5, (168, 108, 64))

    # upper cabinets
    for x0, x1 in ((36, 300), (742, 992)):
        rrect_o(x0, 44, x1, 222, 14, (43, 128, 128))
        rrect(x0 + 18, 62, (x0 + x1) // 2 - 8, 204, 10, (54, 148, 146))
        rrect((x0 + x1) // 2 + 8, 62, x1 - 18, 204, 10, (54, 148, 146))
        ellipse((x0 + x1) // 2 - 26, 140, 9, 9, (250, 205, 92))
        ellipse((x0 + x1) // 2 + 26, 140, 9, 9, (250, 205, 92))

    # ---- counter ----------------------------------------------------------
    ellipse(790, 925, 300, 42, (120, 80, 55), alpha=0.35)     # shadow
    rrect_o(600, 600, 1030, 902, 10, (38, 118, 120))
    rrect(628, 636, 790, 866, 12, (48, 138, 138))
    rrect(818, 636, 990, 866, 12, (48, 138, 138))
    ellipse(762, 750, 10, 10, (250, 205, 92))
    ellipse(846, 750, 10, 10, (250, 205, 92))
    rrect_o(572, 552, 1030, 606, 12, (226, 170, 104))         # counter top
    line((590, 580), (1010, 580), 5, (196, 138, 80))

    # ---- cookie jar on the counter ---------------------------------------
    rrect_o(742, 296, 968, 556, 44, (214, 238, 244))
    for cx, cy, r in ((800, 492, 46), (884, 500, 50), (928, 438, 40),
                      (806, 410, 44), (892, 412, 48), (848, 348, 40),
                      (782, 342, 34), (924, 352, 36)):
        cookie(cx, cy, r)
    rrect(742, 296, 968, 556, 44, (178, 226, 238), alpha=0.30)   # glass
    for (x0, y0, x1, y1) in ((786, 296, 924, 296), (786, 556, 924, 556),
                             (742, 340, 742, 512), (968, 340, 968, 512)):
        line((x0, y0), (x1, y1), 9, INK)
    for cx, cy, a0, a1 in ((786, 340, 180, 270), (924, 340, 270, 360),
                           (924, 512, 0, 90), (786, 512, 90, 180)):
        arc(cx, cy, 44, 44, a0, a1, 9, INK)
    line((766, 340), (766, 515), 14, (255, 255, 255), alpha=0.55)  # shine
    ellipse(855, 296, 118, 30, INK)
    ellipse(855, 296, 108, 24, (150, 205, 222))
    ellipse(855, 296, 88, 17, (96, 58, 34))                   # dark opening
    # lid abandoned flat on the counter, stray cookie rolling away
    ell_o(692, 548, 50, 16, (214, 74, 74), rot=-8)
    ellipse(692, 539, 14, 10, (250, 205, 92))

    # ---- loot sack on the floor ------------------------------------------
    ellipse(735, 952, 150, 34, (120, 80, 55), alpha=0.35)
    ell_o(738, 882, 118, 82, (196, 158, 102))
    poly([(664, 836), (812, 836), (788, 782), (688, 782)], INK)
    poly([(674, 830), (802, 830), (782, 788), (694, 788)], (210, 172, 112))
    ellipse(738, 788, 58, 20, INK)
    ellipse(738, 786, 48, 15, (120, 86, 48))
    cookie(700, 768, 38, -15)
    cookie(768, 760, 42, 10)
    cookie(734, 736, 36, 30)
    rrect_o(700, 862, 776, 922, 8, (222, 190, 132), ow=5)      # stitched patch
    for px in range(708, 772, 16):
        line((px, 862), (px + 8, 862), 4, (150, 112, 66))
        line((px, 922), (px + 8, 922), 4, (150, 112, 66))
    cookie(596, 958, 34, 15)                                  # spilled loot
    cookie(888, 962, 36, -20)
    cookie(820, 985, 28, 40)

    # ---- the dog ----------------------------------------------------------
    ellipse(330, 952, 265, 40, (120, 80, 55), alpha=0.35)
    # wagging tail + motion arcs
    stroke([(195, 770), (118, 672), (102, 558)], 66, INK)
    stroke([(195, 770), (118, 672), (102, 558)], 48, (232, 164, 92))
    ellipse(102, 545, 29, 36, (255, 240, 214))
    for r in (58, 92, 126):
        arc(150, 610, r, r, 155, 232, 9, (214, 120, 70))
    # feet and body
    ell_o(228, 928, 98, 40, (232, 164, 92))
    ell_o(438, 928, 98, 40, (232, 164, 92))
    for fx in (185, 228, 395, 438):
        line((fx, 905), (fx, 932), 6, INK)
    ell_o(330, 685, 188, 232, (232, 164, 92))
    ellipse(348, 725, 126, 168, (255, 240, 214))              # belly
    # thumbs-up arm (viewer left)
    stroke([(195, 630), (118, 532)], 84, INK)
    stroke([(195, 630), (118, 532)], 64, (232, 164, 92))
    ell_o(108, 505, 50, 56, (255, 240, 214))
    stroke([(96, 484), (76, 418)], 48, INK)
    stroke([(96, 484), (76, 418)], 33, (255, 240, 214))       # thumb
    arc(112, 500, 34, 38, -60, 90, 6, INK)                    # fist crease
    # boosting arm (viewer right) - raccoon stands on this paw
    stroke([(468, 618), (598, 462)], 92, INK)
    stroke([(468, 618), (598, 462)], 70, (232, 164, 92))
    ell_o(618, 450, 88, 34, (255, 240, 214))
    for fx in (575, 618, 660):
        line((fx, 428), (fx, 452), 6, INK)
    # ears, head, eye patch
    ell_o(172, 372, 64, 132, (146, 92, 52), rot=24)
    ell_o(492, 362, 60, 122, (146, 92, 52), rot=-24)
    ell_o(330, 362, 178, 158, (240, 178, 104))
    ellipse(414, 332, 66, 74, (176, 116, 64))                 # patch
    ellipse(212, 452, 34, 22, (250, 150, 140), alpha=0.65)   # blush
    ellipse(462, 452, 34, 22, (250, 150, 140), alpha=0.65)
    # eyes looking proudly at the viewer
    for ex in (262, 408):
        ell_o(ex, 338, 36, 44, (255, 255, 255), ow=6)
        ellipse(ex + 6, 344, 17, 21, INK)
        ellipse(ex + 12, 334, 6, 7, (255, 255, 255))
    arc(262, 296, 40, 20, 205, 335, 11, INK)                  # raised brows
    arc(408, 296, 40, 20, 205, 335, 11, INK)
    # muzzle, nose, huge grin, tongue
    ell_o(338, 452, 108, 74, (255, 240, 214))
    ell_o(338, 414, 44, 31, (52, 40, 48), ow=5)
    ellipse(322, 403, 13, 8, (255, 255, 255))
    arc(338, 448, 72, 54, 18, 162, 12, INK)                   # beaming smile
    ell_o(382, 502, 31, 40, (250, 128, 150), rot=-14, ow=6)   # tongue lolling
    line((376, 478), (388, 524), 6, (214, 92, 118))
    arc(262, 452, 20, 26, 100, 230, 8, INK)                   # cheek creases
    arc(414, 452, 20, 26, -50, 80, 8, INK)
    for dx, dy in ((-72, -18), (-58, -2), (66, -16), (56, 0)):
        ellipse(338 + dx, 452 + dy, 4, 4, (176, 130, 84))     # freckles
    # guard cap, tilted, with a gold star badge
    cap = [(330 + 168 * math.cos(math.radians(a)),
            268 + 92 * math.sin(math.radians(a))) for a in range(180, 361, 6)]
    poly([(x, y - 6) for x, y in cap] + [(498, 262), (162, 262)], INK)
    poly(cap + [(492, 258), (168, 258)], (44, 62, 110))
    ell_o(462, 272, 76, 24, (34, 48, 88), rot=-7)             # brim
    star(322, 222, 30, (250, 205, 92))
    ellipse(322, 222, 7, 7, (214, 160, 60))
    # collar + star tag
    arc(338, 478, 150, 108, 25, 155, 36, (214, 74, 74))
    arc(338, 478, 150, 108, 25, 155, 36, (214, 74, 74))
    ell_o(338, 592, 34, 34, (250, 205, 92), ow=6)
    star(338, 592, 22, (214, 150, 44))
    # pride sparkles
    for sx, sy, sr in ((128, 250, 26), (548, 210, 20), (90, 360, 18)):
        star(sx, sy, sr, (250, 190, 70), rot=-90)

    # ---- the raccoon, boosted on the dog's paw ---------------------------
    # striped tail curling up behind, tapered to a dark tip
    poly([(568, 438), (512, 404), (484, 332), (482, 260), (498, 228),
          (524, 250), (532, 322), (556, 388), (614, 424)], INK)
    poly([(574, 428), (522, 398), (494, 330), (492, 264), (502, 240),
          (516, 256), (522, 324), (546, 384), (604, 416)], (142, 152, 164))
    poly([(492, 264), (502, 240), (516, 256), (519, 292), (494, 296)],
         (66, 72, 84))                                        # dark tip
    poly([(496, 338), (524, 348), (530, 372), (502, 364)], (66, 72, 84))
    poly([(528, 392), (552, 402), (570, 420), (540, 414)], (66, 72, 84))
    # legs planted on the paw platform
    stroke([(628, 420), (618, 448)], 34, INK)
    stroke([(682, 420), (690, 448)], 34, INK)
    ell_o(612, 450, 30, 15, (66, 72, 84), ow=5)
    ell_o(696, 450, 30, 15, (66, 72, 84), ow=5)
    # body
    ell_o(652, 352, 80, 98, (142, 152, 164))
    ellipse(660, 380, 50, 64, (240, 238, 228))
    # left arm clutching a cookie to its cheek
    stroke([(592, 340), (560, 302)], 44, INK)
    stroke([(592, 340), (560, 302)], 30, (142, 152, 164))
    cookie(548, 288, 34, -20)
    # right arm reaching into the jar, lifting a cookie out
    stroke([(716, 332), (800, 302), (848, 300)], 48, INK)
    stroke([(716, 332), (800, 302), (848, 300)], 33, (142, 152, 164))
    cookie(884, 262, 40, 15)
    ell_o(848, 298, 24, 20, (66, 72, 84), ow=5)
    # ears + head + cheek fur
    poly([(592, 188), (606, 118), (652, 160)], INK)
    poly([(600, 178), (610, 132), (640, 160)], (142, 152, 164))
    poly([(604, 168), (612, 142), (630, 160)], (250, 170, 170))
    poly([(742, 188), (728, 118), (682, 160)], INK)
    poly([(734, 178), (724, 132), (694, 160)], (142, 152, 164))
    poly([(730, 168), (722, 142), (704, 160)], (250, 170, 170))
    ell_o(667, 228, 92, 80, (158, 168, 180))
    poly([(582, 238), (556, 282), (596, 282)], (240, 238, 228))
    poly([(752, 238), (778, 282), (738, 282)], (240, 238, 228))
    ellipse(596, 272, 32, 28, (240, 238, 228))                # stuffed cheeks
    ellipse(738, 272, 32, 28, (240, 238, 228))
    # bandit mask + smug eyes glancing at the jar
    ellipse(667, 224, 84, 40, (52, 56, 68), rot=-4)
    for ex in (634, 702):
        ell_o(ex, 222, 18, 21, (255, 255, 255), ow=4)
        ellipse(ex + 7, 226, 8, 10, INK)
        ellipse(ex + 10, 220, 3, 3, (255, 255, 255))
        arc(ex, 216, 20, 15, 180, 360, 13, (52, 56, 68))      # heavy lids
    # muzzle + smug grin + crumbs
    ell_o(672, 272, 44, 31, (240, 238, 228), ow=5)
    ell_o(672, 258, 15, 11, (52, 40, 48), ow=4)
    arc(672, 272, 26, 18, 15, 150, 7, INK)
    for dx, dy in ((-30, 22), (34, 18), (-8, 34)):
        ellipse(672 + dx, 272 + dy, 5, 5, (176, 116, 64))
    # crumbs tumbling toward the sack
    for cx, cy, r in ((800, 620, 7), (770, 665, 6), (812, 700, 5),
                      (748, 712, 6), (700, 660, 5)):
        ellipse(cx, cy, r, r, (176, 116, 64))


def write_png(path):
    # box-downsample the supersampled buffer to 1024x1024
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        row0 = (2 * y) * SW * 3
        row1 = (2 * y + 1) * SW * 3
        for x in range(W):
            i = row0 + 6 * x
            j = row1 + 6 * x
            raw.append((buf[i] + buf[i + 3] + buf[j] + buf[j + 3]) >> 2)
            raw.append((buf[i + 1] + buf[i + 4] + buf[j + 1] + buf[j + 4]) >> 2)
            raw.append((buf[i + 2] + buf[i + 5] + buf[j + 2] + buf[j + 5]) >> 2)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    draw()
    try:
        os.makedirs("/output", exist_ok=True)
        out = "/output/entry.png"
        size = write_png(out)
    except OSError:
        out = os.path.join(os.getcwd(), "entry.png")
        size = write_png(out)
    print(f"wrote {out} {W}x{H} {size} bytes")


if __name__ == "__main__":
    main()
