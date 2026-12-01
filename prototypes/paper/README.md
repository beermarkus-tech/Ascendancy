# Paper prototypes: Lumen Reach

Cheap, printable prototypes for the first two risk questions in the [design plan](../../research/modern-game-plan.md#the-three-big-prototype-questions). They let you test the core feel before writing any code.

| File | What it tests | Pages | Players / time |
|---|---|---|---|
| [`planet-puzzle.pdf`](./planet-puzzle.pdf) | **Q1:** Is building tile by tile on a hex world a satisfying puzzle? | 8 (rules, 4 planet boards, tokens, 2 colony logs) | Solo · 15–25 min per world |
| [`shipwright.pdf`](./shipwright.pdf) | **Q2:** Does fitting shaped parts into hulls feel like crafting? Does the design decide the fight? | 6 (rules, hulls, 2 part sheets, rival fleets, log) | Solo or 2 players · 20–40 min |
| [`playtest-guide.pdf`](./playtest-guide.pdf) | How to run sessions, what to watch for, success criteria, feedback form | 2 | For the person running the test |

Question 3, whether a 3D cluster map is readable on a tablet, can't be tested on paper. It's the first digital prototype.

## Printing

- Paper size is A4. **Print at 100% / "Actual size"**, not "fit to page", so the tokens and parts match the board grids. On US Letter, choose "Actual size" anyway; nothing important sits near the edges.
- Use thick paper (160–200 g/m²) for the token sheet and part sheets if you have it. Otherwise glue them onto cereal-box cardboard.
- Print 2–3 copies of the hull sheet per player and one colony log per game.

## Materials (under €10)

- Scissors, a pencil and an eraser
- 4–6 six-sided dice
- About 15 coins or beads for population markers (optional)

**Pencil mode:** skip all cutting. Write building codes (HAB, FND, LAB …) straight onto the planet tiles, and draw part shapes onto the hull grids.

## Quick start

1. **Planet puzzle:** read page 1 of `planet-puzzle.pdf`, then play *Shard of Ilun* (the tutorial, 8 cycles), then *Verdance* or *Cinderveil* (12 cycles).
2. **Shipwright:** read the rules, design a fleet with a budget of 30, then run *The Gauntlet* against the three rival cards.
3. Fill in the logs and the feedback form. The logs are your first balance data.

## Version

The current print is **v0.2**. The version is printed in every page footer. v0.2 applies fixes found by the [rules simulator](../simulation/README.md): milestone research scoring, Population ×1, smaller adjacency bonuses, Relic Digs capped at 4 Exotics, ablative Plating and Shields, damage-value victory, a bigger Skiff, a cheaper Cruiser, a stronger Void Ripper, and re-specced rival fleets ordered by difficulty.

## Changing numbers

Every cost, yield, hull, part and planet layout is defined at the top of [`make_prototypes.py`](./make_prototypes.py) (`BUILDINGS`, `PLANETS`, `HULLS`, `PARTS`, `ENEMIES`). Edit the values, regenerate the PDFs and reprint:

```bash
python3 make_prototypes.py          # writes the three PDFs next to the script
```

Requires Python 3 and `reportlab` (`pip install reportlab`). It uses the DejaVu fonts if installed and falls back to Helvetica.

Change **one rule at a time** between sessions, bump `VERSION` in the script, and run `python3 ../simulation/sim.py --variants` to see the effect before reprinting.
