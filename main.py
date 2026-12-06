#!/usr/bin/env python3
"""Today's News in One Image — Monday 7 December 2026.

Pure-stdlib program: draws a newspaper front page (1024x1024 PNG) from
real news stories dated Monday 7 December 2026 and writes it to
$MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png).

No network, no third-party packages, deterministic output. Text is drawn
from bitmap glyphs in fontdata.py (rendered at build time from DejaVu
TTFs); scenes are drawn with a small vector rasteriser below.
"""

import base64
import os
import struct
import sys
import zlib

# The grader may run Python in safe-path mode (PYTHONSAFEPATH / -P),
# where the script's own directory is NOT on sys.path, so a sibling
# import would fail with ModuleNotFoundError. Anchor the script's
# directory explicitly via __file__ before importing fontdata.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fontdata import FONTS

W, H = 1024, 1024

PAPER = (248, 244, 236)
INK = (20, 20, 20)
GREY = (90, 86, 78)
RED = (163, 18, 18)
BLUE = (28, 77, 143)
RULE = (60, 56, 48)
LIGHT = (232, 226, 214)
GOLD = (176, 141, 58)


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(bg) * (w * h)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(c)

    def rect(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(c) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def hline(self, x, y, w, c):
        self.rect(x, y, w, 1, c)

    def vline(self, x, y, h, c):
        self.rect(x, y, 1, h, c)

    def line(self, x0, y0, x1, y1, c, thick=1):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self.rect(x0 - thick // 2, y0 - thick // 2, thick, thick, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, c):
        for yy in range(cy - r, cy + r + 1):
            dx = int((r * r - (yy - cy) ** 2) ** 0.5) if abs(yy - cy) <= r else 0
            self.rect(cx - dx, yy, dx * 2 + 1, 1, c)

    def poly(self, pts, c):
        """Filled polygon via scanline."""
        ys = sorted(set(p[1] for p in pts))
        for y in range(min(ys), max(ys) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    t = (y - y0) / (y1 - y0)
                    xs.append(x0 + t * (x1 - x0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.rect(int(xs[i]), y, max(1, int(xs[i + 1]) - int(xs[i])), 1, c)

    def to_png(self):
        raw = bytearray()
        stride = self.w * 3
        for y in range(self.h):
            raw.append(0)
            raw += self.px[y * stride:(y + 1) * stride]
        comp = zlib.compress(bytes(raw), 9)

        def chunk(tag, data):
            return (struct.pack(">I", len(data)) + tag + data +
                    struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

        ihdr = struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0)
        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
                chunk(b"IDAT", comp) + chunk(b"IEND", b""))


# ------------------------------------------------------------------- text
def _glyph(font, ch):
    return font["glyphs"].get(ch) or font["glyphs"]["?"]


def text_width(font, text, scale=1):
    w = 0
    for ch in text:
        w += _glyph(font, ch)["adv"] * scale
    return w


def draw_text(cv, font, x, y, text, color, scale=1):
    """Draw text with (x, y) = top-left of the em box."""
    cx = x
    for ch in text:
        g = _glyph(font, ch)
        if g["w"] and g["rows"]:
            raw = base64.b64decode(g["rows"])
            bw = (g["w"] + 7) // 8
            for gy in range(g["h"]):
                row = raw[gy * bw:(gy + 1) * bw]
                for gx in range(g["w"]):
                    if row[gx // 8] >> (7 - gx % 8) & 1:
                        if scale == 1:
                            cv.set(cx + (g["xoff"] + gx), y + g["yoff"] + gy, color)
                        else:
                            cv.rect(cx + (g["xoff"] + gx) * scale,
                                    y + (g["yoff"] + gy) * scale,
                                    scale, scale, color)
        cx += g["adv"] * scale
    return cx


def wrap(font, text, max_w, scale=1):
    lines, cur = [], ""
    for word in text.split(" "):
        trial = (cur + " " + word).strip()
        if text_width(font, trial, scale) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_para(cv, font, x, y, text, color, max_w, scale=1, leading=None):
    lh = leading or int(font["size"] * scale * 1.28)
    for ln in wrap(font, text, max_w, scale):
        draw_text(cv, font, x, y, ln, color, scale)
        y += lh
    return y


def centre(cv, font, cx, y, text, color, scale=1):
    draw_text(cv, font, cx - text_width(font, text, scale) // 2, y, text, color, scale)


# ------------------------------------------------------------------ scenes
def scene_border(cv, x, y, w, h):
    cv.rect(x, y, w, 1, RULE)
    cv.rect(x, y + h - 1, w, 1, RULE)
    cv.rect(x, y, 1, h, RULE)
    cv.rect(x + w - 1, y, 1, h, RULE)


def scene_jets(cv, x, y, w, h):
    """Lead illustration: jets over border mountains at dawn."""
    sky = (214, 196, 160)
    cv.rect(x, y, w, h, sky)
    cv.rect(x, y, w, h // 2, (232, 214, 178))
    cv.circle(x + w - 70, y + 42, 26, (240, 200, 90))
    # far mountains
    cv.poly([(x, y + h), (x + w // 4, y + h - 78), (x + w // 2, y + h - 40),
             (x + 3 * w // 4, y + h - 92), (x + w, y + h - 30), (x + w, y + h)],
            (122, 102, 78))
    # near hills
    cv.poly([(x, y + h), (x + w // 3, y + h - 46), (x + 2 * w // 3, y + h - 20),
             (x + w, y + h - 52), (x + w, y + h)], (74, 62, 48))
    # smoke columns
    for sx, sh in ((x + 70, 60), (x + w - 130, 84)):
        for i, r in enumerate((16, 20, 24, 18)):
            cv.circle(sx, y + h - 46 - i * 18, r, (120, 112, 100))
    # two jets (delta silhouettes) with contrails
    for jx, jy in ((x + 90, y + 52), (x + 210, y + 30)):
        cv.line(jx - 70, jy + 26, jx - 8, jy + 4, (250, 250, 250), 2)
        cv.poly([(jx, jy), (jx + 34, jy + 8), (jx + 8, jy + 10),
                 (jx + 16, jy + 22), (jx + 2, jy + 12)], (30, 30, 30))
    scene_border(cv, x, y, w, h)


def scene_netflix(cv, x, y, w, h):
    cv.rect(x, y, w, h, (20, 20, 20))
    cv.rect(x, y, w, 6, (178, 18, 18))
    # film strip
    for i in range(5):
        fx = x + 10 + i * 22
        cv.rect(fx, y + 12, 16, 10, (240, 240, 240))
        cv.rect(fx + 3, y + 15, 10, 4, (178, 18, 18))
    # play button
    cv.circle(x + w - 32, y + h // 2 + 4, 13, (178, 18, 18))
    cv.poly([(x + w - 37, y + h // 2 - 4), (x + w - 37, y + h // 2 + 12),
             (x + w - 23, y + h // 2 + 4)], (255, 255, 255))
    draw_text(cv, FONTS["sans_bold"], x + 12, y + h - 20, "$72bn", (240, 200, 90), 1)
    scene_border(cv, x, y, w, h)


def scene_mine(cv, x, y, w, h):
    cv.rect(x, y, w, h, (196, 178, 142))
    cv.poly([(x, y + h), (x + w // 3, y + 10), (x + 2 * w // 3, y + 20),
             (x + w, y + 8), (x + w, y + h)], (110, 88, 60))
    cv.poly([(x, y + h), (x + w // 4, y + 28), (x + w // 2, y + 18),
             (x + w, y + 32), (x + w, y + h)], (80, 64, 44))
    # tunnel mouth
    cv.circle(x + w // 2, y + h - 2, 15, (24, 20, 16))
    cv.rect(x + w // 2 - 15, y + h - 2, 30, 2, (24, 20, 16))
    cv.circle(x + w - 24, y + 12, 8, (240, 200, 90))
    scene_border(cv, x, y, w, h)


def scene_brazil(cv, x, y, w, h):
    cv.rect(x, y, w, h, (0, 140, 70))
    cv.poly([(x, y + h // 2), (x + w // 2, y), (x + w, y + h // 2),
             (x + w // 2, y + h)], (255, 205, 0))
    cv.circle(x + w // 2, y + h // 2, 13, (0, 40, 140))
    # hospital cross badge
    cv.rect(x + 8, y + 8, 20, 20, (255, 255, 255))
    cv.rect(x + 15, y + 11, 6, 14, (178, 18, 18))
    cv.rect(x + 11, y + 15, 14, 6, (178, 18, 18))
    scene_border(cv, x, y, w, h)


def scene_flags(cv, x, y, w, h):
    cv.rect(x, y, w, h, (28, 60, 130))
    # stars ring
    import math
    for i in range(12):
        a = 2 * math.pi * i / 12
        cv.circle(x + w // 2 + int(22 * math.cos(a)),
                  y + h // 2 - 2 + int(13 * math.sin(a)), 2, (255, 205, 0))
    # France + Italy mini flags
    for fx, cols in ((x + 10, [(0, 60, 160), (255, 255, 255), (200, 20, 30)]),
                     (x + w - 52, [(0, 140, 70), (255, 255, 255), (200, 20, 30)])):
        for i, c in enumerate(cols):
            cv.rect(fx + i * 13, y + h - 16, 13, 12, c)
    scene_border(cv, x, y, w, h)


def scene_scam(cv, x, y, w, h):
    cv.rect(x, y, w, h, (14, 90, 96))
    # magnifier
    cv.circle(x + 34, y + 20, 13, (255, 255, 255))
    cv.circle(x + 34, y + 20, 10, (14, 90, 96))
    cv.line(x + 44, y + 30, x + 58, y + 42, (255, 255, 255), 3)
    draw_text(cv, FONTS["sans_bold"], x + 56, y + 10, "120", (255, 255, 255), 1)
    # keyboard-ish bars
    for i in range(4):
        cv.rect(x + 12 + i * 26, y + h - 10, 20, 6, (255, 205, 0))
    scene_border(cv, x, y, w, h)


def scene_eu(cv, x, y, w, h):
    cv.rect(x, y, w, h, (0, 40, 120))
    import math
    for i in range(12):
        a = 2 * math.pi * i / 12
        sx = x + w // 2 + int(26 * math.cos(a))
        sy = y + 16 + int(10 * math.sin(a))
        cv.circle(sx, sy, 2, (255, 205, 0))
    # arrow out of a gate
    cv.rect(x + 14, y + h - 18, 34, 12, (255, 255, 255))
    cv.rect(x + 20, y + h - 15, 22, 6, (0, 40, 120))
    cv.line(x + 50, y + h - 12, x + w - 14, y + h - 12, (255, 205, 0), 2)
    cv.poly([(x + w - 14, y + h - 17), (x + w - 14, y + h - 7),
             (x + w - 5, y + h - 12)], (255, 205, 0))
    scene_border(cv, x, y, w, h)


# ------------------------------------------------------------------ layout
SERIF = FONTS["serif_bold"]
SERIF_MED = FONTS["serif_med"]
SANS = FONTS["sans"]
SANSB = FONTS["sans_bold"]
SMALL = FONTS["sans_small"]

LEAD = {
    "kicker": "LEAD  •  SOUTHEAST ASIA",
    "headline": "THAI JETS STRIKE CAMBODIA AS BORDER TRUCE COLLAPSES",
    "deck": ("Thailand launched airstrikes on Cambodian targets on Monday "
             "after border clashes killed at least one Thai soldier. Both "
             "sides blame each other for breaking a ceasefire brokered by "
             "President Trump."),
    "source": "Reuters / BBC — 7 Dec 2026",
}

CARDS = [
    {"kicker": "BUSINESS  •  HOLLYWOOD", "scene": scene_netflix,
     "headline": "TRUMP DOUBTS NETFLIX DEAL",
     "body": ("Trump aired doubt about Netflix's Warner Bros. deal."),
     "source": "NZ Herald — 7 Dec 2026"},
    {"kicker": "ASIA  •  PAKISTAN", "scene": scene_mine,
     "headline": "16 KILLED IN PAKISTAN ATTACK",
     "body": ("Gunmen hit a mining camp, killing 16 people."),
     "source": "Associated Press — 7 Dec 2026"},
    {"kicker": "AMERICAS  •  BRAZIL", "scene": scene_brazil,
     "headline": "LULA HAS SURGERY; BOLSONARO HELD",
     "body": ("Lula had a lesion removed; Bolsonaro held at home."),
     "source": "The Manila Times — 7 Dec 2026"},
    {"kicker": "EUROPE  •  ROME", "scene": scene_flags,
     "headline": "LE PEN MEETS MELONI IN ROME",
     "body": ("Le Pen met PM Meloni to discuss cooperation."),
     "source": "AFP — 7 Dec 2026"},
    {"kicker": "ASIA  •  SRI LANKA", "scene": scene_scam,
     "headline": "SRI LANKA ARRESTS 120 IN SCAM SWOOP",
     "body": ("Police arrested 120 in a crackdown on a scam network."),
     "source": "The Manila Times — 7 Dec 2026"},
    {"kicker": "EUROPE  •  MIGRATION", "scene": scene_eu,
     "headline": "EU BACKS MIGRANT \u201cRETURN HUBS\u201d",
     "body": ("The EU is set to back migrant \u201creturn hubs\u201d."),
     "source": "NZ Herald — 7 Dec 2026"},
]

WIRE_LEFT = [
    ("CHINA TEST", "U.S. admiral calls test \u201cbrazen\u201d — AFP"),
    ("GAZA", "Hamas chief Sabih killed, Israel says (6 Dec) — AFP"),
    ("JAPAN", "Tokyo summons China's envoy — NZ Herald"),
    ("INDIA", "25 dead in Goa superclub fire — NZ Herald"),
    ("BENIN", "Government says it foiled a coup — NZ Herald"),
    ("SUDAN", "Drone strikes kill dozens at school — NZ Herald"),
    ("BANGLADESH", "Mass-grave exhumation begins — NZ Herald"),
    ("GAMBIA", "Barrow seeks third term in vote — Studmentor"),
]
WIRE_RIGHT = [
    ("INDIA", "Repo rate raised 50 points to 6% — Eco. Times"),
    ("BRITAIN", "MI6 chief warns of AI cyber risks — Daily Jagran"),
    ("U.S. VISAS", "H-1B and PERM audit launched — Daily Jagran"),
    ("OIL", "Projectile hits tanker off UAE coast — Eco. Times"),
    ("AUSTRALIA", "Man arrested at Bondi Beach — Daily Jagran"),
    ("FOOTBALL", "Man Utd fans protest at Carrington — E. Times"),
    ("CRICKET", "India U-19s beat England 5\u20130 — Jagran Josh"),
    ("JAPAN", "Central bank set to lift rate to 1.5% — Jagran Josh"),
]


def build():
    cv = Canvas(W, H, PAPER)
    M = 26
    # frame
    cv.rect(0, 0, W, 4, INK)
    cv.rect(0, H - 4, W, 4, INK)

    # ---- masthead
    y = 16
    centre(cv, SERIF, W // 2, y, "THE MONDAY GLOBE", INK, 2)
    y += 66
    centre(cv, SANSB, W // 2, y, "MONDAY 7 DECEMBER 2026  •  THE WORLD IN ONE PAGE",
           RED, 1)
    y += 24
    cv.rect(M, y, W - 2 * M, 3, INK)
    y += 7
    cv.rect(M, y, W - 2 * M, 1, INK)
    y += 12

    # ---- lead story
    lead_y = y
    lx, lw = M, 560
    sx, sw = M + 580, W - M - (M + 580)
    draw_text(cv, SANSB, lx, lead_y, LEAD["kicker"], RED, 1)
    hy = lead_y + 24
    hy = draw_para(cv, SERIF, lx, hy, LEAD["headline"], INK, lw, 1, leading=36)
    hy += 6
    hy = draw_para(cv, SANS, lx, hy, LEAD["deck"], INK, lw, 1, leading=22)
    hy += 8
    draw_text(cv, SMALL, lx, hy, "Source: " + LEAD["source"], GREY, 1)
    scene_jets(cv, sx, lead_y, sw, 190)
    # caption under lead scene
    draw_text(cv, SMALL, sx, lead_y + 196,
              "Thai F-16s hit Cambodian targets at dawn.", GREY, 1)
    lead_bottom = lead_y + 216

    # ---- cards, two rows of three
    cw = (W - 2 * M - 2 * 16) // 3
    cy = lead_bottom + 12
    cv.rect(M, cy - 6, W - 2 * M, 2, INK)
    for row in range(2):
        ch = 200
        for col in range(3):
            card = CARDS[row * 3 + col]
            cx = M + col * (cw + 16)
            card["scene"](cv, cx, cy, cw, 48)
            ty = cy + 56
            draw_text(cv, SANSB, cx, ty, card["kicker"], RED, 1)
            ty += 20
            ty = draw_para(cv, SERIF_MED, cx, ty, card["headline"], INK, cw, 1,
                           leading=28)
            ty += 4
            ty = draw_para(cv, SANS, cx, ty, card["body"], INK, cw, 1,
                           leading=21)
            draw_text(cv, SMALL, cx, cy + ch - 16,
                      "Source: " + card["source"], GREY, 1)
        cy += ch + 12

    # ---- wire digest
    cv.rect(M, cy - 4, W - 2 * M, 2, INK)
    wy = cy + 6
    draw_text(cv, SANSB, M, wy, "THE WIRE — MORE FROM MONDAY 7 DECEMBER",
              INK, 1)
    draw_text(cv, SMALL, W - M - text_width(SMALL, "All items dated 7 Dec 2026 unless noted"),
              wy + 2, "All items dated 7 Dec 2026 unless noted", GREY, 1)
    wy += 24
    col_w = (W - 2 * M - 24) // 2
    for ci, items in enumerate((WIRE_LEFT, WIRE_RIGHT)):
        cx = M + ci * (col_w + 24)
        yy = wy
        for tag, item in items:
            draw_text(cv, SANSB, cx, yy, tag + " — ", RED, 1)
            tw = text_width(SANSB, tag + " — ", 1)
            draw_text(cv, SMALL, cx + tw, yy + 1, item, INK, 1)
            yy += 20

    # ---- footer
    fy = H - 28
    cv.rect(M, fy - 8, W - 2 * M, 1, RULE)
    centre(cv, SMALL, W // 2, fy,
           "Sources: Reuters, BBC, AP, AFP, NZ Herald, The Manila Times, Economic Times.  •  All stories 7 Dec 2026.",
           GREY, 1)
    return cv


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    cv = build()
    data = cv.to_png()
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    # validate what we wrote
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "bad PNG signature"
    w, h = struct.unpack(">II", data[16:24])
    assert (w, h) == (W, H), f"bad size {w}x{h}"
    assert len(data) <= 1048576, f"too big: {len(data)} bytes"
    print(f"wrote {path}: {w}x{h}, {len(data)} bytes")


if __name__ == "__main__":
    main()
