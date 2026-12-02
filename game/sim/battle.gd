class_name Battle
extends RefCounted
## Shipwright combat, v0.2 rules (same as the paper rules and sim.py):
## up to 4 rounds; ships fire in Speed order; hit if d6 >= target's "hit on" (Beam: 1 easier);
## 6 always hits, 1 always misses. Plating soaks 2 Kinetic hits per battle each, Shields 3 Beam
## hits per battle each, Point Defense cancels 1 Exotic hit per round each. Overheat damages at
## round end. Winner = higher damage value dealt (cost x share of HP removed), within 1 = draw.

const SR := preload("res://sim/ship_rules.gd")


class ShipState:
	var d: ShipDesign
	var s: Dictionary
	var side := 0
	var name := ""
	var hp := 0
	var plating := 0
	var shields := 0
	var pd_left := 0
	var mirror := false
	var alive := true

	func _init(design: ShipDesign, p_side: int, label: String) -> void:
		d = design
		s = design.stats()
		side = p_side
		name = label
		hp = int(s["hp"])
		plating = int(s["plating"]) * SR.PLATING_BLOCKS
		shields = int(s["shields"]) * SR.SHIELD_BLOCKS


static func _choose(enemies: Array) -> ShipState:
	var best: ShipState = enemies[0]
	for e in enemies:
		if int(e.s["dice"]) > int(best.s["dice"]) or (int(e.s["dice"]) == int(best.s["dice"]) and e.hp < best.hp):
			best = e
	return best


## Returns {result: 1 win / 0.5 draw / 0 loss for side A, score_a, score_b, log: Array[String]}
static func fight(fleet_a: Array, fleet_b: Array, rng: RandomNumberGenerator, want_log := false) -> Dictionary:
	var teams := [[], []]
	for i in fleet_a.size():
		teams[0].append(ShipState.new(fleet_a[i], 0, "%s %d" % [fleet_a[i].name, i + 1]))
	for i in fleet_b.size():
		teams[1].append(ShipState.new(fleet_b[i], 1, "%s %d" % [fleet_b[i].name, i + 1]))
	var swap := [false, false]
	for t in 2:
		for sh in teams[t]:
			if sh.s["odd"] == "Swap Knot":
				swap[t] = true
	var log: Array[String] = []
	for rnd in range(1, SR.ROUNDS + 1):
		if want_log:
			log.append("— Round %d —" % rnd)
		var all: Array = teams[0] + teams[1]
		for sh in all:
			sh.pd_left = int(sh.s["pd"])
			sh.mirror = sh.s["odd"] == "Mirror Lattice"
		var marks := [{}, {}]
		for t in 2:
			for sh in teams[t]:
				if sh.alive and sh.s["odd"] == "Tether Lance":
					var en: Array = teams[1 - t].filter(func(e): return e.alive)
					if en.size() > 0:
						var m := _choose(en)
						marks[t][m] = true
						if want_log:
							log.append("%s tethers %s" % [sh.name, m.name])
		var speeds := {}
		for sh in all:
			if sh.alive:
				speeds[int(sh.s["speed"])] = true
		var order := speeds.keys()
		order.sort()
		order.reverse()
		for sp in order:
			var volleys := []
			for sh in all:
				if not sh.alive or int(sh.s["speed"]) != sp or (sh.s["weapons"] as Array).is_empty():
					continue
				var en: Array = teams[1 - sh.side].filter(func(e): return e.alive and not (rnd == 1 and e.s["odd"] == "Quiet Hull"))
				if en.is_empty():
					continue
				var tgt := _choose(en)
				for w in sh.s["weapons"]:
					var need := int(tgt.s["hit"]) - (1 if w["fam"] == "Beam" else 0) - (1 if marks[sh.side].has(tgt) else 0)
					var hits := 0
					for k in int(w["dice"]):
						var roll := rng.randi_range(1, 6)
						if roll == 6 or (roll != 1 and roll >= need):
							hits += 1
					volleys.append([sh, tgt, w["fam"], hits])
			for v in volleys:
				var sh: ShipState = v[0]
				var tgt: ShipState = v[1]
				var fam: String = v[2]
				var hits: int = v[3]
				var dmg := 0
				var notes := []
				for k in hits:
					if fam == "Kinetic" and tgt.plating > 0:
						tgt.plating -= 1
						notes.append("plating")
					elif fam == "Beam" and tgt.mirror:
						tgt.mirror = false
						notes.append("mirrored")
						if sh.shields > 0:
							sh.shields -= 1
						else:
							sh.hp -= 1
					elif fam == "Beam" and tgt.shields > 0:
						tgt.shields -= 1
						notes.append("shield")
					elif fam == "Exotic" and tgt.pd_left > 0:
						tgt.pd_left -= 1
						notes.append("point defense")
					else:
						dmg += 1
				if dmg >= tgt.hp and swap[tgt.side]:
					var allies: Array = teams[tgt.side].filter(func(a): return a.alive and a != tgt and a.hp > dmg)
					if allies.size() > 0:
						swap[tgt.side] = false
						var to: ShipState = allies[0]
						for a in allies:
							if a.hp > to.hp:
								to = a
						if want_log:
							log.append("Swap Knot! %s's hits land on %s instead" % [sh.name, to.name])
						tgt = to
				tgt.hp -= dmg
				if want_log:
					log.append("%s → %s: %s, %d hit%s, %d damage%s" % [sh.name, tgt.name, fam, hits,
						"" if hits == 1 else "s", dmg, (" (blocked: " + ", ".join(notes) + ")") if notes.size() > 0 else ""])
			for sh in all:
				if sh.alive and sh.hp <= 0:
					sh.alive = false
					if want_log:
						log.append("✖ %s destroyed" % sh.name)
		for sh in all:
			if sh.alive and int(sh.s["overheat"]) > 0:
				sh.hp -= int(sh.s["overheat"])
				if want_log:
					log.append("%s overheats: -%d HP" % [sh.name, int(sh.s["overheat"])])
				if sh.hp <= 0:
					sh.alive = false
					if want_log:
						log.append("✖ %s burns out" % sh.name)
		if teams[0].filter(func(e): return e.alive).is_empty() or teams[1].filter(func(e): return e.alive).is_empty():
			break
	var score := [0.0, 0.0]
	for t in 2:
		for sh in teams[1 - t]:
			var maxhp := float(sh.s["hp"])
			score[t] += float(sh.s["cost"]) * clampf((maxhp - maxf(sh.hp, 0.0)) / maxhp, 0.0, 1.0)
	var res := 0.5
	if absf(score[0] - score[1]) >= 1.0:
		res = 1.0 if score[0] > score[1] else 0.0
	return {"result": res, "score_a": score[0], "score_b": score[1], "log": log}


static func win_rate(fleet_a: Array, fleet_b: Array, n: int, seed_val: int) -> float:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_val
	var tot := 0.0
	for i in n:
		tot += float(fight(fleet_a, fleet_b, rng)["result"])
	return tot / n


# ---------------------------------------------------------------- rival fleets (same as the paper cards)
static func _d(hull: String, name: String, parts: Array) -> ShipDesign:
	var sd := ShipDesign.new(hull, name)
	for p in parts:
		var err := sd.add(p[0], p[1], p[2], false)
		if err != "":
			push_error("Rival %s: %s at %s: %s" % [name, p[0], str(p[1]), err])
	return sd


static func rivals() -> Dictionary:
	var spark := _d("Skiff", "Spark", [["Railgun", Vector2i(0, 0), 1], ["Reactor", Vector2i(1, 0), 0], ["Radiator", Vector2i(1, 1), 1]])
	var fang := _d("Corvette", "Fang", [["Beam Lance", Vector2i(0, 0), 0], ["Reactor", Vector2i(2, 0), 0],
		["Radiator", Vector2i(0, 2), 0], ["Radiator", Vector2i(0, 3), 0]])
	var hush := _d("Frigate", "Hush", [["Void Ripper", Vector2i(0, 1), 0], ["Quiet Hull", Vector2i(1, 0), 0],
		["Fusion Core", Vector2i(1, 3), 0], ["Radiator", Vector2i(0, 2), 1], ["Radiator", Vector2i(3, 1), 1],
		["Point Defense", Vector2i(3, 3), 0]])
	var anvil := _d("Cruiser", "Anvil", [["Fusion Core", Vector2i(1, 0), 0], ["Railgun", Vector2i(0, 2), 1],
		["Railgun", Vector2i(4, 2), 1], ["Plating", Vector2i(1, 2), 0], ["Plating", Vector2i(3, 2), 0],
		["Plating", Vector2i(2, 2), 0], ["Radiator", Vector2i(1, 4), 0], ["Radiator", Vector2i(3, 4), 1]])
	return {
		"Ghost Choir": {"fleet": [hush, spark], "note": "Exotic trickster · easiest"},
		"Lance Pack": {"fleet": [fang, fang], "note": "Beam wolfpack · medium"},
		"Iron Wall": {"fleet": [anvil], "note": "Kinetic brute · hardest"},
	}
