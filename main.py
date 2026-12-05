#!/usr/bin/env python3
"""make.fun bounty: Sum up 4 December's world news in one image.

Generates a 1024x1024 PNG newspaper front page, entry.png.
Standard library only. No network access. Deterministic output:
no timestamps, no randomness, fixed zlib level, so two runs are
byte-identical.

News verified by web search on 2026-12-04 (all reported that day):
 1. Kyiv mall strike / day of mourning - AP / Reuters
 2. Tanker mine blast, Strait of Hormuz - Just Security / AP
 3. Strongest El Nino on record to persist into 2027 - WMO, via SCMP
 4. Nepal declares 3,915 flood missing dead - Al Jazeera / The Hindu
 5. UAE quits Sudan Quad group - Saachi Baat
 6. US Senate Epstein files vote - Reuters
 7. Senators grill Nvidia chief Huang over China - Reuters
 8. Fake liquor deaths in Odisha, India - Reuters

Font: hand-written 5x7 bitmap font. Lowercase 'g' is drawn with a
closed upper loop and a full-width bar at the very bottom
(rows: 01110 / 10001 / 10001 / 01110 / 00001 / 11111), while digit
'9' has a straight right stem down to the baseline (01110 / 10001 /
10001 / 01111 / 00001 / 00001 / 00001), so 'g' can never be read
as '9': the 'g' has a wide flat foot at the bottom, the '9' has
no foot at all.
"""

import hashlib
import os
import struct
import zlib
from pathlib import Path

W = 1024
H = 1024

# ---------------------------------------------------------------- font
# Each glyph: 7 rows of 5 characters, '#' = ink, '.' = blank.
FONT = {
    'A': ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    'B': ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    'C': ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    'D': ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    'E': ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    'F': ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    'G': ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    'H': ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    'I': ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    'J': ["00111", "00010", "00010", "00010", "00010", "10010", "01100"],
    'K': ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    'L': ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    'M': ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    'N': ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    'O': ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    'P': ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    'Q': ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    'R': ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    'S': ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    'T': ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    'U': ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    'V': ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    'W': ["10001", "10001", "10001", "10101", "10101", "10101", "01010"],
    'X': ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    'Y': ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    'Z': ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    'a': ["00000", "00000", "01110", "00001", "01111", "10001", "01111"],
    'b': ["10000", "10000", "11110", "10001", "10001", "10001", "11110"],
    'c': ["00000", "00000", "01110", "10000", "10000", "10001", "01110"],
    'd': ["00001", "00001", "01111", "10001", "10001", "10001", "01111"],
    'e': ["00000", "00000", "01110", "10001", "11111", "10000", "01110"],
    'f': ["00110", "01001", "01000", "11110", "01000", "01000", "01000"],
    'g': ["00000", "01110", "10001", "10001", "01110", "00001", "11111"],
    'h': ["10000", "10000", "11110", "10001", "10001", "10001", "10001"],
    'i': ["00100", "00000", "01100", "00100", "00100", "00100", "01110"],
    'j': ["00010", "00000", "00110", "00010", "00010", "10010", "01100"],
    'k': ["10000", "10000", "10010", "10100", "11000", "10100", "10010"],
    'l': ["01100", "00100", "00100", "00100", "00100", "00100", "01110"],
    'm': ["00000", "00000", "11010", "10101", "10101", "10101", "10101"],
    'n': ["00000", "00000", "11110", "10001", "10001", "10001", "10001"],
    'o': ["00000", "00000", "01110", "10001", "10001", "10001", "01110"],
    'p': ["00000", "00000", "11110", "10001", "10001", "11110", "10000"],
    'q': ["00000", "00000", "01111", "10001", "10001", "01111", "00001"],
    'r': ["00000", "00000", "10110", "11001", "10000", "10000", "10000"],
    's': ["00000", "00000", "01111", "10000", "01110", "00001", "11110"],
    't': ["01000", "01000", "11110", "01000", "01000", "01000", "00110"],
    'u': ["00000", "00000", "10001", "10001", "10001", "10011", "01101"],
    'v': ["00000", "00000", "10001", "10001", "10001", "01010", "00100"],
    'w': ["00000", "00000", "10001", "10001", "10101", "10101", "01010"],
    'x': ["00000", "00000", "10001", "01010", "00100", "01010", "10001"],
    'y': ["00000", "00000", "10001", "10001", "01111", "00001", "01110"],
    'z': ["00000", "00000", "11111", "00010", "00100", "01000", "11111"],
    '0': ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    '1': ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    '2': ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    '3': ["11111", "00010", "00100", "00010", "00001", "10001", "01110"],
    '4': ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    '5': ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    '6': ["00110", "01000", "10000", "11110", "10001", "10001", "01110"],
    '7': ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    '8': ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    '9': ["01110", "10001", "10001", "01111", "00001", "00001", "00001"],
    ' ': ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
    '.': ["00000", "00000", "00000", "00000", "00000", "00000", "01100"],
    ',': ["00000", "00000", "00000", "00000", "00000", "01100", "01000"],
    ':': ["00000", "01100", "00000", "00000", "00000", "01100", "00000"],
    ';': ["00000", "01100", "00000", "00000", "00000", "01100", "01000"],
    '!': ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    '?': ["01110", "10001", "00001", "00110", "00100", "00000", "00100"],
    "'": ["00100", "00100", "01000", "00000", "00000", "00000", "00000"],
    '-': ["00000", "00000", "00000", "01110", "00000", "00000", "00000"],
    '/': ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    '(': ["00010", "00100", "01000", "01000", "01000", "00100", "00010"],
    ')': ["01000", "00100", "00010", "00010", "00010", "00100", "01000"],
    '&': ["01100", "10010", "10100", "01000", "10101", "10010", "01101"],
    '%': ["11001", "11010", "00010", "00100", "01000", "01011", "10011"],
    '$': ["00100", "01111", "10100", "01110", "00101", "11110", "00100"],
}

# ---------------------------------------------------------------- canvas
# Grayscale buffer: 255 = white paper, 0 = black ink.
pixels = bytearray([255]) * (W * H)


def set_px(x, y):
    if 0 <= x < W and 0 <= y < H:
        pixels[y * W + x] = 0


def fill_rect(x0, y0, x1, y1):
    for y in range(max(0, y0), min(H, y1)):
        base = y * W
        for x in range(max(0, x0), min(W, x1)):
            pixels[base + x] = 0


def hline(y, x0, x1, thick=1):
    fill_rect(x0, y, x1, y + thick)


def draw_char(ch, x, y, scale):
    glyph = FONT.get(ch)
    if glyph is None:
        raise ValueError("no glyph for character: %r" % ch)
    for row in range(7):
        for col in range(5):
            if glyph[row][col] == '1':
                for dy in range(scale):
                    for dx in range(scale):
                        set_px(x + col * scale + dx, y + row * scale + dy)


def text_width(text, scale):
    return len(text) * 6 * scale - scale


def draw_text(text, x, y, scale):
    for i, ch in enumerate(text):
        draw_char(ch, x + i * 6 * scale, y, scale)


def draw_text_centered(text, cx, y, scale):
    draw_text(text, cx - text_width(text, scale) // 2, y, scale)


def wrap(text, max_chars):
    """Greedy word wrap; returns a list of lines, each <= max_chars."""
    lines = []
    for paragraph in text.split('\n'):
        words = paragraph.split(' ')
        cur = ''
        for word in words:
            trial = word if not cur else cur + ' ' + word
            if len(trial) <= max_chars:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
    return lines


# ---------------------------------------------------------------- stories
# (number, headline, deck, source) - ASCII only, every char in FONT.
STORIES = [
    ("01", "KYIV MOURNS AFTER MALL STRIKE KILLS FOUR",
     "Russia hits a shopping centre in Obolon, Kyiv, in a third day of deadly attacks. Friday is a day of mourning.",
     "SOURCE: AP / REUTERS"),
    ("02", "TANKER CATCHES FIRE AFTER MINE BLAST IN HORMUZ",
     "Iran says a tanker hit a sea mine while leaving the Strait of Hormuz. The vessel is unnamed and the claim is unverified.",
     "SOURCE: JUST SECURITY / AP"),
    ("03", "STRONGEST EL NINO ON RECORD TO LAST INTO 2027",
     "The WMO says the strongest El Nino since 1950 will persist well into 2027, raising risks of heat, floods and drought.",
     "SOURCE: WMO VIA SCMP"),
    ("04", "NEPAL DECLARES 3,915 FLOOD MISSING DEAD",
     "Nepal declares dead 3,915 people missing since August flash floods in the Trishuli-Bhotekoshi river system.",
     "SOURCE: AL JAZEERA / THE HINDU"),
    ("05", "UAE QUITS SUDAN QUAD GROUP OVER CEASEFIRE SPLIT",
     "The UAE leaves the Quad on Sudan with immediate effect, saying it favours an immediate, unconditional ceasefire.",
     "SOURCE: SAACHI BAAT"),
    ("06", "US SENATE VOTES TO FORCE RELEASE OF EPSTEIN FILES",
     "Senators unanimously approve a proposal to force the release of more files tied to Jeffrey Epstein.",
     "SOURCE: REUTERS"),
    ("07", "SENATORS GRILL NVIDIA CHIEF HUANG OVER CHINA CHIPS",
     "Jensen Huang faces questions in the US Senate over AI chip exports and security risks tied to China.",
     "SOURCE: REUTERS"),
    ("08", "FAKE LIQUOR KILLS AT LEAST 15 IN ODISHA, INDIA",
     "At least 15 people die in Odisha after drinking suspected fake liquor, officials say. Local media report more.",
     "SOURCE: REUTERS"),
]


def draw_story(idx, x, y, width):
    num, headline, deck, source = STORIES[idx]
    # Number kicker, small.
    draw_text(num + "  WORLD", x, y, 1)
    y += 16
    # Headline, scale 3: char width 18, so ~26 chars per line.
    max_head = max(1, width // 18)
    head_lines = wrap(headline, max_head)[:3]
    for line in head_lines:
        draw_text(line, x, y, 3)
        y += 26
    y += 4
    # Deck, scale 2: char width 12, so ~39 chars per line.
    max_deck = max(1, width // 12)
    deck_lines = wrap(deck, max_deck)[:3]
    for line in deck_lines:
        draw_text(line, x, y, 2)
        y += 18
    y += 4
    # Source line, scale 1.
    draw_text(source, x, y, 1)


# ---------------------------------------------------------------- PNG
def chunk(ctype, data):
    out = struct.pack(">I", len(data)) + ctype + data
    out += struct.pack(">I", zlib.crc32(ctype + data) & 0xFFFFFFFF)
    return out


def write_png(path):
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 0, 0, 0, 0)  # 8-bit grayscale
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter: none
        raw.extend(pixels[y * W:(y + 1) * W])
    compressed = zlib.compress(bytes(raw), 9)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", compressed)
    png += chunk(b"IEND", b"")
    Path(path).write_bytes(png)
    return png


# ---------------------------------------------------------------- page
def main():
    # Outer border and masthead.
    fill_rect(8, 8, W - 8, 11)
    fill_rect(8, H - 11, W - 8, H - 8)
    fill_rect(8, 8, 11, H - 8)
    fill_rect(W - 11, 8, W - 8, H - 8)

    draw_text_centered("WORLD NEWS", W // 2, 28, 6)
    draw_text_centered("FRIDAY, 4 DECEMBER 2026", W // 2, 84, 2)
    hline(116, 24, W - 24, 3)
    hline(124, 24, W - 24, 1)

    # 2 columns x 4 rows of stories.
    margin = 28
    gutter = 24
    col_w = (W - 2 * margin - gutter) // 2
    top = 148
    row_h = 202
    for i in range(8):
        col = i % 2
        row = i // 2
        x = margin + col * (col_w + gutter)
        y = top + row * row_h
        if row > 0:
            hline(y - 12, margin, W - margin, 1)
        if col == 1:
            fill_rect(x - gutter // 2, y, x - gutter // 2 + 1, y + row_h - 24)
        draw_story(i, x, y, col_w)

    # Footer.
    fy = 962
    hline(fy, margin, W - margin, 2)
    draw_text_centered("SOURCES: AP, REUTERS, JUST SECURITY, WMO, SCMP, AL JAZEERA, THE HINDU, SAACHI BAAT",
                       W // 2, fy + 10, 1)
    draw_text_centered("SUMMARY OF WORLD NEWS REPORTED ON 4 DECEMBER 2026",
                       W // 2, fy + 26, 1)

    # Scorer runs with a read-only repo dir and a writable output dir
    # given by MAKEFUN_OUTPUT_DIR (default /output). Write there first;
    # fall back to next to the script if that fails, so local runs
    # without the env var still work.
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
        out = out_dir / "entry.png"
        data = write_png(out)
    except OSError:
        out = Path(__file__).resolve().parent / "entry.png"
        data = write_png(out)
    print("wrote %s (%d bytes, sha256 %s)" % (out, len(data), hashlib.sha256(data).hexdigest()))


if __name__ == "__main__":
    main()
