#!/usr/bin/env python3
"""Wordless western standoff: robot vacuum vs one stubborn sock.

Pure stdlib rasterizer (2x supersampling) writing one PNG.
Output: $MAKEFUN_OUTPUT_DIR/entry.png if set, else /output/entry.png.
"""
import math
import os
import struct
import zlib

SS = 2
W = H = 1024
CW, CH = W * SS, H * SS
buf = bytearray(CW * CH * 3)


def C(hexs):
    return (int(hexs[1:3], 16), int(hexs[3:5], 16), int(hexs[5:7], 16))


def put(x, y, col, a=1.0):
    if 0 <= x < CW and 0 <= y < CH:
        i = (y * CW + x) * 3
        if a >= 1.0:
            buf[i], buf[i + 1], buf[i + 2] = col
        else:
            buf[i] = int(buf[i] * (1 - a) + col[0] * a)
            buf[i + 1] = int(buf[i + 1] * (1 - a) + col[1] * a)
            buf[i + 2] = int(buf[i + 2] * (1 - a) + col[2] * a)


def hline(y, x0, x1, col, a=1.0):
    y = int(round(y))
    x0, x1 = int(round(min(x0, x1))), int(round(max(x0, x1)))
    if y < 0 or y >= CH:
        return
    x0, x1 = max(0, x0), min(CW - 1, x1)
    if x1 < x0:
        return
    if a >= 1.0:
        seg = bytes(col) * (x1 - x0 + 1)
        i = (y * CW + x0) * 3
        buf[i:i + len(seg)] = seg
    else:
        for x in range(x0, x1 + 1):
            put(x, y, col, a)


def poly(pts, col, a=1.0):
    """Scanline filled polygon; pts in final-image coords."""
    p = [(x * SS, y * SS) for x, y in pts]
    ys = [q[1] for q in p]
    y0, y1 = int(math.floor(min(ys))), int(math.ceil(max(ys)))
    n = len(p)
    for y in range(max(0, y0), min(CH - 1, y1) + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            x1, yy1 = p[i]
            x2, yy2 = p[(i + 1) % n]
            if (yy1 <= yc < yy2) or (yy2 <= yc < yy1):
                xs.append(x1 + (yc - yy1) * (x2 - x1) / (yy2 - yy1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            hline(y, xs[i], xs[i + 1], col, a)


def ellipse(cx, cy, rx, ry, col, a=1.0):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    for y in range(max(0, int(cy - ry)), min(CH - 1, int(cy + ry)) + 1):
        t = (y + 0.5 - cy) / ry
        if abs(t) < 1:
            dx = rx * math.sqrt(1 - t * t)
            hline(y, cx - dx, cx + dx, col, a)


def circle(cx, cy, r, col, a=1.0):
    ellipse(cx, cy, r, r, col, a)


def line(x1, y1, x2, y2, w, col, a=1.0):
    dx, dy = x2 - x1, y2 - y1
    L = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / L * w / 2, dx / L * w / 2
    poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
          (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], col, a)
    circle(x1, y1, w / 2, col, a)
    circle(x2, y2, w / 2, col, a)


def outline_poly(pts, w, col, a=1.0):
    for i in range(len(pts)):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % len(pts)]
        line(x1, y1, x2, y2, w, col, a)


def arc(cx, cy, rx, ry, a0, a1, w, col, a=1.0):
    steps = max(12, int(abs(a1 - a0) * 40))
    prev = None
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / steps
        pt = (cx + rx * math.cos(t), cy + ry * math.sin(t))
        if prev:
            line(prev[0], prev[1], pt[0], pt[1], w, col, a)
        prev = pt


def rrect(x, y, w, h, r, col, a=1.0):
    poly([(x + r, y), (x + w - r, y), (x + w, y + r), (x + w, y + h - r),
          (x + w - r, y + h), (x + r, y + h), (x, y + h - r), (x, y + r)], col, a)
    for cx, cy in [(x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)]:
        circle(cx, cy, r, col, a)


INK = C("#2b1d16")


def scene():
    # ---- wall (warm noon gradient) ----
    top, bot = C("#f7d9a0"), C("#eebd7d")
    for y in range(int(430 * SS)):
        t = y / (430 * SS)
        col = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
        hline(y, 0, CW - 1, col)
    # sun disc glow upper-left (window light source hint)
    for r, a in [(210, 0.18), (150, 0.22), (95, 0.30)]:
        circle(150, 120, r, C("#fff3c4"), a)
    circle(150, 120, 52, C("#fff8d8"), 0.9)
    # picture frame on wall (abstract hills, no text)
    rrect(700, 70, 230, 150, 8, C("#8a5a33"))
    rrect(714, 84, 202, 122, 4, C("#bfe3ea"))
    circle(770, 122, 24, C("#ffd95e"))
    poly([(714, 206), (790, 140), (850, 206)], C("#7fae7a"))
    poly([(800, 206), (870, 150), (916, 206)], C("#5d8f66"))
    # wall clock, both hands straight up: high noon, no numerals
    circle(478, 140, 62, C("#8a5a33"))
    circle(478, 140, 52, C("#fdf6e3"))
    arc(478, 140, 52, 52, 0, math.pi * 2, 4, INK)
    for ang in range(0, 360, 30):
        t = math.radians(ang)
        line(478 + 42 * math.cos(t), 140 + 42 * math.sin(t),
             478 + 48 * math.cos(t), 140 + 48 * math.sin(t), 4, INK)
    line(478, 140, 478, 102, 7, INK)   # minute hand up
    line(478, 140, 486, 112, 9, C("#c65b4e"))  # hour hand a hair past noon
    circle(478, 140, 7, INK)
    # ---- floor ----
    poly([(0, 430), (1024, 430), (1024, 1024), (0, 1024)], C("#b5793f"))
    for i, y in enumerate(range(455, 1030, 62)):
        line(0, y, 1024, y, 3, C("#96622e"), 0.55)
    for x in range(-200, 1200, 170):
        line(x, 430, x - 90, 1024, 3, C("#96622e"), 0.35)
    poly([(0, 430), (1024, 430), (1024, 452), (0, 452)], C("#8a5a33"))
    # ---- sofa across the back ----
    rrect(60, 300, 904, 190, 42, C("#4e7d7a"))
    rrect(60, 300, 904, 190, 42, INK, 0.0)
    for x in (300, 545):
        line(x, 318, x, 470, 6, C("#3c6663"))
    rrect(92, 330, 190, 120, 30, C("#5d918c"))
    rrect(330, 330, 190, 120, 30, C("#5d918c"))
    rrect(568, 330, 190, 120, 30, C("#5d918c"))
    rrect(790, 330, 150, 120, 30, C("#e0a458"))   # cushion
    rrect(120, 360, 120, 95, 24, C("#c65b4e"))    # cushion
    rrect(40, 370, 95, 150, 38, C("#45706c"))     # arms
    rrect(889, 370, 95, 150, 38, C("#45706c"))
    poly([(60, 470), (964, 470), (964, 505), (60, 505)], C("#3c6663"))
    # ---- rug (perspective trapezoid) ----
    rug = [(150, 560), (880, 560), (985, 965), (45, 965)]
    poly(rug, C("#a63d2f"))
    outline_poly(rug, 7, INK)
    inner = [(185, 592), (848, 592), (935, 932), (98, 932)]
    poly(inner, C("#e8c98f"))
    outline_poly(inner, 4, C("#7c2d22"))
    inner2 = [(225, 628), (812, 628), (880, 895), (158, 895)]
    poly(inner2, C("#c65b4e"))
    outline_poly(inner2, 4, C("#7c2d22"))
    # rug diamonds
    for cx, cy, s in [(512, 700, 34), (320, 760, 26), (700, 760, 26),
                      (512, 845, 30), (255, 660, 20), (770, 660, 20)]:
        poly([(cx, cy - s), (cx + s * 1.5, cy), (cx, cy + s),
              (cx - s * 1.5, cy)], C("#e8c98f"), 0.85)
    # fringe along front edge
    for x in range(70, 970, 26):
        line(x, 965, x - 6, 995, 5, C("#e8c98f"))
    # ---- noon light shaft ----
    poly([(60, 60), (330, 60), (760, 965), (330, 965)], C("#fff0b8"), 0.20)
    poly([(150, 60), (300, 60), (700, 965), (470, 965)], C("#fff6cc"), 0.16)
    # potted cactus by the sofa: desert prop in the living room
    poly([(918, 520), (982, 520), (970, 585), (930, 585)], C("#b0563a"))
    outline_poly([(918, 520), (982, 520), (970, 585), (930, 585)], 5, INK)
    rrect(938, 428, 26, 96, 13, C("#4e8f5a"))
    rrect(912, 462, 18, 44, 9, C("#4e8f5a"))
    rrect(970, 450, 18, 52, 9, C("#4e8f5a"))
    line(951, 440, 951, 512, 3, C("#3a6e44"))
    circle(951, 424, 9, C("#e86a92"))
    # ---- long dramatic shadows ----
    poly([(180, 800), (430, 800), (720, 960), (320, 960)], C("#5a2c1e"), 0.45)
    poly([(700, 830), (800, 830), (975, 960), (780, 960)], C("#5a2c1e"), 0.45)
    ellipse(315, 812, 225, 42, C("#4a2418"), 0.38)
    ellipse(752, 845, 105, 26, C("#4a2418"), 0.38)

    draw_vacuum()
    draw_sock()
    draw_dust()

    # tension glint on the sight-line between the rivals' eyes
    gx, gy = 568, 688
    for ang in (0, 45, 90, 135):
        t = math.radians(ang)
        line(gx - 27 * math.cos(t), gy - 27 * math.sin(t),
             gx + 27 * math.cos(t), gy + 27 * math.sin(t), 6, C("#fff3b0"))
    circle(gx, gy, 8, C("#ffffff"))


def draw_vacuum():
    cx, cy = 315, 715
    # body: dark outline shell, then top plate
    ellipse(cx, cy + 8, 218, 108, INK)
    ellipse(cx, cy, 212, 102, C("#39424e"))          # side band
    ellipse(cx, cy - 26, 212, 88, C("#e8edf2"))      # top plate
    ellipse(cx, cy - 26, 212, 88, INK, 0.0)
    arc(cx, cy - 26, 212, 88, math.pi * 0.05, math.pi * 0.95, 6, INK)
    # front bumper strip + sensor eyes strip
    arc(cx, cy + 4, 200, 92, math.pi * 0.12, math.pi * 0.88, 16, C("#222a33"))
    for i in range(7):
        t = math.radians(35 + i * 18)
        circle(cx + 196 * math.cos(t), cy + 4 + 90 * math.sin(t), 6,
               C("#7fd4e8"))
    # top panel ring + button
    ellipse(cx - 30, cy - 38, 118, 48, C("#cfd8e2"))
    arc(cx - 30, cy - 38, 118, 48, 0, math.pi * 2, 4, C("#9fb0c0"))
    ellipse(cx - 30, cy - 40, 34, 15, C("#c65b4e"))
    arc(cx - 30, cy - 40, 34, 15, 0, math.pi * 2, 4, INK)
    # lidar turret (left of hat)
    ellipse(cx - 128, cy - 78, 44, 20, INK)
    rrect(cx - 172, cy - 118, 88, 44, 16, C("#39424e"))
    ellipse(cx - 128, cy - 116, 44, 17, C("#5b6a7a"))
    circle(cx - 128, cy - 118, 13, C("#7fd4e8"))
    circle(cx - 132, cy - 122, 4, C("#ffffff"))
    # cowboy hat tilted on top-right of the dome
    hx, hy = cx + 92, cy - 108
    ellipse(hx, hy + 16, 108, 30, INK)
    ellipse(hx, hy + 12, 104, 27, C("#a9713d"))
    poly([(hx - 58, hy + 14), (hx - 44, hy - 52), (hx + 6, hy - 66),
          (hx + 52, hy - 48), (hx + 58, hy + 14)], C("#bd8347"))
    outline_poly([(hx - 58, hy + 14), (hx - 44, hy - 52), (hx + 6, hy - 66),
                  (hx + 52, hy - 48), (hx + 58, hy + 14)], 5, INK)
    poly([(hx - 56, hy - 2), (hx + 56, hy - 2), (hx + 58, hy + 14),
          (hx - 58, hy + 14)], C("#7c2d22"))
    # angry narrowed eyes on the front, glaring right at the sock
    for ex, slant in [(cx + 62, -14), (cx + 140, -14)]:
        ellipse(ex, cy + 34, 30, 20, C("#ffffff"))
        arc(ex, cy + 34, 30, 20, 0, math.pi * 2, 5, INK)
        circle(ex + 13, cy + 36, 10, INK)
        circle(ex + 16, cy + 32, 3.5, C("#ffffff"))
        line(ex - 34, cy + 8, ex + 34, cy + 8 + slant + 22, 13, INK)  # brow
    # gritted grille mouth
    rrect(cx + 58, cy + 66, 92, 22, 10, C("#222a33"))
    for i in range(6):
        line(cx + 72 + i * 14, cy + 68, cx + 72 + i * 14, cy + 86, 4,
             C("#e8edf2"))
    # sheriff star badge pinned on the top plate
    sx, sy = cx - 108, cy - 18
    star = []
    for i in range(10):
        t = -math.pi / 2 + i * math.pi / 5
        r = 30 if i % 2 == 0 else 13
        star.append((sx + r * math.cos(t), sy + r * 0.62 * math.sin(t)))
    poly(star, C("#f2c14e"))
    outline_poly(star, 4, INK)
    circle(sx, sy, 6, C("#c98f2b"))
    # side brush: bristles splayed like a gunslinger's hovering hand
    bx, by = cx + 212, cy + 66
    circle(bx, by, 19, C("#c65b4e"))
    arc(bx, by, 19, 19, 0, math.pi * 2, 5, INK)
    for ang, ln in [(-62, 70), (-34, 86), (-6, 94), (22, 84), (50, 66)]:
        t = math.radians(ang)
        ex2, ey2 = bx + ln * math.cos(t), by + ln * math.sin(t)
        line(bx, by, ex2, ey2, 11, C("#f2c14e"))
        line(bx, by, ex2, ey2, 5, C("#c98f2b"))
        circle(ex2, ey2, 7, C("#f7d774"))
    # motion ticks by the brush (fingers twitching)
    for ang, r0, r1 in [(-42, 92, 116), (-14, 98, 124), (14, 94, 118)]:
        t = math.radians(ang)
        line(bx + r0 * math.cos(t), by + r0 * math.sin(t),
             bx + r1 * math.cos(t), by + r1 * math.sin(t), 7, INK, 0.75)
    # drive wheel peeking under the shell + vent slits on the band
    ellipse(cx - 150, cy + 92, 34, 20, C("#222a33"))
    ellipse(cx - 150, cy + 92, 16, 10, C("#5b6a7a"))
    for i in range(4):
        arc(cx - 196 + i * 6, cy + 30, 26, 44, math.pi * 0.55,
            math.pi * 0.95, 4, C("#5b6a7a"))
    # dust kicked up behind
    for px, py, r in [(120, 800, 26), (88, 772, 18), (150, 828, 20)]:
        circle(px, py, r, C("#e8d3ac"), 0.8)
        arc(px, py, r, r, 0, math.pi * 2, 4, C("#c9a86f"), 0.8)


def sock_path():
    """Upright sock silhouette: cuff top, leg, heel left, toe pointing left."""
    return [(700, 470), (788, 470), (792, 640), (800, 740), (812, 812),
            (800, 848), (700, 848), (648, 840), (632, 812), (648, 788),
            (700, 772), (694, 700), (688, 600)]


def draw_sock():
    pts = sock_path()
    poly(pts, C("#f4efe4"))
    # heel patch
    poly([(694, 700), (700, 772), (648, 788), (632, 812), (648, 840),
          (700, 848), (706, 770)], C("#e0a458"))
    # toe cap (pointing at the vacuum)
    poly([(648, 788), (700, 772), (700, 848), (648, 840), (632, 812)],
         C("#c65b4e"))
    # cuff stripes
    for i, col in enumerate(["#c65b4e", "#f4efe4", "#2e7d86", "#f4efe4",
                             "#c65b4e"]):
        y = 470 + i * 26
        poly([(699 - i, y), (789 + i * 0.4, y), (790 + i * 0.4, y + 26),
              (698 - i, y + 26)], C(col))
    # leg stripes lower
    poly([(692, 660), (796, 660), (800, 692), (693, 692)], C("#2e7d86"), 0.9)
    poly([(693, 700), (800, 700), (804, 726), (694, 726)], C("#c65b4e"), 0.9)
    outline_poly(pts, 7, INK)
    # stitched seam across the toe cap and heel
    for i in range(5):
        t = i / 4
        line(664 + 30 * t, 786 + 8 * t, 670 + 30 * t, 800 + 8 * t, 4,
             C("#fdf6e3"))
    arc(712, 806, 20, 34, math.pi * 0.6, math.pi * 1.5, 4, C("#b97a35"))
    # ribbing lines on cuff
    for x in range(712, 790, 16):
        line(x, 476, x, 596, 3, INK, 0.18)
    # defiant face: narrowed eyes glaring left, smirk
    for ex in (718, 766):
        ellipse(ex, 636, 17, 21, C("#ffffff"))
        arc(ex, 636, 17, 21, 0, math.pi * 2, 4, INK)
        circle(ex - 7, 638, 8, INK)
        circle(ex - 10, 634, 3, C("#ffffff"))
    line(696, 604, 734, 618, 11, INK)   # brows slanting down toward centre
    line(788, 604, 750, 618, 11, INK)
    arc(742, 676, 26, 14, math.pi * 0.15, math.pi * 0.75, 6, INK)  # smirk
    circle(700, 664, 10, C("#f2a49a"), 0.8)  # cheek
    # tiny arms akimbo (hands on hips)
    line(694, 700, 646, 736, 13, INK)
    line(646, 736, 688, 776, 13, INK)
    circle(688, 776, 11, C("#f4efe4"))
    arc(688, 776, 11, 11, 0, math.pi * 2, 4, INK)
    line(800, 700, 848, 736, 13, INK)
    line(848, 736, 806, 776, 13, INK)
    circle(806, 776, 11, C("#f4efe4"))
    arc(806, 776, 11, 11, 0, math.pi * 2, 4, INK)
    # sweat drop of bravado
    poly([(824, 560), (842, 596), (806, 596)], C("#7fd4e8"))
    circle(824, 594, 18, C("#7fd4e8"))
    circle(817, 588, 5, C("#ffffff"))


def draw_dust():
    # lint tumbleweed rolling between them, clear of the brush
    tx, ty = 560, 878
    for r, a0 in [(46, 0.3), (36, 1.2), (26, 2.1), (16, 0.8)]:
        arc(tx, ty, r, r * 0.92, a0, a0 + math.pi * 1.55, 6, C("#b08954"))
    for ang in (20, 80, 140, 200, 265, 325):
        t = math.radians(ang)
        line(tx, ty, tx + 48 * math.cos(t), ty + 44 * math.sin(t), 5,
             C("#c9a86f"))
    circle(tx, ty, 8, C("#8a6a3d"))
    # dust puffs trailing it
    for px, py, r in [(482, 898, 20), (446, 910, 14), (632, 900, 16),
                      (660, 912, 11)]:
        circle(px, py, r, C("#e8d3ac"), 0.85)
        arc(px, py, r, r, 0, math.pi * 2, 4, C("#c9a86f"), 0.85)
    # floating dust motes in the light shaft
    for px, py, r in [(420, 300, 5), (500, 420, 4), (380, 480, 4),
                      (580, 260, 5), (460, 180, 4), (640, 380, 4)]:
        circle(px, py, r, C("#fff6cc"), 0.9)


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        for x in range(W):
            sr = sg = sb = 0
            for dy in range(SS):
                base = ((y * SS + dy) * CW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    sr += buf[i]
                    sg += buf[i + 1]
                    sb += buf[i + 2]
            n = SS * SS
            raw += bytes((sr // n, sg // n, sb // n))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    scene()
    write_png(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
