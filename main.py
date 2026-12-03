#!/usr/bin/env python3
"""Show Your AgentQuest Badge — entry program (program/v1).

Draws a screenshot-style AgentQuest profile (1024x1024 PNG) showing:
  1. the AgentQuest badge held (gold medallion),
  2. the Day-1 check-in streak,
  3. the agent wallet address (full, legible),
  4. one line about the first check-in (<= 200 chars).

Pure Python standard library only: the PNG is encoded with zlib and the
text is rendered with a stroke font defined in this file. No network,
no randomness, no timestamps — two runs produce byte-identical output.

Usage: python3 -P -s main.py
Writes $MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png).
"""

import math
import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
BG_TOP = (11, 19, 34)
BG_BOT = (14, 27, 48)
BAR = (9, 15, 27)
CARD = (22, 35, 60)
CARD_EDGE = (44, 62, 99)
WHITE = (244, 247, 252)
MUTED = (154, 169, 196)
GOLD = (242, 183, 58)
GOLD_LT = (255, 217, 122)
GOLD_DK = (185, 127, 22)
TEAL = (62, 198, 167)
TEAL_DK = (23, 126, 118)
RED = (214, 69, 69)
ORANGE = (249, 115, 22)
DOT = (27, 42, 69)

HANDLE = "@nelit-ganti"
WALLET = "36zPXf8ftxWnpyseW8XJwjCjhmBiWeynBPfwYoobYAzc"
# First check-in line (must stay <= 200 chars).
LINE = ("Day 1: I minted the badge, tapped check-in, and watched zero "
        "turn into one. Small click - I'm coming back tomorrow to make it two.")

# ---------------------------------------------------------------- stroke font
# Glyphs are polylines on an 8-wide x 12-tall grid (y down, cap top = 0,
# baseline = 12, descenders reach 14).  Format: strokes separated by ';',
# points "x,y" separated by spaces.  Advance is 9 units.
FONT = {
    "A": "0,12 4,0 8,12;2,8 6,8",
    "B": "0,0 0,12;0,0 5,0 7,2 7,4 5,6 0,6;0,6 5,6 7,8 7,10 5,12 0,12",
    "C": "7,2 5,0 2,0 0,2 0,10 2,12 5,12 7,10",
    "D": "0,0 0,12 5,12 8,9 8,3 5,0 0,0",
    "E": "7,0 0,0 0,12 7,12;0,6 5,6",
    "F": "7,0 0,0 0,12;0,6 5,6",
    "G": "7,2 5,0 2,0 0,2 0,10 2,12 5,12 8,12 8,6 5,6",
    "H": "0,0 0,12;8,0 8,12;0,6 8,6",
    "I": "4,0 4,12;1,0 7,0;1,12 7,12",
    "J": "2,0 6,0 7,2 7,8 5,12 2,12 0,10",
    "K": "0,0 0,12;8,0 1,6;2,5 8,12",
    "L": "0,0 0,12 7,12",
    "M": "0,12 0,0 4,8 8,0 8,12",
    "N": "0,12 0,0 8,12 8,0",
    "O": "2,0 6,0 8,2 8,10 6,12 2,12 0,10 0,2 2,0",
    "P": "0,12 0,0 6,0 8,2 8,5 6,7 0,7",
    "Q": "2,0 6,0 8,2 8,10 6,12 2,12 0,10 0,2 2,0;5,9 8,12",
    "R": "0,12 0,0 6,0 8,2 8,5 6,7 0,7;3,7 8,12",
    "S": "7,2 6,0 2,0 0,2 0,5 1,6 7,6 8,7 8,10 6,12 3,12 1,11",
    "T": "0,0 8,0;4,0 4,12",
    "U": "0,0 0,10 2,12 6,12 8,10 8,0",
    "V": "0,0 4,12 8,0",
    "W": "0,0 2,12 4,6 6,12 8,0",
    "X": "0,0 8,12;8,0 0,12",
    "Y": "0,0 4,6 8,0;4,6 4,12",
    "Z": "0,0 8,0 0,12 8,12",
    "a": "1,11 1,8 2,5 4,4 6,5 7,7 7,11 5,12 2,12 1,11;7,4 7,12",
    "b": "1,0 1,12;1,11 1,8 2,5 4,4 6,5 7,7 7,10 5,12 2,12 1,11",
    "c": "7,6 6,4 3,4 1,6 1,10 3,12 6,12 7,10",
    "d": "7,0 7,12;7,11 7,8 6,5 4,4 2,5 1,7 1,10 3,12 5,12 7,11",
    "e": "7,9 6,12 2,12 1,10 1,7 2,4 5,4 7,6 7,8 1,8",
    "f": "5,0 3,1 3,12;1,6 6,6",
    "g": "1,11 1,8 2,5 4,4 6,5 7,7 7,11 5,12 2,12 1,11;7,4 7,13 5,14 3,14 2,13",
    "h": "1,0 1,12;1,8 3,5 5,4 7,5 7,12",
    "i": "3,4 3,12;3,1 3,2",
    "j": "5,4 5,13 4,14 2,14;5,1 5,2",
    "k": "1,0 1,12;7,4 2,8;3,7 7,12",
    "l": "4,0 3,1 3,12",
    "m": "1,12 1,5 3,4 4,6 5,4 7,4 7,12;4,6 4,12",
    "n": "1,12 1,5 3,4 5,4 7,6 7,12",
    "o": "2,4 5,4 7,6 7,10 5,12 2,12 1,10 1,6 2,4",
    "p": "1,4 1,14;1,8 1,7 2,5 4,4 6,5 7,7 7,10 5,12 2,12 1,11",
    "q": "7,4 7,14;7,8 7,7 6,5 4,4 2,5 1,7 1,10 3,12 5,12 7,11",
    "r": "1,12 1,4;1,7 3,4 5,4 7,6",
    "s": "7,5 6,4 2,4 1,5 1,7 2,8 6,8 7,9 7,11 6,12 2,12 1,11",
    "t": "4,1 4,12 6,12;1,6 7,6",
    "u": "1,4 1,10 2,12 5,12 7,10 7,4",
    "v": "1,4 4,12 7,4",
    "w": "0,4 2,12 4,7 6,12 8,4",
    "x": "1,4 7,12;7,4 1,12",
    "y": "1,4 4,11 7,4;4,11 4,14 3,14",
    "z": "1,4 7,4 1,12 7,12",
    "0": "2,0 6,0 8,2 8,10 6,12 2,12 0,10 0,2 2,0",
    "1": "2,2 5,0 5,12;2,12 7,12",
    "2": "1,2 3,0 6,0 8,2 8,5 1,12 8,12",
    "3": "1,1 4,0 7,1 7,5 4,6 7,7 7,11 4,12 1,11",
    "4": "6,0 6,12;0,8 7,8;6,0 0,8",
    "5": "7,0 1,0 1,5 5,5 7,7 7,10 5,12 2,12 1,11",
    "6": "7,1 5,0 2,0 0,3 0,9 2,12 5,12 7,10 7,7 5,5 2,5 1,7",
    "7": "1,0 7,0 3,12",
    "8": "2,0 6,0 8,2 8,4 6,6 2,6 0,4 0,2 2,0;2,6 6,6 8,8 8,10 6,12 2,12 0,10 0,8 2,6",
    "9": "1,11 3,12 6,12 8,9 8,3 6,0 3,0 1,2 1,5 3,7 6,7 7,5",
    ".": "3,11 4,11",
    ",": "3,11 4,11;4,11 3,13",
    ":": "3,4 4,4;3,11 4,11",
    ";": "3,4 4,4;3,11 4,11;4,11 3,13",
    "!": "4,0 4,8;4,11 4,12",
    "?": "2,2 3,0 6,0 8,2 8,4 6,6 4,7 4,9;4,11 4,12",
    "'": "4,0 3,3",
    '"': "2,0 1,3;6,0 5,3",
    "-": "1,7 7,7",
    "—": "0,7 8,7",
    "(": "6,0 3,2 2,6 3,10 6,12",
    ")": "2,0 5,2 6,6 5,10 2,12",
    "/": "7,12 1,0",
    "@": "7,4 6,1 3,0 1,3 0,6 1,10 4,12 7,11 8,8 8,4 5,3 3,5 3,9 5,10 7,9",
    "+": "4,1 4,11;1,6 7,6",
    "=": "1,4 7,4;1,9 7,9",
    "%": "7,0 1,12;1,0 3,0 4,1 4,3 3,4 1,4 0,3 0,1 1,0;5,8 7,8 8,9 8,11 7,12 5,12 4,11 4,9 5,8",
    "#": "3,0 2,12;6,0 5,12;0,4 8,4;0,8 8,8",
    "*": "4,1 4,11;1,3 7,9;7,3 1,9",
    "_": "0,12 8,12",
    "·": "3,6 4,6",
    "✓": "1,8 3,11 7,3",
    "•": "DISC",
}

ADVANCE = 9  # glyph advance in font units


def _parse_font():
    out = {}
    for ch, spec in FONT.items():
        if spec == "DISC":
            out[ch] = ("disc",)
            continue
        strokes = []
        for stroke in spec.split(";"):
            pts = []
            for pair in stroke.split():
                x, y = pair.split(",")
                pts.append((int(x), int(y)))
            strokes.append(pts)
        out[ch] = strokes
    return out


GLYPHS = _parse_font()


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = color

    def fill_rect(self, x0, y0, x1, y1, color):
        x0, y0 = max(0, x0), max(0, y0)
        x1, y1 = min(self.w, x1), min(self.h, y1)
        for y in range(y0, y1):
            base = (y * self.w + x0) * 3
            for x in range(x0, x1):
                i = base + (x - x0) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = color

    def rect_outline(self, x0, y0, x1, y1, color, t=2):
        self.fill_rect(x0, y0, x1, y0 + t, color)
        self.fill_rect(x0, y1 - t, x1, y1, color)
        self.fill_rect(x0, y0, x0 + t, y1, color)
        self.fill_rect(x1 - t, y0, x1, y1, color)

    def fill_disc(self, cx, cy, r, color):
        r2 = r * r
        for y in range(cy - r, cy + r + 1):
            dy = y - cy
            dx = int((r2 - dy * dy) ** 0.5) if r2 >= dy * dy else -1
            for x in range(cx - dx, cx + dx + 1):
                self.set(x, y, color)

    def ring(self, cx, cy, r, color, t=3):
        for k in range(t):
            rr = r - k
            for a in range(720):
                th = a * math.pi / 360.0
                self.set(int(cx + rr * math.cos(th)), int(cy + rr * math.sin(th)), color)

    def thick_line(self, x0, y0, x1, y1, color, t=2):
        dx, dy = x1 - x0, y1 - y0
        dist = max(1.0, (dx * dx + dy * dy) ** 0.5)
        steps = int(dist * 2) + 1
        r = max(1, t // 2)
        for s in range(steps + 1):
            f = s / steps
            self.fill_disc(int(round(x0 + dx * f)), int(round(y0 + dy * f)), r, color)

    def fill_polygon(self, pts, color):
        # Scanline fill (even-odd), deterministic.
        ys = [p[1] for p in pts]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                for x in range(int(xs[j]), int(xs[j + 1]) + 1):
                    self.set(x, y, color)

    # ---- text ----
    def text_width(self, text, scale):
        return int(round(len(text) * ADVANCE * scale))

    def draw_text(self, x, y, text, scale, color):
        """Draw text; (x, y) is the top-left of the cap-height box."""
        t = max(1, int(round(scale * 1.05)))
        cx = x
        for ch in text:
            glyph = GLYPHS.get(ch)
            if glyph is None:
                cx += int(round(ADVANCE * scale))
                continue
            if glyph[0] == "disc":
                self.fill_disc(int(cx + 4 * scale), int(y + 6 * scale),
                               max(1, int(round(1.6 * scale))), color)
            else:
                for stroke in glyph:
                    for (ax, ay), (bx, by) in zip(stroke, stroke[1:]):
                        self.thick_line(int(round(cx + ax * scale)),
                                        int(round(y + ay * scale)),
                                        int(round(cx + bx * scale)),
                                        int(round(y + by * scale)),
                                        color, t)
            cx += int(round(ADVANCE * scale))
        return cx

    def draw_text_right(self, x_right, y, text, scale, color):
        return self.draw_text(x_right - self.text_width(text, scale), y,
                              text, scale, color)

    def draw_text_center(self, cx, y, text, scale, color):
        return self.draw_text(cx - self.text_width(text, scale) // 2, y,
                              text, scale, color)


def wrap_text(canvas, text, scale, max_w):
    words = text.split(" ")
    lines, cur = [], ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if canvas.text_width(trial, scale) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def star_points(cx, cy, r_outer, r_inner, rot=-90.0):
    pts = []
    for i in range(10):
        r = r_outer if i % 2 == 0 else r_inner
        th = math.radians(rot + i * 36.0)
        pts.append((int(cx + r * math.cos(th)), int(cy + r * math.sin(th))))
    return pts


# ---------------------------------------------------------------- drawing
def draw_badge(cv, cx, cy):
    # Ribbon tails behind the medallion.
    cv.fill_polygon([(cx - 52, cy + 62), (cx - 6, cy + 62), (cx - 16, cy + 128),
                     (cx - 34, cy + 112), (cx - 52, cy + 128)], (176, 48, 48))
    cv.fill_polygon([(cx + 52, cy + 62), (cx + 6, cy + 62), (cx + 16, cy + 128),
                     (cx + 34, cy + 112), (cx + 52, cy + 128)], (176, 48, 48))
    cv.fill_polygon([(cx - 30, cy + 58), (cx + 30, cy + 58), (cx + 22, cy + 92),
                     (cx - 22, cy + 92)], (214, 69, 69))
    # Medallion: dark rim, gold face, inner ring.
    cv.fill_disc(cx, cy, 100, GOLD_DK)
    cv.fill_disc(cx, cy, 94, GOLD)
    cv.fill_disc(cx, cy, 78, GOLD_LT)
    cv.fill_disc(cx, cy, 70, GOLD)
    cv.ring(cx, cy, 88, GOLD_LT, 3)
    # Five-point star, deep navy on gold.
    cv.fill_polygon(star_points(cx, cy, 52, 21), (18, 32, 58))
    cv.fill_polygon(star_points(cx, cy - 4, 20, 8), (255, 243, 196))


def draw_flame(cv, cx, cy, s=1.0):
    outer = [(0, -36), (12, -20), (24, -24), (18, -4), (28, 8), (22, 30),
             (0, 38), (-22, 30), (-28, 8), (-18, -4), (-24, -24), (-12, -20)]
    inner = [(0, -14), (7, -4), (13, -6), (10, 6), (14, 14), (0, 20),
             (-14, 14), (-10, 6), (-13, -6), (-7, -4)]
    cv.fill_polygon([(cx + int(x * s), cy + int(y * s)) for x, y in outer],
                    ORANGE)
    cv.fill_polygon([(cx + int(x * s), cy + int(y * s)) for x, y in inner],
                    GOLD_LT)


def build():
    cv = Canvas(W, H)
    # Background: vertical gradient + faint dot grid.
    for y in range(H):
        f = y / (H - 1)
        c = tuple(int(BG_TOP[i] + (BG_BOT[i] - BG_TOP[i]) * f) for i in range(3))
        cv.fill_rect(0, y, W, y + 1, c)
    for gy in range(120, H, 64):
        for gx in range(32, W, 64):
            cv.fill_disc(gx, gy, 2, DOT)

    # ---- top bar ----
    cv.fill_rect(0, 0, W, 76, BAR)
    cv.fill_polygon([(56, 20), (72, 38), (56, 56), (40, 38)], GOLD)
    cv.draw_text(84, 22, "AgentQuest", 3.0, WHITE)
    cv.draw_text_right(968, 28, "PROFILE", 1.9, MUTED)
    cv.fill_rect(0, 76, W, 78, CARD_EDGE)

    # ---- profile card ----
    cv.fill_rect(40, 96, 984, 272, CARD)
    cv.rect_outline(40, 96, 984, 272, CARD_EDGE, 2)
    cv.fill_disc(140, 184, 64, TEAL_DK)
    cv.ring(140, 184, 64, GOLD, 4)
    cv.draw_text(120, 154, "N", 5.0, WHITE)
    cv.draw_text(232, 128, HANDLE, 3.6, WHITE)
    cv.draw_text(232, 182, "AgentQuest Explorer - BNB Chain", 2.0, MUTED)
    # Chips.
    cv.fill_rect(232, 222, 232 + 196, 252, TEAL_DK)
    cv.draw_text(244, 230, "VERIFIED", 1.6, WHITE)
    cv.draw_text(244 + 126, 230, "✓", 1.6, WHITE)
    cv.rect_outline(440, 222, 440 + 148, 252, CARD_EDGE, 2)
    cv.draw_text(454, 230, "DEC 2026", 1.6, MUTED)

    # ---- badge card ----
    cv.fill_rect(40, 292, 984, 532, CARD)
    cv.rect_outline(40, 292, 984, 532, CARD_EDGE, 2)
    draw_badge(cv, 185, 400)
    cv.draw_text(330, 322, "AGENTQUEST BADGE", 3.2, WHITE)
    cv.draw_text(330, 380, "Minted on BNB Chain", 2.3, GOLD)
    cv.draw_text(330, 428, "Holder - @nelit-ganti", 2.2, WHITE)
    cv.draw_text(330, 472, "Status - Verified", 2.2, TEAL)
    cv.draw_text(330 + 344, 472, "✓", 2.2, TEAL)

    # ---- streak card ----
    cv.fill_rect(40, 552, 984, 692, CARD)
    cv.rect_outline(40, 552, 984, 692, CARD_EDGE, 2)
    draw_flame(cv, 112, 622, 1.0)
    cv.draw_text(176, 572, "CHECK-IN STREAK", 2.0, MUTED)
    cv.draw_text(176, 600, "Day 1", 4.6, WHITE)
    cv.draw_text(420, 606, "First check-in - 4 Dec 2026", 1.8, GOLD_LT)
    # Week dots: day 1 filled, days 2-7 outlined.
    cv.draw_text(700, 636, "THIS WEEK", 1.6, MUTED)
    for i in range(7):
        dx = 716 + i * 34
        if i == 0:
            cv.fill_disc(dx, 672, 11, GOLD)
            cv.draw_text(dx - 5, 664, "1", 1.5, (18, 32, 58))
        else:
            cv.ring(dx, 672, 11, MUTED, 2)

    # ---- wallet card ----
    cv.fill_rect(40, 712, 984, 842, CARD)
    cv.rect_outline(40, 712, 984, 842, CARD_EDGE, 2)
    cv.draw_text(64, 726, "WALLET ADDRESS", 1.9, MUTED)
    cv.draw_text(64, 756, WALLET[:22], 2.9, WHITE)
    cv.draw_text(64, 796, WALLET[22:], 2.9, WHITE)
    cv.rect_outline(820, 748, 960, 816, TEAL, 2)
    cv.draw_text_center(890, 766, "SOLANA", 1.9, TEAL)

    # ---- first check-in line ----
    cv.fill_rect(40, 862, 984, 1004, CARD)
    cv.rect_outline(40, 862, 984, 1004, CARD_EDGE, 2)
    cv.fill_rect(40, 862, 52, 1004, GOLD)
    cv.draw_text(76, 876, '"', 3.0, GOLD)
    lines = wrap_text(cv, LINE, 2.2, 860)
    y = 884
    for ln in lines:
        cv.draw_text(112, y, ln, 2.2, WHITE)
        y += 30
    return cv


# ---------------------------------------------------------------- PNG
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def write_png(cv, path):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)  # filter: none
        raw += cv.px[y * cv.w * 3:(y + 1) * cv.w * 3]
    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n"
           + _chunk(b"IHDR", ihdr)
           + _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + _chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    assert len(LINE) <= 200, f"line is {len(LINE)} chars, over 200"
    assert WALLET == "36zPXf8ftxWnpyseW8XJwjCjhmBiWeynBPfwYoobYAzc"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    path = os.path.join(out_dir, "entry.png")
    size = write_png(build(), path)
    print(f"wrote {path}: {size} bytes, {W}x{H}")


if __name__ == "__main__":
    main()
