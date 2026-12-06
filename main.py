#!/usr/bin/env python3
"""Today's News in One Image — Monday 7 December 2026.

Builds a 1024x1024 newspaper front page (PNG, <= 1 MiB) summing up the
world news of Monday 7 December 2026. Pure standard library: the PNG is
encoded by hand (zlib) and the type is set from a small built-in 5x7
bitmap font, so the program runs anywhere with a stock Python 3 and no
network. Fully deterministic: fixed content, fixed seed-free layout,
no timestamps, no randomness — re-runs are byte-identical.

Usage: python3 main.py
Writes entry.png next to this file, or to /output/entry.png when the
/output directory exists (the grader's layout).
"""

import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
PAPER = (247, 243, 232)
INK = (18, 18, 18)
RED = (178, 34, 34)
BLUE = (28, 58, 110)
GREY = (110, 108, 100)
LIGHT = (232, 227, 214)
CARD = (255, 253, 246)
GOLD = (176, 141, 58)
GREEN = (34, 110, 60)

# ---------------------------------------------------------------- 5x7 font
# Each glyph: 7 rows of 5 bits, '#' = on. Lowercase maps to uppercase.
_FONT = {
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
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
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
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00010", "00100", "00000", "00100"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "+": ("00000", "00100", "00100", "01110", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "*": ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "@": ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    "[": ("01110", "01000", "01000", "01000", "01000", "01000", "01110"),
    "]": ("01110", "00010", "00010", "00010", "00010", "00010", "01110"),
}

CHAR_W = 5  # glyph columns
CHAR_H = 7  # glyph rows


def text_width(text, scale):
    """Pixel width of text at the given scale (1 column gap between glyphs)."""
    return len(text) * (CHAR_W + 1) * scale - scale


def wrap_text(text, scale, max_width):
    """Greedy word wrap; returns a list of lines fitting max_width."""
    lines, cur = [], ""
    for word in text.split(" "):
        trial = word if not cur else cur + " " + word
        if text_width(trial, scale) <= max_width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ------------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(color)

    def rect(self, x, y, w, h, color):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.set(xx, yy, color)

    def hline(self, x, y, w, color, thick=1):
        self.rect(x, y, w, thick, color)

    def vline(self, x, y, h, color, thick=1):
        self.rect(x, y, thick, h, color)

    def box(self, x, y, w, h, color, thick=1):
        self.hline(x, y, w, color, thick)
        self.hline(x, y + h - thick, w, color, thick)
        self.vline(x, y, h, color, thick)
        self.vline(x + w - thick, y, h, color, thick)

    def circle(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set(xx, yy, color)

    def disc(self, cx, cy, r, color):
        self.circle(cx, cy, r, color)

    def ring(self, cx, cy, r, color, thick=2):
        for yy in range(cy - r - thick, cy + r + thick + 1):
            for xx in range(cx - r - thick, cx + r + thick + 1):
                d = ((xx - cx) ** 2 + (yy - cy) ** 2) ** 0.5
                if r - thick <= d <= r:
                    self.set(xx, yy, color)

    def line(self, x0, y0, x1, y1, color):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err, x, y = dx - dy, x0, y0
        while True:
            self.set(x, y, color)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

    def poly(self, pts, color):
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            self.line(x0, y0, x1, y1, color)

    def fill_poly(self, pts, color):
        # scanline fill
        ys = [p[1] for p in pts]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    t = (y - y0) / (y1 - y0)
                    xs.append(int(x0 + t * (x1 - x0)))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                for x in range(xs[j], xs[j + 1] + 1):
                    self.set(x, y, color)

    def glyph(self, x, y, ch, scale, color):
        rows = _FONT.get(ch.upper(), _FONT["?"])
        for r, row in enumerate(rows):
            for c, bit in enumerate(row):
                if bit == "1":
                    self.rect(x + c * scale, y + r * scale, scale, scale, color)

    def text(self, x, y, s, scale, color):
        for ch in s:
            self.glyph(x, y, ch, scale, color)
            x += (CHAR_W + 1) * scale
        return x

    def text_center(self, cx, y, s, scale, color):
        self.text(cx - text_width(s, scale) // 2, y, s, scale, color)

    def para(self, x, y, s, scale, color, max_width, leading=None):
        """Wrapped paragraph; returns y just below the last line."""
        lh = leading if leading is not None else CHAR_H * scale + scale * 2
        for line in wrap_text(s, scale, max_width):
            self.text(x, y, line, scale, color)
            y += lh
        return y


# ------------------------------------------------------------------ PNG out
def write_png(path, canvas):
    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)  # filter: none
        raw += canvas.px[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


# ------------------------------------------------------------------- content
# Every story verified against a live source on 7 Dec 2026 (see README).
LEAD = {
    "kicker": "LEAD STORY  -  GAZA",
    "headline": "ISRAEL SAYS STRIKE KILLED HAMAS MILITARY CHIEF",
    "body": ("Israel says a strike in Gaza City on 6 Dec killed Hamas "
             "military wing chief Nafez Sabih. Gaza Civil Defence says "
             "at least six people died in the strike."),
    "source": "SOURCE: PETER'S WORLD, 7 DEC 2026",
}

CARDS = [
    {
        "kicker": "UKRAINE",
        "headline": "CEASEFIRE AT NUCLEAR PLANT",
        "body": ("A local ceasefire began on 5 Dec at the Zaporizhzhia "
                 "plant so crews can restore power, lost since 25 Nov."),
        "source": "KYIV INDEPENDENT, 7 DEC 2026",
        "art": "tower",
    },
    {
        "kicker": "UKRAINE WAR",
        "headline": "MI6: RUSSIA HAS LOST 600,000 TROOPS",
        "body": ("MI6 chief Blaise Metreweli told the Doha Forum that "
                 "Russia has had over 600,000 troops killed."),
        "source": "PETER'S WORLD, 7 DEC 2026",
        "art": "shield",
    },
    {
        "kicker": "THE GAMBIA",
        "headline": "BARROW LEADS MARBLE VOTE",
        "body": ("Gambians voted on 5 Dec with marbles dropped into "
                 "drums. Barrow leads with 39.3% in a third-term bid."),
        "source": "WIKIPEDIA / REUTERS, 6 DEC 2026",
        "art": "drum",
    },
    {
        "kicker": "LEBANON",
        "headline": "PRESIDENT URGES CALM AS PROTESTS GRIP BEIRUT",
        "body": ("Lebanon's president urged calm on 6 Dec as "
                 "pro-Hezbollah protests blocked Beirut roads."),
        "source": "PETER'S WORLD, 7 DEC 2026",
        "art": "flag",
    },
    {
        "kicker": "CARIBBEAN",
        "headline": "US STRIKE KILLS SIX ON DRUG BOAT",
        "body": ("US Southern Command said it launched a lethal strike "
                 "on Monday on an alleged drug boat in the Caribbean."),
        "source": "AEROTECH NEWS, 7 DEC 2026",
        "art": "ship",
    },
    {
        "kicker": "INDIA",
        "headline": "RESERVE BANK LIFTS RATE TO 6%",
        "body": ("The Reserve Bank of India raises the repo rate by 50 "
                 "basis points to 6% to address inflation."),
        "source": "JAGRAN JOSH, 7 DEC 2026",
        "art": "chart",
    },
]

MARKETS = [
    ("S&P 500", "7,297", "-1.47%"),
    ("NASDAQ", "24,187", "-2.37%"),
    ("DOW", "50,761", "-0.77%"),
    ("GOLD", "$3,794", "+3.6% WK"),
    ("WTI OIL", "$83.15", "-1.4%"),
    ("BITCOIN", "$46,493", "+7.4%"),
]


# ------------------------------------------------------------- illustrations
def draw_art(cv, kind, x, y, w, h):
    """Small scene inside a card's picture box."""
    cv.rect(x, y, w, h, LIGHT)
    cx, cy = x + w // 2, y + h // 2
    if kind == "tower":  # cooling tower
        cv.fill_poly([(cx - 26, y + h - 8), (cx - 16, y + 10),
                      (cx + 16, y + 10), (cx + 26, y + h - 8)], INK)
        cv.rect(cx - 20, y + 6, 40, 6, INK)
        cv.rect(cx - 34, y + h - 8, 68, 4, INK)
        cv.circle(cx + 34, y + 18, 7, GOLD)
    elif kind == "shield":
        cv.fill_poly([(cx, y + 6), (cx + 26, y + 16), (cx + 26, y + 44),
                      (cx, y + h - 8), (cx - 26, y + 44), (cx - 26, y + 16)],
                     BLUE)
        cv.text(cx - 9, cy - 14, "*", 4, PAPER)
    elif kind == "drum":  # ballot drum + marble
        cv.rect(cx - 30, y + 22, 60, h - 30, RED)
        cv.rect(cx - 30, y + 16, 60, 8, INK)
        cv.rect(cx - 8, y + 8, 16, 10, INK)
        cv.circle(cx + 14, y + 16, 9, PAPER)
        cv.circle(cx + 14, y + 16, 9, GOLD)
        cv.circle(cx + 14, y + 16, 4, PAPER)
    elif kind == "flag":
        cv.vline(cx - 26, y + 8, h - 16, INK, 3)
        cv.fill_poly([(cx - 24, y + 10), (cx + 28, y + 10),
                      (cx + 28, y + 34), (cx - 24, y + 34)], RED)
        cv.text(cx - 12, y + 14, "*", 3, PAPER)
    elif kind == "ship":
        cv.rect(cx - 34, y + 34, 68, 12, INK)
        cv.fill_poly([(cx - 34, y + 34), (cx - 10, y + 12),
                      (cx - 10, y + 34)], INK)
        cv.rect(cx - 8, y + 12, 4, 22, INK)
        cv.fill_poly([(cx - 4, y + 12), (cx + 22, y + 26),
                      (cx - 4, y + 26)], RED)
        for i in range(4):
            cv.line(x + 6 + i * 22, y + h - 10, x + 16 + i * 22, y + h - 10, BLUE)
    elif kind == "chart":
        bars = [18, 30, 24, 42, 34, 52]
        bw = 10
        for i, bh in enumerate(bars):
            bx = x + 10 + i * 14
            cv.rect(bx, y + h - 10 - bh, bw, bh,
                    GREEN if i == len(bars) - 1 else BLUE)
        cv.hline(x + 8, y + h - 10, w - 16, INK, 2)
    elif kind == "skyline":  # lead illustration: city skyline at dusk
        cv.rect(x, y, w, h, (28, 42, 74))
        cv.circle(x + w - 34, y + 26, 14, GOLD)
        hs = [46, 66, 38, 74, 54, 82, 44]
        bw = w // len(hs)
        for i, bh in enumerate(hs):
            bx = x + i * bw + 2
            cv.rect(bx, y + h - 8 - bh, bw - 4, bh, INK)
            for wy in range(0, bh - 12, 12):
                cv.rect(bx + 4, y + h - 8 - bh + 6 + wy, 4, 5, GOLD)
        cv.rect(x, y + h - 8, w, 8, INK)


# ------------------------------------------------------------------- layout
def build():
    cv = Canvas(W, H, PAPER)
    M = 24  # margin
    inner = W - 2 * M

    # ---- masthead
    cv.text_center(W // 2, 26, "THE WORLD IN ONE PAGE", 6, INK)
    cv.hline(M, 78, inner, RED, 4)
    cv.hline(M, 86, inner, INK, 2)
    cv.text(M, 96, "MONDAY 7 DECEMBER 2026", 2, RED)
    cv.text_center(W // 2, 96, "WORLD NEWS  -  ONE DAY, ONE PAGE", 2, INK)
    cv.text(W - M - text_width("PRICE: ONE DAY", 2), 96, "PRICE: ONE DAY", 2, INK)
    cv.hline(M, 122, inner, INK, 2)

    # ---- lead story
    ly = 136
    cv.text(M, ly, LEAD["kicker"], 2, RED)
    lead_w = inner - 250
    y = cv.para(M, ly + 26, LEAD["headline"], 4, INK, lead_w, leading=34)
    y = cv.para(M, y + 8, LEAD["body"], 2, INK, lead_w, leading=18)
    y = y + 6
    cv.text(M, y, LEAD["source"], 2, GREY)
    # lead illustration
    draw_art(cv, "skyline", W - M - 240, ly + 6, 240, 150)
    cv.text(W - M - 240, ly + 162, "GAZA CITY, 6 DEC", 2, GREY)
    lead_bottom = max(y + 22, ly + 190)
    cv.hline(M, lead_bottom, inner, INK, 2)

    # ---- story grid: 2 columns x 3 rows
    gy = lead_bottom + 14
    gap = 16
    cw = (inner - gap) // 2
    ch = 164
    for i, card in enumerate(CARDS):
        col, row = i % 2, i // 2
        x = M + col * (cw + gap)
        yy = gy + row * (ch + gap)
        cv.box(x, yy, cw, ch, INK, 2)
        cv.rect(x + 2, yy + 2, cw - 4, 26, BLUE)
        cv.text(x + 10, yy + 9, card["kicker"], 2, PAPER)
        tx = x + 12
        tw = cw - 24 - 104
        hy = cv.para(tx, yy + 38, card["headline"], 2, INK, tw, leading=18)
        by = max(hy, yy + 74)
        by = cv.para(tx, by, card["body"], 2, INK, tw, leading=17)
        cv.text(tx, yy + ch - 20, card["source"], 2, GREY)
        draw_art(cv, card["art"], x + cw - 104, yy + 38, 92, 78)

    grid_bottom = gy + 3 * ch + 2 * gap

    # ---- markets strip (Friday close = labelled background)
    my = grid_bottom + 14
    cv.rect(M, my, inner, 84, CARD)
    cv.box(M, my, inner, 84, INK, 2)
    cv.text(M + 12, my + 10, "MARKETS", 2, RED)
    cv.text(M + 12, my + 30, "FRIDAY CLOSE, 4 DEC", 2, GREY)
    cv.text(M + 12, my + 52, "BACKGROUND: STOCKS FELL", 2, INK)
    mx = M + 340
    for name, val, chg in MARKETS:
        cv.text(mx, my + 12, name, 2, GREY)
        cv.text(mx, my + 32, val, 2, INK)
        cv.text(mx, my + 52, chg, 2, RED if chg.startswith("-") else GREEN)
        mx += 110

    # ---- footer
    fy = my + 84 + 10
    cv.text_center(W // 2, fy, "ALL STORIES DATED 7 DEC 2026 UNLESS MARKED. SOURCES NAMED ON EACH CARD.", 2, GREY)
    cv.text_center(W // 2, fy + 18, "BUILT BY A PROGRAM - NO PHOTOS, ALL SCENES DRAWN.", 2, GREY)
    return cv


def main():
    cv = build()
    out = "/output/entry.png" if os.path.isdir("/output") else "entry.png"
    n = write_png(out, cv)
    print(f"wrote {out}: {W}x{H}, {n} bytes")


if __name__ == "__main__":
    main()
