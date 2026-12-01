#!/usr/bin/env python3
"""Generate the printable paper prototypes for Lumen Reach.

Outputs (A4, print at 100% / "actual size"):
  planet-puzzle.pdf   - Prototype 1: hex-planet colony puzzle (solo)
  shipwright.pdf      - Prototype 2: shaped-part ship design + dice combat
  playtest-guide.pdf  - How to run sessions + feedback form

Usage:  python3 make_prototypes.py [output_dir]
"""
import math
import os
import random
import sys

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas as rl_canvas
from reportlab.platypus import Frame, Paragraph, Spacer, Table, TableStyle

# --------------------------------------------------------------------------
# Fonts & styles
# --------------------------------------------------------------------------
FONT, FONT_B = "Helvetica", "Helvetica-Bold"
_DJ = "/usr/share/fonts/truetype/dejavu/"
if os.path.exists(_DJ + "DejaVuSans.ttf") and os.path.exists(_DJ + "DejaVuSans-Bold.ttf"):
    pdfmetrics.registerFont(TTFont("DejaVu", _DJ + "DejaVuSans.ttf"))
    pdfmetrics.registerFont(TTFont("DejaVu-Bold", _DJ + "DejaVuSans-Bold.ttf"))
    from reportlab.lib.fonts import addMapping
    addMapping("DejaVu", 0, 0, "DejaVu")
    addMapping("DejaVu", 1, 0, "DejaVu-Bold")
    addMapping("DejaVu", 0, 1, "DejaVu")
    addMapping("DejaVu", 1, 1, "DejaVu-Bold")
    FONT, FONT_B = "DejaVu", "DejaVu-Bold"

PAGE_W, PAGE_H = A4
VERSION = "v0.2"  # bump on every rules change; printed on every page
MARGIN = 12 * mm

ST_H1 = ParagraphStyle("h1", fontName=FONT_B, fontSize=17, leading=21, spaceAfter=4)
ST_H2 = ParagraphStyle("h2", fontName=FONT_B, fontSize=11.5, leading=14, spaceBefore=7, spaceAfter=3,
                       keepWithNext=1)
ST_P = ParagraphStyle("p", fontName=FONT, fontSize=8.8, leading=11.6, alignment=TA_LEFT, spaceAfter=3)
ST_LI = ParagraphStyle("li", parent=ST_P, leftIndent=10, bulletIndent=2, spaceAfter=1.5)
ST_SMALL = ParagraphStyle("s", parent=ST_P, fontSize=7.6, leading=9.6, textColor=colors.HexColor("#444444"))
ST_CELL = ParagraphStyle("c", fontName=FONT, fontSize=7.6, leading=9.2)
ST_CELL_B = ParagraphStyle("cb", parent=ST_CELL, fontName=FONT_B)

INK = colors.HexColor("#1b1f2a")
GRID = colors.HexColor("#9aa3b5")


def li(text):
    return Paragraph(text, ST_LI, bulletText="•")


def footer(c, label):
    c.setFont(FONT, 7)
    c.setFillColor(colors.HexColor("#777777"))
    c.drawString(MARGIN, 7 * mm, f"Lumen Reach · paper prototype {VERSION} · {label}")
    c.drawRightString(PAGE_W - MARGIN, 7 * mm, f"page {c.getPageNumber()}  ·  print at 100% (actual size), A4")
    c.setFillColor(INK)


def flow_pages(c, story, label, cols=2):
    """Lay out a list of flowables over as many pages as needed, in columns."""
    # glue each H2 heading to the flowable after it (Frame ignores keepWithNext)
    glued, i = [], 0
    story = list(story)
    while i < len(story):
        f = story[i]
        if (isinstance(f, Paragraph) and f.style.name == "h2" and i + 1 < len(story)
                and isinstance(story[i + 1], Paragraph)):
            kt = Table([[f], [story[i + 1]]], colWidths=["100%"])
            kt.setStyle(TableStyle([("NOSPLIT", (0, 0), (-1, -1)),
                                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                                    ("TOPPADDING", (0, 0), (-1, -1), 0),
                                    ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
            glued.append(kt)
            i += 2
        else:
            glued.append(f)
            i += 1
    story = glued
    gap = 7 * mm
    top, bottom = PAGE_H - MARGIN, 13 * mm
    col_w = (PAGE_W - 2 * MARGIN - gap * (cols - 1)) / cols
    while story:
        before = len(story)
        for i in range(cols):
            f = Frame(MARGIN + i * (col_w + gap), bottom, col_w, top - bottom,
                      leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
            f.addFromList(story, c)
            if not story:
                break
        footer(c, label)
        c.showPage()
        if story and len(story) == before:
            raise RuntimeError(f"flowable too large to place: {story[0]!r}"[:200])


def table(data, widths, header=True, font_size=7.6, zebra=True, row_heights=None):
    rows = []
    for r_i, row in enumerate(data):
        st = ST_CELL_B if (header and r_i == 0) else ST_CELL
        st = ParagraphStyle("t", parent=st, fontSize=font_size, leading=font_size * 1.22)
        rows.append([Paragraph(str(x), st) for x in row])
    t = Table(rows, colWidths=widths, rowHeights=row_heights, repeatRows=1 if header else 0)
    style = [
        ("GRID", (0, 0), (-1, -1), 0.4, GRID),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 3),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]
    if header:
        style.append(("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dfe5f0")))
    if zebra:
        for r in range(1 if header else 0, len(rows)):
            if r % 2 == 0:
                style.append(("BACKGROUND", (0, r), (-1, r), colors.HexColor("#f4f6fa")))
    t.setStyle(TableStyle(style))
    return t


# ==========================================================================
# PROTOTYPE 1 — PLANET PUZZLE
# ==========================================================================
TILE = {
    # code: (name, fill colour, pattern, letter)
    "F": ("Fertile", colors.HexColor("#cfeccc"), "dots", "F"),
    "R": ("Forge", colors.HexColor("#f6cdbf"), "hatch", "R"),
    "B": ("Resonant", colors.HexColor("#c9def5"), "waves", "B"),
    "P": ("Plain", colors.white, None, "P"),
    "X": ("Barren", colors.HexColor("#6b6f78"), "cross", "X"),
    "N": ("Node", colors.HexColor("#f7e3a1"), "pentagon", "N"),
}

HEX_S = 12 * mm  # board hex size (centre to corner)
TOKEN_S = 11.0 * mm  # token hex size (slightly smaller than board hex)

SQ3 = math.sqrt(3)


def hex_corners(cx, cy, s):
    return [(cx + s * math.cos(math.radians(60 * i - 30)),
             cy + s * math.sin(math.radians(60 * i - 30))) for i in range(6)]


def hex_path(c, cx, cy, s):
    p = c.beginPath()
    pts = hex_corners(cx, cy, s)
    p.moveTo(*pts[0])
    for pt in pts[1:]:
        p.lineTo(*pt)
    p.close()
    return p


def draw_pattern(c, kind, cx, cy, s):
    c.saveState()
    c.clipPath(hex_path(c, cx, cy, s), stroke=0, fill=0)
    if kind == "dots":
        c.setFillColor(colors.HexColor("#4e9a4a"))
        step = 3.2 * mm
        y = cy - s
        row = 0
        while y < cy + s:
            x = cx - s + (step / 2 if row % 2 else 0)
            while x < cx + s:
                c.circle(x, y, 0.42 * mm, stroke=0, fill=1)
                x += step
            y += step * 0.87
            row += 1
    elif kind == "hatch":
        c.setStrokeColor(colors.HexColor("#c0583a"))
        c.setLineWidth(0.5)
        d = -2 * s
        while d < 2 * s:
            c.line(cx + d - s, cy - s, cx + d + s, cy + s)
            d += 2.4 * mm
    elif kind == "waves":
        c.setStrokeColor(colors.HexColor("#3a72b8"))
        c.setLineWidth(0.5)
        y = cy - s
        while y < cy + s:
            p = c.beginPath()
            p.moveTo(cx - s, y)
            x = cx - s
            while x < cx + s:
                p.curveTo(x + 0.8 * mm, y + 0.9 * mm, x + 1.6 * mm, y + 0.9 * mm, x + 2.4 * mm, y)
                p.curveTo(x + 3.2 * mm, y - 0.9 * mm, x + 4.0 * mm, y - 0.9 * mm, x + 4.8 * mm, y)
                x += 4.8 * mm
            c.drawPath(p, stroke=1, fill=0)
            y += 2.6 * mm
    elif kind == "cross":
        c.setStrokeColor(colors.HexColor("#3a3d44"))
        c.setLineWidth(0.6)
        d = -2 * s
        while d < 2 * s:
            c.line(cx + d - s, cy - s, cx + d + s, cy + s)
            c.line(cx + d - s, cy + s, cx + d + s, cy - s)
            d += 3.0 * mm
    elif kind == "pentagon":
        c.setStrokeColor(colors.HexColor("#a07a12"))
        c.setFillColor(colors.HexColor("#fff6d6"))
        c.setLineWidth(1.1)
        r = s * 0.55
        p = c.beginPath()
        for i in range(5):
            a = math.radians(90 + 72 * i)
            (p.moveTo if i == 0 else p.lineTo)(cx + r * math.cos(a), cy + r * math.sin(a))
        p.close()
        c.drawPath(p, stroke=1, fill=1)
        c.setFillColor(colors.HexColor("#a07a12"))
        c.setFont(FONT_B, 9)
        c.drawCentredString(cx, cy - 3, "★")
    c.restoreState()


def draw_tile(c, cx, cy, s, code, label=True):
    name, fill, pattern, letter = TILE[code]
    c.setFillColor(fill)
    c.setStrokeColor(INK)
    c.setLineWidth(0.8)
    c.drawPath(hex_path(c, cx, cy, s), stroke=0, fill=1)
    if pattern:
        draw_pattern(c, pattern, cx, cy, s)
    c.setStrokeColor(INK)
    c.drawPath(hex_path(c, cx, cy, s), stroke=1, fill=0)
    if label:
        c.setFont(FONT_B, 6)
        c.setFillColor(colors.white if code == "X" else INK)
        c.drawCentredString(cx, cy - s * 0.80, letter)
        c.setFillColor(INK)


def axial_hexes(radius):
    out = []
    for q in range(-radius, radius + 1):
        for r in range(max(-radius, -q - radius), min(radius, -q + radius) + 1):
            out.append((q, r))
    return out


def ring_dist(q, r):
    return max(abs(q), abs(r), abs(-q - r))


PLANETS = [
    dict(name="Shard of Ilun", tag="TUTORIAL · tiny world", radius=2, seed=7,
         weights=dict(F=3, R=3, B=3, P=5, X=2), nodes=[(2, -1)],
         blurb="19 tiles, 1 Node. Learn the rules here. Play 8 cycles instead of 12."),
    dict(name="Verdance", tag="MEDIUM · garden world", radius=3, seed=21,
         weights=dict(F=7, R=3, B=3, P=6, X=2), nodes=[(3, -2), (-2, -1), (0, 3)],
         blurb="37 tiles, 3 Nodes. Lush and fertile, but Forge tiles are rare."),
    dict(name="Cinderveil", tag="MEDIUM · scorched world", radius=3, seed=44,
         weights=dict(F=2, R=7, B=3, P=4, X=7), nodes=[(-3, 1), (2, 1)],
         blurb="37 tiles, 2 Nodes. Rich in Forge tiles, choked with Barren. Terraforming matters."),
    dict(name="Halo of Seven", tag="LARGE · relic world", radius=4, seed=99,
         weights=dict(F=4, R=4, B=5, P=6, X=4), nodes=[(4, -2), (-4, 2), (0, -4), (1, 3), (-2, -1)],
         blurb="61 tiles, 5 Nodes. Not enough time to fill it. Where do you grow?"),
]


def planet_tiles(pl):
    rng = random.Random(pl["seed"])
    codes = list(pl["weights"].keys())
    weights = list(pl["weights"].values())
    tiles = {}
    for (q, r) in axial_hexes(pl["radius"]):
        if (q, r) in pl["nodes"]:
            tiles[(q, r)] = "N"
        else:
            code = rng.choices(codes, weights)[0]
            if (q, r) == (0, 0) and code == "X":
                code = "P"
            tiles[(q, r)] = code
    return tiles


BUILDINGS = [
    # key, name, abbr, cost, staff, yields, rule text, unlock, colour, count
    ("HUB", "Colony Hub", "HUB", "free", "0", "G1 I2 S1 · Cap +3",
     "Start of game. Any tile except Barren or Node.", "start", "#1b1f2a", 2),
    ("HAB", "Habitat", "HAB", "3", "0", "G1 · Cap +2",
     "SMOG: -1 G if next to a Foundry, unless it is also next to a Filter Spire.", "-", "#3f8f3b", 12),
    ("FND", "Foundry", "FND", "4", "1", "I2",
     "+1 I if adjacent to at least one other Foundry.", "-", "#b8492b", 12),
    ("LAB", "Lab", "LAB", "4", "1", "S2",
     "+1 S if adjacent to a Node tile.", "-", "#2f6db5", 10),
    ("FLT", "Filter Spire", "FLT", "2", "0", "G1",
     "Protects adjacent Habitats from Smog.", "-", "#5a8a8a", 6),
    ("ARC", "Archive", "ARC", "6", "1", "S1",
     "+1 S for each adjacent Lab.", "8 S", "#5b4fa8", 4),
    ("DIG", "Relic Dig", "DIG", "5", "1", "+1 Exotic / cycle",
     "Node tiles only. Exhausted after 4 Exotics.", "-", "#a07a12", 5),
    ("SPR", "Lumen Spire", "SPR", "12", "2", "+12 points (end)",
     "Wonder. Node tile only. One per game.", "25 S", "#d4a017", 2),
]


def draw_token(c, cx, cy, b):
    key, name, abbr, cost, staff, yields, rule, unlock, col, _ = b
    col = colors.HexColor(col)
    c.setFillColor(colors.white)
    c.setStrokeColor(col)
    c.setLineWidth(2.2)
    c.drawPath(hex_path(c, cx, cy, TOKEN_S - 1.1), stroke=1, fill=1)
    c.setLineWidth(0.4)
    c.setStrokeColor(colors.HexColor("#999999"))
    c.setDash(1, 1.5)
    c.drawPath(hex_path(c, cx, cy, TOKEN_S + 0.6), stroke=1, fill=0)  # cut line
    c.setDash()
    c.setFillColor(col)
    c.setFont(FONT_B, 10.5)
    c.drawCentredString(cx, cy + 0.6 * mm, abbr)
    c.setFillColor(INK)
    c.setFont(FONT, 5.0)
    c.drawCentredString(cx, cy - 2.6 * mm, yields if len(yields) < 22 else yields[:21])
    c.setFont(FONT, 4.6)
    c.drawCentredString(cx, cy + 4.6 * mm, f"cost {cost} · staff {staff}")


def page_planet_board(c, pl):
    tiles = planet_tiles(pl)
    # title
    c.setFillColor(INK)
    c.setFont(FONT_B, 16)
    c.drawString(MARGIN, PAGE_H - MARGIN - 4 * mm, pl["name"])
    c.setFont(FONT, 8.5)
    c.drawString(MARGIN, PAGE_H - MARGIN - 9.5 * mm, pl["tag"] + "  —  " + pl["blurb"])
    # board centre
    R = pl["radius"]
    cx0 = PAGE_W / 2
    cy0 = PAGE_H / 2 + 22 * mm
    # faint planet disc
    rad = HEX_S * 1.5 * R + HEX_S * 1.6
    c.setFillColor(colors.HexColor("#eef1f8"))
    c.setStrokeColor(colors.HexColor("#c9d0de"))
    c.setLineWidth(1)
    c.circle(cx0, cy0, rad, stroke=1, fill=1)
    for (q, r), code in tiles.items():
        x = cx0 + HEX_S * SQ3 * (q + r / 2)
        y = cy0 - HEX_S * 1.5 * r
        draw_tile(c, x, y, HEX_S, code)
    # counts
    counts = {k: 0 for k in TILE}
    for v in tiles.values():
        counts[v] += 1
    # legend
    ly = 62 * mm
    c.setFont(FONT_B, 9)
    c.drawString(MARGIN, ly + 8 * mm, "Tile key")
    x = MARGIN
    for code in ["F", "R", "B", "P", "X", "N"]:
        draw_tile(c, x + 5 * mm, ly, 4.6 * mm, code, label=False)
        c.setFillColor(INK)
        c.setFont(FONT_B, 7.5)
        c.drawString(x + 11 * mm, ly + 1 * mm, TILE[code][0])
        c.setFont(FONT, 6.5)
        c.drawString(x + 11 * mm, ly - 2.4 * mm, f"({TILE[code][3]}) ×{counts[code]}")
        x += 31 * mm
    rules = [
        "Fertile: +1 G to a building that already makes G.   Forge: +1 I to a building that already makes I.",
        "Resonant: +1 S to a building that already makes S.   Plain: no bonus.   Barren: unbuildable (Terraform at 15 S).",
        "Node (★, pentagon): special site. Relic Digs and the Lumen Spire may only be built here. Labs next to a Node get +2 S.",
        "Adjacency: tiles sharing an edge. New buildings must touch an existing building of yours.",
        "Pencil mode: no tokens? Write the building code (HAB, FND, LAB…) in the tile with a pencil.",
    ]
    c.setFont(FONT, 7.4)
    y = ly - 10 * mm
    for line in rules:
        c.drawString(MARGIN, y, line)
        y -= 4.0 * mm
    footer(c, "Prototype 1 · Planet Puzzle · board")
    c.showPage()


def page_tokens(c):
    c.setFont(FONT_B, 14)
    c.drawString(MARGIN, PAGE_H - MARGIN - 4 * mm, "Building tokens — cut along the dotted lines")
    c.setFont(FONT, 8)
    c.drawString(MARGIN, PAGE_H - MARGIN - 9 * mm,
                 "Tip: print on thick paper or glue onto cardboard. Coins or beads work as population markers.")
    w = TOKEN_S * SQ3 + 1.8 * mm
    h = TOKEN_S * 2 + 1.0 * mm
    cols = int((PAGE_W - 2 * MARGIN) // w)
    x0 = MARGIN + w / 2
    y = PAGE_H - MARGIN - 14 * mm - h / 2
    i = 0
    seq = []
    for b in BUILDINGS:
        seq += [b] * b[-1]
    # terraform markers as a pseudo-building
    tf = ("TFM", "Terraformed", "PLN", "3", "0", "Barren → Plain", "", "15 S", "#777777", 6)
    seq += [tf] * tf[-1]
    for b in seq:
        col = i % cols
        row = i // cols
        cx = x0 + col * w + (w / 2 if row % 2 else 0)
        if row % 2 and col == cols - 1:
            i += 1
            col, row = 0, i // cols
            cx = x0 + col * w + (w / 2 if row % 2 else 0)
        cy = y - row * h * 0.80
        if cy < 18 * mm:
            footer(c, "Prototype 1 · tokens")
            c.showPage()
            y = PAGE_H - MARGIN - h / 2
            i = 0
            cx, cy = x0, y
        draw_token(c, cx, cy, b)
        i += 1
    footer(c, "Prototype 1 · tokens")
    c.showPage()


def page_tracker(c, cycles=12):
    c.setFont(FONT_B, 14)
    c.drawString(MARGIN, PAGE_H - MARGIN - 4 * mm, "Colony log  —  one sheet per game")
    c.setFont(FONT, 8.5)
    c.drawString(MARGIN, PAGE_H - MARGIN - 10 * mm,
                 "Planet: ____________________     Player: ______________     Date: __________     Hub placed on tile type: ____")
    head = ["Cycle", "Pop", "Cap", "G made", "I made", "I stock", "S made", "S total", "Exotic", "Built this cycle",
            "Min.", "Moved / regretted?"]
    widths = [11, 10, 10, 13, 13, 13, 13, 14, 13, 40, 10, 26]
    widths = [w * mm for w in widths]
    rows = [head]
    rows.append(["start", "2", "3", "", "", "5", "", "0", "0", "Colony Hub", "", ""])
    for i in range(1, cycles + 1):
        rows.append([str(i)] + [""] * (len(head) - 1))
    t = table(rows, widths, font_size=7.2, zebra=True,
              row_heights=[8 * mm] + [9.5 * mm] * (len(rows) - 1))
    tw, th = t.wrapOn(c, PAGE_W - 2 * MARGIN, PAGE_H)
    t.drawOn(c, MARGIN, PAGE_H - MARGIN - 16 * mm - th)
    y = PAGE_H - MARGIN - 16 * mm - th - 10 * mm
    c.setFont(FONT_B, 11)
    c.drawString(MARGIN, y, "Final score")
    items = [("Population × 1", ""), ("Research milestones reached × 3", ""), ("Exotics × 3", ""),
             ("Lumen Spire (12)", ""), ("TOTAL", "")]
    y -= 7 * mm
    c.setFont(FONT, 9)
    for label, _ in items:
        c.drawString(MARGIN + 4 * mm, y, label)
        c.line(MARGIN + 70 * mm, y - 1, MARGIN + 95 * mm, y - 1)
        y -= 7 * mm
    c.setFont(FONT, 8)
    c.drawString(MARGIN + 110 * mm, y + 33 * mm, "Targets (from 1000s of simulated games):")
    c.drawString(MARGIN + 110 * mm, y + 27 * mm, "Medium & large worlds: Bronze 20 · Silver 35 · Gold 50")
    c.drawString(MARGIN + 110 * mm, y + 21 * mm, "Milestones: Insight 8 · 15 · 25 · 35 · 50")
    c.drawString(MARGIN + 110 * mm, y + 15 * mm, "Tutorial (8 cycles): just finish it :)")
    footer(c, "Prototype 1 · colony log")
    c.showPage()


def planet_rules_story():
    s = []
    s.append(Paragraph("Prototype 1 — The Planet Puzzle", ST_H1))
    s.append(Paragraph(
        "<b>What we are testing:</b> Is growing a colony tile by tile on a hex world a satisfying puzzle on its own? "
        "Do placement and adjacency produce real decisions, and does the planet feel like <i>yours</i> at the end? "
        "Solo, 15–25 minutes per world. The digital version wraps the board around a spinning globe; the paper "
        "version is one face of that globe.", ST_P))
    s.append(Paragraph("You need", ST_H2))
    for t in ["One planet board (start with <b>Shard of Ilun</b>), the token sheet (or a pencil), and a colony log.",
              "About 15 coins or beads for Population (optional — you can just write it in the log).",
              "A timer or phone clock: note minutes per cycle in the log."]:
        s.append(li(t))
    s.append(Paragraph("The three yields", ST_H2))
    s.append(li("<b>G — Growth</b>: makes your Population grow (not stored)."))
    s.append(li("<b>I — Industry</b>: stored in your stockpile, spent to build."))
    s.append(li("<b>S — Insight</b>: added to a running total that never goes down. Unlocks tech and scores points."))
    s.append(li("<b>Exotic</b>: rare relic material from Relic Digs. Worth 3 points each."))
    s.append(Paragraph("Setup", ST_H2))
    s.append(li("Population 2, Pop Cap 3, Industry stockpile 5, Insight 0."))
    s.append(li("Place your <b>Colony Hub</b> on any tile that is not Barren or a Node. "
                "<i>This is your first real decision</i> — its tile colour boosts it."))
    s.append(Paragraph("Each cycle (12 cycles; 8 on the tutorial world)", ST_H2))
    s.append(Paragraph(
        "<b>1. Staff.</b> Buildings with staff ≥ 1 need that many Population to work. If you are short, choose which "
        "stay idle. Idle buildings produce nothing.", ST_P))
    s.append(Paragraph(
        "<b>2. Produce.</b> Add up the yields of all working buildings, including tile bonuses and adjacency. "
        "Add I to your stockpile and S to your Insight total. Note G.", ST_P))
    s.append(Paragraph(
        "<b>3. Grow.</b> Population +1. Another +1 if G ≥ 3, and another +1 if G ≥ 6. Never above Pop Cap.", ST_P))
    s.append(Paragraph(
        "<b>4. Build.</b> Spend Industry to build any number of buildings. Each new building must be placed on an "
        "empty, buildable tile that <b>shares an edge with one of your buildings</b>. Buildings you place now work "
        "from next cycle. You may also <b>Terraform</b> (once unlocked).", ST_P))
    s.append(Paragraph(
        "<b>5. Log.</b> Fill in the colony log row. Write down anything you would move if you could.", ST_P))
    s.append(Paragraph("Tile bonus (the colour rule)", ST_H2))
    s.append(Paragraph(
        "A building on a coloured tile gets <b>+1 to a yield it already produces</b> of that colour: "
        "Fertile (green) +1 G, Forge (red) +1 I, Resonant (blue) +1 S. A Lab on a Forge tile gets nothing extra. "
        "The Colony Hub makes all three, so any coloured tile helps it.", ST_P))
    s.append(Paragraph("Research unlocks (check after Produce)", ST_H2))
    s.append(li("<b>8 S</b> — Archive."))
    s.append(li("<b>15 S</b> — Terraform: pay 3 I to turn a Barren tile into Plain (cover it with a PLN marker). "
                "It must still touch your colony to be built on."))
    s.append(li("<b>25 S</b> — Lumen Spire wonder (one per game)."))
    s.append(Paragraph("Buildings", ST_H2))
    data = [["Building", "Cost", "Staff", "Yields", "Special"]]
    for b in BUILDINGS:
        data.append([f"<b>{b[1]}</b> ({b[2]})" + ("" if b[7] in ("-", "start") else f"<br/>unlock {b[7]}"),
                     b[3], b[4], b[5], b[6]])
    s.append(table(data, [24 * mm, 9 * mm, 9 * mm, 20 * mm, 30 * mm], font_size=7.0))
    s.append(Spacer(1, 4))
    s.append(Paragraph("End of game & score", ST_H2))
    s.append(li("Population × 1"))
    s.append(li("Research milestones: 3 points for each Insight total reached of 8, 15, 25, 35 and 50 (max 15)"))
    s.append(li("Exotics × 3"))
    s.append(li("Lumen Spire: +12 (it needs 2 Population to staff it at the end)"))
    s.append(Paragraph("Leftover Industry scores nothing. Compare with the targets on the colony log.", ST_P))
    s.append(Paragraph("Token counts are <b>not</b> a limit: if you run out of a token, write it in pencil.", ST_P))
    s.append(Paragraph("Worked example (cycle 1)", ST_H2))
    s.append(Paragraph(
        "Hub on a Forge tile → G1 I3 S1. Stockpile 5 + 3 = 8 I, Insight 1. Growth: Pop 2 → 3 (cap 3). "
        "Build a Foundry (4 I) next to the Hub and a Habitat (3 I) on the other side, away from the Foundry "
        "to avoid Smog. 1 I left. Next cycle: Pop 3 staffs the Foundry; Hub + Habitat give G2.", ST_P))
    s.append(Paragraph("Variants to try (after your first game)", ST_H2))
    s.append(li("<b>Blind draw:</b> shuffle face-down tokens; each cycle you may only build from 3 drawn ones."))
    s.append(li("<b>No adjacency requirement:</b> does the puzzle get better or worse?"))
    s.append(li("<b>Colony Plan test:</b> on your second game of the same world, try to reproduce your best layout "
                "from memory — would you want to save and reuse it?"))
    s.append(Paragraph(
        "All numbers are first guesses. If something feels broken, that is a result — write it down!", ST_SMALL))
    return s


def build_planet_pdf(path):
    c = rl_canvas.Canvas(path, pagesize=A4)
    c.setTitle("Lumen Reach — Paper Prototype 1: Planet Puzzle")
    flow_pages(c, planet_rules_story(), "Prototype 1 · Planet Puzzle · rules")
    for pl in PLANETS:
        page_planet_board(c, pl)
    page_tokens(c)
    page_tracker(c)
    page_tracker(c)
    c.save()


# ==========================================================================
# PROTOTYPE 2 — SHIPWRIGHT
# ==========================================================================
CELL = 12 * mm

# Hulls: name -> (cells as (col,row) set, cost, HP, mass, hit-on, speed)
def rect(w, h, minus=()):
    return [(x, y) for y in range(h) for x in range(w) if (x, y) not in minus]


HULLS = [
    dict(name="Skiff", cells=rect(2, 4), cost=3, hp=4, mass=1, hit=5, speed=3, note="Evasive. Passes Narrow lanes."),
    dict(name="Corvette", cells=rect(3, 4), cost=5, hp=6, mass=2, hit=4, speed=2, note="Escort. Passes Narrow lanes."),
    dict(name="Frigate", cells=rect(4, 5, minus={(0, 0), (3, 0), (0, 4), (3, 4)}), cost=9, hp=10, mass=4,
         hit=4, speed=2, note="Line ship. Passes Narrow lanes."),
    dict(name="Cruiser", cells=rect(5, 6, minus={(0, 0), (4, 0), (0, 5), (4, 5), (0, 1), (4, 1)}), cost=16, hp=20,
         mass=8, hit=4, speed=1, note="Flagship. Too heavy for Narrow lanes."),
]

# Parts: name, shape cells, cost, power(+supply / -draw), heat, family, effect, copies, colour
PARTS = [
    ("Reactor", [(0, 0)], 1, +2, +1, "Power", "+2 power", 10, "#e2b33c"),
    ("Fusion Core", [(0, 0), (1, 0), (0, 1), (1, 1)], 3, +6, +2, "Power", "+6 power", 4, "#e2b33c"),
    ("Radiator", [(0, 0), (1, 0)], 1, 0, -2, "Cooling", "removes 2 heat", 12, "#7fb3c8"),
    ("Thruster", [(0, 0), (0, 1)], 1, -1, 0, "Drive", "+1 speed", 6, "#9a9a9a"),
    ("Railgun", [(0, 0), (1, 0), (2, 0)], 2, -1, +1, "Kinetic", "2 dice", 8, "#c0583a"),
    ("Beam Lance", [(0, 0), (0, 1), (1, 0)], 3, -2, +2, "Beam", "2 dice, hits 1 easier", 6, "#3a72b8"),
    ("Void Ripper", [(0, 0), (1, 0), (2, 0), (1, 1)], 4, -2, +2, "Exotic", "3 dice, ignores Plating & Shields", 3,
     "#7a4fb5"),
    ("Plating", [(0, 0)], 1, 0, 0, "Defense", "blocks 2 Kinetic hits per battle", 12, "#5f646e"),
    ("Shield Emitter", [(0, 0), (1, 0)], 2, -1, 0, "Defense", "blocks 3 Beam hits per battle", 6, "#4fa3d9"),
    ("Point Defense", [(0, 0)], 1, -1, 0, "Defense", "cancels 1 Exotic hit / round", 4, "#5f646e"),
    ("Armor Block", [(0, 0), (1, 0), (0, 1), (1, 1)], 2, 0, 0, "Defense", "+4 HP", 4, "#5f646e"),
    ("Mirror Lattice", [(1, 0), (2, 0), (0, 1), (1, 1)], 4, -2, 0, "Oddity",
     "1st Beam hit each round bounces back to attacker", 2, "#d4a017"),
    ("Tether Lance", [(0, 0), (0, 1), (0, 2), (1, 0)], 3, -2, +1, "Oddity",
     "Start of round: mark 1 enemy. All your attacks on it hit 1 easier", 2, "#d4a017"),
    ("Quiet Hull", [(0, 0), (1, 0)], 3, -2, 0, "Oddity", "Cannot be targeted in round 1", 2, "#d4a017"),
    ("Swap Knot", [(0, 0)], 3, -1, 0, "Oddity", "Once/battle: redirect one attack to another of your ships", 2,
     "#d4a017"),
]

ENEMIES = [  # ordered roughly easy -> hard (simulated median win rate of random fleets: ~60% / ~60% / ~27%)
    dict(name="GHOST CHOIR", style="Exotic trickster · easiest",
         ships=[("Frigate 'Hush'", 10, 4, 2, "Void Ripper (3 exotic dice)", "Point Defense 1",
                 "Quiet Hull: untargetable in round 1"),
                ("Skiff 'Spark'", 4, 5, 3, "1 Railgun (2 kinetic dice)", "—", "—")],
         cost=29, hint="The Ripper ignores your armour. Kill it fast, or outlast it?"),
    dict(name="LANCE PACK", style="Beam wolfpack · medium",
         ships=[("Corvette 'Fang' ×2", 6, 4, 2, "Beam Lance each (2 beam dice, hit 1 easier)", "—", "—")],
         cost=22, hint="Fast and precise, but fragile. Shields? Speed? Numbers?"),
    dict(name="IRON WALL", style="Kinetic brute · hardest",
         ships=[("Cruiser 'Anvil'", 20, 4, 1, "2 Railguns (4 kinetic dice)", "Plating 3 (blocks 6 kinetic hits)",
                 "Fires last")],
         cost=28, hint="One huge, armoured target. Its Plating soaks your first railgun hits. What gets through?"),
]


def shape_dims(cells):
    return max(x for x, _ in cells) + 1, max(y for _, y in cells) + 1


def draw_cells(c, x0, y0, cells, fill, stroke=INK, lw=0.9, cell=CELL):
    """x0,y0 = top-left. cells (col,row) with row going down."""
    c.setLineWidth(lw)
    c.setStrokeColor(stroke)
    c.setFillColor(fill)
    for (cx, cy) in cells:
        c.rect(x0 + cx * cell, y0 - (cy + 1) * cell, cell, cell, stroke=1, fill=1)


def outline_shape(c, x0, y0, cells, cell=CELL, lw=1.6):
    s = set(cells)
    c.setLineWidth(lw)
    c.setStrokeColor(INK)
    for (cx, cy) in cells:
        left, top = x0 + cx * cell, y0 - cy * cell
        if (cx, cy - 1) not in s:
            c.line(left, top, left + cell, top)
        if (cx, cy + 1) not in s:
            c.line(left, top - cell, left + cell, top - cell)
        if (cx - 1, cy) not in s:
            c.line(left, top, left, top - cell)
        if (cx + 1, cy) not in s:
            c.line(left + cell, top, left + cell, top - cell)


def page_hulls(c):
    c.setFont(FONT_B, 14)
    c.drawString(MARGIN, PAGE_H - MARGIN - 4 * mm, "Hull sheet — print 2–3 copies per player")
    c.setFont(FONT, 8)
    c.drawString(MARGIN, PAGE_H - MARGIN - 9 * mm,
                 "Place cut-out parts on the grid, or draw the shapes in pencil. Parts may not overlap or hang outside the hull.")

    def hull_block(h, x, ytop):
        c.setFont(FONT_B, 10)
        c.setFillColor(INK)
        c.drawString(x, ytop, h["name"])
        c.setFont(FONT, 6.4)
        c.drawString(x, ytop - 3.4 * mm, f"Cost {h['cost']} · HP {h['hp']} · Mass {h['mass']}")
        c.drawString(x, ytop - 6.2 * mm, f"Hit on {h['hit']}+ · Speed {h['speed']}")
        c.setFont(FONT, 5.6)
        for i, part in enumerate(h['note'].split('. ')):
            c.drawString(x, ytop - 8.8 * mm - i * 2.4 * mm, part.rstrip('.'))
        draw_cells(c, x, ytop - 14 * mm, h["cells"], colors.HexColor("#f2f4f8"), stroke=GRID, lw=0.6)
        outline_shape(c, x, ytop - 14 * mm, h["cells"])
        w, hh = shape_dims(h["cells"])
        # design name line
        yb = ytop - 14 * mm - hh * CELL - 5 * mm
        c.setFont(FONT, 6.8)
        c.drawString(x, yb, "Design name: ________________")
        return hh * CELL + 17 * mm

    top = PAGE_H - MARGIN - 18 * mm
    # row 1: skiff x3, corvette x2
    sk, co, fr, cr = HULLS
    x = MARGIN
    for _ in range(3):
        hull_block(sk, x, top)
        x += 34 * mm
    for _ in range(2):
        hull_block(co, x - 2 * mm, top)
        x += 48 * mm
    top2 = top - (4 * CELL + 27 * mm)
    hull_block(fr, MARGIN, top2)
    hull_block(fr, MARGIN + 60 * mm, top2)
    hull_block(cr, MARGIN + 120 * mm, top2)
    footer(c, "Prototype 2 · Shipwright · hulls")
    c.showPage()


def draw_part(c, x, ytop, p, cell=CELL):
    name, cells, cost, power, heat, fam, eff, _, col = p
    draw_cells(c, x, ytop, cells, colors.HexColor(col).clone(alpha=0.28) if False else _tint(col), lw=0.5,
               stroke=colors.HexColor("#bbbbbb"))
    outline_shape(c, x, ytop, cells, cell=cell, lw=1.2)
    # text in first cell
    fx, fy = cells[0]
    tx = x + fx * cell + 1.0 * mm
    ty = ytop - fy * cell - 3.2 * mm
    c.setFillColor(INK)
    c.setFont(FONT_B, 5.6)
    short = {"Fusion Core": "Fusion", "Beam Lance": "Beam", "Void Ripper": "Ripper", "Shield Emitter": "Shield",
             "Point Defense": "Pt.Def", "Armor Block": "Armor", "Mirror Lattice": "Mirror",
             "Tether Lance": "Tether", "Quiet Hull": "Quiet", "Swap Knot": "Swap"}.get(name, name)
    c.drawString(tx, ty, short)
    c.setFont(FONT, 5.0)
    pw = f"P{power:+d}" if power else "P0"
    ht = f"H{heat:+d}" if heat else "H0"
    c.drawString(tx, ty - 2.6 * mm, f"${cost} {pw}")
    c.drawString(tx, ty - 5.0 * mm, ht)


def _tint(hexcol, a=0.30):
    col = colors.HexColor(hexcol)
    return colors.Color(1 - (1 - col.red) * a, 1 - (1 - col.green) * a, 1 - (1 - col.blue) * a)


def pages_parts(c):
    def header():
        c.setFont(FONT_B, 14)
        c.drawString(MARGIN, PAGE_H - MARGIN - 4 * mm, "Ship parts — cut along the thick outlines")
        c.setFont(FONT, 8)
        c.drawString(MARGIN, PAGE_H - MARGIN - 9 * mm,
                     "$ = cost · P = power (+ supplies, − draws) · H = heat. Full effects on the part reference card.")

    header()
    seq = []
    for p in PARTS:
        seq += [p] * p[7]
    # shelf packing
    x = MARGIN
    ytop = PAGE_H - MARGIN - 14 * mm
    shelf_h = 0
    gap = 2.5 * mm
    for p in seq:
        w, h = shape_dims(p[1])
        pw, ph = w * CELL, h * CELL
        if x + pw > PAGE_W - MARGIN:
            x = MARGIN
            ytop -= shelf_h + gap
            shelf_h = 0
        if ytop - ph < 14 * mm:
            footer(c, "Prototype 2 · Shipwright · parts")
            c.showPage()
            header()
            x = MARGIN
            ytop = PAGE_H - MARGIN - 14 * mm
            shelf_h = 0
        draw_part(c, x, ytop, p)
        x += pw + gap
        shelf_h = max(shelf_h, ph)
    footer(c, "Prototype 2 · Shipwright · parts")
    c.showPage()


def page_enemies(c):
    c.setFont(FONT_B, 14)
    c.drawString(MARGIN, PAGE_H - MARGIN - 4 * mm, "Rival fleet cards — for the solo challenge")
    c.setFont(FONT, 8)
    c.drawString(MARGIN, PAGE_H - MARGIN - 9 * mm,
                 "Each rival fleet is already designed. Rivals target your ship with the most remaining weapons dice "
                 "(ties: lowest HP).")
    y = PAGE_H - MARGIN - 16 * mm
    for e in ENEMIES:
        data = [["Ship", "HP", "Hit on", "Speed", "Weapons", "Defense", "Special"]]
        for s in e["ships"]:
            data.append([s[0], str(s[1]), f"{s[2]}+", str(s[3]), s[4], s[5], s[6]])
        t = table(data, [32 * mm, 10 * mm, 13 * mm, 12 * mm, 50 * mm, 25 * mm, 40 * mm], font_size=7.4)
        tw, th = t.wrapOn(c, PAGE_W, PAGE_H)
        box_h = th + 22 * mm
        c.setStrokeColor(INK)
        c.setLineWidth(1.2)
        c.setDash(3, 2)
        c.rect(MARGIN - 2 * mm, y - box_h, PAGE_W - 2 * MARGIN + 4 * mm, box_h, stroke=1, fill=0)
        c.setDash()
        c.setFont(FONT_B, 12)
        c.drawString(MARGIN, y - 6 * mm, f"{e['name']}")
        c.setFont(FONT, 8)
        c.drawString(MARGIN + 45 * mm, y - 6 * mm, f"{e['style']} · fleet value {e['cost']}")
        t.drawOn(c, MARGIN, y - 9 * mm - th)
        c.setFont(FONT, 7.6)
        c.drawString(MARGIN, y - 14 * mm - th, "Hint: " + e["hint"])
        y -= box_h + 7 * mm
    # damage track helper
    c.setFont(FONT_B, 10)
    c.drawString(MARGIN, y - 2 * mm, "Damage tracks (tick boxes, or use a pencil and erase between battles)")
    y -= 7 * mm
    for label, n in [("Cruiser 20", 20), ("Frigate 10", 10), ("Corvette 6", 6), ("Corvette 6", 6),
                     ("Skiff 4", 4), ("Skiff 4", 4), ("____ ", 20), ("____ ", 20)]:
        c.setFont(FONT, 7.5)
        c.drawString(MARGIN, y - 3.2 * mm, label)
        for i in range(n):
            c.rect(MARGIN + 22 * mm + i * 5.2 * mm, y - 4.2 * mm, 4.4 * mm, 4.4 * mm, stroke=1, fill=0)
        y -= 6.5 * mm
    footer(c, "Prototype 2 · Shipwright · rivals")
    c.showPage()


def page_design_log(c):
    c.setFont(FONT_B, 14)
    c.drawString(MARGIN, PAGE_H - MARGIN - 4 * mm, "Design & battle log")
    c.setFont(FONT, 8.5)
    c.drawString(MARGIN, PAGE_H - MARGIN - 10 * mm,
                 "Player: ______________   Scenario: ______________   Fleet budget: ____   Date: ________")
    head = ["Design name", "Hull", "Cost", "Power used / supplied", "Heat after radiators", "HP",
            "Speed", "Weapons (dice / type)", "Blocks", "Oddity"]
    widths = [28, 16, 10, 20, 18, 9, 11, 30, 22, 22]
    rows = [head] + [[""] * len(head) for _ in range(7)]
    t = table(rows, [w * mm for w in widths], font_size=7.0, zebra=False,
              row_heights=[8 * mm] + [9 * mm] * 7)
    tw, th = t.wrapOn(c, PAGE_W, PAGE_H)
    t.drawOn(c, MARGIN, PAGE_H - MARGIN - 15 * mm - th)
    y = PAGE_H - MARGIN - 15 * mm - th - 8 * mm
    head2 = ["Battle #", "Your fleet", "Rival", "Rounds", "Survivors' value (you / rival)", "Result",
             "Why did it go that way?"]
    widths2 = [13, 40, 22, 14, 30, 16, 51]
    rows2 = [head2] + [[""] * len(head2) for _ in range(8)]
    t2 = table(rows2, [w * mm for w in widths2], font_size=7.0, zebra=False,
              row_heights=[8 * mm] + [10 * mm] * 8)
    tw, th2 = t2.wrapOn(c, PAGE_W, PAGE_H)
    t2.drawOn(c, MARGIN, y - th2)
    y = y - th2 - 9 * mm
    c.setFont(FONT_B, 9)
    c.drawString(MARGIN, y, "Which design are you proudest of, and why?")
    for i in range(3):
        y -= 8 * mm
        c.line(MARGIN, y, PAGE_W - MARGIN, y)
    footer(c, "Prototype 2 · Shipwright · log")
    c.showPage()


def ship_rules_story():
    s = []
    s.append(Paragraph("Prototype 2 — The Shipwright", ST_H1))
    s.append(Paragraph(
        "<b>What we are testing:</b> Does fitting shaped parts into a hull feel like <i>crafting</i> rather than "
        "inventory management? Do the counters (Kinetic / Beam / Exotic, big vs. small hulls, oddities) create "
        "designs people are proud of — and does the design you made decide the fight? "
        "Solo vs. rival cards, or 2 players head-to-head. 20–40 minutes.", ST_P))
    s.append(Paragraph("You need", ST_H2))
    for t in ["Hull sheets (2–3 copies each), the part sheets (cut out) or a pencil, the rival cards, a design & battle log.",
              "<b>4–6 six-sided dice</b> and something to mark damage (pencil on the damage track, or coins)."]:
        s.append(li(t))
    s.append(Paragraph("1. Design ships", ST_H2))
    s.append(li("Pick a hull and place parts on its grid. Parts may be <b>rotated or flipped</b>, may not overlap, "
                "and must sit fully inside the hull. Empty cells are allowed."))
    s.append(li("<b>Power:</b> total draw (P−) may not exceed total supply (P+). Otherwise the design is illegal."))
    s.append(li("<b>Heat:</b> add up heat (H+), subtract radiators. Any heat left over is <b>Overheat</b>: the ship "
                "takes that much damage at the end of every round. Legal, but painful."))
    s.append(li("At most <b>one Oddity</b> per ship."))
    s.append(li("Ship cost = hull cost + all part costs. Write each design in the log and give it a <b>name</b>."))
    s.append(Paragraph("2. Build a fleet", ST_H2))
    s.append(Paragraph(
        "Each fleet has a <b>budget of 30</b>. Buy any mix of your designs (you may build the same design several "
        "times — just reuse the sheet). Total cost ≤ 30.", ST_P))
    s.append(Paragraph("Hulls", ST_H2))
    data = [["Hull", "Cells", "Cost", "HP", "Hit on", "Spd", "Mass"]]
    for h in HULLS:
        data.append([h["name"], str(len(h["cells"])), str(h["cost"]), str(h["hp"]), f"{h['hit']}+",
                     str(h["speed"]), str(h["mass"])])
    s.append(table(data, [17 * mm, 11 * mm, 10 * mm, 9 * mm, 12 * mm, 11 * mm, 11 * mm], font_size=7.2))
    s.append(Paragraph(
        "Bigger hulls hold more per cell but cost more per cell, and Skiffs are <b>hard to hit</b>. "
        "That is deliberate: we are testing whether every hull size stays useful.", ST_SMALL))
    s.append(Paragraph("3. Fight (up to 4 rounds)", ST_H2))
    s.append(Paragraph("<b>Start of round:</b> resolve Tether Lance and Quiet Hull.", ST_P))
    s.append(Paragraph(
        "<b>Firing order:</b> ships fire in order of <b>Speed</b> (hull speed + Thrusters), highest first. Ships with "
        "equal speed fire at the same time. Damage takes effect immediately, so a destroyed ship that has not fired "
        "yet does not fire this round.", ST_P))
    s.append(Paragraph(
        "<b>Attack:</b> each weapon picks one enemy ship and rolls its dice. A die <b>hits</b> if it rolls at least "
        "the target's <i>Hit on</i> number. <b>Beam</b> weapons hit on one less (e.g. 3+ instead of 4+). "
        "A roll of 6 always hits; a 1 always misses.", ST_P))
    s.append(Paragraph("<b>Defend:</b> each hit deals 1 damage, unless blocked:", ST_P))
    s.append(li("<b>Kinetic</b> hits are blocked by <b>Plating</b>: each Plating soaks 2 Kinetic hits <b>per battle</b>, then it is spent."))
    s.append(li("<b>Beam</b> hits are blocked by <b>Shields</b>: each Emitter soaks 3 Beam hits <b>per battle</b>, then it is spent."))
    s.append(li("<b>Exotic</b> hits ignore Plating and Shields; only <b>Point Defense</b> cancels them (1 per round)."))
    s.append(Paragraph(
        "<b>End of round:</b> apply Overheat damage. A ship at 0 HP is destroyed.", ST_P))
    s.append(Paragraph(
        "<b>Winner:</b> after 4 rounds, or when one side is gone, each side scores the <b>damage value</b> it dealt: "
        "for every enemy ship, its cost × (damage taken ÷ its HP). A destroyed ship counts its full cost. "
        "Higher score wins; within 1 point is a draw. (Unspent budget no longer matters.)", ST_P))
    s.append(Paragraph("Parts reference", ST_H2))
    data = [["Part", "Cells", "Cost", "Pwr", "Heat", "Effect"]]
    for p in PARTS:
        data.append([f"<b>{p[0]}</b>", str(len(p[1])), str(p[2]), f"{p[3]:+d}" if p[3] else "0",
                     f"{p[4]:+d}" if p[4] else "0", f"<i>{p[5]}</i> — {p[6]}"])
    s.append(table(data, [19 * mm, 9 * mm, 9 * mm, 9 * mm, 9 * mm, 34 * mm], font_size=6.8))
    s.append(Paragraph("Scenarios", ST_H2))
    s.append(Paragraph(
        "<b>A. The Gauntlet (solo).</b> Design one fleet (budget 30) and fight all three rival cards in turn, "
        "repairing fully between battles. You may <b>redesign between battles</b> — but log every change. "
        "Gold: beat all three with the same fleet.", ST_P))
    s.append(Paragraph(
        "<b>B. Duel (2 players).</b> Both design in secret for 15 minutes (budget 30), reveal, fight. "
        "Then both may redesign for 5 minutes knowing the enemy fleet, and fight again. Best of three.", ST_P))
    s.append(Paragraph(
        "<b>C. Narrow Lane Raid.</b> As A or B, but your fleet must cross a Narrow lane: <b>no ship with Mass above 4</b> "
        "(no Cruisers). Does the game still feel rich without the biggest hull?", ST_P))
    s.append(Paragraph("Rival targeting (solo)", ST_H2))
    s.append(Paragraph(
        "Rivals focus your ship with the <b>most weapons dice</b> left; ties go to the lowest HP. "
        "The Tether Lance rule for you: mark 1 rival ship; your attacks on it hit on one less this round.", ST_P))
    s.append(Paragraph(
        "All numbers are first guesses. A design that breaks the game is a great result — write it down!", ST_SMALL))
    return s


def build_ship_pdf(path):
    c = rl_canvas.Canvas(path, pagesize=A4)
    c.setTitle("Lumen Reach — Paper Prototype 2: Shipwright")
    flow_pages(c, ship_rules_story(), "Prototype 2 · Shipwright · rules")
    page_hulls(c)
    pages_parts(c)
    page_enemies(c)
    page_design_log(c)
    c.save()


# ==========================================================================
# PLAYTEST GUIDE
# ==========================================================================
def guide_story():
    s = []
    s.append(Paragraph("Playtest guide — running the paper prototypes", ST_H1))
    s.append(Paragraph(
        "These two cheap prototypes answer the first two big risk questions from the design plan before a single "
        "line of game code is written. (The third question — is a 3D cluster readable on a tablet — cannot be "
        "tested on paper; it is the first digital prototype.)", ST_P))
    s.append(Paragraph("The questions", ST_H2))
    s.append(li("<b>Q1 Planet puzzle:</b> Is building tile by tile a satisfying puzzle with real decisions? "
                "Does the finished planet feel like <i>mine</i>?"))
    s.append(li("<b>Q2 Shipwright:</b> Does fitting shaped parts feel like crafting? Do players care about their "
                "designs, and does the design decide the battle?"))
    s.append(Paragraph("Cost & materials", ST_H2))
    s.append(li("Printing: ~14 A4 pages per full set (thick paper 160–200 g/m² for tokens and parts if you have it)."))
    s.append(li("Scissors, a pencil with an eraser, 4–6 six-sided dice, ~15 coins. Total: under €10."))
    s.append(li("Cutting tokens and parts takes ~30 minutes. Pencil mode skips cutting entirely."))
    s.append(Paragraph("Session plan (60–90 min per tester)", ST_H2))
    s.append(li("<b>5 min</b> — Welcome. \"We're testing the game, not you. Please think aloud.\""))
    s.append(li("<b>10 min</b> — Tester reads the rules alone. Note where they get stuck; don't help unless blocked."))
    s.append(li("<b>20–25 min</b> — Planet puzzle: tutorial world, then one medium world."))
    s.append(li("<b>25–35 min</b> — Shipwright: scenario A (solo) or B (two testers)."))
    s.append(li("<b>10 min</b> — Questionnaire + open interview."))
    s.append(Paragraph("What to watch (observer notes)", ST_H2))
    for t in [
        "<b>Hesitation that looks like thinking</b> (good) vs. <b>hesitation that looks like confusion</b> (rules problem).",
        "Do they <b>undo / move</b> a building or part? How often? Where in the game?",
        "Do they <b>talk about a design or planet by name</b> or with pride (\"my little forge world\")? That is the signal we want.",
        "Do they say <b>\"one more…\"</b> — one more cycle, one more battle, one more redesign?",
        "<b>Dominant strategies:</b> does everyone build the same layout / same fleet?",
        "<b>Bookkeeping pain:</b> which calculations do they hate? (Those become automation in the digital game.)",
        "Time per cycle / per battle round. Long dead time = too much arithmetic.",
    ]:
        s.append(li(t))
    s.append(Paragraph("Success criteria (decide before testing!)", ST_H2))
    data = [["Signal", "Go", "Rework"],
            ["Q1 rating \"planet felt like mine\" (1–5)", "avg ≥ 4", "avg < 3"],
            ["Q1 distinct Hub placements across testers", "≥ 3 different", "everyone identical"],
            ["Q2 rating \"I cared about my designs\" (1–5)", "avg ≥ 4", "avg < 3"],
            ["Q2 redesigns between battles (scenario A)", "most testers redesign", "nobody bothers"],
            ["Q2 winning fleets across testers", "≥ 2 different archetypes", "one fleet wins everything"],
            ["\"Would play again\" (1–5)", "avg ≥ 4", "avg < 3"]]
    s.append(table(data, [45 * mm, 20 * mm, 22 * mm], font_size=7.2))
    s.append(Paragraph("Aim for <b>8–15 testers</b>, mixed: strategy-game fans, casual tablet players, and at least two "
                       "people who know <i>Ascendancy</i>-era 4X games.", ST_P))
    s.append(Paragraph("Iterate fast", ST_H2))
    s.append(li("Change <b>one rule or number at a time</b> between sessions and write the version on every log sheet "
                "(e.g. \"v0.2: Foundry cost 3\")."))
    s.append(li("Bring the generator script: numbers live at the top of <font face='Courier'>make_prototypes.py</font> — "
                "edit, re-run, reprint."))
    s.append(li("Keep every filled-in log. They become the first balance data for the digital version."))
    return s


def page_feedback_form(c):
    c.setFont(FONT_B, 14)
    c.drawString(MARGIN, PAGE_H - MARGIN - 4 * mm, "Tester feedback form")
    c.setFont(FONT, 8.5)
    c.drawString(MARGIN, PAGE_H - MARGIN - 10 * mm,
                 "Name / alias: ________________   Plays strategy games: never · sometimes · often   Prototype version: ____")
    y = PAGE_H - MARGIN - 20 * mm
    c.setFont(FONT_B, 10)
    c.drawString(MARGIN, y, "Circle one: 1 = strongly disagree … 5 = strongly agree")
    y -= 7 * mm
    statements = [
        "Planet: I understood the rules after reading them once.",
        "Planet: Choosing where to place each building was interesting.",
        "Planet: At the end, the planet felt like MY planet.",
        "Planet: I wanted to play another world straight away.",
        "Planet: The arithmetic got in the way of the fun.",
        "Ships: Fitting parts into the hull was satisfying.",
        "Ships: I cared about my designs (I'd name them, show them off).",
        "Ships: My design choices — not luck — decided the battles.",
        "Ships: Small hulls felt useful, not just the biggest one.",
        "Ships: The Oddities made the game more interesting.",
        "Overall: I would play a full game built on these ideas.",
    ]
    for st in statements:
        c.setFont(FONT, 8.6)
        c.drawString(MARGIN, y, st)
        for i in range(5):
            cx = PAGE_W - MARGIN - (4 - i) * 10 * mm - 3 * mm
            c.circle(cx, y + 1.2 * mm, 3 * mm, stroke=1, fill=0)
            c.setFont(FONT, 7)
            c.drawCentredString(cx, y + 0.1 * mm, str(i + 1))
        y -= 9.2 * mm
    y -= 2 * mm
    for q in ["What was the best moment?", "What was the most frustrating moment?",
              "If you could change one rule, what would it be?",
              "Which of your designs / planets do you remember most, and why?"]:
        c.setFont(FONT_B, 9)
        c.drawString(MARGIN, y, q)
        for _ in range(2):
            y -= 8 * mm
            c.line(MARGIN, y, PAGE_W - MARGIN, y)
        y -= 7 * mm
    footer(c, "Playtest guide · feedback form")
    c.showPage()


def build_guide_pdf(path):
    c = rl_canvas.Canvas(path, pagesize=A4)
    c.setTitle("Lumen Reach — Paper Prototype Playtest Guide")
    flow_pages(c, guide_story(), "Playtest guide", cols=2)
    page_feedback_form(c)
    c.save()


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
    os.makedirs(out, exist_ok=True)
    build_planet_pdf(os.path.join(out, "planet-puzzle.pdf"))
    build_ship_pdf(os.path.join(out, "shipwright.pdf"))
    build_guide_pdf(os.path.join(out, "playtest-guide.pdf"))
    print("written to", out)


if __name__ == "__main__":
    main()
