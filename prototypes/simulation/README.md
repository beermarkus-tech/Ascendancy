# Rules simulator

`sim.py` plays the two paper prototypes thousands of times with simple bots. The aim is to catch broken numbers before human testers spend time on them. It imports all content (buildings, planets, hulls, parts, rival fleets) from [`../paper/make_prototypes.py`](../paper/make_prototypes.py), so it always tests exactly what gets printed.

```bash
python3 sim.py              # full analysis of the current rules → results.md (about 2 min)
python3 sim.py --quick      # faster, noisier
python3 sim.py --variants   # compare rule versions side by side → variants.md
```

Requires Python 3 and `reportlab`, which is only needed because it imports the PDF generator.

## How it plays

**Planet Puzzle**
- *Random* bots make random legal moves.
- *Greedy* bots value yields with random priorities and buy the best value per Industry.
- An *expert* is a greedy bot whose priorities are hill-climbed per world.

**Shipwright**
- Random legal designs are generated and packed into the hull grids by an exact polyomino solver.
- They are combined into random fleets with a budget of 30.
- Fleets fight the three rival cards and each other under the printed combat rules.

**Caveat:** the bots are much weaker planners than people. In particular, they often hoard Industry and rarely discover narrow strategies. Treat the numbers as evidence about the *structure* of the rules (what dominates, what is never worth it, what is impossible), not as exact human scores.

## What it found, and what changed in v0.2

| # | Problem in v0.1 | Evidence | Change in v0.2 |
|---|---|---|---|
| P1 | **Insight dominated the score.** Labs compound because Insight is scored as a running total. | 54–77% of top scores came from Insight; strong bots built Labs and little else | Research now scores **3 points per milestone** reached (8, 15, 25, 35, 50; max 15) |
| P2 | **Snowballing Industry.** Foundry chains paid back in one cycle and every tile filled up. | Expert games filled 100% of tiles and used up every token | Foundry adjacency bonus is **+1 max** (was +2); Lab Node bonus **+1** (was +2) |
| P3 | Population was worth ×2, so it took over once Insight was fixed | Pop share rose to 60–80% in test variants | Population scores **×1** |
| P4 | One early Relic Dig could carry a whole game | An expert game scored 33 of its points from a single Dig | A Dig is **exhausted after 4 Exotics** |
| P5 | Printed score targets didn't match the new scoring | Simulated median, p90 and expert scores | Targets changed to **20 / 35 / 50** |
| P6 | Token supply acted as a hidden rule | Experts ran out of Habitat and Foundry tokens | Rules now say token counts are **not** a limit |
| S1 | **Iron Wall was unbeatable.** Per-round Plating made it immune to Kinetic weapons, and the "surviving value" rule decided most fights before any damage was done. | 0% median win rate; 3-round fights often ended with everyone alive | Plating soaks **2 Kinetic hits per battle** and Shields **3 Beam hits per battle** (both spent when used); fights last **4 rounds** |
| S2 | **Victory rewarded spending the budget, not fighting well.** A 30-point fleet beat a 29-point fleet if nothing died. | Top fleets were all exactly 30 points | Winner is whoever dealt more **damage value** (cost × share of HP removed) |
| S3 | **The 6-cell Skiff had one possible design** | Exhaustive packing found 2 legal Skiff designs | Skiff is **2×4**, cost 3, HP 4 (13 legal designs) |
| S4 | The biggest hull swung between dominant and useless | Cruisers took 50% of top budgets in v0.1 and 0–2% in early fixes | Cruiser **cost 16, HP 20, hit on 4+** |
| S5 | The Void Ripper was never worth taking | Lift 0.17 in strong fleets | Ripper **cost 4, power −2, 3 dice** |
| S6 | Rival cards had no difficulty curve, and Iron Wall broke the budget under the new costs | Medians of 0% / 17% / 75% | Re-specced and ordered by difficulty: Ghost Choir about 55%, Lance Pack about 55%, Iron Wall about 23% |

**v0.2 result in simulation** (`variants.md`):
- Planet: no score source above about 60% (usually about 45% population), and skill matters, since the expert scores 2–4× the median greedy bot.
- Ships: every hull size appears in strong fleets (budget share Skiff 30%, Corvette 31%, Frigate 20%, Cruiser 18%).
- The gauntlet is solvable: the best fleet wins over 90% of its worst matchup.
- The narrow-lane scenario (no Cruisers) is nearly as strong as the unrestricted one.
- 4 rock-paper-scissors triangles exist among the top fleets, so there is no single best answer in duels.

## Open questions for human testers

The simulator can't settle these, so watch for them:

1. **The Archive is almost never built.** Under milestone scoring, extra research has little value. Do people build it? Candidates: cut it, or let it score points.
2. **Industry piles up late in the game** once tiles run out. Does that feel bad, or is it just bot behaviour? In the full game this is where ship building would absorb Industry.
3. **Tether Lance, Quiet Hull and Swap Knot** look weak in simulation. Their tactical value is modelled crudely, so ask testers whether they *feel* useful and fun.
4. **Relic Digs** after the cap: still a must-build, or now balanced?
5. **Beam Lance** is the most-used weapon in strong fleets. Is "hits 1 easier" too strong?

Feed every filled-in colony log and battle log back. Real scores will replace the bot calibration.
