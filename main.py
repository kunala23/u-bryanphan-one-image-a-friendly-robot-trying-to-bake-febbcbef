#!/usr/bin/env python3
"""One Image: A Friendly Robot Trying to Bake Bread.

A tiny, earnest kitchen robot -- chef hat askew, dusted in flour -- proudly
holds a hilariously lopsided sourdough loaf overhead: one side balloons up,
the other droops. One clean comic idea, warm uncluttered kitchen, readable
at a glance.

Pure standard library: a small scanline rasteriser draws the scene at 2x
supersampling, box-downscales to 1024x1024 for anti-aliased edges, and
encodes the PNG by hand (zlib + struct). No Pillow, no network, no assets,
so it runs anywhere Python 3 does.

Writes /output/entry.png (ENTRY_OUTPUT overrides the path for local checks).
Gate: whole PNG, 1024x1024, at most 1 MiB.
"""

import math
import os
import struct
import zlib

S = 2            # supersampling factor
W = H = 1024     # final size required by the gate
CW, CH = W * S, H * S


def hexcol(h):
    return (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16))


# Palette: warm bakery creams, teal robot, golden crust.
WALL_TOP = hexcol("#fff3da")
WALL_BOT = hexcol("#ffdcae")
ARCH = hexcol("#ffe9c4")
ARCH_EDGE = hexcol("#f4c98b")
COUNTER = hexcol("#b97a4a")
COUNTER_TOP = hexcol("#d99a5f")
SHADOW = hexcol("#c98d55")
TEAL = hexcol("#2e8b8b")
TEAL_DARK = hexcol("#1f6666")
TEAL_LIGHT = hexcol("#57b8b0")
CREAM = hexcol("#fff7ea")
FACE = hexcol("#fffdf6")
INK = hexcol("#33302e")
CHEEK = hexcol("#ffb3a0")
CRUST_DARK = hexcol("#a85f22")
CRUST = hexcol("#d98a35")
CRUST_LIGHT = hexcol("#f0b45e")
CRUMB = hexcol("#ffe3ae")
FLOUR = hexcol("#ffffff")
APRON = hexcol("#fff1d6")
APRON_EDGE = hexcol("#e8c88f")
RED = hexcol("#e4573d")
GOLD = hexcol("#f7c948")


class Canvas:
    """RGB canvas as a list of bytearray rows, drawn in 1024-space."""

    def __init__(self):
        self.rows = [bytearray(CW * 3) for _ in range(CH)]

    def span(self, y, x0, x1, col, alpha=255):
        """Fill one horizontal span (canvas pixels), optionally blended."""
        if y < 0 or y >= CH:
            return
        x0 = max(0, x0)
        x1 = min(CW - 1, x1)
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
        for y in range(int(y0 * S), int(y1 * S)):
            self.span(y, int(x0 * S), int(x1 * S) - 1, col, alpha)

    def ellipse(self, cx, cy, rx, ry, col, alpha=255):
        cy_c, ry_c = cy * S, ry * S
        for y in range(int(cy_c - ry_c), int(cy_c + ry_c) + 1):
            t = (y - cy_c) / ry_c
            if abs(t) >= 1:
                continue
            dx = rx * S * math.sqrt(1 - t * t)
            self.span(y, int(cx * S - dx), int(cx * S + dx), col, alpha)

    def circle(self, cx, cy, r, col, alpha=255):
        self.ellipse(cx, cy, r, r, col, alpha)

    def rounded_rect(self, x0, y0, x1, y1, rad, col, alpha=255):
        self.rect(x0 + rad, y0, x1 - rad, y1, col, alpha)
        self.rect(x0, y0 + rad, x1, y1 - rad, col, alpha)
        for cx, cy in ((x0 + rad, y0 + rad), (x1 - rad, y0 + rad),
                       (x0 + rad, y1 - rad), (x1 - rad, y1 - rad)):
            self.circle(cx, cy, rad, col, alpha)

    def polygon(self, pts, col, alpha=255):
        """Scanline even-odd fill; pts in 1024-space."""
        scaled = [(x * S, y * S) for x, y in pts]
        ys = [p[1] for p in scaled]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            n = len(scaled)
            for i in range(n):
                x_a, y_a = scaled[i]
                x_b, y_b = scaled[(i + 1) % n]
                if (y_a <= y < y_b) or (y_b <= y < y_a):
                    nodes.append(x_a + (y - y_a) * (x_b - x_a) / (y_b - y_a))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.span(y, int(nodes[i]), int(nodes[i + 1]), col, alpha)

    def thick_line(self, p0, p1, width, col, alpha=255):
        dist = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        steps = max(2, int(dist / 3))
        for i in range(steps + 1):
            t = i / steps
            self.circle(p0[0] + (p1[0] - p0[0]) * t,
                        p0[1] + (p1[1] - p0[1]) * t, width / 2, col, alpha)

    def polyline(self, pts, width, col, alpha=255):
        for a, b in zip(pts, pts[1:]):
            self.thick_line(a, b, width, col, alpha)

    def arc(self, cx, cy, rx, ry, a0, a1, width, col, alpha=255):
        """Thick elliptical arc; angles in degrees, 0 = right, CCW positive
        in math space, so screen y is flipped."""
        steps = max(8, int(abs(a1 - a0) / 4))
        prev = None
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            pt = (cx + rx * math.cos(a), cy - ry * math.sin(a))
            if prev is not None:
                self.thick_line(prev, pt, width, col, alpha)
            prev = pt

    def sparkle(self, cx, cy, r, col=GOLD):
        pts = []
        for i in range(8):
            ang = math.pi / 4 * i
            rad = r if i % 2 == 0 else r * 0.32
            pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
        self.polygon(pts, col)


def chaikin(pts, rounds=3):
    """Corner-cut a closed polygon into a smooth blob outline."""
    for _ in range(rounds):
        out = []
        n = len(pts)
        for i in range(n):
            a, b = pts[i], pts[(i + 1) % n]
            out.append((a[0] * 0.75 + b[0] * 0.25, a[1] * 0.75 + b[1] * 0.25))
            out.append((a[0] * 0.25 + b[0] * 0.75, a[1] * 0.25 + b[1] * 0.75))
        pts = out
    return pts


def scaled_about(pts, cx, cy, fx, fy):
    return [(cx + (x - cx) * fx, cy + (y - cy) * fy) for x, y in pts]


def draw():
    c = Canvas()

    # --- backdrop: warm wall gradient + soft arch window behind the hero ---
    for y in range(CH):
        t = y / CH
        col = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                    for i in range(3))
        c.span(y, 0, CW - 1, col)
    c.rounded_rect(212, 70, 812, 880, 300, ARCH_EDGE)
    c.rounded_rect(232, 90, 792, 880, 285, ARCH)
    # faint tile lines low on the wall, kept quiet so the hero pops
    for x in range(60, 1024, 128):
        c.rect(x, 700, x + 3, 852, ARCH_EDGE, alpha=90)
    c.rect(0, 700, 1024, 703, ARCH_EDGE, alpha=90)

    # --- counter ---
    c.rect(0, 852, 1024, 1024, COUNTER)
    c.rect(0, 852, 1024, 884, COUNTER_TOP)
    c.ellipse(512, 912, 300, 34, SHADOW, alpha=150)

    # --- the hilariously lopsided loaf, held overhead ---
    # One side balloons high (left), the other droops (right): the gag.
    loaf_pts = chaikin([
        (250, 400), (238, 300), (300, 190), (420, 118), (545, 128),
        (640, 205), (742, 262), (800, 345), (768, 428), (640, 462),
        (470, 468), (330, 448),
    ])
    c.polygon(scaled_about(loaf_pts, 520, 300, 1.035, 1.05), CRUST_DARK)
    c.polygon(loaf_pts, CRUST)
    # baked highlight on the ballooning side
    glow = chaikin([(320, 300), (350, 205), (450, 160), (545, 190),
                    (560, 280), (470, 345), (365, 345)])
    c.polygon(glow, CRUST_LIGHT, alpha=170)
    # drooping side shading
    droop = chaikin([(640, 300), (745, 320), (770, 400), (690, 445),
                     (610, 410), (600, 340)])
    c.polygon(droop, CRUST_DARK, alpha=110)
    # sourdough scoring slashes: pale crumb opening along the top, curved
    # and tapered by drawing shrinking segments -- no bright core, so they
    # read as baked cuts, not tubes
    for pts in ([(345, 245), (390, 222), (445, 208), (505, 205)],
                [(415, 308), (465, 285), (525, 274), (590, 278)],
                [(555, 222), (600, 242), (640, 270), (672, 302)]):
        c.polyline(pts, 20, CRUST_DARK, alpha=160)
        c.polyline([(x, y - 4) for x, y in pts], 13, CRUMB)
    # crust speckle for a baked finish
    for x, y in ((330, 330), (390, 380), (500, 360), (590, 330), (680, 380),
                 (450, 160), (610, 190), (290, 280), (720, 320), (540, 420)):
        c.ellipse(x, y, 9, 5, CRUST_DARK, alpha=90)
    # scattered flour dusting on the crust
    for x, y, r in ((300, 360, 16), (700, 230, 12), (610, 395, 14),
                    (430, 410, 11), (760, 380, 10)):
        c.ellipse(x, y, r * 1.7, r, FLOUR, alpha=120)

    # tray the loaf rests on, tilted with the loaf's lean
    c.polygon([(238, 470), (792, 438), (806, 462), (252, 496)], TEAL_DARK)
    c.polygon([(238, 470), (792, 438), (796, 450), (244, 482)], TEAL_LIGHT)

    # --- robot arms stretched up to the tray (drawn before the body) ---
    # segmented metal arms: teal limb, pale joint rings, elbow bolts
    c.polyline([(408, 724), (330, 600), (300, 486)], 44, TEAL)
    c.polyline([(616, 724), (700, 598), (730, 462)], 44, TEAL)
    for x, y in ((369, 662), (330, 600), (315, 543),
                 (658, 661), (700, 598), (715, 530)):
        c.circle(x, y, 23, TEAL_LIGHT)
        c.circle(x, y, 10, TEAL_DARK)
        c.circle(x, y, 4, GOLD)
    # mitten hands gripping the tray edge, dusted white
    c.circle(298, 478, 34, TEAL_LIGHT)
    c.circle(732, 454, 34, TEAL_LIGHT)
    c.circle(290, 466, 17, FLOUR, alpha=200)
    c.circle(724, 442, 17, FLOUR, alpha=200)

    # --- tiny body with apron ---
    c.rounded_rect(398, 668, 626, 884, 90, TEAL)
    c.rounded_rect(398, 668, 626, 884, 90, TEAL_DARK, alpha=0)
    c.ellipse(512, 700, 114, 46, TEAL_LIGHT, alpha=130)
    # apron
    apron = chaikin([(452, 700), (572, 700), (596, 862), (428, 862)])
    c.polygon(scaled_about(apron, 512, 790, 1.04, 1.03), APRON_EDGE)
    c.polygon(apron, APRON)
    c.rect(452, 700, 572, 722, RED)                     # neckerchief band
    c.polygon([(488, 722), (536, 722), (512, 768)], RED)
    # flour handprint on the apron: palm + four finger dots
    c.ellipse(548, 812, 20, 24, FLOUR, alpha=210)
    for dx, dy in ((-20, -30), (-7, -36), (7, -36), (20, -29)):
        c.ellipse(548 + dx, 812 + dy, 7, 12, FLOUR, alpha=210)
    # chest control panel peeking over the apron: gauge + buttons, so the
    # body reads as a machine, not a plush toy
    c.rounded_rect(462, 724, 562, 772, 14, TEAL_DARK)
    c.circle(492, 748, 15, CREAM)
    c.polyline([(492, 748), (501, 738)], 5, RED)
    c.circle(492, 748, 4, INK)
    for bx, bcol in ((526, RED), (544, GOLD)):
        c.circle(bx, 740, 7, bcol)
        c.circle(bx, 758, 7, TEAL_LIGHT)
    c.circle(442, 740, 6, TEAL_DARK)
    c.circle(582, 740, 6, TEAL_DARK)

    # feet peeking under the body, standing on the counter
    c.ellipse(452, 896, 52, 22, TEAL_DARK)
    c.ellipse(572, 896, 52, 22, TEAL_DARK)
    c.ellipse(440, 888, 30, 12, TEAL_LIGHT, alpha=160)
    c.ellipse(560, 888, 30, 12, TEAL_LIGHT, alpha=160)

    # --- head: rounded metal shell, dark screen face, earnest glow ---
    c.circle(348, 596, 34, TEAL_DARK)                   # ear caps / dials
    c.circle(676, 596, 34, TEAL_DARK)
    c.circle(348, 596, 20, TEAL_LIGHT)
    c.circle(676, 596, 20, TEAL_LIGHT)
    c.circle(348, 596, 8, GOLD)
    c.circle(676, 596, 8, GOLD)
    c.ellipse(512, 592, 166, 146, TEAL_DARK)
    c.ellipse(512, 588, 166, 146, TEAL)
    c.ellipse(470, 500, 90, 34, TEAL_LIGHT, alpha=110)  # shell highlight
    # screen face
    c.rounded_rect(388, 512, 636, 692, 78, hexcol("#173f3f"))
    c.rounded_rect(398, 522, 626, 682, 70, hexcol("#1d4d4a"))
    # panel screws in the screen corners
    for sx, sy in ((420, 544), (604, 544), (420, 660), (604, 660)):
        c.circle(sx, sy, 7, TEAL_LIGHT)
        c.polyline([(sx - 4, sy), (sx + 4, sy)], 3, TEAL_DARK)
    # flour smudge on the shell and one screen corner
    c.ellipse(408, 500, 40, 17, FLOUR, alpha=200)
    c.ellipse(618, 676, 22, 10, FLOUR, alpha=80)
    # closed, proud, happy glowing eyes (^ ^)
    glow_eye = hexcol("#aef2d8")
    c.arc(456, 612, 34, 30, 15, 165, 16, TEAL_LIGHT, alpha=120)
    c.arc(568, 612, 34, 30, 15, 165, 16, TEAL_LIGHT, alpha=120)
    c.arc(456, 612, 34, 30, 15, 165, 11, glow_eye)
    c.arc(568, 612, 34, 30, 15, 165, 11, glow_eye)
    # speaker-grille smile: a glowing arc over three grille slots
    c.arc(512, 636, 30, 25, 200, 340, 10, glow_eye)
    for gx in (492, 512, 532):
        c.rounded_rect(gx - 4, 668, gx + 4, 680, 4, TEAL_LIGHT, alpha=170)
    # rosy LED cheeks
    c.ellipse(424, 646, 26, 15, CHEEK, alpha=220)
    c.ellipse(600, 646, 26, 15, CHEEK, alpha=220)

    # --- chef hat, smaller and tilted left, squashed under the tray ---
    hat = chaikin([(402, 500), (388, 452), (428, 420), (492, 412),
                   (552, 428), (578, 462), (562, 504)])
    c.polygon(scaled_about(hat, 483, 460, 1.05, 1.07), APRON_EDGE)
    c.polygon(hat, CREAM)
    c.rounded_rect(398, 486, 568, 524, 18, CREAM)
    c.rect(398, 514, 568, 524, APRON_EDGE, alpha=170)
    c.ellipse(458, 448, 34, 15, FLOUR, alpha=220)       # flour on the hat
    # antenna with a glowing ball, poking out right of the hat
    c.polyline([(596, 500), (632, 448)], 9, TEAL_DARK)
    c.circle(638, 440, 17, GOLD)
    c.circle(632, 434, 6, FLOUR, alpha=220)
    # --- flour puffs + sparkles: the triumphant moment ---
    for x, y, r, a in ((188, 438, 34, 150), (232, 400, 23, 170),
                       (836, 408, 36, 150), (794, 362, 22, 170),
                       (162, 566, 20, 130), (864, 546, 21, 130),
                       (512, 88, 18, 140)):
        c.circle(x, y, r, FLOUR, alpha=a)
        c.circle(x + r * 0.7, y + r * 0.35, r * 0.62, FLOUR, alpha=a)
    for x, y, r in ((150, 250, 30), (880, 220, 34), (856, 660, 24),
                    (140, 700, 22), (700, 110, 22)):
        c.sparkle(x, y, r)
    # flour specks drifting down
    for x, y in ((260, 560), (760, 580), (330, 150), (690, 150),
                 (200, 640), (820, 640), (450, 90), (600, 80)):
        c.circle(x, y, 6, FLOUR, alpha=200)

    # small props on the counter: flour sack + rolling pin, kept minimal
    sack = chaikin([(118, 852), (128, 762), (168, 738), (212, 762),
                    (222, 852)])
    c.polygon(sack, hexcol("#e8d3ac"))
    c.ellipse(170, 756, 42, 16, FLOUR)
    c.circle(170, 812, 17, GOLD)
    c.polyline([(800, 862), (918, 846)], 30, hexcol("#d9a066"))
    c.polyline([(782, 865), (806, 862)], 14, COUNTER)
    c.polyline([(914, 847), (940, 843)], 14, COUNTER)

    return c


def downscale(canvas):
    """Box-downscale the 2x canvas to 1024x1024 rows."""
    out = []
    for y in range(H):
        top, bot = canvas.rows[2 * y], canvas.rows[2 * y + 1]
        row = bytearray(W * 3)
        for x in range(W):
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
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    png = encode_png(downscale(draw()))
    assert png[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    assert len(png) <= 1_048_576, f"over the 1 MiB gate: {len(png)} bytes"
    out = os.environ.get("ENTRY_OUTPUT", "/output/entry.png")
    parent = os.path.dirname(out)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(out, "wb") as fh:
        fh.write(png)
    print(f"wrote {out}: {W}x{H} PNG, {len(png)} bytes")


if __name__ == "__main__":
    main()
