#!/usr/bin/env python3
"""Deny Everything — editorial cartoon renderer (provenance).

Draws the golden retriever / exploded sofa cushion cartoon with PIL at
2x supersampling, downscales to 1024x1024, writes entry.png. The graded
entrypoint is main.py (stdlib only, embeds these exact bytes) because
PIL is not available in the make.fun grader sandbox.

Usage: python3 render.py [A|B] [out.png]
  A = Throne Crater (full sofa, paw sealing the seam, fluff on nose)
  B = Fluff Beard (closer crop, serene half-closed eyes, tag in mouth)
"""
import math
import random
import sys

from PIL import Image, ImageDraw, ImageFilter

SS = 2
W = 1024 * SS

INK = (51, 36, 26)          # warm near-black outline
WALL_TOP = (246, 226, 196)
WALL_BOT = (238, 205, 164)
FLOOR = (176, 116, 72)
FLOOR_D = (150, 94, 56)
RUG = (196, 84, 72)
RUG_D = (170, 66, 58)
SOFA = (46, 127, 134)       # teal
SOFA_D = (34, 99, 106)
SOFA_L = (74, 154, 158)
LINING = (222, 199, 160)    # torn cushion lining
FLUFF = (255, 253, 248)
FLUFF_SH = (214, 224, 232)
GOLD = (232, 168, 76)
GOLD_D = (201, 123, 45)
GOLD_L = (247, 217, 160)
CREAM = (252, 238, 205)
NOSE = (74, 48, 40)
TONGUE = (232, 130, 140)
TAG = (250, 246, 235)


def S(v):
    return v * SS


def pts(seq):
    return [(S(x), S(y)) for x, y in seq]


def bez(p0, p1, p2, p3, n=24):
    out = []
    for i in range(n + 1):
        t = i / n
        mt = 1 - t
        x = mt**3 * p0[0] + 3 * mt * mt * t * p1[0] + 3 * mt * t * t * p2[0] + t**3 * p3[0]
        y = mt**3 * p0[1] + 3 * mt * mt * t * p1[1] + 3 * mt * t * t * p2[1] + t**3 * p3[1]
        out.append((x, y))
    return out


def shape(d, outline_pts, fill, width=7, line=INK):
    d.polygon(pts(outline_pts), fill=fill)
    if width:
        d.line(pts(outline_pts + [outline_pts[0]]), fill=line, width=S(width), joint="curve")


def ell(d, box, fill, width=7, line=INK):
    d.ellipse([S(box[0]), S(box[1]), S(box[2]), S(box[3])], fill=fill,
              outline=line if width else None, width=S(width) if width else 1)


def rrect(d, box, r, fill, width=7, line=INK):
    d.rounded_rectangle([S(box[0]), S(box[1]), S(box[2]), S(box[3])],
                        radius=S(r), fill=fill,
                        outline=line if width else None, width=S(width) if width else 1)


def line(d, seq, fill=INK, width=7):
    d.line(pts(seq), fill=fill, width=S(width), joint="curve")
    for x, y in (seq[0], seq[-1]):
        r = width / 2
        d.ellipse([S(x - r), S(y - r), S(x + r), S(y + r)], fill=fill)


def arc(d, box, a0, a1, fill=INK, width=7):
    d.arc([S(box[0]), S(box[1]), S(box[2]), S(box[3])], a0, a1, fill=fill, width=S(width))


def tube(d, seq, fill, width):
    """Thick outlined limb/tail along a path."""
    line(d, seq, fill=INK, width=width + 14)
    line(d, seq, fill=fill, width=width)


def fluff_blob(d, cx, cy, r, rng, squash=0.72, outline=True):
    """One cloud-like tuft of cushion stuffing."""
    n = 7
    bumps = []
    for i in range(n):
        a = 2 * math.pi * i / n + rng.uniform(-0.15, 0.15)
        rr = r * rng.uniform(0.62, 0.95)
        bumps.append((cx + rr * math.cos(a), cy + rr * squash * math.sin(a),
                      r * rng.uniform(0.42, 0.6)))
    for x, y, br in bumps:
        ell(d, (x - br, y - br * squash, x + br, y + br * squash),
            FLUFF, width=5 if outline else 0, line=(176, 190, 202))
    ell(d, (cx - r * 0.72, cy - r * 0.55 * squash, cx + r * 0.72, cy + r * 0.55 * squash),
        FLUFF, width=0)
    # soft inner shadow arcs
    for _ in range(2):
        x = cx + rng.uniform(-0.4, 0.4) * r
        y = cy + rng.uniform(-0.1, 0.35) * r * squash
        arc(d, (x - r * 0.3, y - r * 0.2, x + r * 0.3, y + r * 0.25),
            15, 165, fill=FLUFF_SH, width=5)


def background(d, variant):
    # wall gradient
    for y in range(0, 1024, 4):
        t = y / 1024
        c = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t) for i in range(3))
        d.rectangle([0, S(y), W, S(y + 4)], fill=c)
    # floor
    d.rectangle([0, S(838), W, W], fill=FLOOR)
    line(d, [(0, 838), (1024, 838)], fill=FLOOR_D, width=6)
    for y in (884, 936, 984):
        line(d, [(0, y), (1024, y)], fill=FLOOR_D, width=4)
    for x in (180, 520, 860):
        line(d, [(x, 838), (x - 40, 1024)], fill=FLOOR_D, width=4)
    # rug
    ell(d, (120, 852, 904, 1006), RUG, width=6, line=RUG_D)
    ell(d, (176, 876, 848, 984), RUG, width=5, line=RUG_D)
    # crooked picture frame (the blast tilted it)
    cx, cy, w, h, ang = 168, 196, 196, 150, math.radians(-9)
    corners = []
    for dx, dy in ((-w/2, -h/2), (w/2, -h/2), (w/2, h/2), (-w/2, h/2)):
        corners.append((cx + dx * math.cos(ang) - dy * math.sin(ang),
                        cy + dx * math.sin(ang) + dy * math.cos(ang)))
    shape(d, corners, (150, 104, 64), width=7)
    inner = []
    for dx, dy in ((-w/2+18, -h/2+18), (w/2-18, -h/2+18), (w/2-18, h/2-18), (-w/2+18, h/2-18)):
        inner.append((cx + dx * math.cos(ang) - dy * math.sin(ang),
                      cy + dx * math.sin(ang) + dy * math.cos(ang)))
    shape(d, inner, (198, 222, 226), width=4)
    # little painted hills + sun inside the frame
    sx, sy = cx - 44, cy - 26
    ell(d, (sx - 20, sy - 20, sx + 20, sy + 20), (246, 196, 92), width=4)
    hill = bez((cx - 78, cy + 56), (cx - 30, cy - 6), (cx + 6, cy + 30), (cx + 40, cy + 56))
    hill += bez((cx + 40, cy + 56), (cx + 62, cy + 18), (cx + 74, cy + 34), (cx + 80, cy + 56))
    shape(d, hill + [(cx + 80, cy + 58), (cx - 78, cy + 58)], (122, 172, 120), width=4)
    # wall clock, hands stopped, also tilted
    ell(d, (806, 96, 946, 236), CREAM, width=8)
    ell(d, (824, 114, 928, 218), (255, 252, 244), width=4, line=(196, 172, 140))
    line(d, [(876, 166), (876, 128)], width=8)
    line(d, [(876, 166), (908, 184)], width=8)
    ell(d, (866, 156, 886, 176), INK, width=0)


def sofa(d, variant):
    # legs
    for x in (168, 812):
        rrect(d, (x, 800, x + 34, 872), 8, (110, 72, 44), width=6)
    # backrest
    rrect(d, (128, 348, 896, 668), 64, SOFA, width=8)
    rrect(d, (152, 372, 872, 640), 48, SOFA_L, width=0)
    # back cushions: left + right intact, centre is where the dog sits
    rrect(d, (168, 392, 392, 622), 40, SOFA, width=7)
    rrect(d, (632, 392, 856, 622), 40, SOFA, width=7)
    # button tufts
    for x, y in ((280, 470), (280, 548), (744, 470), (744, 548)):
        ell(d, (x - 9, y - 9, x + 9, y + 9), SOFA_D, width=4)
    # seat base
    rrect(d, (128, 620, 896, 822), 42, SOFA_D, width=8)
    # intact seat cushions either side of the crater
    rrect(d, (196, 640, 398, 742), 34, SOFA, width=7)
    rrect(d, (626, 640, 828, 742), 34, SOFA, width=7)
    line(d, [(216, 676), (378, 676)], fill=SOFA_D, width=5)
    line(d, [(646, 676), (808, 676)], fill=SOFA_D, width=5)
    # arms
    rrect(d, (84, 512, 224, 812), 56, SOFA, width=8)
    rrect(d, (800, 512, 940, 812), 56, SOFA, width=8)
    ell(d, (104, 528, 204, 600), SOFA_L, width=5, line=SOFA_D)
    ell(d, (820, 528, 920, 600), SOFA_L, width=5, line=SOFA_D)


def crater(d, rng):
    """Exploded centre cushion: wide torn shell, flaps, seam, fluff mound."""
    cx, cy = 512, 692
    # torn cushion shell: jagged ring wider than the dog
    ring = []
    for i in range(28):
        a = 2 * math.pi * i / 28
        jag = 1.0 if i % 2 == 0 else 0.82
        ring.append((cx + 252 * jag * math.cos(a), cy + 138 * jag * math.sin(a)))
    shape(d, ring, SOFA_D, width=8)
    ring2 = [(cx + (x - cx) * 0.88, cy + (y - cy) * 0.86) for x, y in ring]
    shape(d, ring2, LINING, width=5, line=(178, 152, 112))
    # dark hollow
    ell(d, (cx - 176, cy - 96, cx + 176, cy + 108), (24, 70, 76), width=6)
    # peel-back flaps left and right with lining showing
    for sgn in (-1, 1):
        flap = (bez((cx + sgn * 148, cy - 70), (cx + sgn * 216, cy - 122),
                    (cx + sgn * 262, cy - 104), (cx + sgn * 272, cy - 52)) +
                bez((cx + sgn * 272, cy - 52), (cx + sgn * 238, cy - 6),
                    (cx + sgn * 268, cy + 22), (cx + sgn * 232, cy + 52)) +
                bez((cx + sgn * 232, cy + 52), (cx + sgn * 188, cy + 40),
                    (cx + sgn * 158, cy + 18), (cx + sgn * 148, cy - 70)))
        shape(d, flap, SOFA, width=7)
        inner = [(cx + (x - cx) * 0.9, cy + (y - cy) * 0.88) for x, y in flap]
        shape(d, inner, LINING, width=4, line=(178, 152, 112))
    # burst seam stitching around the rim
    for i in range(30):
        a = 2 * math.pi * i / 30
        x, y = cx + 226 * math.cos(a), cy + 122 * math.sin(a)
        dx, dy = -9 * math.sin(a), 6 * math.cos(a)
        line(d, [(x - dx, y - dy), (x + dx, y + dy)], fill=CREAM, width=5)
    # fluff mound the dog is planted in
    for bx, by, r in ((392, 724, 74), (632, 724, 74), (452, 762, 82),
                      (572, 762, 82), (512, 786, 88), (336, 772, 56),
                      (688, 772, 56)):
        fluff_blob(d, bx, by, r, rng)


def dog(d, rng, variant):
    cx = 512
    big = 1.0 if variant == "A" else 1.18
    head_cy = 392 if variant == "A" else 368
    hr = 148 * big  # head radius-ish

    # tail curling out to the left, wagging, fluff on the tip
    tail_path = (bez((420, 736), (330, 712), (282, 648), (284, 576)) +
                 bez((284, 576), (286, 560), (292, 548), (300, 540)))
    tube(d, tail_path[::3], GOLD, 44)
    fluff_blob(d, 300, 542, 27, rng)

    # haunches (sitting, splayed)
    ell(d, (cx - 196, 612, cx - 40, 806), GOLD, width=8)
    ell(d, (cx + 40, 612, cx + 196, 806), GOLD, width=8)
    # hind paws splayed at the base
    for sgn in (-1, 1):
        px = cx + sgn * 168
        ell(d, (px - 58, 756, px + 58, 826), GOLD_L, width=7)
        for t in (-30, 0, 30):
            line(d, [(px + t, 768), (px + t, 796)], width=5)

    # body: proud upright pear
    body = (bez((cx - 118, 788), (cx - 138, 640), (cx - 104, 520), (cx - 74, 472)) +
            bez((cx - 74, 472), (cx - 30, 442), (cx + 30, 442), (cx + 74, 472)) +
            bez((cx + 74, 472), (cx + 104, 520), (cx + 138, 640), (cx + 118, 788)) +
            bez((cx + 118, 788), (cx + 50, 816), (cx - 50, 816), (cx - 118, 788)))
    shape(d, body, GOLD, width=8)
    # cream chest bib
    chest = (bez((cx - 72, 760), (cx - 84, 620), (cx - 58, 516), (cx - 34, 482)) +
             bez((cx - 34, 482), (cx - 10, 466), (cx + 10, 466), (cx + 34, 482)) +
             bez((cx + 34, 482), (cx + 58, 516), (cx + 84, 620), (cx + 72, 760)) +
             bez((cx + 72, 760), (cx + 30, 784), (cx - 30, 784), (cx - 72, 760)))
    shape(d, chest, CREAM, width=0)

    # front legs: left planted straight; right reaches out to seal the seam
    rrect(d, (cx - 104, 596, cx - 44, 790), 28, GOLD, width=7)
    ell(d, (cx - 116, 762, cx - 32, 826), GOLD_L, width=7)
    for t in (-22, 2, 26):
        line(d, [(cx - 74 + t, 776), (cx - 74 + t, 802)], width=5)
    if variant == "A":
        # right leg angled out, paw pressed over the torn seam flap
        leg_path = bez((cx + 62, 606), (cx + 118, 640), (cx + 156, 676), (cx + 176, 712))
        tube(d, leg_path[::2], GOLD, 52)
        shape(d, chest, CREAM, width=0)  # chest covers the shoulder cap
        # paw flattened on the seam, toes spread
        ell(d, (cx + 122, 684, cx + 230, 762), GOLD_L, width=7)
        for t in (0, 1, 2):
            x = cx + 152 + 27 * t
            line(d, [(x, 698), (x + 5, 728)], width=5)
        # fluff squeezing out between the toes — the giveaway
        for x, y, r in ((cx + 146, 690, 23), (cx + 192, 682, 26), (cx + 226, 708, 21)):
            fluff_blob(d, x, y, r, rng)
    else:
        rrect(d, (cx + 44, 596, cx + 104, 790), 28, GOLD, width=7)
        ell(d, (cx + 32, 762, cx + 116, 826), GOLD_L, width=7)
        for t in (-22, 2, 26):
            line(d, [(cx + 74 + t, 776), (cx + 74 + t, 802)], width=5)

    # ears: long floppy, darker gold, fluff stuck in the left one
    for sgn in (-1, 1):
        ex = cx + sgn * hr * 0.82
        ear = (bez((ex, head_cy - hr * 0.62), (ex + sgn * 66, head_cy - 40),
                   (ex + sgn * 58, head_cy + 108), (ex + sgn * 6, head_cy + 168)) +
               bez((ex + sgn * 6, head_cy + 168), (ex - sgn * 44, head_cy + 120),
                   (ex - sgn * 40, head_cy - 30), (ex, head_cy - hr * 0.62)))
        shape(d, ear, GOLD_D, width=8)
        inner = (bez((ex + sgn * 8, head_cy - 30), (ex + sgn * 40, head_cy + 30),
                     (ex + sgn * 30, head_cy + 104), (ex + sgn * 4, head_cy + 132)) +
                 bez((ex + sgn * 4, head_cy + 132), (ex - sgn * 20, head_cy + 70),
                     (ex - sgn * 16, head_cy + 6), (ex + sgn * 8, head_cy - 30)))
        shape(d, inner, (176, 102, 52), width=0)
    fluff_blob(d, cx - hr * 0.95, head_cy + 96, 30, rng)

    # head
    head = (bez((cx - hr, head_cy + 30), (cx - hr, head_cy - hr * 0.78),
                (cx - hr * 0.45, head_cy - hr), (cx, head_cy - hr)) +
            bez((cx, head_cy - hr), (cx + hr * 0.45, head_cy - hr),
                (cx + hr, head_cy - hr * 0.78), (cx + hr, head_cy + 30)) +
            bez((cx + hr, head_cy + 30), (cx + hr * 0.92, head_cy + hr * 0.72),
                (cx + hr * 0.5, head_cy + hr * 0.98), (cx, head_cy + hr * 0.98)) +
            bez((cx, head_cy + hr * 0.98), (cx - hr * 0.5, head_cy + hr * 0.98),
                (cx - hr * 0.92, head_cy + hr * 0.72), (cx - hr, head_cy + 30)))
    shape(d, head, GOLD, width=8)
    # forehead blaze
    blaze = (bez((cx - 34, head_cy - hr + 16), (cx - 16, head_cy - 60),
                 (cx - 12, head_cy - 26), (cx - 26, head_cy + 6)) +
             bez((cx - 26, head_cy + 6), (cx - 4, head_cy + 22),
                 (cx + 22, head_cy + 10), (cx + 28, head_cy - 18)) +
             bez((cx + 28, head_cy - 18), (cx + 14, head_cy - 66),
                 (cx + 16, head_cy - hr + 22), (cx - 34, head_cy - hr + 16)))
    shape(d, blaze, GOLD_L, width=0)

    # muzzle
    mz_y = head_cy + hr * 0.42
    ell(d, (cx - 92 * big, mz_y - 52 * big, cx + 92 * big, mz_y + 76 * big), CREAM, width=6)
    # nose
    nose = (bez((cx - 40 * big, mz_y - 34 * big), (cx - 38 * big, mz_y - 62 * big),
                (cx + 38 * big, mz_y - 62 * big), (cx + 40 * big, mz_y - 34 * big)) +
            bez((cx + 40 * big, mz_y - 34 * big), (cx + 30 * big, mz_y - 6 * big),
                (cx - 30 * big, mz_y - 6 * big), (cx - 40 * big, mz_y - 34 * big)))
    shape(d, nose, NOSE, width=6)
    ell(d, (cx - 26 * big, mz_y - 54 * big, cx - 4 * big, mz_y - 38 * big),
        (255, 240, 226), width=0)
    # mouth: smug, offset, closed — the denial smile
    line(d, [(cx, mz_y - 8 * big), (cx, mz_y + 16 * big)], width=6)
    arc(d, (cx - 58 * big, mz_y - 6 * big, cx + 2 * big, mz_y + 46 * big),
        8, 96, width=7)
    arc(d, (cx - 2 * big, mz_y - 10 * big, cx + 66 * big, mz_y + 40 * big),
        84, 178, width=7)
    # whisker dots
    for sgn in (-1, 1):
        for dx, dy in ((46, 6), (62, 18), (48, 26)):
            x, y = cx + sgn * dx * big, mz_y + dy * big
            ell(d, (x - 4, y - 4, x + 4, y + 4), GOLD_D, width=0)

    if variant == "B":
        # magnificent fluff beard + moustache
        for x, y, r in ((cx - 96, mz_y + 52, 46), (cx - 48, mz_y + 86, 52),
                        (cx + 8, mz_y + 96, 54), (cx + 62, mz_y + 82, 50),
                        (cx + 104, mz_y + 46, 44), (cx - 118, mz_y + 6, 38),
                        (cx + 122, mz_y + 2, 38)):
            fluff_blob(d, x, y, r, rng)
        # redraw mouth over beard top edge: tiny serene smile
        arc(d, (cx - 30, mz_y + 8, cx + 34, mz_y + 44), 15, 165, width=7)

    # eyes
    eye_y = head_cy - hr * 0.18
    for sgn in (-1, 1):
        ex = cx + sgn * 66 * big
        if variant == "A":
            # wide innocent eyes, pupils slid hard to the side (side-eye)
            ell(d, (ex - 30 * big, eye_y - 34 * big, ex + 30 * big, eye_y + 34 * big),
                (255, 252, 246), width=6)
            px = ex - 16 * big  # both pupils glance left, away from the seam paw
            ell(d, (px - 14 * big, eye_y - 16 * big, px + 14 * big, eye_y + 16 * big),
                INK, width=0)
            ell(d, (px - 8 * big, eye_y - 12 * big, px + 2 * big, eye_y - 2 * big),
                (255, 255, 255), width=0)
        else:
            # serene half-closed arcs
            arc(d, (ex - 32 * big, eye_y - 26 * big, ex + 32 * big, eye_y + 30 * big),
                195, 345, width=9)
            line(d, [(ex - 30 * big, eye_y + 2), (ex - 42 * big, eye_y - 8)], width=6)
    # brows: one raised high (who, me?), one flat
    arc(d, (cx - 102 * big, eye_y - 92 * big, cx - 34 * big, eye_y - 44 * big),
        200, 330, width=9)
    arc(d, (cx + 36 * big, eye_y - 78 * big, cx + 102 * big, eye_y - 36 * big),
        205, 325, width=9)

    # cushion care-tag dangling from the mouth corner — Exhibit A
    tx, ty = cx + 62 * big, mz_y + 30 * big
    tag = [(tx, ty), (tx + 52, ty + 14), (tx + 40, ty + 78), (tx - 12, ty + 62)]
    shape(d, tag, TAG, width=6)
    for i in range(3):
        y0 = ty + 22 + i * 16
        line(d, [(tx + 4, y0), (tx + 34, y0 + 8)], fill=(150, 150, 150), width=5)
    ell(d, (tx + 2, ty + 4, tx + 16, ty + 18), (196, 84, 72), width=4)

    if variant == "A":
        # fluff spilling over the seat edge in front of the paws
        for bx, by, r in ((404, 812, 46), (512, 830, 52), (620, 812, 46)):
            fluff_blob(d, bx, by, r, rng, squash=0.55)
        # one incriminating tuft stuck right on the nose
        fluff_blob(d, cx + 44, mz_y - 40 * big, 20, rng)


def scatter(d, rng, variant):
    # fluff drift on the sofa arms / seat
    for cx, cy, r in ((196, 560, 40), (836, 548, 44), (268, 700, 46),
                      (764, 706, 42), (150, 742, 36), (884, 756, 38)):
        fluff_blob(d, cx, cy, r, rng)
    # floor drift with paw prints leading to the sofa
    for cx, cy, r in ((238, 912, 66), (372, 948, 76), (648, 950, 78),
                      (786, 914, 64), (512, 972, 84), (128, 952, 48), (900, 956, 48)):
        fluff_blob(d, cx, cy, r, rng, squash=0.5)
    for x, y, a in ((300, 934, -0.4), (404, 916, 0.3), (478, 940, -0.2),
                    (612, 922, 0.4), (700, 944, -0.3)):
        ell(d, (x - 17, y - 12, x + 17, y + 12), FLUFF_SH, width=0)
        for t in (-16, 0, 16):
            ell(d, (x + t - 7, y - 26, x + t + 7, y - 12), FLUFF_SH, width=0)
    # airborne tufts still settling
    for cx, cy, r in ((212, 330, 28), (806, 318, 32), (300, 210, 22),
                      (716, 186, 24), (128, 452, 24), (912, 440, 26)):
        fluff_blob(d, cx, cy, r, rng)
    # tiny specks
    for _ in range(16):
        x, y = rng.uniform(60, 964), rng.uniform(80, 820)
        r = rng.uniform(3, 8)
        ell(d, (x - r, y - r, x + r, y + r), FLUFF, width=0)


def render(variant):
    rng = random.Random(20261215 if variant == "A" else 20261216)
    img = Image.new("RGB", (W, W), WALL_TOP)
    d = ImageDraw.Draw(img)
    background(d, variant)
    sofa(d, variant)
    crater(d, rng)
    dog(d, rng, variant)
    scatter(d, rng, variant)
    img = img.resize((1024, 1024), Image.LANCZOS)
    return img


if __name__ == "__main__":
    variant = sys.argv[1] if len(sys.argv) > 1 else "A"
    out = sys.argv[2] if len(sys.argv) > 2 else "entry.png"
    render(variant).save(out, optimize=True)
    print("wrote", out, "variant", variant)
