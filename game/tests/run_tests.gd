extends SceneTree
## Headless tests:  godot --headless --path game -s res://tests/run_tests.gd

const R := preload("res://sim/planet_rules.gd")
var fails := 0
var passes := 0


func check(cond: bool, msg: String) -> void:
	if cond:
		passes += 1
	else:
		fails += 1
		printerr("FAIL: " + msg)


func line_graph(types: String) -> PlanetGame:
	# tiles in a row: 0-1-2-3-... each touching its neighbours
	var n := types.length()
	var nb: Array[PackedInt32Array] = []
	for i in n:
		var a := PackedInt32Array()
		if i > 0:
			a.append(i - 1)
		if i < n - 1:
			a.append(i + 1)
		nb.append(a)
	var tiles := PackedStringArray()
	for c in types:
		tiles.append(c)
	return PlanetGame.new(tiles, nb)


func _init() -> void:
	# --- geometry
	for f in [[1, 12], [2, 42], [3, 92], [4, 162]]:
		var g := Goldberg.create(f[0])
		check(g.count() == f[1], "GP(%d,0) has %d tiles (got %d)" % [f[0], f[1], g.count()])
		var pents := 0
		var sym := true
		for i in g.count():
			pents += g.is_pentagon[i]
			var k := g.neighbors[i].size()
			check(k == 5 or k == 6, "tile %d has 5 or 6 neighbours" % i)
			check(g.corners[i].size() == k, "tile %d corner count matches neighbours" % i)
			for j in g.neighbors[i]:
				if not (i in Array(g.neighbors[j])):
					sym = false
		check(pents == 12, "exactly 12 pentagons for n=%d" % f[0])
		check(sym, "neighbour relation symmetric for n=%d" % f[0])
	var g2 := Goldberg.create(2)
	check(g2.nearest_tile(g2.centers[17]) == 17, "nearest_tile finds a tile centre")

	# --- worked example from the paper rules: Hub on Forge
	var gm := line_graph("PRPFPN")
	check(gm.place_error("FND", 1) != "", "cannot build before the Hub")
	check(gm.place("HUB", 1) == "", "Hub placement ok")
	check(gm.last == Vector4(1, 3, 1, 0), "Hub on Forge yields G1 I3 S1 (got %s)" % str(gm.last))
	check(gm.industry == 8, "stockpile 5 + 3 = 8 (got %d)" % gm.industry)
	check(gm.pop == 3 and gm.cap() == 3, "pop 2 -> 3, cap 3")
	check(gm.place_error("FND", 4) == "Must touch your colony", "adjacency rule")
	check(gm.place("FND", 2) == "", "Foundry next to Hub")
	check(gm.place("HAB", 0) == "", "Habitat on the other side")
	check(gm.industry == 1, "8 - 4 - 3 = 1 left")
	check(gm.place_error("HAB", 3) == "Needs 3 Industry", "cost check")
	gm.undo()
	check(gm.industry == 4 and not gm.bld.has(0), "undo restores Industry and tile")
	gm.place("HAB", 0)

	# --- smog and filter
	var sm := line_graph("PFPP")
	sm.place("HUB", 0)
	sm.industry = 99
	sm.place("HAB", 1)
	check(sm.yields_at(1, "HAB", sm.bld).x == 2, "Habitat on Fertile G2")
	sm.place("FND", 2)
	check(sm.yields_at(1, "HAB", sm.bld).x == 1, "smog: -1 G next to Foundry")
	var b2 := sm.bld.duplicate()
	b2[0] = "FLT"
	check(sm.yields_at(1, "HAB", b2).x == 2, "Filter Spire protects the Habitat")

	# --- foundry adjacency max +1, lab node bonus +1
	var fa := line_graph("PPPPN")
	fa.place("HUB", 0)
	fa.industry = 99
	fa.place("FND", 1)
	fa.place("FND", 2)
	fa.place("FND", 3)
	check(fa.yields_at(2, "FND", fa.bld).y == 3, "Foundry between two Foundries: I3, not I4")
	var lb := line_graph("PBN")
	lb.place("HUB", 0)
	lb.industry = 99
	lb.place("LAB", 1)
	check(lb.yields_at(1, "LAB", lb.bld).z == 4, "Lab on Resonant next to Node: 2 +1 +1 = 4")
	check(lb.place_error("LAB", 2) == "", "other buildings may stand on Nodes")
	check(lb.place_error("DIG", 1) != "", "Relic Dig needs a Node")

	# --- unlocks, dig cap, milestones, spire
	var dg := line_graph("PNPN")
	dg.place("HUB", 0)
	dg.industry = 99
	check(dg.place_error("ARC", 2) == "Unlocks at 8 Insight", "Archive locked below 8 Insight")
	check(dg.place_error("SPR", 1) == "Unlocks at 25 Insight", "Spire locked below 25 Insight")
	dg.place("DIG", 1)
	dg.pop = 3
	for c in 7:
		dg.end_cycle()
	check(dg.exotics == 4, "Relic Dig exhausted after 4 Exotics (got %d)" % dg.exotics)
	dg.insight = 25
	check(dg.milestones() == 3, "25 Insight = 3 milestones")
	dg.place("LAB", 2)
	check(dg.place("SPR", 3) == "", "Spire on a Node once unlocked")
	check(dg.place_error("SPR", 3) != "", "only one Spire")
	var sb := dg.score_breakdown()
	check(sb["Research milestones"] == 9 and sb["Exotics"] == 12 and sb["Lumen Spire"] == 12, "score parts %s" % str(sb))

	# --- full game reaches the end after 12 cycles
	var fg := line_graph("PPPPPP")
	fg.place("HUB", 0)
	for c in 12:
		fg.end_cycle()
	check(fg.over and fg.cycle == 12 and fg.history.size() == 12, "12 production cycles, then game over")

	# --- terraform
	var tf := line_graph("PX")
	tf.place("HUB", 0)
	tf.industry = 10
	check(tf.terraform_error(1).begins_with("Terraforming unlocks"), "terraform locked")
	tf.insight = 15
	check(tf.terraform(1) == "" and tf.tiles[1] == "P" and tf.industry == 7, "terraform Barren -> Plain for 3")

	# --- planet generation
	var tiles := PlanetGen.generate(g2, 7, "garden", 3)
	var nodes := 0
	for t in tiles:
		if t == "N":
			nodes += 1
	check(tiles.size() == 42 and nodes == 3, "garden world: 42 tiles, 3 Nodes")

	print("tests: %d passed, %d failed" % [passes, fails])
	quit(1 if fails > 0 else 0)
