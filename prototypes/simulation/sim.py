#!/usr/bin/env python3
"""Rules simulator for the Lumen Reach paper prototypes.

Plays the Planet Puzzle and the Shipwright thousands of times with simple
bots, then writes results.md with the numbers. All content (buildings, planets,
hulls, parts, rival fleets) is imported from ../paper/make_prototypes.py, so the
simulator always tests exactly what gets printed.

Usage:  python3 sim.py [--quick] [--seed N]
"""
import argparse
import re
import itertools
import os
import random
import statistics as st
import sys
import time
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "paper"))
import make_prototypes as mp  # noqa: E402

OUT = []


def out(line=""):
    OUT.append(line)
    print(line)


def pct(xs, p):
    xs = sorted(xs)
    if not xs:
        return 0
    k = (len(xs) - 1) * p / 100
    f, c = int(k), min(int(k) + 1, len(xs) - 1)
    return xs[f] + (xs[c] - xs[f]) * (k - f)


# ==========================================================================
# PLANET PUZZLE
# ==========================================================================
NB = [(1, 0), (1, -1), (0, -1), (-1, 0), (-1, 1), (0, 1)]
B = {b[0]: b for b in mp.BUILDINGS}
COST = {k: (0 if b[3] == "free" else int(b[3])) for k, b in B.items()}
STAFF = {k: int(b[4]) for k, b in B.items()}
LIMIT = {k: 99 for k in B}  # v0.2: token counts are not a limit
LIMIT["HUB"] = 1
LIMIT["SPR"] = 1
UNLOCK = {k: int(b[7].split()[0]) for k, b in B.items() if b[7] not in ("-", "start")}
TERRA_AT, TERRA_COST = 15, 3
BUILDABLE = [k for k in B if k != "HUB"]
BASE_COST = dict(COST)

# Planet rule knobs. Defaults = the printed v0.2 rules (see PLANET_V01 for the original).
PR0 = dict(hub=(1, 2, 1), hab_g=1, flt_g=1, fnd_i=2, fnd_adj_max=1, lab_s=2, lab_node=1, arc_s=1, arc_per_lab=1,
           pop_base=1, pop_t1=3, pop_t2=6, ins_div=2, pop_pts=1, exo_pts=3, spire_pts=12, start_I=5, cost={},
           ins_mode="milestones", milestones=(8, 15, 25, 35, 50), ms_pts=3, dig_max=4)
PLANET_V01 = dict(fnd_adj_max=2, lab_node=2, pop_pts=2, ins_mode="div", ins_div=2, dig_max=999)
PR = dict(PR0)


def set_planet_rules(**kw):
    PR.clear(); PR.update(PR0); PR.update(kw)
    COST.clear(); COST.update(BASE_COST); COST.update(PR["cost"])


def nbrs(p):
    return [(p[0] + dq, p[1] + dr) for dq, dr in NB]


class Colony:
    def __init__(self, tiles, cycles):
        self.tiles = dict(tiles)
        self.cycles = cycles
        self.b = {}  # pos -> key
        self.pop, self.I, self.S, self.X = 2, PR["start_I"], 0, 0
        self.count = Counter()
        self.dug = Counter()
        self.terra = 0
        self.log = []

    # -- derived
    def cap(self):
        return 3 * self.count["HUB"] + 2 * self.count["HAB"]

    def yields_of(self, pos, key=None):
        key = key or self.b[pos]
        t = self.tiles[pos]
        nb = [self.b.get(n) for n in nbrs(pos)]
        G = I = S = X = 0
        if key == "HUB":
            G, I, S = PR["hub"]
        elif key == "HAB":
            G = PR["hab_g"]
        elif key == "FND":
            I = PR["fnd_i"] + min(PR["fnd_adj_max"], nb.count("FND"))
        elif key == "LAB":
            S = PR["lab_s"] + (PR["lab_node"] if any(self.tiles.get(n) == "N" for n in nbrs(pos)) else 0)
        elif key == "FLT":
            G = PR["flt_g"]
        elif key == "ARC":
            S = PR["arc_s"] + PR["arc_per_lab"] * nb.count("LAB")
        elif key == "DIG":
            X = 1
        if t == "F" and G > 0:
            G += 1
        if t == "R" and I > 0:
            I += 1
        if t == "B" and S > 0:
            S += 1
        if key == "HAB" and "FND" in nb and "FLT" not in nb:
            G = max(0, G - 1)
        return G, I, S, X

    def staffed(self, prio=None):
        """Return set of positions that work this cycle (greedy by priority)."""
        need = [(p, k) for p, k in self.b.items() if STAFF[k] > 0]
        free = {p for p, k in self.b.items() if STAFF[k] == 0}
        prio = prio or (lambda p, k: sum(self.yields_of(p, k)[:3]) + 3 * self.yields_of(p, k)[3] + (99 if k == "SPR" else 0))
        need.sort(key=lambda pk: -prio(*pk))
        left = self.pop
        for p, k in need:
            if STAFF[k] <= left:
                left -= STAFF[k]
                free.add(p)
        return free

    def legal_tiles(self, key):
        if key in UNLOCK and self.S < UNLOCK[key]:
            return []
        if self.count[key] >= LIMIT[key]:
            return []
        out_ = set()
        for p in self.b:
            for n in nbrs(p):
                if n in self.tiles and n not in self.b:
                    t = self.tiles[n]
                    if t == "X":
                        continue
                    if key in ("DIG", "SPR") and t != "N":
                        continue
                    out_.add(n)
        return sorted(out_)

    def terra_targets(self):
        if self.S < TERRA_AT:
            return []
        out_ = set()
        for p in self.b:
            for n in nbrs(p):
                if self.tiles.get(n) == "X":
                    out_.add(n)
        return sorted(out_)

    def place(self, key, pos):
        self.I -= COST[key]
        self.b[pos] = key
        self.count[key] += 1

    def ins_points(self):
        if PR["ins_mode"] == "milestones":
            return PR["ms_pts"] * sum(self.S >= m for m in PR["milestones"])
        return self.S // PR["ins_div"]

    def score(self):
        spire = 0
        if self.count["SPR"]:
            spire = PR["spire_pts"] if self.pop >= 2 else 0  # must be staffable at end
        return self.pop * PR["pop_pts"] + self.ins_points() + self.X * PR["exo_pts"] + spire

    def breakdown(self):
        return dict(pop=self.pop * PR["pop_pts"], insight=self.ins_points(), exotic=self.X * PR["exo_pts"],
                    spire=PR["spire_pts"] if self.count["SPR"] and self.pop >= 2 else 0)

    def run(self, policy):
        hub = policy.choose_hub(self)
        self.place("HUB", hub)
        self.hub_tile = self.tiles[hub]
        for c in range(1, self.cycles + 1):
            work = self.staffed()
            G = I = S = X = 0
            for p in work:
                g, i, s, x = self.yields_of(p)
                if x and self.dug[p] >= PR["dig_max"]:
                    x = 0
                self.dug[p] += x
                G += g; I += i; S += s; X += x
            self.I += I
            self.S += S
            self.X += X
            self.pop = min(self.cap(), self.pop + PR["pop_base"] + (G >= PR["pop_t1"]) + (G >= PR["pop_t2"]))
            policy.build(self, c)
            self.log.append(dict(c=c, G=G, I=I, S=S, pop=self.pop, stock=self.I, Stot=self.S))
        return self.score()


class RandomPolicy:
    def __init__(self, rng):
        self.r = rng

    def choose_hub(self, col):
        return self.r.choice([p for p, t in col.tiles.items() if t not in ("X", "N")])

    def build(self, col, c):
        for _ in range(12):
            opts = [(k, p) for k in BUILDABLE if COST[k] <= col.I for p in col.legal_tiles(k)]
            if col.I >= TERRA_COST:
                opts += [("TERRA", p) for p in col.terra_targets()]
            if not opts or self.r.random() < .2:
                return
            k, p = self.r.choice(opts)
            if k == "TERRA":
                col.I -= TERRA_COST; col.tiles[p] = "P"; col.terra += 1
            else:
                col.place(k, p)


class GreedyPolicy:
    """Values yields with weights, picks best value-per-cost each step."""
    KEYS = ("G", "I", "S", "X", "cap", "unstaffed", "thr", "spire", "terra", "hub_bias")

    def __init__(self, w, rng):
        self.w, self.r = w, rng

    @staticmethod
    def random_weights(rng):
        return dict(G=rng.uniform(.3, 3), I=rng.uniform(.3, 3), S=rng.uniform(.2, 2.5), X=rng.uniform(.5, 4),
                    cap=rng.uniform(0, 2), unstaffed=rng.uniform(0, .8), thr=rng.uniform(0, .6),
                    spire=rng.uniform(.5, 3), terra=rng.uniform(0, 2), hub_bias=rng.choice("FRBP"))

    def value(self, col, c):
        w, h = self.w, (col.cycles - c) / col.cycles
        v = 0
        for p in col.b:
            g, i, s, x = col.yields_of(p)
            v += (w["G"] * g + w["I"] * i + w["S"] * s + w["X"] * x) * h
        v += w["cap"] * min(col.cap(), col.pop + 4) * h
        return v

    def choose_hub(self, col):
        cands = [p for p, t in col.tiles.items() if t not in ("X", "N")]
        pref = [p for p in cands if col.tiles[p] == self.w["hub_bias"]] or cands
        # prefer central-ish tiles with many buildable neighbours
        return max(pref, key=lambda p: sum(1 for n in nbrs(p) if col.tiles.get(n) not in (None, "X")) + self.r.random() * .5)

    def build(self, col, c):
        w = self.w
        for _ in range(12):
            base = self.value(col, c)
            demand = sum(STAFF[k] for k in col.b.values())
            best, bv = None, w["thr"]
            for k in BUILDABLE:
                if COST[k] > col.I:
                    continue
                for p in col.legal_tiles(k):
                    if k == "SPR":
                        v = w["spire"] * PR["spire_pts"] / COST[k]
                    else:
                        col.b[p] = k; col.count[k] += 1
                        v = (self.value(col, c) - base)
                        del col.b[p]; col.count[k] -= 1
                        if STAFF[k] and col.pop - demand < STAFF[k]:
                            v *= w["unstaffed"]
                        v /= max(1, COST[k])
                    if v > bv:
                        best, bv = (k, p), v
            if col.I >= TERRA_COST:
                for p in col.terra_targets():
                    free = sum(1 for q in col.b for n in nbrs(q) if n in col.tiles and n not in col.b and col.tiles[n] != "X")
                    v = w["terra"] / TERRA_COST * (2.0 if free < 3 else .3)
                    if v > bv:
                        best, bv = ("TERRA", p), v
            if not best:
                return
            k, p = best
            if k == "TERRA":
                col.I -= TERRA_COST; col.tiles[p] = "P"; col.terra += 1
            else:
                col.place(k, p)


def planet_study(quick, rng):
    out("## 1. Planet Puzzle")
    out()
    n_rand = 300 if quick else 1500
    n_search = 120 if quick else 500
    summary = []
    for pl in mp.PLANETS:
        tiles = mp.planet_tiles(pl)
        cycles = 8 if pl["radius"] == 2 else 12
        rand_scores = []
        for _ in range(n_rand):
            col = Colony(tiles, cycles)
            rand_scores.append(col.run(RandomPolicy(rng)))
        greedy = []
        for _ in range(n_search):
            w = GreedyPolicy.random_weights(rng)
            col = Colony(tiles, cycles)
            s = col.run(GreedyPolicy(w, rng))
            greedy.append((s, w, col))
        # hill-climb the best few weight sets ("expert" player)
        greedy.sort(key=lambda x: -x[0])
        best = greedy[0]
        for s0, w0, _ in greedy[:5]:
            w = dict(w0)
            for _ in range(40 if quick else 120):
                w2 = dict(w)
                k = rng.choice(GreedyPolicy.KEYS[:-1])
                w2[k] = max(0, w2[k] * rng.uniform(.6, 1.5) + rng.uniform(-.1, .1))
                if rng.random() < .1:
                    w2["hub_bias"] = rng.choice("FRBP")
                col = Colony(tiles, cycles)
                s = col.run(GreedyPolicy(w2, rng))
                if s >= s0:
                    s0, w = s, w2
                    if s > best[0]:
                        best = (s, w2, col)
        gscores = [g[0] for g in greedy]
        top = [g for g in greedy if g[0] >= pct(gscores, 90)]
        out(f"### {pl['name']} ({len(tiles)} tiles, {cycles} cycles)")
        out()
        out("| Player model | Median | 90th pct | Best |")
        out("|---|---:|---:|---:|")
        out(f"| Random legal moves ({n_rand} games) | {pct(rand_scores, 50):.0f} | {pct(rand_scores, 90):.0f} | {max(rand_scores)} |")
        out(f"| Greedy, random priorities ({n_search} games) | {pct(gscores, 50):.0f} | {pct(gscores, 90):.0f} | {max(gscores)} |")
        out(f"| Tuned \"expert\" (hill-climbed) | | | **{best[0]}** |")
        out()
        # composition of top games
        comp = defaultdict(list)
        builds = Counter()
        hubs = Counter()
        spire = terra = 0
        leftover = []
        for s, w, col in top:
            for k, v in col.breakdown().items():
                comp[k].append(v)
            builds.update(col.count)
            hubs[col.hub_tile] += 1
            spire += col.count["SPR"] > 0
            terra += col.terra > 0
            leftover.append(col.I)
        n = len(top)
        out(f"Top 10% of greedy games (n={n}): score from population {st.mean(comp['pop']):.1f}, "
            f"insight {st.mean(comp['insight']):.1f}, exotics {st.mean(comp['exotic']):.1f}, "
            f"spire {st.mean(comp['spire']):.1f}. Spire built in {spire}/{n}; terraformed in {terra}/{n}; "
            f"unspent Industry at end {st.mean(leftover):.1f}.")
        out()
        out("Buildings per top game: " + ", ".join(f"{k} {builds[k] / n:.1f}" for k in B) + ".")
        out()
        out("Hub tile in top games: " + ", ".join(f"{mp.TILE[t][0]} {c}" for t, c in hubs.most_common()) + ".")
        bc = best[2]
        out()
        out(f"Expert game: {dict(bc.count)}; breakdown {bc.breakdown()}; hub on {mp.TILE[bc.hub_tile][0]}; "
            f"Insight reached {bc.S} (unlocks: Archive 8, Terraform 15, Spire 25).")
        traj = " → ".join(f"{e['pop']}" for e in bc.log)
        out(f"Expert population by cycle: {traj}.")
        out()
        summary.append(dict(name=pl["name"], rand=pct(rand_scores, 50), g50=pct(gscores, 50), g90=pct(gscores, 90),
                            best=best[0], spire=spire / n, builds={k: builds[k] / n for k in B}))
    out("### Calibrated score targets")
    out()
    out("Bronze = median of greedy players, Silver = their 90th percentile, Gold = 95% of the tuned expert.")
    out()
    out("| World | Bronze | Silver | Gold | Printed targets |")
    out("|---|---:|---:|---:|---|")
    printed = {"Shard of Ilun": "—", "Verdance": "20 / 35 / 50", "Cinderveil": "20 / 35 / 50", "Halo of Seven": "20 / 35 / 50"}
    for s in summary:
        out(f"| {s['name']} | {s['g50']:.0f} | {s['g90']:.0f} | {round(s['best'] * .95)} | {printed[s['name']]} |")
    out()
    return summary


# ==========================================================================
# SHIPWRIGHT
# ==========================================================================
PART = {p[0]: dict(name=p[0], cells=p[1], cost=p[2], power=p[3], heat=p[4], fam=p[5],
                  dice=int(re.match(r"(\d+) dice", p[6]).group(1)) if re.match(r"(\d+) dice", p[6]) else 0)
        for p in mp.PARTS}
HULL = {h["name"]: h for h in mp.HULLS}
WEAPON = {"Railgun": "kin", "Beam Lance": "beam", "Void Ripper": "exo"}
ODDITIES = [k for k, v in PART.items() if v["fam"] == "Oddity"]


def orientations(cells):
    res = set()
    for flip in (False, True):
        pts = [(-x, y) if flip else (x, y) for x, y in cells]
        for _ in range(4):
            pts = [(y, -x) for x, y in pts]
            mx, my = min(p[0] for p in pts), min(p[1] for p in pts)
            res.add(tuple(sorted((x - mx, y - my) for x, y in pts)))
    return [list(o) for o in res]


ORI = {k: orientations(v["cells"]) for k, v in PART.items()}
_pack_cache = {}


def packable(hull_name, parts):
    key = (hull_name, tuple(sorted(parts)))
    if key in _pack_cache:
        return _pack_cache[key]
    hull = set(HULL[hull_name]["cells"])
    if sum(len(PART[p]["cells"]) for p in parts) > len(hull):
        _pack_cache[key] = False
        return False
    order = sorted(parts, key=lambda p: -len(PART[p]["cells"]))
    cells = sorted(hull, key=lambda c: (c[1], c[0]))
    seen = set()

    def rec(occ, rem, slack):
        if not rem:
            return True
        k = (occ, tuple(rem))
        if k in seen:
            return False
        seen.add(k)
        free = [c for c in cells if c not in occ]
        if not free:
            return False
        first = free[0]
        tried = set()
        for idx, p in enumerate(rem):
            if p in tried:
                continue
            tried.add(p)
            for o in ORI[p]:
                ax, ay = o[0]
                placed = [(first[0] + x - ax, first[1] + y - ay) for x, y in o]
                if all(c in hull and c not in occ for c in placed):
                    if rec(occ | frozenset(placed), rem[:idx] + rem[idx + 1:], slack):
                        return True
        if slack > 0:  # leave this cell empty
            return rec(occ | frozenset([first]), rem, slack - 1)
        return False

    slack = len(hull) - sum(len(PART[p]["cells"]) for p in parts)
    ok = rec(frozenset(), order, slack)
    _pack_cache[key] = ok
    return ok


# Ship rule knobs. Defaults = the printed v0.2 rules (see SHIP_V01 for the original).
SR0 = dict(rounds=4, victory="damage", plating="battle", plating_n=2, shield="battle", shield_n=3, pd_n=1)
SHIP_V01 = dict(rounds=3, victory="survivors", plating="round", plating_n=1, shield="round", shield_n=2)
HULL_V01 = dict(Skiff=dict(cells=[(x, y) for y in range(3) for x in range(2)], cost=2, hp=3),
                Cruiser=dict(hp=16, hit=3))
SR = dict(SR0)


def set_ship_rules(**kw):
    SR.clear(); SR.update(SR0); SR.update(kw)


class Design:
    def __init__(self, hull, parts, name=None):
        self.hull, self.parts = hull, list(parts)
        h = HULL[hull]
        c = Counter(parts)
        self.name = name or f"{hull}[{', '.join(f'{k}×{v}' if v > 1 else k for k, v in sorted(c.items()))}]"
        self.cost = h["cost"] + sum(PART[p]["cost"] for p in parts)
        supply = sum(PART[p]["power"] for p in parts if PART[p]["power"] > 0)
        draw = -sum(PART[p]["power"] for p in parts if PART[p]["power"] < 0)
        self.power_ok = draw <= supply
        self.overheat = max(0, sum(PART[p]["heat"] for p in parts))
        self.hp = h["hp"] + 4 * c["Armor Block"]
        self.speed = h["speed"] + c["Thruster"]
        self.hit = h["hit"]
        self.mass = h["mass"]
        self.weapons = [(WEAPON[p], PART[p]["dice"]) for p in parts if p in WEAPON]
        self.plating, self.shield, self.pd = c["Plating"], 2 * c["Shield Emitter"], c["Point Defense"]
        self.odd = [p for p in parts if p in ODDITIES]
        self.legal = self.power_ok and len(self.odd) <= 1 and packable(hull, parts)

    @property
    def dice(self):
        return sum(d for _, d in self.weapons)


class Ship:
    __slots__ = ("d", "hp", "pl", "sh", "pdl", "mir", "alive")

    def __init__(self, d):
        self.d, self.hp, self.alive = d, d.hp, True
        self.pl, self.sh = d.plating * SR["plating_n"], d.shield // 2 * SR["shield_n"]


def battle(fa, fb, rng, rounds=None):
    rounds = rounds or SR["rounds"]
    A, Bs = [Ship(d) for d in fa], [Ship(d) for d in fb]
    swap = {0: any("Swap Knot" in s.d.odd for s in A), 1: any("Swap Knot" in s.d.odd for s in Bs)}
    side = {}
    for s in A:
        side[id(s)] = 0
    for s in Bs:
        side[id(s)] = 1
    teams = (A, Bs)

    def choose(enemies):
        return max(enemies, key=lambda e: (e.d.dice, -e.hp))

    for r in range(1, rounds + 1):
        for s in A + Bs:
            if SR["plating"] == "round":
                s.pl = s.d.plating * SR["plating_n"]
            if SR["shield"] == "round":
                s.sh = s.d.shield // 2 * SR["shield_n"]
            s.pdl, s.mir = s.d.pd * SR["pd_n"], "Mirror Lattice" in s.d.odd
        marks = {0: set(), 1: set()}
        for t in (0, 1):
            for s in teams[t]:
                if s.alive and "Tether Lance" in s.d.odd:
                    en = [e for e in teams[1 - t] if e.alive]
                    if en:
                        marks[t].add(id(choose(en)))
        speeds = sorted({s.d.speed for s in A + Bs if s.alive}, reverse=True)
        for sp in speeds:
            shooters = [s for s in A + Bs if s.alive and s.d.speed == sp]
            vols = []
            for s in shooters:
                t = side[id(s)]
                en = [e for e in teams[1 - t] if e.alive and not (r == 1 and "Quiet Hull" in e.d.odd)]
                if not en or not s.d.weapons:
                    continue
                tgt = choose(en)
                for typ, dice in s.d.weapons:
                    need = tgt.d.hit - (typ == "beam") - (id(tgt) in marks[t])
                    hits = 0
                    for _ in range(dice):
                        roll = rng.randint(1, 6)
                        if roll == 6 or (roll != 1 and roll >= need):
                            hits += 1
                    if hits:
                        vols.append((s, tgt, typ, hits))
            for s, tgt, typ, hits in vols:
                t_side = side[id(tgt)]
                dmg = 0
                for _ in range(hits):
                    if typ == "kin" and tgt.pl > 0:
                        tgt.pl -= 1
                    elif typ == "beam" and tgt.mir:
                        tgt.mir = False
                        if s.sh > 0:
                            s.sh -= 1
                        else:
                            s.hp -= 1
                    elif typ == "beam" and tgt.sh > 0:
                        tgt.sh -= 1
                    elif typ == "exo" and tgt.pdl > 0:
                        tgt.pdl -= 1
                    else:
                        dmg += 1
                if dmg >= tgt.hp and swap[t_side]:
                    allies = [a for a in teams[t_side] if a.alive and a is not tgt and a.hp > dmg]
                    if allies:
                        swap[t_side] = False
                        tgt = max(allies, key=lambda a: a.hp)
                tgt.hp -= dmg
            for s in A + Bs:
                if s.alive and s.hp <= 0:
                    s.alive = False
        for s in A + Bs:
            if s.alive and s.d.overheat:
                s.hp -= s.d.overheat
                if s.hp <= 0:
                    s.alive = False
        if not any(s.alive for s in A) or not any(s.alive for s in Bs):
            break
    if SR["victory"] == "damage":  # value of damage inflicted on the enemy
        va = sum(s.d.cost * min(1, (s.d.hp - max(s.hp, 0)) / s.d.hp) for s in Bs)
        vb = sum(s.d.cost * min(1, (s.d.hp - max(s.hp, 0)) / s.d.hp) for s in A)
        if abs(va - vb) < .5:
            return .5
    else:
        va = sum(s.d.cost for s in A if s.alive)
        vb = sum(s.d.cost for s in Bs if s.alive)
    return 1.0 if va > vb else 0.0 if va < vb else 0.5


# Rival fleets, as the parts they would need (checked for legality below)
RIVALS = {
    "GHOST CHOIR": [Design("Frigate", ["Void Ripper", "Quiet Hull", "Fusion Core", "Radiator", "Radiator",
                                       "Point Defense"], "Hush"),
                    Design("Skiff", ["Reactor", "Railgun", "Radiator"], "Spark")],
    "LANCE PACK": [Design("Corvette", ["Beam Lance", "Reactor", "Radiator", "Radiator"], "Fang"),
                   Design("Corvette", ["Beam Lance", "Reactor", "Radiator", "Radiator"], "Fang")],
    "IRON WALL": [Design("Cruiser", ["Fusion Core", "Railgun", "Railgun", "Plating", "Plating", "Plating",
                                     "Radiator", "Radiator"], "Anvil")],
}


def support(parts, rng, allow_heat=0):
    out_ = list(parts)
    draw = -sum(PART[p]["power"] for p in out_ if PART[p]["power"] < 0)
    sup = 0
    while draw > sup:
        if draw - sup > 3 and rng.random() < .7:
            out_.append("Fusion Core"); sup += 6
        else:
            out_.append("Reactor"); sup += 2
    heat = sum(PART[p]["heat"] for p in out_)
    while heat > allow_heat:
        out_.append("Radiator"); heat -= 2
    return out_


def ncells(parts):
    return sum(len(PART[p]["cells"]) for p in parts)


def random_design(hull, rng):
    cap = len(HULL[hull]["cells"])
    wpool = ["Railgun", "Beam Lance", "Void Ripper"]
    style = rng.random()
    weapons = [rng.choice(wpool) if style < .5 else wpool[int(style * 3) % 3] for _ in range(rng.randint(1, max(1, cap // 5)))]
    extras = []
    if cap >= 12 and rng.random() < .4:
        extras.append(rng.choice(ODDITIES))
    for p, mx in (("Plating", 5), ("Shield Emitter", 2), ("Point Defense", 2), ("Armor Block", 2), ("Thruster", 2)):
        if rng.random() < .45:
            extras += [p] * rng.randint(1, mx)
    rng.shuffle(extras)
    allow = 1 if rng.random() < .15 else 0
    parts = support(weapons + extras, rng, allow)
    while ncells(parts) > cap and (extras or len(weapons) > 1):
        if extras:
            extras.pop()
        else:
            weapons.pop()
        parts = support(weapons + extras, rng, allow)
    return Design(hull, parts)


def design_pool(rng, per_hull):
    pool = {}
    for hull in HULL:
        made = 0
        for _ in range(per_hull * 12):
            d = random_design(hull, rng)
            if d.legal and d.name not in pool and d.dice > 0:
                pool[d.name] = d
                made += 1
                if made >= per_hull:
                    break
    return list(pool.values())


def random_fleet(pool, rng, budget=30, max_mass=None):
    fleet, left = [], budget
    cands = [d for d in pool if max_mass is None or d.mass <= max_mass]
    for _ in range(40):
        opts = [d for d in cands if d.cost <= left]
        if not opts:
            break
        d = rng.choice(opts)
        fleet.append(d)
        left -= d.cost
    return fleet


def fleet_label(f):
    c = Counter(d.hull for d in f)
    return " + ".join(f"{v}× {k}" for k, v in sorted(c.items(), key=lambda kv: -HULL[kv[0]]["cost"]))


def gauntlet(fleet, rng, n):
    return {name: sum(battle(fleet, rv, rng) for _ in range(n)) / n for name, rv in RIVALS.items()}


def ship_study(quick, rng):
    out("## 2. Shipwright")
    out()
    out("### Rival fleet legality")
    out()
    for name, fl in RIVALS.items():
        for d in fl:
            out(f"- {name} / {d.name} ({d.hull}): cost {d.cost}, power ok {d.power_ok}, overheat {d.overheat}, "
                f"fits hull {packable(d.hull, d.parts)} → **{'legal' if d.legal else 'ILLEGAL'}**")
        out(f"  - fleet value {sum(d.cost for d in fl)} (budget 30)")
    out()
    pool = design_pool(rng, 60 if quick else 160)
    out(f"Generated {len(pool)} legal random designs: " + ", ".join(f"{h} {sum(d.hull == h for d in pool)}" for h in HULL) + ".")
    out()
    n_fleets = 600 if quick else 2500
    n_b = 20 if quick else 40
    results = []
    for _ in range(n_fleets):
        f = random_fleet(pool, rng)
        g = gauntlet(f, rng, n_b)
        results.append((f, g))
    out("### How hard is each rival? (random fleets, budget 30)")
    out()
    out("| Rival | Median win rate | Fleets winning ≥ 80% |")
    out("|---|---:|---:|")
    for name in RIVALS:
        ws = [g[name] for _, g in results]
        out(f"| {name} | {pct(ws, 50):.0%} | {sum(w >= .8 for w in ws) / len(ws):.0%} |")
    out()
    # refine top fleets
    results.sort(key=lambda x: -min(x[1].values()))
    top = []
    for f, _ in results[:40]:
        g = gauntlet(f, rng, 150 if quick else 300)
        top.append((f, g))
    top.sort(key=lambda x: -min(x[1].values()))
    out("### Best gauntlet fleets (win rate vs each rival, worst case first)")
    out()
    out("| Fleet | Cost | vs Ghost Choir | vs Lance Pack | vs Iron Wall |")
    out("|---|---:|---:|---:|---:|")
    for f, g in top[:10]:
        out(f"| {fleet_label(f)} | {sum(d.cost for d in f)} | {g['GHOST CHOIR']:.0%} | {g['LANCE PACK']:.0%} | {g['IRON WALL']:.0%} |")
    out()
    best = top[0][0]
    out("Best fleet in detail: " + "; ".join(d.name + f" (cost {d.cost}, HP {d.hp}, spd {d.speed})" for d in best))
    out()
    # hull and part usage: top 10% vs all
    allf = [f for f, _ in results]
    cut = results[:max(10, len(results) // 10)]
    def usage(fleets):
        hulls, parts = Counter(), Counter()
        for f in fleets:
            for d in f:
                hulls[d.hull] += d.cost
                parts.update(set(d.parts))
        tot = sum(hulls.values())
        return {h: hulls[h] / tot for h in HULL}, {p: parts[p] / len(fleets) for p in PART}
    hu_all, pu_all = usage(allf)
    hu_top, pu_top = usage([f for f, _ in cut])
    out("### What strong fleets are made of (top 10% vs all random fleets)")
    out()
    out("| Hull | Share of budget, all | Share, top 10% | Lift |")
    out("|---|---:|---:|---:|")
    for h in HULL:
        out(f"| {h} | {hu_all[h]:.0%} | {hu_top[h]:.0%} | {hu_top[h] / max(hu_all[h], 1e-9):.2f} |")
    out()
    out("| Part | Fleets using it, all | Top 10% | Lift |")
    out("|---|---:|---:|---:|")
    for p in sorted(PART, key=lambda p: -(pu_top[p] / max(pu_all[p], 1e-9))):
        out(f"| {p} | {pu_all[p]:.0%} | {pu_top[p]:.0%} | {pu_top[p] / max(pu_all[p], 1e-9):.2f} |")
    out()
    # narrow lane scenario
    narrow = []
    for _ in range(n_fleets // 2):
        f = random_fleet(pool, rng, max_mass=4)
        narrow.append((f, gauntlet(f, rng, n_b)))
    narrow.sort(key=lambda x: -min(x[1].values()))
    ntop = [(f, gauntlet(f, rng, 150 if quick else 300)) for f, _ in narrow[:20]]
    ntop.sort(key=lambda x: -min(x[1].values()))
    out("### Narrow Lane Raid (no Cruisers)")
    out()
    out(f"Best worst-case gauntlet win rate: no-Cruiser fleets **{min(ntop[0][1].values()):.0%}** "
        f"vs unrestricted **{min(top[0][1].values()):.0%}**. Best no-Cruiser fleet: {fleet_label(ntop[0][0])}.")
    out()
    # meta: round robin among top distinct fleets
    seen, meta = set(), []
    for f, g in top + ntop:
        lab = fleet_label(f) + "|" + ",".join(sorted(d.name for d in f))
        if lab not in seen:
            seen.add(lab)
            meta.append(f)
        if len(meta) >= 12:
            break
    wins = [[0.0] * len(meta) for _ in meta]
    nb = 60 if quick else 150
    for i, j in itertools.combinations(range(len(meta)), 2):
        w = sum(battle(meta[i], meta[j], rng) for _ in range(nb)) / nb
        wins[i][j], wins[j][i] = w, 1 - w
    out("### Duel meta: round robin of the strongest distinct fleets")
    out()
    rows = sorted(range(len(meta)), key=lambda i: -sum(wins[i]))
    out("| # | Fleet | Avg win rate vs others | Beaten by (win < 45%) |")
    out("|---:|---|---:|---|")
    for rank, i in enumerate(rows, 1):
        avg = sum(wins[i]) / (len(meta) - 1)
        beaten = [str(rows.index(j) + 1) for j in range(len(meta)) if j != i and wins[i][j] < .45]
        out(f"| {rank} | {fleet_label(meta[i])} | {avg:.0%} | {', '.join('#' + b for b in beaten) or '—'} |")
    out()
    cycles = 0
    for i, j, k in itertools.permutations(range(len(meta)), 3):
        if wins[i][j] > .55 and wins[j][k] > .55 and wins[k][i] > .55:
            cycles += 1
    out(f"Rock-paper-scissors triangles (A beats B beats C beats A, each > 55%): {cycles // 3}.")
    out()
    # hull efficiency: one cruiser vs swarm of skiffs at equal budget
    skiffs = [d for d in pool if d.hull == "Skiff"]
    sk = max(skiffs, key=lambda d: d.dice / d.cost) if skiffs else None
    cr_designs = [d for d in pool if d.hull == "Cruiser" and d.cost <= 30]
    if cr_designs and sk:
        cr_best = max(cr_designs, key=lambda d: sum(battle([d], [sk] * (30 // sk.cost), rng) for _ in range(60)))
        w = sum(battle([cr_best], [sk] * (30 // sk.cost), rng) for _ in range(400)) / 400
        out(f"Best single Cruiser ({cr_best.name}, cost {cr_best.cost}) vs {30 // sk.cost}× best-value Skiff "
            f"({sk.name}, cost {sk.cost}): Cruiser wins {w:.0%}.")
        out()
    return dict(top=top, ntop=ntop, hu_top=hu_top, pu_top=pu_top, pu_all=pu_all)


# ==========================================================================
# VARIANT COMPARISON
# ==========================================================================
def planet_metrics(rng, n_search=80, climb=25, planets=("Verdance", "Cinderveil", "Halo of Seven")):
    res = {}
    for pl in mp.PLANETS:
        if pl["name"] not in planets:
            continue
        tiles = mp.planet_tiles(pl)
        games = []
        for _ in range(n_search):
            w = GreedyPolicy.random_weights(rng)
            col = Colony(tiles, 12)
            games.append((col.run(GreedyPolicy(w, rng)), w, col))
        games.sort(key=lambda g: -g[0])
        best = games[0]
        for s0, w0, _ in games[:3]:
            w = dict(w0)
            for _ in range(climb):
                w2 = dict(w)
                k = rng.choice(GreedyPolicy.KEYS[:-1])
                w2[k] = max(0, w2[k] * rng.uniform(.6, 1.5) + rng.uniform(-.1, .1))
                col = Colony(tiles, 12)
                sc = col.run(GreedyPolicy(w2, rng))
                if sc >= s0:
                    s0, w = sc, w2
                    if sc > best[0]:
                        best = (sc, w2, col)
        sc = [g[0] for g in games]
        top = games[:max(5, len(games) // 10)]
        shares = defaultdict(float)
        pres = Counter()
        for g in top:
            bd = g[2].breakdown()
            tot = sum(bd.values()) or 1
            for k, v in bd.items():
                shares[k] += v / tot / len(top)
            pres.update({k for k in g[2].count})
        rnd = [Colony(tiles, 12).run(RandomPolicy(rng)) for _ in range(60)]
        res[pl["name"]] = dict(rand=pct(rnd, 50), med=pct(sc, 50), p90=pct(sc, 90), best=best[0],
                               nb=sum(best[2].count.values()), tiles=len(tiles), share=dict(shares),
                               pres={k: pres[k] / len(top) for k in B}, tok=max(best[2].count[k] / LIMIT[k] for k in BUILDABLE))
    return res


PLANET_VARIANTS = [
    ("v0.1 (first print)", PLANET_V01),
    ("v0.2 (current print)", {}),
]

SHIP_VARIANTS = [
    ("v0.1 (first print)", SHIP_V01, HULL_V01),
    ("v0.2 (current print)", {}, {}),
]
PART_PATCH = {"v0.1 (first print)": {"Void Ripper": dict(cost=5, power=-3, dice=2)}}


def ship_metrics(rng, n_fleets=500, n_b=24):
    _pack_cache.clear()
    pool = design_pool(rng, 50)
    rivals = {k: [Design(d.hull, d.parts, d.name) for d in v] for k, v in RIVALS.items()}
    res = []
    draws = 0
    for _ in range(n_fleets):
        f = random_fleet(pool, rng)
        g = {name: sum(battle(f, rv, rng) for _ in range(n_b)) / n_b for name, rv in rivals.items()}
        res.append((f, g))
    for _ in range(300):
        a, b = random_fleet(pool, rng), random_fleet(pool, rng)
        draws += battle(a, b, rng) == .5
    res.sort(key=lambda x: -sum(x[1].values()))
    top = res[:len(res) // 10]
    hs = Counter()
    for f, _ in top:
        for d in f:
            hs[d.hull] += d.cost
    tot = sum(hs.values())
    labels = Counter(fleet_label(f) for f, _ in top)
    pu_all, pu_top = Counter(), Counter()
    for f, _ in res:
        pu_all.update({p for d in f for p in d.parts})
    for f, _ in top:
        pu_top.update({p for d in f for p in d.parts})
    dead = [p for p in PART if pu_all[p] and (pu_top[p] / len(top)) / (pu_all[p] / len(res)) < .35]
    return dict(rival={k: pct([g[k] for _, g in res], 50) for k in rivals}, draws=draws / 300,
                hull={h: hs[h] / tot for h in HULL}, archetypes=len(labels), best=max(min(g.values()) for _, g in res),
                dead=dead, skiff_designs=sum(d.hull == "Skiff" for d in pool))


def run_variants(rng, only=None):
    L = ["# Rule variant comparison (generated)", "",
         "Each variant is played by the same bots. Planet: greedy bots with random priorities (median, 90th percentile) and a hill-climbed expert. Ships: random legal fleets (budget 30) vs the three rival cards.", ""]
    L += ["## Planet Puzzle variants", "",
          "| Variant | World | Random median | Greedy median | Greedy p90 | Expert | Expert ÷ median | Expert buildings / tiles | Biggest score source (top 10%) | Token use (max) | Buildings rarely used (<30% of top games) |",
          "|---|---|---:|---:|---:|---:|---:|---:|---|---:|---|"]
    for name, kw in (PLANET_VARIANTS if only != "ship" else []):
        set_planet_rules(**kw)
        t0 = time.time()
        m = planet_metrics(rng)
        for w, r in m.items():
            src = max(r["share"], key=r["share"].get)
            rare = [k for k, v in r["pres"].items() if v < .3 and k != "HUB"]
            L.append(f"| {name} | {w} | {r['rand']:.0f} | {r['med']:.0f} | {r['p90']:.0f} | {r['best']} | {r['best'] / max(r['med'], 1):.1f} | "
                     f"{r['nb']} / {r['tiles']} | {src} {r['share'][src]:.0%} | {r['tok']:.0%} | {', '.join(rare) or '—'} |")
        print(name, f"{time.time() - t0:.0f}s", flush=True)
    set_planet_rules()
    L += ["", "## Shipwright variants", "",
          "| Variant | Median win vs Ghost / Lance / Iron Wall | Best fleet's worst matchup | Draw rate (random vs random) | Budget share of top 10% fleets (Skiff/Corv/Frig/Cruiser) | Distinct fleet shapes in top 10% | Legal Skiff designs | Parts that strong fleets avoid |",
          "|---|---|---:|---:|---|---:|---:|---|"]
    orig = {h: dict(HULL[h]) for h in HULL}
    porig = {k: dict(v) for k, v in PART.items()}
    for name, kw, hulls in (SHIP_VARIANTS if only != "planet" else []):
        set_ship_rules(**kw)
        for k in PART:
            PART[k].clear(); PART[k].update(porig[k]); PART[k].update(PART_PATCH.get(name, {}).get(k, {}))
        for h in HULL:
            HULL[h].clear(); HULL[h].update(orig[h]); HULL[h].update(hulls.get(h, {}))
        for v in RIVALS.values():
            pass
        t0 = time.time()
        m = ship_metrics(rng)
        rv = " / ".join(f"{m['rival'][k]:.0%}" for k in RIVALS)
        hs = " / ".join(f"{m['hull'][h]:.0%}" for h in HULL)
        L.append(f"| {name} | {rv} | {m['best']:.0%} | {m['draws']:.0%} | {hs} | {m['archetypes']} | {m['skiff_designs']} | {', '.join(m['dead']) or '—'} |")
        print(name, f"{time.time() - t0:.0f}s", flush=True)
    for h in HULL:
        HULL[h].clear(); HULL[h].update(orig[h])
    for k in PART:
        PART[k].clear(); PART[k].update(porig[k])
    set_ship_rules()
    with open(os.path.join(HERE, "variants.md"), "w") as f:
        f.write("\n".join(L) + "\n")
    print("\n".join(L))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--variants", action="store_true", help="compare rule variants instead")
    ap.add_argument("--only", choices=["planet", "ship"])
    a = ap.parse_args()
    rng = random.Random(a.seed)
    if a.variants:
        return run_variants(rng, a.only)
    t0 = time.time()
    out("# Simulation results (generated)")
    out()
    out(f"Generated by `sim.py` (seed {a.seed}{', quick mode' if a.quick else ''}). Content is imported from "
        "`../paper/make_prototypes.py`, so these numbers describe exactly what is printed.")
    out()
    planet_study(a.quick, rng)
    ship_study(a.quick, rng)
    out(f"_Runtime {time.time() - t0:.0f} s._")
    with open(os.path.join(HERE, "results.md"), "w") as f:
        f.write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
