#!/usr/bin/env python3
"""Night Shift Operator mission patch: crescent-moon satellite dish whose
focal point is the orange head of the autonomous night operator, over a
circuit horizon. Procedural, deterministic, stdlib only. 1024x1024 PNG."""
import math
import os
import struct
import sys
import zlib

S = 2                      # supersample factor for clean edges
W = H = 1024
CW = W * S

INK    = (7, 18, 32)       # near-black navy, page ground
NAVY   = (13, 36, 64)      # patch field
NAVY2  = (18, 52, 86)      # lighter field band
CREAM  = (248, 232, 196)
ORANGE = (238, 106, 44)
AMBER  = (250, 176, 62)
TEAL   = (38, 196, 178)
TEALD  = (16, 110, 108)
RED    = (204, 58, 48)

canvas = bytearray(CW * CW * 3)


def put(x, y, col):
    if 0 <= x < CW and 0 <= y < CW:
        i = (y * CW + x) * 3
        canvas[i:i + 3] = bytes(col)


def fill_all(col):
    row = bytes(col) * CW
    for y in range(CW):
        canvas[y * CW * 3:(y + 1) * CW * 3] = row


CLIP = None  # (cx, cy, r) in final-image coordinates


def _inside_clip(x, y):
    if CLIP is None:
        return True
    cx, cy, r = CLIP
    dx, dy = x / S - cx, y / S - cy
    return dx * dx + dy * dy <= r * r


def span(y, x0, x1, col):
    """Fill one supersampled row segment, honouring the circular clip."""
    if y < 0 or y >= CW:
        return
    x0, x1 = max(0, int(x0)), min(CW - 1, int(x1))
    if CLIP is not None:
        cx, cy, r = CLIP
        dy = y / S - cy
        if abs(dy) >= r:
            return
        dx = math.sqrt(r * r - dy * dy)
        x0 = max(x0, int((cx - dx) * S))
        x1 = min(x1, int((cx + dx) * S))
    if x1 < x0:
        return
    i = (y * CW + x0) * 3
    canvas[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)


def disc(cx, cy, r, col):
    for y in range(int((cy - r) * S), int((cy + r) * S) + 1):
        dy = y / S - cy
        dx = math.sqrt(max(0.0, r * r - dy * dy))
        span(y, (cx - dx) * S, (cx + dx) * S, col)


def ring(cx, cy, r_out, r_in, col):
    for y in range(int((cy - r_out) * S), int((cy + r_out) * S) + 1):
        dy = y / S - cy
        dxo = math.sqrt(max(0.0, r_out * r_out - dy * dy))
        if abs(dy) < r_in:
            dxi = math.sqrt(r_in * r_in - dy * dy)
            span(y, (cx - dxo) * S, (cx - dxi) * S, col)
            span(y, (cx + dxi) * S, (cx + dxo) * S, col)
        else:
            span(y, (cx - dxo) * S, (cx + dxo) * S, col)


def arc(cx, cy, r, width, a0, a1, col):
    """Ring segment stamped along its curve; angles in degrees, 0 = east,
    growing clockwise (y down)."""
    sweep = (a1 - a0) % 360 or 360
    steps = max(8, int(math.radians(sweep) * r / max(2.0, width / 3)))
    for i in range(steps + 1):
        a = math.radians(a0 + sweep * i / steps)
        disc(cx + r * math.cos(a), cy + r * math.sin(a), width / 2, col)


def rect(x0, y0, x1, y1, col):
    for y in range(int(y0 * S), int(y1 * S)):
        span(y, x0 * S, x1 * S - 1, col)


def rrect(x0, y0, x1, y1, rad, col):
    for y in range(int(y0 * S), int(y1 * S)):
        fy = y / S
        qy = min(max(fy, y0 + rad), y1 - rad)
        inset = rad - math.sqrt(max(0.0, rad * rad - (fy - qy) ** 2))
        span(y, (x0 + inset) * S, (x1 - inset) * S, col)


def poly(points, col):
    ys = [p[1] for p in points]
    for y in range(int(min(ys) * S), int(max(ys) * S) + 1):
        fy = y / S
        nodes = []
        for i in range(len(points)):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % len(points)]
            if (y1 <= fy < y2) or (y2 <= fy < y1):
                nodes.append(x1 + (fy - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            span(y, nodes[i] * S, nodes[i + 1] * S, col)


def line(x1, y1, x2, y2, width, col):
    """Thick segment with round caps, stamped along its length."""
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(2, int(dist / max(2.0, width / 3)))
    for i in range(steps + 1):
        t = i / steps
        disc(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, col)


def diamond(cx, cy, r, col):
    poly([(cx, cy - r), (cx + r * 0.62, cy), (cx, cy + r), (cx - r * 0.62, cy)], col)


# 5x7 block font, only the glyphs the patch lettering needs.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    " ": ("00000",) * 7,
}


def glyph(cx, cy, ch, unit, rot_deg, col):
    """One bold letter centred at (cx, cy), rotated by rot_deg (clockwise)."""
    rows = FONT[ch]
    rot = math.radians(rot_deg)
    cosr, sinr = math.cos(rot), math.sin(rot)
    reach = 4.6 * unit
    for y in range(int((cy - reach) * S), int((cy + reach) * S) + 1):
        for x in range(int((cx - reach) * S), int((cx + reach) * S) + 1):
            fx, fy = x / S - cx, y / S - cy
            # inverse-rotate into glyph space
            gx = fx * cosr + fy * sinr
            gy = -fx * sinr + fy * cosr
            col_i = int(gx / unit + 2.5)
            row_i = int(gy / unit + 3.5)
            if 0 <= col_i < 5 and 0 <= row_i < 7 and rows[row_i][col_i] == "1":
                put(x, y, col)


def arc_text(text, cx, cy, radius, centre_deg, spread_deg, unit, col, flip):
    """Letters along a circle. flip=False: top arc reading left to right.
    flip=True: bottom arc, letter tops toward the centre, still L to R."""
    n = len(text)
    for i, ch in enumerate(text):
        frac = 0.5 if n == 1 else i / (n - 1)
        if flip:
            ang = centre_deg + spread_deg / 2 - frac * spread_deg
            rot = ang - 90
        else:
            ang = centre_deg - spread_deg / 2 + frac * spread_deg
            rot = ang + 90
        a = math.radians(ang)
        glyph(cx + radius * math.cos(a), cy + radius * math.sin(a),
              ch, unit, rot, col)


def scene():
    global CLIP
    fill_all(INK)
    cx = cy = 512

    # Patch body: orange lettering ring around a navy field.
    disc(cx, cy, 478, ORANGE)
    disc(cx, cy, 392, NAVY)
    ring(cx, cy, 392, 382, CREAM)
    # Stitched edge, like thread on cloth.
    for a in range(0, 360, 12):
        arc(cx, cy, 470, 5, a, a + 6, CREAM)

    CLIP = (cx, cy, 382)
    # Retro field bands behind the emblem.
    rect(130, 292, 894, 330, NAVY2)
    rect(130, 612, 894, 644, NAVY2)

    # Stars, kept sparse so the emblem stays the focal point.
    for sx, sy, sr, scol in ((812, 262, 17, CREAM), (856, 392, 12, AMBER),
                             (206, 560, 12, CREAM), (836, 560, 14, TEAL),
                             (818, 468, 15, AMBER)):
        diamond(sx, sy, sr, scol)

    # The crescent moon, read as a satellite dish facing the operator.
    disc(408, 438, 252, CREAM)
    disc(506, 384, 224, NAVY)
    arc(408, 438, 248, 12, 62, 262, ORANGE)  # hot rim on the outer curve
    # Craters on the lit limb.
    disc(238, 372, 26, AMBER)
    disc(262, 508, 19, AMBER)
    disc(300, 612, 14, AMBER)

    # Feed arm from the dish to the operator's head.
    line(452, 486, 566, 452, 16, CREAM)
    disc(452, 486, 20, TEAL)
    disc(452, 486, 9, NAVY)

    # Signal arcs leaving the antenna, upper right.
    arc(640, 216, 54, 12, -42, 34, TEAL)
    arc(640, 216, 88, 12, -42, 34, AMBER)

    # Operator: orange helmet, cream face plate, dark visor, teal eyes.
    disc(640, 432, 130, ORANGE)
    arc(640, 432, 116, 24, 198, 342, AMBER)  # helmet crown stripe
    disc(516, 438, 36, TEAL)                 # ear caps / headsets
    disc(764, 438, 36, TEAL)
    disc(516, 438, 16, NAVY)
    disc(764, 438, 16, NAVY)
    rrect(556, 354, 724, 514, 58, CREAM)
    rrect(574, 390, 706, 464, 36, NAVY)
    disc(616, 427, 18, TEAL)
    disc(664, 427, 18, TEAL)
    disc(610, 420, 6, CREAM)
    disc(658, 420, 6, CREAM)
    for gx in (612, 634, 656):               # mouth grille
        rect(gx, 480, gx + 10, 498, NAVY)
    line(640, 308, 640, 244, 15, CREAM)      # antenna
    diamond(640, 216, 32, AMBER)
    disc(640, 216, 11, RED)

    # Shoulders with one chest light, sitting on the horizon.
    poly([(572, 548), (708, 548), (752, 706), (528, 706)], TEALD)
    ring(640, 606, 34, 24, CREAM)
    disc(640, 606, 24, AMBER)

    # Circuit horizon: stepped ground with traces and nodes.
    ground = [(110, 736), (252, 736), (252, 694), (362, 694), (362, 728),
              (512, 728), (512, 700), (776, 700), (776, 728), (914, 728),
              (914, 920), (110, 920)]
    poly(ground, (10, 66, 74))
    for i in range(len(ground) - 3):
        x1, y1 = ground[i]
        x2, y2 = ground[i + 1]
        line(x1, y1, x2, y2, 10, TEAL)
    for x1, y1, x2, y2 in ((196, 786, 196, 836), (196, 836, 330, 836),
                           (330, 836, 330, 786), (452, 792, 600, 792),
                           (600, 792, 600, 848), (712, 786, 830, 786),
                           (830, 786, 830, 840)):
        line(x1, y1, x2, y2, 9, CREAM)
    for nx, ny, ncol in ((196, 786, ORANGE), (330, 786, AMBER),
                         (452, 792, TEAL), (600, 848, ORANGE),
                         (712, 786, AMBER), (830, 840, TEAL)):
        disc(nx, ny, 15, ncol)
        disc(nx, ny, 6, NAVY)
    CLIP = None

    # Lettering on the ring, navy on orange, plus side stars.
    arc_text("NIGHT SHIFT", cx, cy, 435, -90, 86, 8, NAVY, flip=False)
    arc_text("OPERATOR", cx, cy, 435, 90, 72, 8, NAVY, flip=True)
    diamond(78, 512, 26, NAVY)
    diamond(946, 512, 26, NAVY)
    disc(78, 512, 8, CREAM)
    disc(946, 512, 8, CREAM)


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        for x in range(W):
            acc = [0, 0, 0]
            for dy in range(S):
                base = ((y * S + dy) * CW + x * S) * 3
                for dx in range(S):
                    i = base + dx * 3
                    acc[0] += canvas[i]
                    acc[1] += canvas[i + 1]
                    acc[2] += canvas[i + 2]
            n = S * S
            raw += bytes((acc[0] // n, acc[1] // n, acc[2] // n))

    def chunk(tag, data):
        body = tag + data
        return (struct.pack(">I", len(data)) + body +
                struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    scene()
    if len(sys.argv) > 1:
        out = sys.argv[1]
    else:
        out = "/output/entry.png"
        try:
            os.makedirs("/output", exist_ok=True)
        except OSError:
            out = "entry.png"
    write_png(out)
    print("wrote", out)


if __name__ == "__main__":
    main()
