#!/usr/bin/env python3
"""Draw the front page of Saturday 5 December 2026 in one image.

A pure-stdlib Python program: it renders a newspaper front page (masthead,
lead story, four story panels, an "also today" ticker) with a hand-built 5x7
bitmap font, and writes it as a deterministic PNG to /output/entry.png
(or $MAKEFUN_OUTPUT_DIR/entry.png locally). No network, no clock, no random
input: two runs write byte-identical files.

Stories are the events first reported on 5 December 2026 (Lebanon grenade
attack, Bitcoin below $50,000, Gukesh-Sindarov Game 9 draw, Bolton jailed,
Fort Hood execution cleared, Kim ends China visit, UN Horn of Africa appeal,
Gaza rains, India bills, World Soil Day).
"""

import os
import struct
import sys
import zlib

# ---------------------------------------------------------------- font: 5x7
# Each glyph is 7 rows of 5 bits, '#' = ink. Uppercase, digits and the
# punctuation the page text needs. Drawn from scratch for this page.

FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
}

FONT.update({
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
})

# ------------------------------------------------------------------ palette
PAPER = (248, 243, 230)
INK = (26, 26, 26)
RED = (176, 42, 32)
BLUE = (31, 68, 120)
GREY = (120, 116, 108)
LIGHT = (232, 226, 212)
GREEN = (46, 110, 62)
GOLD = (198, 158, 46)

W, H = 1024, 1024


class Canvas:
    """An RGB pixel buffer with tiny vector helpers."""

    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = c

    def rect(self, x, y, w, h, c):
        x0, y0 = max(x, 0), max(y, 0)
        x1, y1 = min(x + w, self.w), min(y + h, self.h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = c

    def hline(self, x, y, w, c, t=1):
        self.rect(x, y, w, t, c)

    def vline(self, x, y, h, c, t=1):
        self.rect(x, y, t, h, c)

    def line(self, x0, y0, x1, y1, c):
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set(x0, y0, c)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, c, fill=False):
        x, y, d = 0, r, 3 - 2 * r
        while x <= y:
            pts = [(cx + x, cy + y), (cx - x, cy + y), (cx + x, cy - y),
                   (cx - x, cy - y), (cx + y, cy + x), (cx - y, cy + x),
                   (cx + y, cy - x), (cx - y, cy - x)]
            if fill:
                for px, py in pts:
                    self.hline(min(px, cx), py, abs(px - cx) + 1, c)
            else:
                for px, py in pts:
                    self.set(px, py, c)
            if d < 0:
                d += 4 * x + 6
            else:
                d += 4 * (x - y) + 10
                y -= 1
            x += 1

    # ------------------------------------------------------------- text
    def text(self, s, x, y, scale, c):
        """Draw uppercase text; returns the x just past the last glyph."""
        cx = x
        for ch in s:
            g = FONT.get(ch)
            if g is None:
                cx += 6 * scale
                continue
            for r, row in enumerate(g):
                for col, bit in enumerate(row):
                    if bit == "1":
                        self.rect(cx + col * scale, y + r * scale,
                                  scale, scale, c)
            cx += 6 * scale
        return cx

    def text_w(self, s, scale):
        return len(s) * 6 * scale - scale

    def text_centred(self, s, cx, y, scale, c):
        self.text(s, cx - self.text_w(s, scale) // 2, y, scale, c)

    def wrap(self, s, width, scale):
        """Greedy word wrap; returns a list of lines fitting width px."""
        words, lines, cur = s.split(" "), [], ""
        for wd in words:
            trial = wd if not cur else cur + " " + wd
            if self.text_w(trial, scale) <= width:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                cur = wd
        if cur:
            lines.append(cur)
        return lines


# -------------------------------------------------------------- pictograms
def burst(cv, cx, cy, r, c):
    """An explosion star: rays out of a filled core."""
    for k in range(16):
        import math
        a = math.pi * 2 * k / 16
        rr = r if k % 2 == 0 else int(r * 0.45)
        cv.line(cx, cy, int(cx + rr * math.cos(a)),
                int(cy + rr * math.sin(a)), c)
    cv.circle(cx, cy, int(r * 0.30), c, fill=True)
    cv.circle(cx, cy, int(r * 0.16), PAPER, fill=True)


def skyline(cv, x, y, w, h, c):
    """A row of plain buildings under the burst."""
    heights = [0.55, 0.8, 0.45, 0.95, 0.65, 0.75, 0.5]
    bw = w // len(heights)
    for i, f in enumerate(heights):
        bh = int(h * f)
        cv.rect(x + i * bw + 2, y + h - bh, bw - 4, bh, c)
        for wy in range(y + h - bh + 6, y + h - 4, 12):
            for wx in range(x + i * bw + 6, x + (i + 1) * bw - 6, 10):
                cv.rect(wx, wy, 3, 4, PAPER)


def chart_fall(cv, x, y, w, h, c):
    """A line chart falling through a dashed $50,000 line."""
    cv.hline(x, y + h // 2, w, RED, 2)
    for xx in range(x, x + w, 12):
        cv.rect(xx, y + h // 2, 5, 2, RED)
    pts = [(0, 0.10), (0.2, 0.22), (0.4, 0.18), (0.55, 0.42),
           (0.7, 0.55), (0.85, 0.78), (1.0, 0.92)]
    for (fx0, fy0), (fx1, fy1) in zip(pts, pts[1:]):
        cv.line(x + int(fx0 * w), y + int(fy0 * h),
                x + int(fx1 * w), y + int(fy1 * h), c)
    cv.circle(x + w - 4, y + int(0.92 * h), 5, RED, fill=True)


def chessboard(cv, x, y, s):
    """An 8x8 board with a few pieces as filled dots."""
    cell = s // 8
    for r in range(8):
        for col in range(8):
            if (r + col) % 2 == 0:
                cv.rect(x + col * cell, y + r * cell, cell, cell, INK)
    for (r, col, c) in [(0, 4, PAPER), (0, 3, PAPER), (7, 4, RED),
                        (7, 3, RED), (3, 4, GOLD), (4, 3, GOLD)]:
        cv.circle(x + col * cell + cell // 2, y + r * cell + cell // 2,
                  cell // 3, c, fill=True)


def prison_bars(cv, x, y, w, h, c):
    for i in range(6):
        bx = x + 6 + i * (w - 12) // 5
        cv.vline(bx, y, h, c, 4)
    cv.hline(x, y, w, c, 4)
    cv.hline(x, y + h - 4, w, c, 4)


def two_flags(cv, x, y, w, h):
    """China's red flag with stars beside Korea's striped flag."""
    fw, fh = w // 2 - 6, h
    cv.rect(x, y, fw, fh, RED)
    for sx, sy in [(10, 10), (26, 16), (30, 28), (20, 34), (10, 26)]:
        cv.circle(x + sx, y + sy, 3, GOLD, fill=True)
    x2 = x + fw + 12
    cv.rect(x2, y, fw, fh // 3, BLUE)
    cv.rect(x2, y + fh // 3, fw, fh // 3, PAPER)
    cv.rect(x2, y + 2 * fh // 3, fw, fh // 3, RED)
    cv.circle(x2 + fw // 2, y + fh // 2, 9, RED, fill=True)


# ------------------------------------------------------------------- page
def draw_page():
    cv = Canvas(W, H, PAPER)
    cv.rect(14, 14, W - 28, H - 28, INK)          # outer frame (as border)
    cv.rect(18, 18, W - 36, H - 36, PAPER)        # paper inside the frame

    # Masthead
    cv.text_centred("THE WORLD IN ONE DAY", W // 2, 40, 6, INK)
    cv.hline(48, 108, W - 96, INK, 3)
    cv.text_centred("SATURDAY, 5 DECEMBER 2026", W // 2, 126, 4, RED)
    cv.text_centred("THE DAY'S NEWS IN ONE PICTURE", W // 2, 164, 2, GREY)
    cv.hline(48, 196, W - 96, INK, 2)

    # ---- lead story: Lebanon -------------------------------------------
    ly = 214
    cv.text("LEBANON", 48, ly, 3, RED)
    cv.hline(48, ly + 28, W - 96, INK, 2)
    burst(cv, 170, ly + 130, 62, RED)
    skyline(cv, 60, ly + 200, 220, 62, INK)
    head = ["GRENADE BLAST WOUNDS", "SOLDIERS AT HEZBOLLAH", "PROTESTS"]
    hy = ly + 44
    for ln in head:
        cv.text(ln, 320, hy, 5, INK)
        hy += 42
    cap = cv.wrap("GRENADE ATTACK INJURES TROOPS AS DEMONSTRATIONS "
                  "SPREAD ACROSS THE COUNTRY", 640, 2)
    cy = hy + 10
    for ln in cap:
        cv.text(ln, 320, cy, 2, INK)
        cy += 20

    # ---- row 2: markets + chess -----------------------------------------
    ry = 500
    pw = (W - 96 - 24) // 2
    # markets panel
    cv.rect(48, ry, pw, 190, LIGHT)
    cv.text("MARKETS", 64, ry + 12, 3, RED)
    cv.text("BITCOIN SLIDES BELOW", 64, ry + 48, 3, INK)
    cv.text("$50,000", 64, ry + 74, 3, INK)
    chart_fall(cv, 64, ry + 112, pw - 32, 56, BLUE)
    cv.text("FEARS OVER ENCRYPTION SECURITY HIT CRYPTO", 64, ry + 172, 1, GREY)
    # chess panel
    cx0 = 48 + pw + 24
    cv.rect(cx0, ry, pw, 190, LIGHT)
    cv.text("CHESS", cx0 + 16, ry + 12, 3, RED)
    cv.text("GAME 9 DRAWN IN WORLD", cx0 + 16, ry + 48, 3, INK)
    cv.text("CHESS CHAMPIONSHIP", cx0 + 16, ry + 74, 3, INK)
    chessboard(cv, cx0 + 16, ry + 100, 80)
    clines = cv.wrap("SINDAROV KEEPS LEAD OVER GUKESH. GAME 9 ENDS IN "
                     "A DRAW.", pw - 132, 2)
    cyy = ry + 118
    for ln in clines:
        cv.text(ln, cx0 + 116, cyy, 2, INK)
        cyy += 22

    # ---- row 3: United States + Asia ------------------------------------
    ry = 706
    cv.rect(48, ry, pw, 190, LIGHT)
    cv.text("UNITED STATES", 64, ry + 12, 3, RED)
    cv.text("BOLTON JAILED OVER", 64, ry + 48, 3, INK)
    cv.text("CLASSIFIED FILES", 64, ry + 74, 3, INK)
    prison_bars(cv, 64, ry + 112, 120, 56, INK)
    ulines = cv.wrap("EX-TRUMP ADVISER SENTENCED FOR MISHANDLING "
                     "DOCUMENTS.", 284, 2)
    uyy = ry + 112
    for ln in ulines:
        cv.text(ln, 200, uyy, 2, INK)
        uyy += 22
    cv.text("COURT REFUSES TO HALT FORT HOOD EXECUTION.", 64, ry + 172, 1, GREY)
    cx0 = 48 + pw + 24
    cv.rect(cx0, ry, pw, 190, LIGHT)
    cv.text("ASIA", cx0 + 16, ry + 12, 3, RED)
    cv.text("KIM ENDS STATE VISIT", cx0 + 16, ry + 48, 3, INK)
    cv.text("TO CHINA", cx0 + 16, ry + 74, 3, INK)
    two_flags(cv, cx0 + 16, ry + 112, 120, 56)
    alines = cv.wrap("NORTH KOREAN LEADER RETURNS HOME AFTER TALKS "
                     "WITH XI.", 284, 2)
    ayy = ry + 112
    for ln in alines:
        cv.text(ln, cx0 + 152, ayy, 2, INK)
        ayy += 22
    cv.text("KIM MET XI IN BEIJING.", cx0 + 16, ry + 172, 1, GREY)

    # ---- ticker ----------------------------------------------------------
    ty = 912
    cv.hline(48, ty, W - 96, INK, 2)
    cv.text("ALSO TODAY:", 48, ty + 14, 2, RED)
    cv.text("UN SEEKS $2.8BN FOR HORN OF AFRICA - RAINS FLOOD GAZA CAMPS",
            48, ty + 38, 2, INK)
    cv.text("INDIA PASSES WOMEN'S RESERVATION BILLS - WORLD SOIL DAY",
            48, ty + 58, 2, INK)
    cv.hline(48, 986, W - 96, INK, 2)
    cv.text_centred("DRAWN FROM REPORTS PUBLISHED SATURDAY 5 DECEMBER 2026",
                    W // 2, 994, 1, GREY)
    return cv


# ------------------------------------------------------------------- PNG
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    return out + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)


def encode_png(cv):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)  # filter: none
        raw += cv.px[y * cv.w * 3:(y + 1) * cv.w * 3]
    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", ihdr)
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    return png


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    png = encode_png(draw_page())
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(png)
    print(f"wrote {path}: {len(png)} bytes, {W}x{H}")
    if len(png) > 1048576:
        print("ERROR: over the 1 MiB cap", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
