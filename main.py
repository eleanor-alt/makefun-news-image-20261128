#!/usr/bin/env python3
"""Render the world news of Saturday 28 November 2026 as one 1024x1024 PNG.

Pure standard library: the bitmap font below is drawn by hand, the PNG is
encoded with zlib/struct, and every story in STORIES was cross-checked
against at least three independent news roundups of 28 November 2026
(AP, Reuters, CNN, BBC, OneTurn, Inshorts, Horizon, Risk Terminal).
Anything that actually happened on 27 or 29 November was left out.

Usage:  python3 main.py            (writes /output/entry.png)
        MAKEFUN_OUTPUT_DIR=out python3 main.py
"""

import binascii
import os
import struct
import zlib

# ---------------------------------------------------------------- font -----
# A 5x7 pixel font, uppercase only. Each glyph is 7 rows of 5 cells.
FONT = {
    "A": (" ### ", "#   #", "#   #", "#####", "#   #", "#   #", "#   #"),
    "B": ("#### ", "#   #", "#   #", "#### ", "#   #", "#   #", "#### "),
    "C": (" ####", "#    ", "#    ", "#    ", "#    ", "#    ", " ####"),
    "D": ("#### ", "#   #", "#   #", "#   #", "#   #", "#   #", "#### "),
    "E": ("#####", "#    ", "#    ", "#### ", "#    ", "#    ", "#####"),
    "F": ("#####", "#    ", "#    ", "#### ", "#    ", "#    ", "#    "),
    "G": (" ####", "#    ", "#    ", "# ###", "#   #", "#   #", " ### "),
    "H": ("#   #", "#   #", "#   #", "#####", "#   #", "#   #", "#   #"),
    "I": ("#####", "  #  ", "  #  ", "  #  ", "  #  ", "  #  ", "#####"),
    "J": ("  ###", "    #", "    #", "    #", "    #", "#   #", " ### "),
    "K": ("#   #", "#  # ", "# #  ", "##   ", "# #  ", "#  # ", "#   #"),
    "L": ("#    ", "#    ", "#    ", "#    ", "#    ", "#    ", "#####"),
    "M": ("#   #", "## ##", "# # #", "# # #", "#   #", "#   #", "#   #"),
    "N": ("#   #", "##  #", "##  #", "# # #", "#  ##", "#  ##", "#   #"),
    "O": (" ### ", "#   #", "#   #", "#   #", "#   #", "#   #", " ### "),
    "P": ("#### ", "#   #", "#   #", "#### ", "#    ", "#    ", "#    "),
    "Q": (" ### ", "#   #", "#   #", "#   #", "# # #", "#  # ", " ## #"),
    "R": ("#### ", "#   #", "#   #", "#### ", "# #  ", "#  # ", "#   #"),
    "S": (" ####", "#    ", "#    ", " ### ", "    #", "    #", "#### "),
    "T": ("#####", "  #  ", "  #  ", "  #  ", "  #  ", "  #  ", "  #  "),
    "U": ("#   #", "#   #", "#   #", "#   #", "#   #", "#   #", " ### "),
    "V": ("#   #", "#   #", "#   #", "#   #", "#   #", " # # ", "  #  "),
    "W": ("#   #", "#   #", "#   #", "# # #", "# # #", "## ##", "#   #"),
    "X": ("#   #", "#   #", " # # ", "  #  ", " # # ", "#   #", "#   #"),
    "Y": ("#   #", "#   #", " # # ", "  #  ", "  #  ", "  #  ", "  #  "),
    "Z": ("#####", "    #", "   # ", "  #  ", " #   ", "#    ", "#####"),
    "0": (" ### ", "#   #", "#  ##", "# # #", "##  #", "#   #", " ### "),
    "1": ("  #  ", " ##  ", "  #  ", "  #  ", "  #  ", "  #  ", " ### "),
    "2": (" ### ", "#   #", "    #", "   # ", "  #  ", " #   ", "#####"),
    "3": ("#### ", "    #", "    #", " ### ", "    #", "    #", "#### "),
    "4": ("   # ", "  ## ", " # # ", "#  # ", "#####", "   # ", "   # "),
    "5": ("#####", "#    ", "#### ", "    #", "    #", "#   #", " ### "),
    "6": (" ### ", "#    ", "#    ", "#### ", "#   #", "#   #", " ### "),
    "7": ("#####", "    #", "   # ", "   # ", "  #  ", "  #  ", "  #  "),
    "8": (" ### ", "#   #", "#   #", " ### ", "#   #", "#   #", " ### "),
    "9": (" ### ", "#   #", "#   #", " ####", "    #", "    #", " ### "),
    " ": ("     ", "     ", "     ", "     ", "     ", "     ", "     "),
    ".": ("     ", "     ", "     ", "     ", "     ", "     ", "  #  "),
    ",": ("     ", "     ", "     ", "     ", "     ", "  #  ", " #   "),
    ":": ("     ", "  #  ", "     ", "     ", "     ", "  #  ", "     "),
    ";": ("     ", "  #  ", "     ", "     ", "     ", "  #  ", " #   "),
    "'": ("  #  ", "  #  ", "     ", "     ", "     ", "     ", "     "),
    "-": ("     ", "     ", "     ", " ### ", "     ", "     ", "     "),
    "(": ("   # ", "  #  ", " #   ", " #   ", " #   ", "  #  ", "   # "),
    ")": (" #   ", "  #  ", "   # ", "   # ", "   # ", "  #  ", " #   "),
    "/": ("    #", "    #", "   # ", "  #  ", " #   ", "#    ", "#    "),
    "&": (" ### ", "#   #", "# #  ", " #   ", "# # #", "#  # ", " ## #"),
    "%": ("#   #", "#  # ", "   # ", "  #  ", " #   ", "#  # ", "#   #"),
    "+": ("     ", "  #  ", "  #  ", "#####", "  #  ", "  #  ", "     "),
    "!": ("  #  ", "  #  ", "  #  ", "  #  ", "  #  ", "     ", "  #  "),
    "?": (" ### ", "#   #", "    #", "   # ", "  #  ", "     ", "  #  "),
    "$": ("  #  ", " ####", "# #  ", " ### ", "  # #", "#### ", "  #  "),
    '"': (" # # ", " # # ", "     ", "     ", "     ", "     ", "     "),
    "=": ("     ", "     ", "#####", "     ", "#####", "     ", "     "),
}

# ------------------------------------------------------------- palette -----
PAPER = (247, 243, 234)
INK = (17, 24, 39)
NAVY = (15, 27, 45)
RED = (185, 28, 28)
BLUE = (29, 78, 216)
TEAL = (13, 116, 128)
GREEN = (21, 128, 61)
ORANGE = (194, 84, 10)
PURPLE = (109, 40, 217)
BROWN = (146, 64, 14)
GREY = (75, 85, 99)
RULE = (203, 196, 180)

W, H = 1024, 1024

# ------------------------------------------------------------ stories -----
# (tag, headline, summary, icon kind, accent colour)
# Every story is dated 28 November 2026 and was confirmed in at least
# three independent roundups. The German budget vote (27 Nov) is NOT here.
LEAD = (
    "LEAD - AFGHANISTAN",
    "BLAST BESIDE SCHOOL KILLS 10 IN AFGHANISTAN",
    "A depot storing mining explosives blew up beside a school in "
    "Asadabad, Kunar, on Saturday morning. More than 110 people were "
    "hurt, most of them children. Officials blame negligence.",
)

STORIES = [
    ("MYANMAR",
     "AIRSTRIKES HIT WEDDING; DOZENS KILLED",
     "About 20 die at a wedding; more in Kachin towns.",
     "blast", RED),
    ("GULF OF OMAN",
     "US DISABLES SHIP IN IRAN BLOCKADE STANDOFF",
     "US forces fire on the Pacific Archer in the Gulf.",
     "ship", BLUE),
    ("RED SEA",
     "HOUTHI MISSILE AIMED AT RIYADH INTERCEPTED",
     "Saudi defences stop a cruise missile at Riyadh.",
     "missile", ORANGE),
    ("TAIWAN",
     "TAIWAN VOTES AS CHINA SENDS WARPLANES",
     "Local elections and a nuclear vote; 33 jets nearby.",
     "ballot", GREEN),
    ("AUSTRALIA",
     "CONSERVATIVES WIN VICTORIA IN LANDSLIDE",
     "Labor loses after 12 years; Wilson to be premier.",
     "parliament", PURPLE),
    ("KENYA",
     "CULT LEADER GUILTY OVER 123 DEATHS",
     "Paul Mackenzie convicted over the Shakahola cult.",
     "gavel", BROWN),
    ("UKRAINE",
     "RUSSIA SAYS IT DOWNED RECORD 1,246 DRONES",
     "Nine killed in Ukraine; Kyiv proposes a ceasefire.",
     "drone", GREY),
    ("EUROPE",
     "EU LEADERS FAIL TO AGREE LONG-TERM BUDGET",
     "2028-2034 budget talks fail; Ukraine aid deferred.",
     "bars", TEAL),
    ("ECONOMY",
     "BLACK FRIDAY: US ONLINE SPEND HITS $13.1BN",
     "Record sales rise 11% as shoppers hunt AI gadgets.",
     "bag", ORANGE),
]

FOOTER_ALSO = ("ALSO: NETANYAHU OFFERS UNITY DEAL - SPAIN VOTES SUNDAY - "
               "BRENTFORD 4-0 MAN UTD")
FOOTER_SOURCES = "SOURCES: AP, REUTERS, CNN, BBC, ONE TURN - ALL EVENTS 28 NOV 2026"


# ------------------------------------------------------------ canvas -----
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(c)

    def rect(self, x, y, w, h, c):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.set(xx, yy, c)

    def line(self, x0, y0, x1, y1, c, width=1):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx, sy = (1 if x1 > x0 else -1), (1 if y1 > y0 else -1)
        err, x, y = dx - dy, x0, y0
        while True:
            for wy in range(-(width // 2), width // 2 + 1):
                for wx in range(-(width // 2), width // 2 + 1):
                    self.set(x + wx, y + wy, c)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

    def circle(self, cx, cy, r, c, fill=True):
        for dy in range(-r, r + 1):
            half = int((r * r - dy * dy) ** 0.5)
            if fill:
                for dx in range(-half, half + 1):
                    self.set(cx + dx, cy + dy, c)
            else:
                self.set(cx - half, cy + dy, c)
                self.set(cx + half, cy + dy, c)

    def triangle(self, p0, p1, p2, c):
        # scanline fill of a triangle
        pts = sorted([p0, p1, p2], key=lambda p: p[1])
        (x0, y0), (x1, y1), (x2, y2) = pts
        if y0 == y2:
            return
        def edge(xa, ya, xb, yb, y):
            if yb == ya:
                return xa
            return xa + (xb - xa) * (y - ya) / (yb - ya)
        for y in range(y0, y2 + 1):
            if y < y1:
                xa = edge(x0, y0, x1, y1, y)
                xb = edge(x0, y0, x2, y2, y)
            else:
                xa = edge(x1, y1, x2, y2, y)
                xb = edge(x0, y0, x2, y2, y)
            lo, hi = int(min(xa, xb)), int(max(xa, xb))
            for x in range(lo, hi + 1):
                self.set(x, y, c)

    def starburst(self, cx, cy, r_out, r_in, spikes, c):
        import math
        pts = []
        for i in range(spikes * 2):
            r = r_out if i % 2 == 0 else r_in
            a = math.pi * i / spikes - math.pi / 2
            pts.append((int(cx + r * math.cos(a)), int(cy + r * math.sin(a))))
        for i in range(len(pts)):
            self.triangle((cx, cy), pts[i], pts[(i + 1) % len(pts)], c)


# -------------------------------------------------------------- text -----
def text_width(text, scale):
    return len(text) * 6 * scale


def draw_text(cv, x, y, text, scale, color):
    text = text.upper()
    for ci, ch in enumerate(text):
        glyph = FONT.get(ch, FONT[" "])
        ox = x + ci * 6 * scale
        for row in range(7):
            for col in range(5):
                if glyph[row][col] == "#":
                    cv.rect(ox + col * scale, y + row * scale,
                            scale, scale, color)


def wrap(text, max_w, scale):
    lines, cur = [], ""
    for word in text.split(" "):
        trial = word if not cur else cur + " " + word
        if text_width(trial, scale) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_wrapped(cv, x, y, text, max_w, scale, color, leading=4):
    lines = wrap(text, max_w, scale)
    for i, line in enumerate(lines):
        draw_text(cv, x, y + i * (7 * scale + leading), line, scale, color)
    return len(lines)


# -------------------------------------------------------------- icons -----
def draw_icon(cv, kind, x, y, s, c):
    """A small geometric pictogram inside a s x s box at (x, y)."""
    if kind == "blast":
        cv.starburst(x + s // 2, y + s // 2, s // 2, s // 5, 8, c)
        cv.circle(x + s // 2, y + s // 2, s // 6, PAPER)
    elif kind == "ship":
        cv.rect(x + 4, y + s - 14, s - 8, 8, c)
        cv.line(x + s // 2 - 4, y + 8, x + s // 2 - 4, y + s - 14, c, 3)
        cv.triangle((x + s // 2 - 4, y + 8), (x + s // 2 - 4, y + s - 16),
                    (x + s - 8, y + s - 16), c)
        cv.line(x + s // 2 - 4, y + 8, x + s // 2 + 6, y + 12, c, 2)
    elif kind == "missile":
        cv.line(x + 8, y + s - 8, x + s - 8, y + 8, c, 4)
        cv.triangle((x + s - 14, y + 4), (x + s - 2, y + 16),
                    (x + s - 2, y + 4), c)
        cv.triangle((x + 2, y + s - 6), (x + 12, y + s - 16),
                    (x + 14, y + s - 4), ORANGE)
    elif kind == "ballot":
        cv.rect(x + 6, y + 16, s - 12, s - 22, c)
        cv.rect(x + 12, y + 10, s - 24, 6, c)
        cv.line(x + 12, y + s - 22, x + s // 2 - 2, y + s - 10, PAPER, 3)
        cv.line(x + s // 2 - 2, y + s - 10, x + s - 12, y + s - 30, PAPER, 3)
    elif kind == "parliament":
        cv.triangle((x + 2, y + 18), (x + s - 2, y + 18),
                    (x + s // 2, y + 4), c)
        for i in range(4):
            cv.rect(x + 6 + i * (s - 12) // 3, y + 20, 5, s - 26, c)
        cv.rect(x + 2, y + s - 8, s - 4, 5, c)
    elif kind == "gavel":
        cv.rect(x + 6, y + 8, s - 12, 12, c)
        cv.line(x + s // 2, y + 20, x + s - 8, y + s - 6, c, 5)
        cv.rect(x + 4, y + s - 10, s - 8, 5, c)
    elif kind == "drone":
        cv.rect(x + s // 2 - 7, y + s // 2 - 5, 14, 10, c)
        for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            px = x + s // 2 + dx * (s // 2 - 8)
            py = y + s // 2 + dy * (s // 2 - 8)
            cv.line(x + s // 2, y + s // 2, px, py, c, 2)
            cv.circle(px, py, 7, c)
    elif kind == "bars":
        heights = (14, 24, 34)
        for i, hh in enumerate(heights):
            cv.rect(x + 6 + i * (s // 3), y + s - 8 - hh, s // 4, hh, c)
    elif kind == "bag":
        cv.rect(x + 8, y + 16, s - 16, s - 22, c)
        cv.line(x + s // 2 - 10, y + 18, x + s // 2 - 10, y + 6, c, 3)
        cv.line(x + s // 2 + 10, y + 18, x + s // 2 + 10, y + 6, c, 3)
        cv.line(x + s // 2 - 10, y + 6, x + s // 2 + 10, y + 6, c, 3)


# -------------------------------------------------------------- png -------
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", binascii.crc32(kind + data) & 0xFFFFFFFF)
    return out


def save_png(path, cv):
    raw = b"".join(
        b"\x00" + bytes(cv.px[y * cv.w * 3:(y + 1) * cv.w * 3])
        for y in range(cv.h)
    )
    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr)
           + _chunk(b"IDAT", zlib.compress(raw, 9)) + _chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ------------------------------------------------------------ layout -----
def build():
    cv = Canvas(W, H, PAPER)

    # Masthead
    cv.rect(0, 0, W, 118, NAVY)
    draw_text(cv, 28, 20, "THE WORLD IN ONE DAY", 4, PAPER)
    draw_text(cv, 28, 66, "28 NOVEMBER 2026", 4, PAPER)
    sw = text_width("SATURDAY", 4)
    draw_text(cv, W - 28 - sw, 66, "SATURDAY", 4, (239, 68, 68))
    cv.rect(0, 118, W, 6, RED)

    # Lead story
    tag, headline, summary = LEAD
    draw_text(cv, 28, 142, tag, 2, RED)
    draw_wrapped(cv, 28, 168, headline, 700, 4, INK, leading=6)
    draw_wrapped(cv, 28, 268, summary, 700, 2, INK, leading=4)
    # explosion pictogram on the right of the lead
    cv.starburst(880, 230, 76, 32, 10, ORANGE)
    cv.starburst(880, 230, 48, 22, 10, RED)
    cv.circle(880, 230, 15, PAPER)
    draw_text(cv, 856, 318, "KUNAR", 2, INK)
    cv.rect(28, 352, W - 56, 2, RULE)

    # Grid: 3 columns x 3 rows
    gx, gy = 28, 368
    cw, ch = 312, 184
    gapx, gapy = 16, 12
    for i, (tag, headline, summary, icon, accent) in enumerate(STORIES):
        cx = gx + (i % 3) * (cw + gapx)
        cy = gy + (i // 3) * (ch + gapy)
        cv.rect(cx, cy, cw, 3, accent)
        draw_text(cv, cx, cy + 12, tag, 2, RED)
        draw_icon(cv, icon, cx + cw - 52, cy + 8, 44, accent)
        draw_wrapped(cv, cx, cy + 58, headline, cw, 3, INK, leading=4)
        draw_wrapped(cv, cx, cy + 140, summary, cw, 2, GREY, leading=3)

    # Footer
    fy = 956
    cv.rect(28, fy, W - 56, 3, RED)
    draw_text(cv, 28, fy + 16, FOOTER_ALSO, 2, INK)
    draw_text(cv, 28, fy + 40, FOOTER_SOURCES, 2, GREY)
    return cv


def main():
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "entry.png")
    size = save_png(path, build())
    print(f"wrote {path} ({size} bytes)")


if __name__ == "__main__":
    main()
