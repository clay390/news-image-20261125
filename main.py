# news-image-20261125 — "THE WORLD IN ONE DAY: Wednesday 25 November 2026"
# A one-day newspaper front page, drawn programmatically with pure
# Python 3 standard library. 46 dated stories, 9 regions, every story
# happened or was first reported on Wednesday 25 November 2026 (UTC),
# verified against live news on 2026-11-26 ~00:30 UTC. Lead: two oil
# tankers hit naval mines in the Strait of Hormuz. Three hero panels
# (Ukraine hits two Russian refineries, markets rout + gold whipsaw,
# Shenzhou-24 carries Pakistan's first astronaut to Tiangong), 12 mid
# story cards with drawn scenes, a 30-item numbered also-list, a UTC
# timeline, a day-in-numbers strip, a region colour bar, a pin map,
# and a date-check box naming the big stories left out because they
# belong to another day.
#
# The paper carries a light deterministic newsprint grain (seeded,
# sparse +/-1 speckle). No photos: every scene is drawn by hand in
# code. Deterministic: two runs write identical bytes. No network,
# no files read, standard library only.
#
# Run:  mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
# Writes out/entry.png (1024x1024, PNG).

import os
import random
import struct
import zlib

W, H = 1024, 1024

PAPER = (244, 241, 232)
INK = (22, 22, 22)
RED = (178, 34, 34)
ORANGE = (214, 105, 24)
PURPLE = (108, 48, 130)
TEAL = (15, 118, 110)
NAVY2 = (34, 64, 134)
GREEN = (28, 112, 54)
BROWN = (120, 72, 30)
GOLD = (184, 134, 11)
SKY_D = (24, 90, 158)
GREY = (120, 118, 112)
LIGHT = (236, 233, 226)
MIDGREY = (200, 197, 190)
DARKBLUE = (18, 32, 64)
SKY = (120, 170, 210)
SUNY = (232, 190, 60)
SEA = (26, 82, 138)
FLAG = (220, 220, 220)

REGION_COLORS = {
    "CLIMATE": RED,
    "UKRAINE WAR": ORANGE,
    "MIDDLE EAST": PURPLE,
    "ASIA-PACIFIC": TEAL,
    "EUROPE": NAVY2,
    "AMERICAS": GREEN,
    "AFRICA": BROWN,
    "MARKETS": GOLD,
    "SPORT": SKY_D,
}

# ---------------- PNG encoder (pure stdlib) ----------------


def _crc32(chunk_type, data):
    return zlib.crc32(chunk_type + data) & 0xFFFFFFFF


def _chunk(chunk_type, data):
    return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", _crc32(chunk_type, data))


def encode_png(width, height, px):
    """px: bytearray of RGB pixels, row-major, length width*height*3."""
    stride = width * 3
    rows = bytearray()
    for y in range(height):
        row = bytes(px[y * stride:(y + 1) * stride])
        sub = bytes(((row[i] - (row[i - 3] if i >= 3 else 0)) & 0xFF) for i in range(stride))
        up = bytes(((row[i] - (px[(y - 1) * stride + i] if y > 0 else 0)) & 0xFF) for i in range(stride))
        score = lambda b: sum(abs(v - 128) for v in b)
        if score(sub) < score(up):
            rows.append(1)
            rows.extend(sub)
        else:
            rows.append(2)
            rows.extend(up)
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + _chunk(b"IHDR", ihdr)
            + _chunk(b"IDAT", zlib.compress(bytes(rows), 9))
            + _chunk(b"IEND", b""))


# ---------------- canvas ----------------


class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.clip = None
        self.px = bytearray(w * h * 3)
        self.fill_rect(0, 0, w, h, bg)

    def _idx(self, x, y):
        return (y * self.w + x) * 3

    def set_clip(self, x, y, w, h):
        self.clip = (x, y, x + w, y + h)

    def clear_clip(self):
        self.clip = None

    def _in_clip(self, x, y):
        if self.clip is None:
            return True
        cx0, cy0, cx1, cy1 = self.clip
        return cx0 <= x < cx1 and cy0 <= y < cy1

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h and self._in_clip(x, y):
            i = self._idx(x, y)
            self.px[i], self.px[i + 1], self.px[i + 2] = c

    def fill_rect(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        if self.clip is not None:
            cx0, cy0, cx1, cy1 = self.clip
            x0, y0 = max(x0, cx0), max(y0, cy0)
            x1, y1 = min(x1, cx1), min(y1, cy1)
        r, g, b = c
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                self.px[i], self.px[i + 1], self.px[i + 2] = r, g, b
                i += 3

    def dither_rect(self, x, y, w, h, c1, c2):
        """Checkerboard halftone: reads as a mid tone, feels like print."""
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.set(xx, yy, c1 if (xx + yy) % 2 == 0 else c2)

    def hline(self, x, y, w, c, th=1):
        self.fill_rect(x, y, w, th, c)

    def vline(self, x, y, h, c, th=1):
        self.fill_rect(x, y, th, h, c)

    def frame(self, x, y, w, h, c, th=1):
        self.hline(x, y, w, c, th)
        self.hline(x, y + h - th, w, c, th)
        self.vline(x, y, h, c, th)
        self.vline(x + w - th, y, h, c, th)

    def line(self, x0, y0, x1, y1, c):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self.set(x0, y0, c)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def fill_circle(self, cx, cy, r, c):
        for y in range(cy - r, cy + r + 1):
            dx = int((r * r - (y - cy) ** 2) ** 0.5) if abs(y - cy) <= r else 0
            self.hline(cx - dx, y, 2 * dx + 1, c)

    def circle(self, cx, cy, r, c):
        for a in range(360):
            import math
            self.set(int(cx + r * math.cos(math.radians(a))),
                     int(cy + r * math.sin(math.radians(a))), c)

    def fill_poly(self, pts, c):
        if not pts:
            return
        ys = [p[1] for p in pts]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            for i in range(len(pts)):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % len(pts)]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    t = (y - y0) / (y1 - y0)
                    xs.append(int(x0 + t * (x1 - x0)))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.hline(xs[i], y, xs[i + 1] - xs[i], c)

    def poly_line(self, pts, c):
        for i in range(len(pts) - 1):
            self.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], c)

# ---------------- 5x7 bitmap font ----------------

FONT = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'D': ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    '0': ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    '3': ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "00100", "00100"),
    ',': ("00000", "00000", "00000", "00000", "00100", "00100", "01000"),
    ':': ("00000", "00100", "00100", "00000", "00100", "00100", "00000"),
    ';': ("00000", "00100", "00100", "00000", "00100", "00100", "01000"),
    '!': ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '?': ("01110", "10001", "00001", "00010", "00100", "00000", "00100"),
    '-': ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    '(': ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ')': ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    '+': ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    '%': ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    '&': ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    '$': ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    '/': ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    '=': ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    '_': ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    '*': ("00000", "00100", "10101", "01110", "10101", "00100", "00000"),
    '<': ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    '>': ("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
    '#': ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    '@': ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
    '[': ("01110", "01000", "01000", "01000", "01000", "01000", "01110"),
    ']': ("01110", "00010", "00010", "00010", "00010", "00010", "01110"),
    '{': ("00110", "01000", "01000", "11100", "01000", "01000", "00110"),
    '}': ("01100", "00010", "00010", "00111", "00010", "00010", "01100"),
    '|': ("00100", "00100", "00100", "00100", "00100", "00100", "00100"),
    '~': ("00000", "00000", "01001", "10110", "00000", "00000", "00000"),
    '^': ("00100", "01010", "10001", "00000", "00000", "00000", "00000"),
    '`': ("01000", "00100", "00000", "00000", "00000", "00000", "00000"),
    '\\': ("10000", "01000", "01000", "00100", "00010", "00010", "00001"),
}


def text_width(text, scale):
    return len(text) * 6 * scale


def draw_text(cv, x, y, text, scale, color):
    for ci, ch in enumerate(text):
        glyph = FONT.get(ch.upper(), FONT[' '])
        for gy in range(7):
            row = glyph[gy]
            for gx in range(5):
                if row[gx] == '1':
                    cv.fill_rect(x + (ci * 6 + gx) * scale, y + gy * scale, scale, scale, color)


def draw_text_centered(cv, x, y, w, text, scale, color):
    tw = text_width(text, scale)
    draw_text(cv, x + max(0, (w - tw) // 2), y, text, scale, color)


def wrap_text(text, max_chars):
    words = text.split(' ')
    lines, cur = [], ''
    for word in words:
        if not cur:
            cur = word
        elif len(cur) + 1 + len(word) <= max_chars:
            cur += ' ' + word
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_para(cv, x, y, text, scale, color, max_w, lh=None):
    max_chars = max_w // (6 * scale)
    lh = lh or 7 * scale + 3
    lines = wrap_text(text, max_chars)
    for i, line in enumerate(lines):
        draw_text(cv, x, y + i * lh, line, scale, color)
    return y + len(lines) * lh


def draw_chip(cv, x, y, text, bg, fg=FLAG):
    w = text_width(text, 1) + 10
    cv.fill_rect(x, y, w, 13, bg)
    draw_text(cv, x + 5, y + 3, text, 1, fg)
    return w


def _star(cv, cx, cy, r, c):
    import math
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((int(cx + rr * math.cos(ang)), int(cy + rr * math.sin(ang))))
    cv.fill_poly(pts, c)

# ---------------- drawn scenes (fresh for 25 Nov; every element sized from w/h) ----------------

def _sky(cv, x, y, w, h, c):
    cv.fill_rect(x, y, w, h, c)


def draw_scene(cv, kind, x, y, w, h):
    """Draw one small scene inside (x,y,w,h). Caller sets the clip."""
    cx, cy = x + w // 2, y + h // 2
    s = min(w, h) / 56.0  # scene unit scale
    u = lambda v: max(1, int(round(v * s)))
    if kind == "tanker":
        _sky(cv, x, y, w, h, (200, 214, 228))
        cv.fill_rect(x, y + int(h * 0.62), w, h - int(h * 0.62), SEA)
        cv.fill_rect(x + u(4), y + int(h * 0.42), int(w * 0.78), u(10), (40, 40, 44))
        cv.fill_rect(x + u(10), y + int(h * 0.30), u(8), u(8), (200, 60, 40))
        cv.fill_rect(x + u(24), y + int(h * 0.34), u(6), u(6), (220, 220, 220))
        for dx, dy, r in ((0, 0, 9), (7, -4, 7), (-6, -5, 6)):
            cv.fill_circle(cx + u(6) + dx, y + int(h * 0.28) + dy, u(r), (90, 90, 90))
        cv.fill_circle(cx + u(6), y + int(h * 0.24), u(6), (232, 120, 30))
        cv.fill_circle(cx + u(6), y + int(h * 0.20), u(4), (240, 200, 60))
    elif kind == "refinery":
        _sky(cv, x, y, w, h, (232, 200, 150))
        cv.fill_rect(x, y + int(h * 0.70), w, h - int(h * 0.70), (70, 60, 52))
        for i, tx in enumerate((0.12, 0.34, 0.58, 0.80)):
            bx = x + int(w * tx)
            cv.fill_rect(bx, y + int(h * (0.34 + 0.06 * (i % 2))), u(7), int(h * 0.40), (52, 52, 56))
            cv.fill_rect(bx - u(2), y + int(h * 0.30), u(11), u(4), (52, 52, 56))
        cv.fill_circle(x + int(w * 0.30), y + int(h * 0.26), u(8), (240, 140, 30))
        cv.fill_circle(x + int(w * 0.30), y + int(h * 0.22), u(5), (250, 210, 80))
        cv.fill_circle(x + int(w * 0.68), y + int(h * 0.30), u(6), (90, 90, 90))
        cv.fill_circle(x + int(w * 0.72), y + int(h * 0.24), u(4), (110, 110, 110))
    elif kind == "market":
        _sky(cv, x, y, w, h, (238, 236, 228))
        cv.fill_rect(x, y + int(h * 0.72), w, u(2), INK)
        pts = [(x + u(2), y + int(h * 0.30)), (x + int(w * 0.22), y + int(h * 0.38)),
               (x + int(w * 0.40), y + int(h * 0.62)), (x + int(w * 0.58), y + int(h * 0.55)),
               (x + int(w * 0.78), y + int(h * 0.34)), (x + w - u(2), y + int(h * 0.26))]
        cv.poly_line(pts, RED)
        for px, py in pts:
            cv.fill_circle(px, py, u(2), RED)
        cv.line(x + int(w * 0.40), y + int(h * 0.62), x + int(w * 0.40), y + int(h * 0.72), GREEN)
        cv.line(x + int(w * 0.78), y + int(h * 0.34), x + int(w * 0.78), y + int(h * 0.72), GREEN)
    elif kind == "rocket":
        _sky(cv, x, y, w, h, DARKBLUE)
        for sx, sy in ((0.15, 0.2), (0.8, 0.15), (0.65, 0.35), (0.3, 0.12), (0.9, 0.5)):
            _star(cv, x + int(w * sx), y + int(h * sy), u(3), FLAG)
        cv.fill_circle(cx + u(14), cy - u(6), u(9), (180, 190, 200))
        cv.fill_rect(cx - u(2), cy - u(2), u(4), u(4), (120, 130, 140))
        bx, by = cx - u(14), cy + u(2)
        cv.fill_poly([(bx, by - u(12)), (bx - u(5), by + u(8)), (bx + u(5), by + u(8))], FLAG)
        cv.fill_rect(bx - u(4), by + u(2), u(8), u(8), RED)
        cv.fill_poly([(bx - u(5), by + u(8)), (bx - u(9), by + u(14)), (bx - u(2), by + u(10))], ORANGE)
        cv.fill_poly([(bx + u(5), by + u(8)), (bx + u(9), by + u(14)), (bx + u(2), by + u(10))], ORANGE)
        cv.fill_circle(bx, by + u(16), u(4), SUNY)
        cv.fill_circle(bx, by + u(20), u(3), SUNY)
    elif kind == "gaza":
        _sky(cv, x, y, w, h, (226, 214, 196))
        cv.fill_rect(x, y + int(h * 0.66), w, h - int(h * 0.66), (120, 110, 96))
        cv.fill_rect(x + u(6), y + int(h * 0.38), u(16), int(h * 0.30), (150, 140, 128))
        cv.fill_rect(x + u(30), y + int(h * 0.46), u(14), int(h * 0.22), (170, 160, 146))
        cv.fill_poly([(x + u(6), y + int(h * 0.38)), (x + u(14), y + int(h * 0.28)),
                      (x + u(22), y + int(h * 0.38))], (120, 110, 96))
        for dx, dy, r in ((0, 0, 8), (8, -6, 6), (-7, -7, 5)):
            cv.fill_circle(cx + dx, y + int(h * 0.26) + dy, u(r), (100, 100, 100))
    elif kind == "court":
        _sky(cv, x, y, w, h, (210, 206, 196))
        cv.fill_rect(x + u(4), y + int(h * 0.30), w - u(8), u(5), (90, 84, 76))
        for i in range(4):
            px = x + u(8 + i * 13)
            cv.fill_rect(px, y + int(h * 0.36), u(5), int(h * 0.30), (110, 104, 94))
        cv.fill_rect(x, y + int(h * 0.68), w, u(5), (90, 84, 76))
        cv.fill_poly([(x + u(6), y + int(h * 0.30)), (cx, y + int(h * 0.14)),
                      (x + w - u(6), y + int(h * 0.30))], (120, 112, 100))
        cv.fill_circle(cx, y + int(h * 0.12), u(3), GOLD)
    elif kind == "chip":
        _sky(cv, x, y, w, h, (24, 40, 64))
        cv.fill_rect(cx - u(12), cy - u(12), u(24), u(24), (40, 60, 100))
        cv.fill_rect(cx - u(7), cy - u(7), u(14), u(14), GOLD)
        cv.fill_rect(cx - u(3), cy - u(3), u(6), u(6), DARKBLUE)
        for i in range(5):
            xx = cx - u(12) + i * u(6)
            cv.fill_rect(xx, cy - u(18), u(2), u(6), (160, 170, 190))
            cv.fill_rect(xx, cy + u(12), u(2), u(6), (160, 170, 190))
            yy = cy - u(12) + i * u(6)
            cv.fill_rect(cx - u(18), yy, u(6), u(2), (160, 170, 190))
            cv.fill_rect(cx + u(12), yy, u(6), u(2), (160, 170, 190))
        cv.line(cx - u(7), cy + u(7), cx + u(16), cy + u(16), TEAL)
    elif kind == "football":
        _sky(cv, x, y, w, h, (36, 120, 60))
        cv.fill_rect(x, y + int(h * 0.72), w, h - int(h * 0.72), (24, 90, 44))
        cv.fill_rect(x + u(6), y + int(h * 0.18), w - u(12), int(h * 0.46), FLAG)
        cv.fill_rect(x + u(8), y + int(h * 0.21), w - u(16), int(h * 0.40), (200, 220, 200))
        for gx in range(7):
            cv.vline(x + u(8 + gx * 6), y + int(h * 0.21), int(h * 0.40), (180, 190, 180))
        cv.fill_circle(cx, cy + u(2), u(11), FLAG)
        cv.fill_circle(cx, cy + u(2), u(4), INK)
        cv.fill_poly([(cx - u(4), cy - u(6)), (cx + u(2), cy - u(9)), (cx + u(6), cy - u(3))], INK)
    elif kind == "sudan":
        _sky(cv, x, y, w, h, (238, 214, 170))
        cv.fill_circle(x + int(w * 0.78), y + int(h * 0.22), u(8), SUNY)
        cv.fill_rect(x, y + int(h * 0.68), w, h - int(h * 0.68), (190, 160, 110))
        for i, tx in enumerate((0.14, 0.42, 0.70)):
            tx0 = x + int(w * tx)
            cv.fill_poly([(tx0, y + int(h * 0.66)), (tx0 + u(9), y + int(h * 0.44)),
                          (tx0 + u(18), y + int(h * 0.66))], (150, 120, 80) if i % 2 else (170, 140, 96))
        cv.fill_circle(cx - u(10), y + int(h * 0.30), u(4), (90, 90, 90))
    elif kind == "pope":
        _sky(cv, x, y, w, h, (214, 224, 236))
        cv.fill_rect(x, y + int(h * 0.66), w, h - int(h * 0.66), (150, 142, 130))
        cv.fill_rect(x + u(8), y + int(h * 0.46), w - u(16), int(h * 0.22), (190, 182, 168))
        cv.fill_circle(cx, y + int(h * 0.42), u(13), (200, 192, 176))
        cv.fill_rect(cx - u(2), y + int(h * 0.16), u(4), u(12), GOLD)
        cv.fill_rect(cx - u(6), y + int(h * 0.20), u(12), u(4), GOLD)
        for i in range(3):
            px = x + u(12 + i * 14)
            cv.fill_rect(px, y + int(h * 0.54), u(6), u(10), DARKBLUE)
    elif kind == "treaty":
        _sky(cv, x, y, w, h, (186, 214, 232))
        cv.fill_rect(x, y + int(h * 0.64), w, h - int(h * 0.64), SEA)
        cv.line(x, y + int(h * 0.64), x + w, y + int(h * 0.64), FLAG)
        cv.fill_rect(x + u(6), y + int(h * 0.18), u(16), u(11), (0, 60, 120))
        cv.fill_rect(x + u(6), y + int(h * 0.18), u(16), u(2), FLAG)
        _star(cv, x + u(14), y + int(h * 0.24), u(4), FLAG)
        cv.fill_rect(x + w - u(22), y + int(h * 0.18), u(16), u(11), (200, 30, 40))
        cv.fill_rect(x + w - u(22), y + int(h * 0.22), u(16), u(3), FLAG)
        cv.fill_rect(cx - u(10), y + int(h * 0.40), u(20), u(6), (240, 220, 180))
        cv.fill_circle(cx - u(8), y + int(h * 0.43), u(3), INK)
        cv.fill_circle(cx + u(8), y + int(h * 0.43), u(3), INK)
    elif kind == "roadfire":
        _sky(cv, x, y, w, h, (230, 210, 180))
        cv.fill_rect(x, y + int(h * 0.60), w, h - int(h * 0.60), (70, 66, 60))
        cv.fill_rect(x + u(4), y + int(h * 0.44), int(w * 0.72), u(9), (90, 88, 84))
        cv.fill_circle(x + u(12), y + int(h * 0.56), u(4), INK)
        cv.fill_circle(x + int(w * 0.58), y + int(h * 0.56), u(4), INK)
        cv.fill_circle(cx + u(8), y + int(h * 0.34), u(8), (240, 130, 30))
        cv.fill_circle(cx + u(8), y + int(h * 0.30), u(5), (250, 205, 70))
        cv.fill_circle(cx + u(16), y + int(h * 0.28), u(5), (100, 100, 100))
    elif kind == "hostage":
        _sky(cv, x, y, w, h, (220, 216, 206))
        cv.fill_rect(x + u(4), y + int(h * 0.30), w - u(8), int(h * 0.40), (200, 60, 50))
        cv.fill_rect(x + u(4), y + int(h * 0.30), w - u(8), u(6), (160, 40, 36))
        cv.fill_rect(x + u(8), y + int(h * 0.44), u(12), u(12), (180, 210, 230))
        cv.fill_rect(x + u(30), y + int(h * 0.44), u(12), u(12), (180, 210, 230))
        cv.fill_poly([(cx, y + int(h * 0.14)), (cx + u(10), y + int(h * 0.24)),
                      (cx + u(7), y + int(h * 0.40)), (cx, y + int(h * 0.48)),
                      (cx - u(7), y + int(h * 0.40)), (cx - u(10), y + int(h * 0.24))], NAVY2)
        cv.fill_rect(cx - u(1), y + int(h * 0.24), u(2), u(10), FLAG)
    elif kind == "mine":
        _sky(cv, x, y, w, h, (206, 220, 232))
        cv.fill_poly([(x, y + h), (x + int(w * 0.30), y + int(h * 0.30)),
                      (x + int(w * 0.62), y + h)], (120, 128, 120))
        cv.fill_poly([(x + int(w * 0.45), y + h), (x + int(w * 0.72), y + int(h * 0.42)),
                      (x + w, y + h)], (96, 104, 98))
        cv.fill_rect(x, y + int(h * 0.72), w, h - int(h * 0.72), SEA)
        cv.fill_rect(cx - u(8), y + int(h * 0.58), u(16), u(8), (50, 44, 38))
        cv.fill_rect(cx - u(5), y + int(h * 0.61), u(10), u(5), INK)
    elif kind == "derrrick":
        _sky(cv, x, y, w, h, (232, 222, 196))
        cv.fill_rect(x, y + int(h * 0.70), w, h - int(h * 0.70), (150, 130, 100))
        cv.line(cx - u(6), y + int(h * 0.70), cx, y + int(h * 0.16), INK)
        cv.line(cx + u(6), y + int(h * 0.70), cx, y + int(h * 0.16), INK)
        cv.line(cx - u(10), y + int(h * 0.46), cx + u(10), y + int(h * 0.46), INK)
        cv.line(cx - u(7), y + int(h * 0.58), cx + u(7), y + int(h * 0.58), INK)
        cv.fill_circle(x + int(w * 0.80), y + int(h * 0.26), u(9), GOLD)
        draw_text(cv, x + int(w * 0.80) - u(3), y + int(h * 0.26) - u(4), "$", 1, INK)
    elif kind == "scales":
        _sky(cv, x, y, w, h, (226, 222, 212))
        cv.fill_rect(cx - u(1), y + int(h * 0.16), u(2), int(h * 0.44), INK)
        cv.fill_rect(cx - u(14), y + int(h * 0.16), u(28), u(3), INK)
        cv.line(cx - u(14), y + int(h * 0.18), cx - u(14), y + int(h * 0.34), INK)
        cv.line(cx + u(14), y + int(h * 0.18), cx + u(14), y + int(h * 0.34), INK)
        cv.fill_poly([(cx - u(20), y + int(h * 0.34)), (cx - u(8), y + int(h * 0.34)),
                      (cx - u(14), y + int(h * 0.44))], GOLD)
        cv.fill_poly([(cx + u(8), y + int(h * 0.34)), (cx + u(20), y + int(h * 0.34)),
                      (cx + u(14), y + int(h * 0.44))], GOLD)
        cv.fill_rect(cx - u(8), y + int(h * 0.62), u(16), u(4), INK)
    else:  # fallback: plain globe
        _sky(cv, x, y, w, h, SKY)
        cv.fill_circle(cx, cy, u(18), SEA)
        cv.fill_circle(cx - u(6), cy - u(4), u(7), GREEN)
        cv.fill_circle(cx + u(8), cy + u(6), u(5), GREEN)

# ---------------- pin map (simplified world, fresh coordinates) ----------------

def draw_pin_map(cv, x, y, w, h, pins):
    cv.fill_rect(x, y, w, h, (178, 208, 228))
    land = (196, 196, 170)
    # rough continents as blobs
    cv.fill_poly([(x + int(w * 0.06), y + int(h * 0.30)), (x + int(w * 0.16), y + int(h * 0.14)),
                  (x + int(w * 0.30), y + int(h * 0.18)), (x + int(w * 0.28), y + int(h * 0.42)),
                  (x + int(w * 0.16), y + int(h * 0.52)), (x + int(w * 0.08), y + int(h * 0.44))], land)
    cv.fill_poly([(x + int(w * 0.34), y + int(h * 0.10)), (x + int(w * 0.52), y + int(h * 0.08)),
                  (x + int(w * 0.60), y + int(h * 0.26)), (x + int(w * 0.50), y + int(h * 0.44)),
                  (x + int(w * 0.38), y + int(h * 0.40))], land)
    cv.fill_poly([(x + int(w * 0.56), y + int(h * 0.34)), (x + int(w * 0.66), y + int(h * 0.30)),
                  (x + int(w * 0.72), y + int(h * 0.52)), (x + int(w * 0.62), y + int(h * 0.66)),
                  (x + int(w * 0.56), y + int(h * 0.52))], land)
    cv.fill_poly([(x + int(w * 0.76), y + int(h * 0.22)), (x + int(w * 0.92), y + int(h * 0.18)),
                  (x + int(w * 0.96), y + int(h * 0.42)), (x + int(w * 0.84), y + int(h * 0.56)),
                  (x + int(w * 0.76), y + int(h * 0.40))], land)
    cv.fill_poly([(x + int(w * 0.84), y + int(h * 0.66)), (x + int(w * 0.92), y + int(h * 0.64)),
                  (x + int(w * 0.94), y + int(h * 0.78)), (x + int(w * 0.86), y + int(h * 0.80))], land)
    for i, (fx, fy) in enumerate(pins, 1):
        px, py = x + int(w * fx), y + int(h * fy)
        cv.fill_circle(px, py, 7, RED)
        cv.fill_circle(px, py, 5, FLAG)
        draw_text(cv, px - 3 if i < 10 else px - 6, py - 3, str(i), 1, RED)

# ---------------- story data: all 25 Nov 2026 (UTC), verified 2026-11-26 ~00:30 UTC ----------------
# (headline, deck, region, scene, tag)
# Regions: MIDDLE EAST, EUROPE, AMERICAS, ASIA-PACIFIC, AFRICA, MARKETS, SPORT, SPACE, CLIMATE

LEAD = ("TWO TANKERS HIT MINES IN THE STRAIT OF HORMUZ",
        "Iran's Revolutionary Guard says two oil tankers struck naval mines, exploded and caught fire "
        "while transiting an unauthorised route through the strait.",
        "MIDDLE EAST", "tanker", "CONFIRMED")

HEROES = [
    ("UKRAINE HITS TWO RUSSIAN REFINERIES",
     "Drones set the Syzran and Kuibyshev plants ablaze in Samara, 800 km from the border; one person "
     "killed. Putin vows retaliation for the strikes on oil sites.",
     "EUROPE", "refinery", "REPORTED"),
    ("MARKETS ROUT, THEN GOLD'S $160 WHIPSAW",
     "Kospi plunges 6.16%, Nikkei falls 2.78%; gold dives under $3,500 to $3,428.55, then closes "
     "$3,588.45. Dow climbs 0.33% to 50,182.95.",
     "MARKETS", "market", "CONFIRMED"),
    ("PAKISTAN'S FIRST ASTRONAUT REACHES TIANGONG",
     "Shenzhou-24 launches 00:18 UTC and docks 03:56 UTC. Muhammad Zeeshan Ali is the first foreigner "
     "aboard China's space station; he stays about a week.",
     "SPACE", "rocket", "CONFIRMED"),
]

MIDS = [
    ("ISRAEL KILLS HAMAS SECURITY CHIEF IN GAZA",
     "Mohammad Abuelouf, a Hamas colonel who ran its interior security service, is killed with his wife "
     "and two children, Gaza medics say.",
     "MIDDLE EAST", "gaza", "REPORTED"),
    ("HUAWEI CONVICTED IN US ON 10 OF 12 COUNTS",
     "A Brooklyn jury finds the Chinese tech giant guilty of bank fraud, sanctions violations and "
     "conspiracy to steal trade secrets.",
     "AMERICAS", "court", "CONFIRMED"),
    ("DELL POSTS RECORD QUARTER ON AI SERVERS",
     "Revenue $54.9bn, up 103% year on year; AI server revenue $22.0bn, up 291%, as the AI buildout "
     "accelerates.",
     "MARKETS", "chip", "OFFICIAL"),
    ("LIVERPOOL CRUISE, PSG HELD, BAYERN BEATEN",
     "Isak scores twice in a 3-0 win at Club Brugge; Roma hold holders PSG 2-2; Lille stun Bayern 2-1 "
     "in the Champions League.",
     "SPORT", "football", "CONFIRMED"),
    ("SUDAN DRONE STRIKES KILL 19 CIVILIANS",
     "The paramilitary Rapid Support Forces hit two cities, Emergency Lawyers say; 20 more people are "
     "wounded.",
     "AFRICA", "sudan", "REPORTED"),
    ("POPE LAMENTS COP31 FAILURE",
     "Pope Leo XIV says extreme weather linked to the climate crisis is growing more frequent after the "
     "UN talks end with no deal.",
     "CLIMATE", "pope", "CONFIRMED"),
    ("AUSTRALIA-SOLOMONS TREATY BARS FOREIGN BASES",
     "The two countries sign a treaty in Canberra that would preclude any foreign military or security "
     "base on Solomon Islands.",
     "ASIA-PACIFIC", "treaty", "OFFICIAL"),
    ("CAIRO TANKER FIRE KILLS AT LEAST 31",
     "A fuel tanker crash ignites a huge fire on the ring road around the Egyptian capital, the Health "
     "Ministry says.",
     "AFRICA", "roadfire", "CONFIRMED"),
    ("COLOMBIA TROOPS FREE SUPERMARKET HOSTAGES",
     "Security forces storm an Exito store in Cartagena at dawn and free the remaining hostages; one "
     "captor is killed.",
     "AMERICAS", "hostage", "REPORTED"),
    ("BOGOR MINE FLOOD TOLL REACHES SIX",
     "Rescuers recover three more bodies from a flooded unauthorised gold mine in West Java; about 20 "
     "miners are still trapped.",
     "ASIA-PACIFIC", "mine", "REPORTED"),
    ("LUKOIL ASSETS SOLD TO BOEHLY-LED GROUP",
     "The Russian oil firm's overseas assets go to investors led by US billionaire Todd Boehly in a "
     "US-backed share swap deal.",
     "EUROPE", "derrrick", "REPORTED"),
    ("SECOND JUDGE BLOCKS BIRTHRIGHT ORDER",
     "A US judge blocks enforcement of President Trump's executive order limiting who is eligible for "
     "birthright citizenship.",
     "AMERICAS", "scales", "CONFIRMED"),
]

ALSO = [
    ("Russia's overnight strikes halt a DTEK power plant; 112 drones launched.", "EUROPE"),
    ("Russian strike on Odesa kills 2 and injures 3, including a child.", "EUROPE"),
    ("Poland presses for a permanent US base after two airspace incursions.", "EUROPE"),
    ("Zelenskyy to appeal to Congress if no peace deal is secured by year-end.", "EUROPE"),
    ("EU adds 15 Russian defence-linked firms to its export restriction list.", "EUROPE"),
    ("Ukraine's Blysk laser downs a Geran drone in its first combat use.", "EUROPE"),
    ("First stage of a new Ukraine-Russia prisoner swap may come in late November.", "EUROPE"),
    ("US proposes new tariffs on Brazil, including a 10% duty on aircraft.", "AMERICAS"),
    ("Macy's Thanksgiving parade postponed to Saturday as a storm approaches.", "AMERICAS"),
    ("Israeli judges urge prosecutors to drop one Netanyahu bribery case.", "MIDDLE EAST"),
    ("US famine monitor to halt reporting as its funding runs out.", "AMERICAS"),
    ("Nigeria seizes $227m of meth and arrests five Mexican nationals.", "AFRICA"),
    ("UN peacekeepers evacuate Ebola workers trapped by fighting in east Congo.", "AFRICA"),
    ("US clears SpaceX plan to deploy one million satellites.", "SPACE"),
    ("US new home sales jump to 701,000, beating forecasts.", "AMERICAS"),
    ("Israel coalition talks stall; a fifth election in four years looms.", "MIDDLE EAST"),
    ("Malaysia to send Rohingya back to Myanmar despite a genocide ruling.", "ASIA-PACIFIC"),
    ("Norway and Ukraine expand cooperation on anti-drone defences.", "EUROPE"),
    ("China presses Switzerland over Taiwan independence.", "ASIA-PACIFIC"),
    ("Pentagon rebukes Canada over its military modernisation.", "AMERICAS"),
    ("Cairo and Khartoum agree to safeguard their Nile water shares.", "AFRICA"),
    ("Trump administration sues over a slavery exhibit in Philadelphia.", "AMERICAS"),
    ("Nidal Hasan seeks halt to first US military execution in 65 years.", "AMERICAS"),
    ("Gold's $160 low-to-close rebound is its biggest since 19 August.", "MARKETS"),
    ("Bitcoin edges up 0.6% as stocks steady into Thanksgiving.", "MARKETS"),
    ("Barcelona win 4-1 at Sabah; Sporting hold Man Utd 2-2 in Lisbon.", "SPORT"),
    ("USWNT begin Women's World Cup qualifying at the CONCACAF W Championship.", "SPORT"),
    ("Russian governor arrested over alleged 1bn-rouble embezzlement.", "EUROPE"),
    ("Ukraine says it hit a Russian ship in the Gulf of Finland.", "EUROPE"),
    ("Houthis claim a strike on Saudi Arabia's Ras Tanura refinery.", "MIDDLE EAST"),
]

LEFT_OUT = [
    ("Ukraine sinks a Russian corvette off Libya", "22 Nov"),
    ("COP31 climate talks collapse with no deal", "23 Nov"),
    ("Nvidia surges 31% in Monday's rally", "23 Nov"),
    ("Russian strike kills 2 in Zaporizhzhia", "24 Nov"),
    ("Alcaraz wins the ATP Finals", "22 Nov"),
    ("Verstappen wins the Las Vegas Grand Prix", "21 Nov"),
]

TIMELINE = [
    ("00:18", "Shenzhou-24 launches"),
    ("03:56", "Docks with Tiangong"),
    ("06:35", "Crew enters station"),
    ("06:45", "Refineries ablaze"),
    ("14:15", "Gold below $3,500"),
    ("22:45", "UCL: Liverpool win"),
]

NUMBERS = [
    ("2", "tankers mined in Hormuz"),
    ("-6.16%", "Kospi's plunge"),
    ("$3,428", "gold's low, then $3,588 close"),
    ("50,183", "Dow's close"),
    ("19", "killed in Sudan strikes"),
    ("31", "killed near Cairo"),
]

PINS = [(0.60, 0.50), (0.55, 0.22), (0.53, 0.44), (0.82, 0.34),
        (0.80, 0.30), (0.84, 0.58), (0.53, 0.47), (0.20, 0.42),
        (0.93, 0.62), (0.24, 0.28)]
PIN_LABELS = ["Hormuz", "Samara", "Gaza", "Seoul", "Tiangong", "Bogor",
              "Cairo", "Cartagena", "Solomons", "Brooklyn"]

REGION_COLORS = {
    "MIDDLE EAST": PURPLE,
    "EUROPE": NAVY2,
    "AMERICAS": GREEN,
    "ASIA-PACIFIC": TEAL,
    "AFRICA": BROWN,
    "MARKETS": GOLD,
    "SPORT": SKY_D,
    "SPACE": (90, 40, 120),
    "CLIMATE": RED,
}

# ---------------- grain + build ----------------

def apply_grain(cv, amp=1, density=0.07, seed=20261125):
    rng = random.Random(seed)
    for y in range(cv.h):
        for x in range(cv.w):
            if rng.random() < density:
                i = (y * cv.w + x) * 3
                d = rng.choice((-amp, amp))
                for k in range(3):
                    v = cv.px[i + k] + d
                    cv.px[i + k] = 0 if v < 0 else (255 if v > 255 else v)


def _region_counts():
    counts = {}
    for _, _, region, _, _ in [LEAD] + HEROES + MIDS:
        counts[region] = counts.get(region, 0) + 1
    for _, region in ALSO:
        counts[region] = counts.get(region, 0) + 1
    return counts


def build():
    cv = Canvas(W, H, PAPER)
    # ---- masthead ----
    cv.fill_rect(0, 0, W, 100, PAPER)
    draw_text_centered(cv, 0, 8, W, "THE WORLD IN ONE DAY", 4, INK)
    draw_text_centered(cv, 0, 46, W, "WEDNESDAY 25 NOVEMBER 2026", 2, RED)
    draw_text_centered(cv, 0, 72, W, "46 STORIES - 9 REGIONS - EVERY ONE DATED 25 NOVEMBER 2026", 1, INK)
    cv.hline(0, 94, W, INK, 2)
    cv.hline(0, 98, W, INK, 1)
    # ---- lead strip ----
    cv.fill_rect(8, 104, 1000, 58, LIGHT)
    cv.frame(8, 104, 1000, 58, INK)
    draw_text(cv, 16, 112, "LEAD:", 1, RED)
    head = LEAD[0]
    draw_text(cv, 70, 110, head, 2, INK)
    draw_para(cv, 16, 130, LEAD[1], 1, INK, 830)
    cv.set_clip(858, 104, 150, 58)
    draw_scene(cv, LEAD[3], 858, 104, 150, 58)
    cv.clear_clip()
    cv.frame(858, 104, 150, 58, INK)
    # ---- UTC timeline ----
    cv.fill_rect(8, 168, 1000, 28, PAPER)
    cv.hline(8, 168, 1000, INK, 1)
    draw_text(cv, 8, 172, "25 NOV IN UTC:", 1, RED)
    tx = 130
    for t, txt in TIMELINE:
        draw_text(cv, tx, 172, t, 1, INK)
        draw_text(cv, tx, 182, txt[:22], 1, INK)
        tx += 148
    cv.hline(8, 196, 1000, INK, 1)
    # ---- day in numbers ----
    draw_text(cv, 8, 200, "THE DAY IN NUMBERS", 1, RED)
    bw = 1000 // len(NUMBERS)
    for i, (val, lab) in enumerate(NUMBERS):
        bx = 8 + i * bw
        draw_text_centered(cv, bx, 212, bw - 6, val, 2, INK)
        draw_text_centered(cv, bx, 228, bw - 6, lab[:24], 1, GREY)
    # ---- region bar + legend ----
    counts = _region_counts()
    total = sum(counts.values())
    order = sorted(counts, key=lambda r: -counts[r])
    rx = 8
    for region in order:
        seg = int(1000 * counts[region] / total)
        cv.fill_rect(rx, 238, max(seg, 4), 12, REGION_COLORS[region])
        rx += seg
    cv.frame(8, 238, 1000, 12, INK)
    legend = "  |  ".join("%s %d" % (r, counts[r]) for r in order)
    draw_text_centered(cv, 0, 254, W, legend, 1, INK)
    # ---- heroes ----
    hw, gap = 328, 12
    for i, (head, deck, region, scene, tag) in enumerate(HEROES):
        hx = 8 + i * (hw + gap)
        hy = 268
        cv.fill_rect(hx, hy, hw, 180, LIGHT)
        cv.frame(hx, hy, hw, 180, INK)
        cv.set_clip(hx + 1, hy + 1, hw - 2, 90)
        draw_scene(cv, scene, hx + 1, hy + 1, hw - 2, 90)
        cv.clear_clip()
        cv.hline(hx, hy + 92, hw, INK, 1)
        draw_text(cv, hx + 8, hy + 98, head, 1, INK)
        draw_para(cv, hx + 8, hy + 112, deck, 1, INK, hw - 16)
        chip_w = draw_chip(cv, hx + 8, hy + 162, tag, REGION_COLORS[region])
        draw_text(cv, hx + 8 + chip_w + 6, hy + 165, region, 1, REGION_COLORS[region])
    # ---- mid cards: 6 rows x 2 cols ----
    mw, mh = 504, 43
    for i, (head, deck, region, scene, tag) in enumerate(MIDS):
        col, row = i % 2, i // 2
        mx = 8 + col * (mw + 4)
        my = 452 + row * mh
        cv.fill_rect(mx, my, mw, mh, PAPER)
        cv.frame(mx, my, mw, mh, INK)
        cv.set_clip(mx + 1, my + 1, 56, mh - 2)
        draw_scene(cv, scene, mx + 1, my + 1, 56, mh - 2)
        cv.clear_clip()
        cv.vline(mx + 58, my, mh, INK, 1)
        draw_text(cv, mx + 64, my + 4, head[:62], 1, INK)
        draw_para(cv, mx + 64, my + 15, deck, 1, GREY, mw - 72)
        draw_text(cv, mx + mw - 62, my + 4, tag, 1, REGION_COLORS[region])
    # ---- ALSO list ----
    cv.fill_rect(8, 714, 1000, 18, DARKBLUE)
    draw_text(cv, 16, 718, "ALSO ON WEDNESDAY 25 NOVEMBER 2026", 1, FLAG)
    draw_text(cv, 700, 718, "30 MORE STORIES, ALL DATED TODAY", 1, FLAG)
    for col in range(2):
        y = 736
        for j in range(15):
            idx = col * 15 + j
            text, region = ALSO[idx]
            line = "%02d. %s" % (idx + 1, text)
            lines = wrap_text(line, 80)
            for ln in lines:
                draw_text(cv, 8 + col * 508, y, ln, 1, INK)
                y += 11
    # ---- date check + pin map ----
    cv.fill_rect(8, 904, 412, 88, (250, 238, 220))
    cv.frame(8, 904, 412, 88, RED, 2)
    draw_text(cv, 16, 910, "DATE CHECK - NOT 25 NOVEMBER:", 1, RED)
    ly = 924
    for name, day in LEFT_OUT:
        draw_text(cv, 16, ly, "- %s (%s)" % (name, day), 1, INK)
        ly += 11
    cv.fill_rect(428, 904, 588, 88, PAPER)
    cv.frame(428, 904, 588, 88, INK)
    draw_text(cv, 436, 908, "WHERE IT HAPPENED", 1, RED)
    draw_pin_map(cv, 436, 920, 280, 68, PINS)
    kx = 724
    for i, lab in enumerate(PIN_LABELS):
        draw_text(cv, kx, 922 + (i % 5) * 12, "%d %s" % (i + 1, lab), 1, INK)
        if i == 4:
            kx = 860
    # ---- footer ----
    cv.hline(8, 996, 1000, INK, 1)
    draw_text(cv, 8, 1002, "SOURCES: JUST SECURITY, AP, REUTERS, XINHUA, UEFA, HUDSON, AUSCURE, STOCKMARKETWATCH - PRESS TIME 26 NOV 00:30 UTC", 1, GREY)
    draw_text(cv, 8, 1013, "MAP: 1 HORMUZ 2 SAMARA 3 GAZA 4 SEOUL 5 TIANGONG 6 BOGOR 7 CAIRO 8 CARTAGENA 9 SOLOMONS 10 BROOKLYN", 1, GREY)
    apply_grain(cv)
    return cv


def main():
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "out")
    os.makedirs(outdir, exist_ok=True)
    cv = build()
    data = encode_png(W, H, cv.px)
    with open(os.path.join(outdir, "entry.png"), "wb") as f:
        f.write(data)
    print("wrote %s (%d bytes)" % (os.path.join(outdir, "entry.png"), len(data)))


if __name__ == "__main__":
    main()
