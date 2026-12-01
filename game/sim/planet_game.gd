class_name PlanetGame
extends RefCounted
## Rules engine for one colony game. Pure logic: no nodes, no rendering.
## Turn structure (same as paper): each cycle = staff → produce → grow, then the player builds.

const R := preload("res://sim/planet_rules.gd")

var tiles: PackedStringArray
var nbr: Array[PackedInt32Array]
var bld := {}            # tile index -> building key
var pop := R.START_POP
var industry := R.START_INDUSTRY
var insight := 0
var exotics := 0
var cycle := 0           # 0 = before the Hub is placed
var over := false
var dug := {}            # tile -> exotics already dug
var staffed := {}        # tile -> true for buildings working this cycle
var last := Vector4.ZERO # G, I, S, X produced at the start of this cycle
var history: Array = []  # per-cycle log
var _undo: Array = []


func _init(p_tiles: PackedStringArray, p_nbr: Array[PackedInt32Array]) -> void:
	tiles = p_tiles.duplicate()
	nbr = p_nbr


# ---------------------------------------------------------------- queries
func cap() -> int:
	var c := 0
	for t in bld:
		if bld[t] == "HUB":
			c += R.HUB_CAP
		elif bld[t] == "HAB":
			c += R.HAB_CAP
	return c


func count_of(key: String) -> int:
	var n := 0
	for t in bld:
		if bld[t] == key:
			n += 1
	return n


func unlocked(key: String) -> bool:
	return insight >= int(R.BUILDINGS[key]["unlock"])


func can_terraform_now() -> bool:
	return insight >= R.TERRAFORM_AT


func yields_at(t: int, key: String, bmap: Dictionary) -> Vector4:
	var g := 0
	var i := 0
	var s := 0
	var x := 0
	var nkeys: Array = []
	var near_node := false
	for n in nbr[t]:
		nkeys.append(bmap.get(n, ""))
		if tiles[n] == "N":
			near_node = true
	match key:
		"HUB":
			g = 1; i = 2; s = 1
		"HAB":
			g = 1
		"FND":
			i = 2 + (1 if nkeys.has("FND") else 0)
		"LAB":
			s = 2 + (1 if near_node else 0)
		"FLT":
			g = 1
		"ARC":
			s = 1 + nkeys.count("LAB")
		"DIG":
			x = 1
	var tt := tiles[t]
	if tt == "F" and g > 0:
		g += 1
	if tt == "R" and i > 0:
		i += 1
	if tt == "B" and s > 0:
		s += 1
	if key == "HAB" and nkeys.has("FND") and not nkeys.has("FLT"):
		g = maxi(0, g - 1)
	return Vector4(g, i, s, x)


func _priority(t: int, bmap: Dictionary) -> float:
	var k: String = bmap[t]
	if k == "SPR":
		return 99.0
	var y := yields_at(t, k, bmap)
	if k == "DIG" and int(dug.get(t, 0)) >= R.DIG_MAX:
		y.w = 0
	return y.x + y.y + y.z + 3.0 * y.w


func compute_staffed(bmap: Dictionary, people: int) -> Dictionary:
	var out := {}
	var need: Array = []
	for t in bmap:
		if int(R.BUILDINGS[bmap[t]]["staff"]) == 0:
			out[t] = true
		else:
			need.append(t)
	need.sort_custom(func(a, b): return _priority(a, bmap) > _priority(b, bmap))
	var left := people
	for t in need:
		var s := int(R.BUILDINGS[bmap[t]]["staff"])
		if s <= left:
			left -= s
			out[t] = true
	return out


func production(bmap: Dictionary, people: int) -> Vector4:
	var work := compute_staffed(bmap, people)
	var tot := Vector4.ZERO
	for t in work:
		var y := yields_at(t, bmap[t], bmap)
		if y.w > 0 and int(dug.get(t, 0)) >= R.DIG_MAX:
			y.w = 0
		tot += y
	return tot


func staff_needed() -> int:
	var n := 0
	for t in bld:
		n += int(R.BUILDINGS[bld[t]]["staff"])
	return n


func adjacent_to_colony(t: int) -> bool:
	for n in nbr[t]:
		if bld.has(n):
			return true
	return false


func place_error(key: String, t: int) -> String:
	if over:
		return "The game is over"
	var tt := tiles[t]
	if cycle == 0:
		if key != "HUB":
			return "Place your Colony Hub first"
		if tt == "X" or tt == "N":
			return "The Hub can't go on Barren or Node tiles"
		return ""
	if key == "HUB":
		return "You already have a Colony Hub"
	if bld.has(t):
		return "This tile is already built on"
	if tt == "X":
		return "Barren tile. Terraform it first (unlocks at 15 Insight)"
	if (key == "DIG" or key == "SPR") and tt != "N":
		return "%s must stand on a Node" % R.BUILDINGS[key]["name"]
	if key == "SPR" and count_of("SPR") > 0:
		return "Only one Lumen Spire per game"
	if not unlocked(key):
		return "Unlocks at %d Insight" % int(R.BUILDINGS[key]["unlock"])
	if industry < int(R.BUILDINGS[key]["cost"]):
		return "Needs %d Industry" % int(R.BUILDINGS[key]["cost"])
	if not adjacent_to_colony(t):
		return "Must touch your colony"
	return ""


func terraform_error(t: int) -> String:
	if over or cycle == 0:
		return "Not now"
	if tiles[t] != "X":
		return "Only Barren tiles can be terraformed"
	if not can_terraform_now():
		return "Terraforming unlocks at %d Insight" % R.TERRAFORM_AT
	if industry < R.TERRAFORM_COST:
		return "Needs %d Industry" % R.TERRAFORM_COST
	if not adjacent_to_colony(t):
		return "Must touch your colony"
	return ""


## Per-tile change in yields if `key` were built on `t` (for the drag preview).
func preview(key: String, t: int) -> Dictionary:
	var after := bld.duplicate()
	after[t] = key
	var out := {}
	var touched: Array = [t]
	touched.append_array(Array(nbr[t]))
	for u in touched:
		if not after.has(u):
			continue
		var before_y := yields_at(u, bld[u], bld) if bld.has(u) else Vector4.ZERO
		var after_y := yields_at(u, after[u], after)
		var d := after_y - before_y
		if d != Vector4.ZERO:
			out[u] = d
	return out


func milestones() -> int:
	var n := 0
	for m in R.MILESTONES:
		if insight >= m:
			n += 1
	return n


func next_milestone() -> int:
	for m in R.MILESTONES:
		if insight < m:
			return m
	return -1


func score_breakdown() -> Dictionary:
	return {
		"Population": pop * R.POP_POINTS,
		"Research milestones": milestones() * R.MILESTONE_POINTS,
		"Exotics": exotics * R.EXOTIC_POINTS,
		"Lumen Spire": R.SPIRE_POINTS if count_of("SPR") > 0 and pop >= 2 else 0,
	}


func score() -> int:
	var s := 0
	var b := score_breakdown()
	for k in b:
		s += int(b[k])
	return s


# ---------------------------------------------------------------- actions
func _snapshot() -> Dictionary:
	return {"tiles": tiles.duplicate(), "bld": bld.duplicate(), "industry": industry}


func can_undo() -> bool:
	return not _undo.is_empty()


func undo() -> void:
	if _undo.is_empty():
		return
	var s: Dictionary = _undo.pop_back()
	tiles = s["tiles"]
	bld = s["bld"]
	industry = s["industry"]


func place(key: String, t: int) -> String:
	var err := place_error(key, t)
	if err != "":
		return err
	if key == "HUB":
		bld[t] = "HUB"
		cycle = 1
		_produce()
		return ""
	_undo.append(_snapshot())
	industry -= int(R.BUILDINGS[key]["cost"])
	bld[t] = key
	return ""


func terraform(t: int) -> String:
	var err := terraform_error(t)
	if err != "":
		return err
	_undo.append(_snapshot())
	industry -= R.TERRAFORM_COST
	tiles[t] = "P"
	return ""


func end_cycle() -> void:
	if over or cycle == 0:
		return
	_undo.clear()
	if cycle >= R.CYCLES:
		over = true
		staffed = compute_staffed(bld, pop)
		return
	cycle += 1
	_produce()


func _produce() -> void:
	staffed = compute_staffed(bld, pop)
	var tot := Vector4.ZERO
	for t in staffed:
		var y := yields_at(t, bld[t], bld)
		if y.w > 0:
			if int(dug.get(t, 0)) >= R.DIG_MAX:
				y.w = 0
			else:
				dug[t] = int(dug.get(t, 0)) + 1
		tot += y
	industry += int(tot.y)
	insight += int(tot.z)
	exotics += int(tot.w)
	pop = mini(cap(), pop + 1 + (1 if tot.x >= 3 else 0) + (1 if tot.x >= 6 else 0))
	last = tot
	history.append({"cycle": cycle, "G": int(tot.x), "I": int(tot.y), "S": int(tot.z), "X": int(tot.w),
		"pop": pop, "cap": cap(), "industry": industry, "insight": insight})
