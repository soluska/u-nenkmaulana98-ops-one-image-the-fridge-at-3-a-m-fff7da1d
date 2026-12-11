#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M.

A procedural, stdlib-only drawing. The cake slice claims innocence
(halo included) while frosting footprints lead straight to it, a milk
carton detective follows the trail, and the eggs gasp as witnesses.
Rendered at 2x and box-downsampled for smooth edges.
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2  # supersampling factor


class Canvas:
    def __init__(self, w, h, ss=SS):
        self.w, self.h, self.ss = w * ss, h * ss, ss
        self.px = bytearray(self.w * self.h * 3)

    def _set(self, x, y, color, alpha=1.0):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            if alpha >= 1.0:
                self.px[i:i + 3] = bytes(color)
            else:
                for c in range(3):
                    self.px[i + c] = int(self.px[i + c] * (1 - alpha) + color[c] * alpha)

    def fill(self, color):
        self.px[:] = bytes(color) * (self.w * self.h)

    def rect(self, x0, y0, x1, y1, color, alpha=1.0):
        s = self.ss
        for y in range(int(y0 * s), int(y1 * s)):
            for x in range(int(x0 * s), int(x1 * s)):
                self._set(x, y, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        s = self.ss
        for y in range(int((cy - ry) * s), int((cy + ry) * s) + 1):
            for x in range(int((cx - rx) * s), int((cx + rx) * s) + 1):
                dx = (x / s - cx) / rx
                dy = (y / s - cy) / ry
                if dx * dx + dy * dy <= 1.0:
                    self._set(x, y, color, alpha)

    def ring(self, cx, cy, rx, ry, thick, color, alpha=1.0):
        s = self.ss
        for y in range(int((cy - ry - thick) * s), int((cy + ry + thick) * s) + 1):
            for x in range(int((cx - rx - thick) * s), int((cx + rx + thick) * s) + 1):
                dx = (x / s - cx) / rx
                dy = (y / s - cy) / ry
                d = math.sqrt(dx * dx + dy * dy)
                if abs(d - 1.0) * min(rx, ry) <= thick / 2:
                    self._set(x, y, color, alpha)

    def polygon(self, pts, color, alpha=1.0):
        s = self.ss
        ys = [p[1] for p in pts]
        xs = [p[0] for p in pts]
        for y in range(int(min(ys) * s), int(max(ys) * s) + 1):
            py = y / s
            nodes = []
            n = len(pts)
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= py < y2) or (y2 <= py < y1):
                    nodes.append(x1 + (py - y1) / (y2 - y1) * (x2 - x1))
            nodes.sort()
            for k in range(0, len(nodes) - 1, 2):
                for x in range(int(nodes[k] * s), int(nodes[k + 1] * s) + 1):
                    self._set(x, y, color, alpha)
        _ = xs

    def line(self, x1, y1, x2, y2, thick, color, alpha=1.0):
        s = self.ss
        r = thick / 2
        for y in range(int((min(y1, y2) - r - 1) * s), int((max(y1, y2) + r + 1) * s) + 1):
            for x in range(int((min(x1, x2) - r - 1) * s), int((max(x1, x2) + r + 1) * s) + 1):
                px_, py_ = x / s, y / s
                dx, dy = x2 - x1, y2 - y1
                t = max(0.0, min(1.0, ((px_ - x1) * dx + (py_ - y1) * dy) / (dx * dx + dy * dy)))
                d = math.hypot(px_ - (x1 + t * dx), py_ - (y1 + t * dy))
                if d <= r:
                    self._set(x, y, color, alpha)

    def arc(self, cx, cy, rx, ry, a0, a1, thick, color, alpha=1.0):
        steps = 90
        prev = None
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev:
                self.line(prev[0], prev[1], p[0], p[1], thick, color, alpha)
            prev = p

    def rounded_rect(self, x0, y0, x1, y1, r, color, alpha=1.0):
        self.rect(x0 + r, y0, x1 - r, y1, color, alpha)
        self.rect(x0, y0 + r, x1, y1 - r, color, alpha)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.ellipse(cx, cy, r, r, color, alpha)

    def downsample(self):
        s = self.ss
        out = bytearray(W * H * 3)
        for y in range(H):
            for x in range(W):
                for c in range(3):
                    total = 0
                    for dy in range(s):
                        base = ((y * s + dy) * self.w + x * s) * 3 + c
                        for dx in range(s):
                            total += self.px[base + dx * 3]
                    out[(y * W + x) * 3 + c] = total // (s * s)
        return bytes(out)


# palette
INK = (24, 22, 38)
WALL_DARK = (16, 34, 54)
WALL = (26, 58, 82)
WALL_LIGHT = (44, 92, 118)
SHELF = (150, 196, 214)
SHELF_DARK = (74, 116, 140)
CREAM = (255, 243, 214)
PINK = (255, 122, 168)
PINK_DARK = (232, 74, 128)
CAKE = (255, 205, 110)
CAKE_DARK = (226, 154, 66)
CHOC = (120, 66, 38)
WHITE = (252, 252, 248)
MILK_BLUE = (64, 140, 220)
YELLOW = (255, 214, 64)
RED = (235, 64, 64)
EGG = (255, 250, 238)
CARTON = (196, 140, 84)
CARTON_DARK = (150, 100, 56)


def eye(cv, cx, cy, r=13, look=(0, 0), wide=False):
    cv.ellipse(cx, cy, r, r * (1.25 if wide else 1.1), WHITE)
    cv.ellipse(cx + look[0], cy + look[1], r * 0.52, r * 0.58, INK)
    cv.ellipse(cx + look[0] + r * 0.18, cy + look[1] - r * 0.2, r * 0.16, r * 0.16, WHITE)


def draw():
    cv = Canvas(W, H)
    cv.fill(WALL_DARK)

    # fridge interior: back wall, side walls, door-frame vignette
    cv.rect(70, 40, 954, 984, WALL)
    cv.polygon([(70, 40), (150, 110), (150, 900), (70, 984)], WALL_DARK)
    cv.polygon([(954, 40), (874, 110), (874, 900), (954, 984)], WALL_DARK)
    cv.polygon([(70, 40), (954, 40), (874, 110), (150, 110)], (34, 72, 98))
    cv.rect(150, 110, 874, 900, WALL_LIGHT)

    # faint back-shelf jars (silhouettes, low contrast)
    for jx, jh, jc in ((210, 110, (58, 110, 128)), (790, 90, (58, 110, 128))):
        cv.rounded_rect(jx, 300 - jh, jx + 62, 300, 10, jc)
        cv.rect(jx + 6, 300 - jh - 16, jx + 56, 300 - jh, jc)
    cv.rect(150, 300, 874, 316, SHELF_DARK)
    cv.rect(150, 300, 874, 306, SHELF)

    # bulb + spotlight cone onto the main shelf
    cv.polygon([(512, 150), (210, 760), (814, 760)], (255, 238, 170), alpha=0.20)
    cv.polygon([(512, 150), (330, 760), (694, 760)], (255, 238, 170), alpha=0.16)
    cv.ellipse(512, 148, 90, 60, (255, 240, 180), alpha=0.35)
    cv.ellipse(512, 146, 44, 34, (255, 246, 200))
    cv.ellipse(512, 146, 44, 34, (255, 246, 200))
    cv.rect(492, 104, 532, 122, (90, 100, 116))

    # clock on wall, top right: 3:00
    cv.ellipse(796, 196, 62, 62, INK)
    cv.ellipse(796, 196, 54, 54, CREAM)
    for ang in range(0, 360, 30):
        a = math.radians(ang)
        cv.line(796 + 44 * math.cos(a), 196 + 44 * math.sin(a),
                796 + 50 * math.cos(a), 196 + 50 * math.sin(a), 4, INK)
    cv.line(796, 196, 796, 158, 8, INK)          # minute hand up
    cv.line(796, 196, 830, 196, 9, RED)          # hour hand at 3
    cv.ellipse(796, 196, 7, 7, INK)

    # main shelf: deep lit surface so the footprint trail has a floor
    cv.rect(120, 742, 904, 794, SHELF)
    cv.rect(120, 742, 904, 754, (190, 222, 236))
    cv.rect(120, 794, 904, 814, SHELF_DARK)
    cv.rect(150, 814, 874, 900, (30, 66, 92))
    # soft pool of light on shelf
    cv.ellipse(512, 748, 330, 26, (255, 240, 190), alpha=0.30)

    # ---------- empty plate + frosting footprints ----------
    cv.ellipse(318, 736, 104, 26, (210, 226, 236))
    cv.ellipse(318, 730, 104, 26, WHITE)
    cv.ellipse(318, 730, 72, 17, (224, 236, 244))
    # a few crumbs left behind
    for cx, cy in ((292, 728), (330, 734), (312, 722)):
        cv.ellipse(cx, cy, 7, 4, CAKE_DARK)
    # footprints: pink frosting soles + toes marching plate -> cake feet
    prints = [(372, 776), (448, 762), (524, 778), (596, 762)]
    for fx, fy in prints:
        cv.ellipse(fx, fy, 24, 12, PINK_DARK)
        cv.ellipse(fx - 2, fy - 2, 21, 10, PINK)
        cv.ellipse(fx - 20, fy + 3, 9, 7, PINK)  # heel
        for toe in (-13, 0, 13):
            cv.ellipse(fx + 22, fy - 4 + toe // 2, 6, 6, PINK)

    # ---------- the cake slice (center stage, "innocent") ----------
    # slice body: big wedge, tall back on the right, tip pointing left-down
    body = [(440, 698), (718, 428), (718, 712), (508, 730)]
    cv.polygon(body, CAKE)
    # layer stripes low on the wedge, leaving the face a clean field
    cv.polygon([(492, 700), (718, 616), (718, 660), (508, 722)], PINK)
    cv.polygon([(508, 722), (718, 672), (718, 712), (508, 730)], CHOC)
    cv.polygon([(440, 698), (718, 428), (718, 476), (468, 694)], CREAM)  # frosting top edge
    # dripping frosting down the tall back
    cv.rect(680, 428, 718, 712, CREAM)
    cv.ellipse(699, 540, 19, 36, CREAM)
    cv.ellipse(699, 626, 19, 28, CREAM)
    # cherry on top
    cv.line(678, 416, 706, 378, 6, (70, 130, 60))
    cv.ellipse(670, 424, 32, 30, RED)
    cv.ellipse(659, 413, 10, 8, (255, 170, 170))
    # outline hints
    cv.line(440, 698, 718, 428, 7, CAKE_DARK)
    cv.line(718, 428, 718, 712, 7, CAKE_DARK)
    cv.line(508, 730, 718, 712, 7, CAKE_DARK)

    # halo (glowing, slightly too proud of itself)
    for grow, a in ((26, 0.16), (16, 0.28), (8, 0.5)):
        cv.ring(600, 368, 84 + grow, 25 + grow // 2, 10, YELLOW, alpha=a)
    cv.ring(600, 368, 84, 25, 13, YELLOW)
    cv.ring(600, 368, 84, 25, 5, (255, 240, 170))

    # innocent face: eyes looking away, whistling mouth, frosting on chin
    eye(cv, 578, 592, 16, look=(-7, -4))
    eye(cv, 642, 574, 16, look=(-7, -4))
    cv.arc(578, 562, 21, 12, 200, 330, 6, INK)   # raised brows
    cv.arc(642, 544, 21, 12, 200, 330, 6, INK)
    cv.ellipse(610, 638, 13, 16, INK)            # whistling "o" mouth
    cv.ellipse(610, 638, 6, 8, (90, 40, 50))
    # frosting smeared around mouth and chin -- the giveaway
    cv.ellipse(590, 656, 21, 12, PINK)
    cv.ellipse(632, 654, 19, 11, PINK)
    cv.ellipse(610, 672, 25, 13, PINK)
    cv.ellipse(610, 692, 10, 14, PINK)
    # rosy cheeks
    cv.ellipse(550, 630, 17, 11, PINK, alpha=0.65)
    cv.ellipse(668, 612, 17, 11, PINK, alpha=0.65)
    # little arms: shrugging, palms up ("who, me?")
    cv.line(516, 650, 450, 600, 13, CAKE_DARK)
    cv.ellipse(444, 596, 15, 12, CREAM)
    cv.line(718, 626, 772, 580, 13, CAKE_DARK)
    cv.ellipse(778, 576, 15, 12, CREAM)
    # tiny feet in frosting
    cv.ellipse(566, 730, 27, 11, PINK)
    cv.ellipse(664, 726, 27, 11, PINK)

    # ---------- milk carton detective (left) ----------
    # shadow
    cv.ellipse(212, 746, 86, 15, (20, 44, 64), alpha=0.55)
    # carton body + gable
    cv.polygon([(150, 470), (212, 408), (274, 470)], MILK_BLUE)
    cv.rect(150, 470, 274, 742, WHITE)
    cv.polygon([(150, 470), (212, 408), (274, 470), (274, 500), (150, 500)], MILK_BLUE)
    cv.rect(150, 640, 274, 742, MILK_BLUE)
    cv.ellipse(212, 694, 34, 30, WHITE)  # label badge, no text
    cv.ellipse(212, 694, 22, 19, MILK_BLUE)
    # detective hat brim over the gable
    cv.ellipse(212, 452, 96, 20, (96, 70, 48))
    cv.polygon([(162, 452), (176, 398), (248, 398), (262, 452)], (120, 88, 58))
    cv.rect(168, 430, 256, 448, (70, 50, 34))
    # suspicious squint, eyes locked on the footprints
    cv.line(172, 540, 202, 552, 8, INK)
    cv.line(252, 540, 222, 552, 8, INK)
    eye(cv, 188, 572, 14, look=(7, 5))
    eye(cv, 236, 572, 14, look=(7, 5))
    cv.line(188, 616, 236, 616, 8, INK)  # flat, unimpressed mouth
    # arm holding magnifying glass over the footprint trail
    cv.line(268, 640, 348, 690, 15, MILK_BLUE)
    cv.ellipse(352, 692, 14, 12, WHITE)
    cv.line(356, 696, 398, 728, 13, (96, 70, 48))          # handle
    cv.ring(438, 712, 54, 54, 13, (96, 70, 48))            # lens rim over a print
    cv.ellipse(438, 712, 48, 48, (190, 230, 250), alpha=0.22)
    cv.line(410, 682, 434, 662, 8, WHITE, alpha=0.8)       # lens glint
    # other arm pointing accusingly at the cake
    cv.line(156, 650, 108, 606, 15, MILK_BLUE)
    cv.ellipse(104, 602, 13, 11, WHITE)

    # ---------- eggs: gasping witnesses (right) ----------
    cv.ellipse(818, 746, 92, 15, (20, 44, 64), alpha=0.55)
    eggs = [(756, 640), (820, 622), (882, 640)]
    for ex, ey in eggs:
        cv.ellipse(ex, ey, 42, 54, EGG)
        cv.ellipse(ex - 13, ey - 22, 12, 18, WHITE)
    # faces: wide eyes toward cake, O mouths, hands on cheeks for middle egg
    for ex, ey in eggs:
        eye(cv, ex - 15, ey - 8, 10, look=(-4, 2), wide=True)
        eye(cv, ex + 15, ey - 8, 10, look=(-4, 2), wide=True)
        cv.ellipse(ex, ey + 24, 10, 13, INK)
        cv.ellipse(ex, ey + 28, 5, 6, (200, 90, 110))
    # (gasping faces carry it; no hands needed)
    # carton tray in front
    cv.polygon([(706, 690), (934, 690), (916, 752), (724, 752)], CARTON)
    cv.rect(706, 690, 934, 706, CARTON_DARK)
    for gx in (762, 820, 878):
        cv.polygon([(gx - 26, 690), (gx, 656), (gx + 26, 690)], CARTON_DARK)

    # cold mist wisps along the shelf
    for mx, my, mr in ((250, 706, 60), (700, 716, 70), (470, 700, 46)):
        cv.ellipse(mx, my, mr, 13, WHITE, alpha=0.14)

    # dim lower shelf with sleepy bottles, filling the fridge depth
    cv.rect(150, 884, 874, 898, SHELF_DARK)
    for bx, bh in ((250, 78), (330, 58), (700, 70)):
        cv.rounded_rect(bx, 884 - bh, bx + 46, 884, 9, (36, 78, 102))
        cv.rect(bx + 14, 884 - bh - 20, bx + 32, 884 - bh, (36, 78, 102))

    # dark vignette corners
    for cx, cy in ((0, 0), (W, 0), (0, H), (W, H)):
        cv.ellipse(cx, cy, 260, 260, (6, 12, 24), alpha=0.18)

    return cv


def write_png(path, raw):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    stride = W * 3
    scan = b"".join(b"\x00" + raw[y * stride:(y + 1) * stride] for y in range(H))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(scan, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    write_png(path, draw().downsample())
    print(f"wrote {path} ({os.path.getsize(path)} bytes)")


if __name__ == "__main__":
    main()
