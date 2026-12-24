"""The visual motif: a board of round lamps lit from one corner ("Nur" means light)."""

from math import hypot

GRID = 15
LIGHT = (11.9, 1.9)
REACH = 15.5
RINGS = 12

LETTER_N = [
    "##.....##",
    "###....##",
    "####...##",
    "##.##..##",
    "##..##.##",
    "##...####",
    "##....###",
    "##.....##",
    "##.....##",
]
LETTER_OFFSET = 3

LETTER_STEP = 6.8  # five lamps plus the gap between letters

# 5x7 lamp font, only the letters the name needs.
FONT = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "N": ["10001", "11001", "11001", "10101", "10011", "10011", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
}


def _rgb(color):
    return tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))


def mix(first, second, amount):
    pairs = zip(_rgb(first), _rgb(second))
    return "#" + "".join(f"{round(a + (b - a) * amount):02x}" for a, b in pairs)


def ramp(stops, position):
    """Colour at position 0..1 along the list of stops."""
    scaled = min(max(position, 0), 1) * (len(stops) - 1)
    index = min(int(scaled), len(stops) - 2)
    return mix(stops[index], stops[index + 1], scaled - index)


def is_letter(col, row):
    x, y = col - LETTER_OFFSET, row - LETTER_OFFSET
    return 0 <= y < len(LETTER_N) and 0 <= x < len(LETTER_N[0]) and LETTER_N[y][x] == "#"


def board(theme):
    """Lamps of the N board as (col, row, radius, colour, ring); radius is in grid units."""
    lamps = []
    for row in range(GRID):
        for col in range(GRID):
            distance = min(hypot(col - LIGHT[0], row - LIGHT[1]) / REACH, 1)
            ring = int(distance * (RINGS - 1))
            color = ramp(theme["ramp"], distance)
            if is_letter(col, row):
                lamps.append((col, row, 0.47, color, ring))
                continue
            glow = max(1 - distance * 2.6, 0)
            shade = mix(theme["off"], color, min(glow * 1.3, 1))
            lamps.append((col, row, 0.12 + 0.3 * glow, shade, ring))
    return lamps


def word(string):
    """Lit lamps of a word as (col, row)."""
    return [(index * LETTER_STEP + col, row)
            for index, letter in enumerate(string)
            for row, line in enumerate(FONT[letter])
            for col, lamp in enumerate(line) if lamp == "1"]
