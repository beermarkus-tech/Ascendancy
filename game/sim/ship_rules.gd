class_name ShipRules
extends RefCounted
## Shipwright rules v0.2: identical to the paper prototype and the simulator.

const VERSION := "v0.2"
const BUDGET := 30
const ROUNDS := 4
const PLATING_BLOCKS := 2   # Kinetic hits soaked per Plating, per battle
const SHIELD_BLOCKS := 3    # Beam hits soaked per Shield Emitter, per battle


static func rect(w: int, h: int, minus: Array = []) -> Array:
	var out := []
	for y in h:
		for x in w:
			if not (Vector2i(x, y) in minus):
				out.append(Vector2i(x, y))
	return out


static var HULLS := {
	"Skiff": {"cells": rect(2, 4), "cost": 3, "hp": 4, "hit": 5, "speed": 3, "mass": 1,
		"note": "Evasive · passes Narrow lanes"},
	"Corvette": {"cells": rect(3, 4), "cost": 5, "hp": 6, "hit": 4, "speed": 2, "mass": 2,
		"note": "Escort · passes Narrow lanes"},
	"Frigate": {"cells": rect(4, 5, [Vector2i(0, 0), Vector2i(3, 0), Vector2i(0, 4), Vector2i(3, 4)]), "cost": 9,
		"hp": 10, "hit": 4, "speed": 2, "mass": 4, "note": "Line ship · passes Narrow lanes"},
	"Cruiser": {"cells": rect(5, 6, [Vector2i(0, 0), Vector2i(4, 0), Vector2i(0, 5), Vector2i(4, 5), Vector2i(0, 1),
		Vector2i(4, 1)]), "cost": 16, "hp": 20, "hit": 4, "speed": 1, "mass": 8, "note": "Flagship · too heavy for Narrow lanes"},
}
const HULL_ORDER := ["Skiff", "Corvette", "Frigate", "Cruiser"]

# family: Power, Cooling, Drive, Kinetic, Beam, Exotic, Defense, Oddity
static var PARTS := {
	"Reactor": {"cells": [Vector2i(0, 0)], "cost": 1, "power": 2, "heat": 1, "fam": "Power", "text": "+2 power"},
	"Fusion Core": {"cells": [Vector2i(0, 0), Vector2i(1, 0), Vector2i(0, 1), Vector2i(1, 1)], "cost": 3, "power": 6,
		"heat": 2, "fam": "Power", "text": "+6 power"},
	"Radiator": {"cells": [Vector2i(0, 0), Vector2i(1, 0)], "cost": 1, "power": 0, "heat": -2, "fam": "Cooling",
		"text": "removes 2 heat"},
	"Thruster": {"cells": [Vector2i(0, 0), Vector2i(0, 1)], "cost": 1, "power": -1, "heat": 0, "fam": "Drive",
		"text": "+1 speed"},
	"Railgun": {"cells": [Vector2i(0, 0), Vector2i(1, 0), Vector2i(2, 0)], "cost": 2, "power": -1, "heat": 1,
		"fam": "Kinetic", "dice": 2, "text": "2 kinetic dice"},
	"Beam Lance": {"cells": [Vector2i(0, 0), Vector2i(0, 1), Vector2i(1, 0)], "cost": 3, "power": -2, "heat": 2,
		"fam": "Beam", "dice": 2, "text": "2 beam dice, hit 1 easier"},
	"Void Ripper": {"cells": [Vector2i(0, 0), Vector2i(1, 0), Vector2i(2, 0), Vector2i(1, 1)], "cost": 4, "power": -2,
		"heat": 2, "fam": "Exotic", "dice": 3, "text": "3 dice, ignore Plating & Shields"},
	"Plating": {"cells": [Vector2i(0, 0)], "cost": 1, "power": 0, "heat": 0, "fam": "Defense",
		"text": "soaks 2 kinetic hits / battle"},
	"Shield Emitter": {"cells": [Vector2i(0, 0), Vector2i(1, 0)], "cost": 2, "power": -1, "heat": 0, "fam": "Defense",
		"text": "soaks 3 beam hits / battle"},
	"Point Defense": {"cells": [Vector2i(0, 0)], "cost": 1, "power": -1, "heat": 0, "fam": "Defense",
		"text": "cancels 1 exotic hit / round"},
	"Armor Block": {"cells": [Vector2i(0, 0), Vector2i(1, 0), Vector2i(0, 1), Vector2i(1, 1)], "cost": 2, "power": 0,
		"heat": 0, "fam": "Defense", "text": "+4 HP"},
	"Mirror Lattice": {"cells": [Vector2i(1, 0), Vector2i(2, 0), Vector2i(0, 1), Vector2i(1, 1)], "cost": 4, "power": -2,
		"heat": 0, "fam": "Oddity", "text": "reflects 1st beam hit each round"},
	"Tether Lance": {"cells": [Vector2i(0, 0), Vector2i(0, 1), Vector2i(0, 2), Vector2i(1, 0)], "cost": 3, "power": -2,
		"heat": 1, "fam": "Oddity", "text": "marked enemy is hit 1 easier"},
	"Quiet Hull": {"cells": [Vector2i(0, 0), Vector2i(1, 0)], "cost": 3, "power": -2, "heat": 0, "fam": "Oddity",
		"text": "untargetable in round 1"},
	"Swap Knot": {"cells": [Vector2i(0, 0)], "cost": 3, "power": -1, "heat": 0, "fam": "Oddity",
		"text": "once: redirect a killing volley"},
}
const PART_ORDER := ["Reactor", "Fusion Core", "Radiator", "Thruster", "Railgun", "Beam Lance", "Void Ripper",
	"Plating", "Shield Emitter", "Point Defense", "Armor Block", "Mirror Lattice", "Tether Lance", "Quiet Hull", "Swap Knot"]
const FAMILY_COLOR := {
	"Power": Color("e2b33c"), "Cooling": Color("7fb3c8"), "Drive": Color("9aa3b5"), "Kinetic": Color("e0714a"),
	"Beam": Color("4a8fe0"), "Exotic": Color("a070e0"), "Defense": Color("7d8597"), "Oddity": Color("f2c94c"),
}


## Cells of a part after rotation (0..3 quarter turns) and optional mirror, normalised to start at 0,0.
static func shape(part: String, rot: int, flip: bool) -> Array:
	var out := []
	for c in PARTS[part]["cells"]:
		var p: Vector2i = c
		if flip:
			p = Vector2i(-p.x, p.y)
		for i in posmod(rot, 4):
			p = Vector2i(-p.y, p.x)
		out.append(p)
	var mn := Vector2i(999, 999)
	for p in out:
		mn = Vector2i(mini(mn.x, p.x), mini(mn.y, p.y))
	var res := []
	for p in out:
		res.append(p - mn)
	return res
