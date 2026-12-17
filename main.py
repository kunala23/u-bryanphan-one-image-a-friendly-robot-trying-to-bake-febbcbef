#!/usr/bin/env python3
"""One image: a friendly robot trying to bake bread.

Authored fresh for this retry. Pure standard library: a scanline
rasteriser draws a tiny flour-dusted kitchen robot proudly holding a
hilariously lopsided sourdough loaf overhead, supersampled 2x and
box-downscaled to 1024x1024, PNG encoded by hand (zlib + struct).
Writes entry.png into MAKEFUN_OUTPUT_DIR (default /output).
"""

import math
import os
import stat
import struct
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

SS = 2
SIZE = 1024
CW = SIZE * SS


def rgb(h):
    return (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16))


WALL_A, WALL_B = rgb("#fff6e0"), rgb("#ffdfae")
ARCH, ARCH_EDGE = rgb("#ffedc9"), rgb("#f2c078")
COUNTER, COUNTER_TOP = rgb("#a96f3f"), rgb("#cf9257")
TEAL, TEAL_D, TEAL_L = rgb("#2f8f83"), rgb("#1e655c"), rgb("#5db8a9")
CREAM, INK = rgb("#fff8ec"), rgb("#2e2a26")
SCREEN, GLOW = rgb("#17403c"), rgb("#a9f0d2")
CHEEK, GOLD, RED = rgb("#ffb59d"), rgb("#f6c453"), rgb("#e4573d")
CRUST, CRUST_D, CRUST_L = rgb("#d98a35"), rgb("#a85f22"), rgb("#f2b968")
CRUMB, FLOUR = rgb("#ffe6b3"), rgb("#ffffff")
APRON, APRON_E = rgb("#fff1d6"), rgb("#e3c184")


class Canvas:
    def __init__(self):
        self.rows = [bytearray(CW * 3) for _ in range(CW)]

    def span(self, y, x0, x1, col, alpha=255):
        if y < 0 or y >= CW:
            return
        x0, x1 = max(0, x0), min(CW - 1, x1)
        if x1 < x0:
            return
        row = self.rows[y]
        r, g, b = col
        if alpha >= 255:
            row[x0 * 3:(x1 + 1) * 3] = bytes((r, g, b)) * (x1 - x0 + 1)
        else:
            inv = 255 - alpha
            for x in range(x0, x1 + 1):
                i = x * 3
                row[i] = (r * alpha + row[i] * inv) // 255
                row[i + 1] = (g * alpha + row[i + 1] * inv) // 255
                row[i + 2] = (b * alpha + row[i + 2] * inv) // 255

    def rect(self, x0, y0, x1, y1, col, alpha=255):
        for y in range(int(y0 * SS), int(y1 * SS)):
            self.span(y, int(x0 * SS), int(x1 * SS) - 1, col, alpha)

    def ellipse(self, cx, cy, rx, ry, col, alpha=255):
        for y in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
            t = (y / SS - cy) / ry
            if abs(t) >= 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.span(y, int((cx - dx) * SS), int((cx + dx) * SS), col, alpha)

    def circle(self, cx, cy, r, col, alpha=255):
        self.ellipse(cx, cy, r, r, col, alpha)

    def rrect(self, x0, y0, x1, y1, rad, col, alpha=255):
        self.rect(x0 + rad, y0, x1 - rad, y1, col, alpha)
        self.rect(x0, y0 + rad, x1, y1 - rad, col, alpha)
        for cx, cy in ((x0 + rad, y0 + rad), (x1 - rad, y0 + rad),
                       (x0 + rad, y1 - rad), (x1 - rad, y1 - rad)):
            self.circle(cx, cy, rad, col, alpha)

    def polygon(self, pts, col, alpha=255):
        scaled = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in scaled]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for i in range(len(scaled)):
                xa, ya = scaled[i]
                xb, yb = scaled[(i + 1) % len(scaled)]
                if (ya <= y < yb) or (yb <= y < ya):
                    nodes.append(xa + (y - ya) * (xb - xa) / (yb - ya))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.span(y, int(nodes[i]), int(nodes[i + 1]), col, alpha)

    def line(self, p0, p1, width, col, alpha=255):
        steps = max(2, int(math.hypot(p1[0] - p0[0], p1[1] - p0[1]) / 3))
        for i in range(steps + 1):
            t = i / steps
            self.circle(p0[0] + (p1[0] - p0[0]) * t,
                        p0[1] + (p1[1] - p0[1]) * t, width / 2, col, alpha)

    def polyline(self, pts, width, col, alpha=255):
        for a, b in zip(pts, pts[1:]):
            self.line(a, b, width, col, alpha)

    def arc(self, cx, cy, rx, ry, a0, a1, width, col, alpha=255):
        steps = max(8, int(abs(a1 - a0) / 4))
        prev = None
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            pt = (cx + rx * math.cos(a), cy - ry * math.sin(a))
            if prev is not None:
                self.line(prev, pt, width, col, alpha)
            prev = pt

    def sparkle(self, cx, cy, r):
        pts = []
        for i in range(8):
            ang = math.pi / 4 * i
            rad = r if i % 2 == 0 else r * 0.32
            pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
        self.polygon(pts, GOLD)


def smooth(pts, rounds=3):
    for _ in range(rounds):
        out = []
        for i in range(len(pts)):
            a, b = pts[i], pts[(i + 1) % len(pts)]
            out.append((a[0] * 0.75 + b[0] * 0.25, a[1] * 0.75 + b[1] * 0.25))
            out.append((a[0] * 0.25 + b[0] * 0.75, a[1] * 0.25 + b[1] * 0.75))
        pts = out
    return pts


def grow(pts, cx, cy, f):
    return [(cx + (x - cx) * f, cy + (y - cy) * f) for x, y in pts]


def draw():
    c = Canvas()
    for y in range(CW):
        t = y / CW
        col = tuple(int(WALL_A[i] + (WALL_B[i] - WALL_A[i]) * t)
                    for i in range(3))
        c.span(y, 0, CW - 1, col)
    c.rrect(200, 60, 824, 880, 300, ARCH_EDGE)
    c.rrect(222, 82, 802, 880, 285, ARCH)
    c.rect(0, 856, 1024, 1024, COUNTER)
    c.rect(0, 856, 1024, 888, COUNTER_TOP)
    c.ellipse(512, 916, 290, 32, rgb("#c98d55"), alpha=150)

    # lopsided loaf: left side balloons, right side droops
    loaf = smooth([(255, 405), (245, 300), (310, 195), (430, 122),
                   (550, 132), (645, 210), (745, 268), (798, 350),
                   (762, 430), (635, 462), (465, 468), (332, 450)])
    c.polygon(grow(loaf, 520, 300, 1.04), CRUST_D)
    c.polygon(loaf, CRUST)
    c.polygon(smooth([(325, 300), (358, 208), (455, 165), (545, 195),
                      (558, 282), (468, 345), (368, 345)]), CRUST_L, alpha=170)
    c.polygon(smooth([(642, 302), (742, 322), (766, 400), (688, 444),
                      (612, 410), (602, 342)]), CRUST_D, alpha=110)
    for pts in ([(348, 248), (395, 224), (450, 210), (508, 208)],
                [(418, 310), (468, 288), (528, 276), (590, 280)],
                [(556, 226), (602, 246), (640, 274), (670, 304)]):
        c.polyline(pts, 20, CRUST_D, alpha=160)
        c.polyline([(x, y - 4) for x, y in pts], 13, CRUMB)
    for x, y, r in ((302, 362, 16), (700, 234, 12), (612, 396, 14),
                    (432, 412, 11), (758, 382, 10)):
        c.ellipse(x, y, r * 1.7, r, FLOUR, alpha=120)
    # tilted tray
    c.polygon([(240, 472), (790, 440), (804, 464), (254, 498)], TEAL_D)
    c.polygon([(240, 472), (790, 440), (794, 452), (246, 484)], TEAL_L)

    # arms up to the tray
    c.polyline([(410, 726), (332, 602), (302, 488)], 44, TEAL)
    c.polyline([(614, 726), (698, 600), (728, 464)], 44, TEAL)
    for x, y in ((371, 664), (332, 602), (317, 545),
                 (656, 663), (698, 600), (713, 532)):
        c.circle(x, y, 23, TEAL_L)
        c.circle(x, y, 10, TEAL_D)
        c.circle(x, y, 4, GOLD)
    c.circle(300, 480, 34, TEAL_L)
    c.circle(730, 456, 34, TEAL_L)
    c.circle(292, 468, 17, FLOUR, alpha=200)
    c.circle(722, 444, 17, FLOUR, alpha=200)

    # body + apron
    c.rrect(400, 670, 624, 886, 90, TEAL)
    c.ellipse(512, 702, 112, 44, TEAL_L, alpha=130)
    apron = smooth([(454, 702), (570, 702), (594, 864), (430, 864)])
    c.polygon(grow(apron, 512, 790, 1.04), APRON_E)
    c.polygon(apron, APRON)
    c.rect(454, 702, 570, 724, RED)
    c.polygon([(490, 724), (534, 724), (512, 770)], RED)
    c.ellipse(546, 814, 20, 24, FLOUR, alpha=210)
    for dx, dy in ((-20, -30), (-7, -36), (7, -36), (20, -29)):
        c.ellipse(546 + dx, 814 + dy, 7, 12, FLOUR, alpha=210)
    c.rrect(464, 726, 560, 774, 14, TEAL_D)
    c.circle(494, 750, 15, CREAM)
    c.polyline([(494, 750), (503, 740)], 5, RED)
    c.circle(494, 750, 4, INK)
    for bx, bcol in ((526, RED), (544, GOLD)):
        c.circle(bx, 742, 7, bcol)
        c.circle(bx, 760, 7, TEAL_L)
    c.ellipse(454, 898, 52, 22, TEAL_D)
    c.ellipse(570, 898, 52, 22, TEAL_D)

    # head with screen face
    c.circle(350, 598, 34, TEAL_D)
    c.circle(674, 598, 34, TEAL_D)
    c.circle(350, 598, 20, TEAL_L)
    c.circle(674, 598, 20, TEAL_L)
    c.circle(350, 598, 8, GOLD)
    c.circle(674, 598, 8, GOLD)
    c.ellipse(512, 594, 166, 146, TEAL_D)
    c.ellipse(512, 590, 166, 146, TEAL)
    c.ellipse(468, 502, 90, 34, TEAL_L, alpha=110)
    c.rrect(390, 514, 634, 694, 78, SCREEN)
    for sx, sy in ((422, 546), (602, 546), (422, 662), (602, 662)):
        c.circle(sx, sy, 7, TEAL_L)
    c.ellipse(410, 502, 40, 17, FLOUR, alpha=200)
    c.arc(458, 614, 34, 30, 15, 165, 16, TEAL_L, alpha=120)
    c.arc(566, 614, 34, 30, 15, 165, 16, TEAL_L, alpha=120)
    c.arc(458, 614, 34, 30, 15, 165, 11, GLOW)
    c.arc(566, 614, 34, 30, 15, 165, 11, GLOW)
    c.arc(512, 638, 30, 25, 200, 340, 10, GLOW)
    c.ellipse(426, 648, 26, 15, CHEEK, alpha=220)
    c.ellipse(598, 648, 26, 15, CHEEK, alpha=220)

    # tilted chef hat + antenna
    hat = smooth([(404, 502), (390, 454), (430, 422), (494, 414),
                  (552, 430), (578, 464), (562, 506)])
    c.polygon(grow(hat, 484, 462, 1.05), APRON_E)
    c.polygon(hat, CREAM)
    c.rrect(400, 488, 566, 526, 18, CREAM)
    c.rect(400, 516, 566, 526, APRON_E, alpha=170)
    c.ellipse(460, 450, 34, 15, FLOUR, alpha=220)
    c.polyline([(594, 502), (630, 450)], 9, TEAL_D)
    c.circle(636, 442, 17, GOLD)
    c.circle(630, 436, 6, FLOUR, alpha=220)

    # flour puffs, sparkles, props
    for x, y, r, a in ((188, 440, 34, 150), (834, 410, 36, 150),
                       (162, 568, 20, 130), (862, 548, 21, 130)):
        c.circle(x, y, r, FLOUR, alpha=a)
        c.circle(x + r * 0.7, y + r * 0.35, r * 0.62, FLOUR, alpha=a)
    for x, y, r in ((150, 252, 30), (878, 222, 34), (854, 662, 24),
                    (142, 702, 22), (702, 112, 22)):
        c.sparkle(x, y, r)
    sack = smooth([(120, 856), (130, 766), (170, 742), (212, 766),
                   (222, 856)])
    c.polygon(sack, rgb("#e8d3ac"))
    c.ellipse(171, 760, 42, 16, FLOUR)
    c.circle(171, 814, 17, GOLD)
    c.polyline([(802, 864), (916, 848)], 30, rgb("#d9a066"))
    return c


def downscale(canvas):
    out = []
    for y in range(SIZE):
        top, bot = canvas.rows[2 * y], canvas.rows[2 * y + 1]
        row = bytearray(SIZE * 3)
        for x in range(SIZE):
            i, j = x * 6, x * 3
            row[j] = (top[i] + top[i + 3] + bot[i] + bot[i + 3]) // 4
            row[j + 1] = (top[i + 1] + top[i + 4] + bot[i + 1] + bot[i + 4]) // 4
            row[j + 2] = (top[i + 2] + top[i + 5] + bot[i + 2] + bot[i + 5]) // 4
        out.append(bytes(row))
    return out


def encode_png(rows):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = b"".join(b"\x00" + row for row in rows)
    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    png = encode_png(downscale(draw()))
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert len(png) <= 1_048_576, len(png)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    for name in os.listdir(out_dir):
        path = os.path.join(out_dir, name)
        if os.path.isfile(path):
            os.remove(path)
    target = os.path.join(out_dir, "entry.png")
    with open(target, "wb") as fh:
        fh.write(png)
    os.chmod(target, stat.S_IRUSR | stat.S_IWUSR | stat.S_IRGRP | stat.S_IROTH)
    print(f"wrote {target}: {SIZE}x{SIZE} PNG, {len(png)} bytes")


if __name__ == "__main__":
    main()
