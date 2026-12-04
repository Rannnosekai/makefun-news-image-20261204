#!/usr/bin/env python3
"""make.fun bounty entry: "Sum up 4 December's world news in one image".

Generates a 1024x1024 PNG news poster for Friday, 4 December 2026.
STANDARD LIBRARY ONLY. No network access at runtime: all news text is
embedded below as data. Output is fully deterministic: running this script
twice produces byte-identical PNGs.

Usage: python3 main.py
Writes: /output/entry.png  and  ./entry.png (next to this script).
"""

import os
import struct
import zlib

W = H = 1024

# ---------------------------------------------------------------------------
# Embedded 5x7 bitmap font. Each glyph is 7 rows of 5 characters ('#'=on).
# Covers A-Z, a-z, 0-9, space and common punctuation. All text in this
# program is ASCII and uses only characters present in this table.
# ---------------------------------------------------------------------------
FONT = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "a": (".....", ".###.", "....#", ".####", "#...#", "#...#", ".###."),
    "b": ("#....", "#....", "####.", "#...#", "#...#", "#...#", "####."),
    "c": (".....", ".....", ".####", "#....", "#....", "#....", ".####"),
    "d": ("....#", "....#", ".####", "#...#", "#...#", "#...#", ".####"),
    "e": (".....", ".....", ".###.", "#...#", "#####", "#....", ".###."),
    "f": ("..##.", ".#..#", ".#...", "####.", ".#...", ".#...", ".#..."),
    "g": (".....", ".###.", "#...#", "#...#", "#...#", ".####", "##..."),
    "h": ("#....", "#....", "####.", "#...#", "#...#", "#...#", "#...#"),
    "i": (".....", "..#..", ".....", ".##..", "..#..", "..#..", ".###."),
    "j": (".....", "..#..", ".....", ".##..", "..#..", "..#..", "##..."),
    "k": ("#....", "#....", "#..#.", "#.#..", "##...", "#.#..", "#..#."),
    "l": (".##..", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "m": (".....", ".....", "##.#.", "#.#.#", "#.#.#", "#.#.#", "#.#.#"),
    "n": (".....", ".....", "####.", "#...#", "#...#", "#...#", "#...#"),
    "o": (".....", ".....", ".###.", "#...#", "#...#", "#...#", ".###."),
    "p": (".....", ".....", "####.", "#...#", "#...#", "####.", "#...."),
    "q": (".....", ".....", ".####", "#...#", "#...#", ".####", "....#"),
    "r": (".....", ".....", "#.##.", "##..#", "#....", "#....", "#...."),
    "s": (".....", ".....", ".####", "#....", ".###.", "....#", "####."),
    "t": (".#...", ".#...", "####.", ".#...", ".#...", ".#...", "..##."),
    "u": (".....", ".....", "#...#", "#...#", "#...#", "#..##", ".##.#"),
    "v": (".....", ".....", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "w": (".....", ".....", "#...#", "#...#", "#.#.#", "#.#.#", ".#.#."),
    "x": (".....", ".....", "#...#", ".#.#.", "..#..", ".#.#.", "#...#"),
    "y": (".....", ".....", "#...#", "#...#", "#...#", ".####", "....#"),
    "z": (".....", ".....", "#####", "....#", "...#.", "..#..", "#####"),
    "0": (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "...#.", "..#..", "..#..", "..#.."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".....", ".##..", ".#..."),
    ":": (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ";": (".....", ".##..", ".##..", ".....", ".##..", ".#...", "....."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    '"': (".#.#.", ".#.#.", ".#.#.", ".....", ".....", ".....", "....."),
    "-": (".....", ".....", ".....", ".###.", ".....", ".....", "....."),
    "(": ("...##", "..#..", ".#...", ".#...", ".#...", "..#..", "...##"),
    ")": ("##...", "..#..", "...#.", "...#.", "...#.", "..#..", "##..."),
    "/": ("....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."),
    "%": ("##..#", "##.#.", "..#..", "..#..", ".#...", "#.##.", "#..##"),
    "+": (".....", "..#..", "..#..", ".###.", "..#..", "..#..", "....."),
    "&": (".##..", "#..#.", "#..#.", ".#...", "#.#.#", "#..#.", ".##.#"),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "=": (".....", ".....", ".###.", ".....", ".###.", ".....", "....."),
    "$": ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
    "@": (".###.", "#...#", "#.###", "#.#.#", "#.###", "#....", ".###."),
    "#": (".#.#.", ".#.#.", "#####", ".#.#.", "#####", ".#.#.", ".#.#."),
    "*": (".....", ".#.#.", "..#..", "#####", "..#..", ".#.#.", "....."),
    "_": (".....", ".....", ".....", ".....", ".....", ".....", "#####"),
}

# ---------------------------------------------------------------------------
# Stories for Friday, 4 December 2026. Every headline/sub-line matches a
# real story found in reporting on 4 Dec 2026 (sources listed in FOOTER).
# Headlines are <= 38 chars (fit one line at scale 4), sub-lines <= 77
# chars (fit one line at scale 2).
# ---------------------------------------------------------------------------
STORIES = [
    {
        "num": "01", "tag": "EUROPE - UKRAINE",
        "headline": "KYIV MOURNS ITS DEAD",
        "sub": "Day of mourning after Russian strikes killed 13 in Kyiv over two days.",
    },
    {
        "num": "02", "tag": "MIDDLE EAST",
        "headline": "IRAN CLAIMS TANKER HIT MINE",
        "sub": "Fifth such claim in a week; US calls the reports false. No ship named.",
    },
    {
        "num": "03", "tag": "ASIA",
        "headline": "KIM RETURNS TO PYONGYANG",
        "sub": "First state visit to China ends after talks with Xi in Beijing, Tianjin.",
    },
    {
        "num": "04", "tag": "UNITED STATES",
        "headline": "US JOBS REPORT DUE TODAY",
        "sub": "Economists expect about 90,000 new jobs; jobless rate seen at 4.1%.",
    },
    {
        "num": "05", "tag": "EUROPE - ITALY",
        "headline": "ITALY GRINDS TO A HALT",
        "sub": "Nationwide general strike halts trains from 9pm Thursday to 9pm Friday.",
    },
    {
        "num": "06", "tag": "TECHNOLOGY",
        "headline": "NVIDIA CHIPS SMUGGLED TO CHINA",
        "sub": "Nvidia chief tells US Senate its AI chips were smuggled into China.",
    },
    {
        "num": "07", "tag": "SOUTH AMERICA",
        "headline": "VENEZUELA'S GONZALEZ TO RETURN",
        "sub": "Opposition leader to end two years in exile, SCMP reports.",
    },
    {
        "num": "08", "tag": "CLIMATE",
        "headline": "RECORD EL NINO SET TO PERSIST",
        "sub": "UN warns the strongest El Nino on record will persist well into next year.",
    },
]

KICKER = "EIGHT STORIES FROM AROUND THE WORLD"
TITLE = "WORLD NEWS"
DATE_LINE = "FRIDAY, 4 DECEMBER 2026"
FOOTER_1 = "Sources: UNN, LB.ua, Al Arabiya, CNN, Yonhap, Newsquawk, Dolcevia, SCMP."
FOOTER_2 = "Headlines verified against reporting on 4 December 2026."

# ---------------------------------------------------------------------------
# Palette
# ---------------------------------------------------------------------------
NAVY = (14, 30, 51)        # masthead band
PAPER = (247, 244, 237)    # body background
INK = (22, 35, 58)         # headlines
RED = (193, 39, 45)        # story numbers, masthead bar
ORANGE = (232, 99, 44)     # kicker on navy
GOLD = (232, 184, 75)      # date line on navy
TAG_GRAY = (107, 114, 128) # story tags
SUB_GRAY = (74, 85, 104)   # sub-lines
HAIR = (217, 210, 195)     # hairline rules
WHITE = (255, 255, 255)
FOOT_GRAY = (90, 96, 110)  # footer text

MARGIN = 48
MASTHEAD_H = 180
RED_BAR_H = 6
STORY_TOP = 206
PITCH = 92
FOOTER_RULE_Y = 946
FOOTER_LINE1_Y = 960
FOOTER_LINE2_Y = 982


# ---------------------------------------------------------------------------
# Canvas helpers (RGB bytearray, row-major)
# ---------------------------------------------------------------------------
class Canvas:
    def __init__(self, w, h, color):
        self.w = w
        self.h = h
        self.px = bytearray(color * (w * h))

    def fill_rect(self, x, y, w, h, color):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(color) * (x1 - x0)
        for yy in range(y0, y1):
            off = (yy * self.w + x0) * 3
            self.px[off:off + len(row)] = row

    def set_pixel(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            off = (y * self.w + x) * 3
            self.px[off] = color[0]
            self.px[off + 1] = color[1]
            self.px[off + 2] = color[2]


def text_width(text, scale):
    return len(text) * 6 * scale


def _draw_text_once(cv, x, y, text, scale, color):
    for i, ch in enumerate(text):
        glyph = FONT.get(ch, FONT["?"])
        cx = x + i * 6 * scale
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == "#":
                    cv.fill_rect(cx + col * scale, y + row * scale,
                                 scale, scale, color)


def draw_text(cv, x, y, text, scale, color, bold=False):
    _draw_text_once(cv, x, y, text, scale, color)
    if bold:
        # Double-strike: bold offset grows with scale so it stays visible.
        dx = 1 if scale < 6 else 2
        _draw_text_once(cv, x + dx, y, text, scale, color)


# ---------------------------------------------------------------------------
# PNG encoder (stdlib only). Fixed zlib level -> deterministic bytes.
# ---------------------------------------------------------------------------
def png_bytes(width, height, rgb):
    raw = bytearray()
    stride = width * 3
    for y in range(height):
        raw.append(0)  # filter type: None
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(typ, data):
        out = struct.pack(">I", len(data)) + typ + data
        out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


# ---------------------------------------------------------------------------
# Layout
# ---------------------------------------------------------------------------
def render():
    cv = Canvas(W, H, PAPER)

    # Masthead band (navy) + red rule under it.
    cv.fill_rect(0, 0, W, MASTHEAD_H, NAVY)
    cv.fill_rect(0, MASTHEAD_H, W, RED_BAR_H, RED)

    draw_text(cv, MARGIN, 30, KICKER, 2, ORANGE)
    draw_text(cv, MARGIN, 54, TITLE, 10, WHITE, bold=True)
    draw_text(cv, MARGIN, 146, DATE_LINE, 3, GOLD)

    # Stories.
    for i, s in enumerate(STORIES):
        ty = STORY_TOP + i * PITCH
        # Number (red, scale 3) + tag (gray, scale 2), vertically centred.
        draw_text(cv, MARGIN, ty, s["num"], 3, RED, bold=True)
        draw_text(cv, MARGIN + 2 * 18 + 14, ty + 4, s["tag"], 2, TAG_GRAY)
        # Headline (bold, scale 4) and sub-line (scale 2).
        draw_text(cv, MARGIN, ty + 21, s["headline"], 4, INK, bold=True)
        draw_text(cv, MARGIN, ty + 58, s["sub"], 2, SUB_GRAY)
        # Hairline between stories (not after the last one).
        if i < len(STORIES) - 1:
            cv.fill_rect(MARGIN, ty + 83, W - 2 * MARGIN, 1, HAIR)

    # Footer.
    cv.fill_rect(MARGIN, FOOTER_RULE_Y, W - 2 * MARGIN, 2, NAVY)
    draw_text(cv, MARGIN, FOOTER_LINE1_Y, FOOTER_1, 2, FOOT_GRAY)
    draw_text(cv, MARGIN, FOOTER_LINE2_Y, FOOTER_2, 2, FOOT_GRAY)

    return png_bytes(W, H, bytes(cv.px))


def main():
    # Sanity: every glyph is 7 rows of 5 chars; every character used exists.
    for ch, glyph in FONT.items():
        assert len(glyph) == 7, ch
        for row in glyph:
            assert len(row) == 5, (ch, row)
    used = set(KICKER + TITLE + DATE_LINE + FOOTER_1 + FOOTER_2)
    for s in STORIES:
        used |= set(s["num"] + s["tag"] + s["headline"] + s["sub"])
    missing = sorted(c for c in used if c not in FONT)
    assert not missing, "missing glyphs: %r" % missing
    # Layout sanity: headlines/sub-lines fit the content width.
    content_w = W - 2 * MARGIN
    for s in STORIES:
        assert text_width(s["headline"], 4) <= content_w, s["headline"]
        assert text_width(s["sub"], 2) <= content_w, s["sub"]
    assert text_width(FOOTER_1, 2) <= content_w
    assert text_width(FOOTER_2, 2) <= content_w
    assert text_width(TITLE, 10) <= content_w
    assert text_width(DATE_LINE, 3) <= content_w

    data = render()

    here = os.path.dirname(os.path.abspath(__file__))
    paths = ["/output/entry.png", os.path.join(here, "entry.png")]
    for p in paths:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(data)
        print("wrote %s (%d bytes)" % (p, len(data)))


if __name__ == "__main__":
    main()
