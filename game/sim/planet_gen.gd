class_name PlanetGen
extends RefCounted
## Seeded tile-type layouts for hex globes.

const PROFILES := {
	"garden": {"label": "garden world", "w": {"F": 7, "R": 3, "B": 3, "P": 6, "X": 2}},
	"scorched": {"label": "scorched world", "w": {"F": 2, "R": 7, "B": 3, "P": 4, "X": 7}},
	"relic": {"label": "relic world", "w": {"F": 4, "R": 4, "B": 5, "P": 6, "X": 4}},
}
const NAMES := ["Verdance", "Cinderveil", "Halo of Seven", "Ilun", "Marrow Deep", "Ostrava Reach",
	"Quillon", "Sable Tide", "Thessaly Drift", "Umbral Gate", "Vey", "Whisperfall"]


static func generate(geo: Goldberg, seed_val: int, profile: String, nodes: int) -> PackedStringArray:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_val
	var w: Dictionary = PROFILES[profile]["w"]
	var keys: Array = w.keys()
	var total := 0
	for k in keys:
		total += int(w[k])
	var tiles := PackedStringArray()
	for i in geo.count():
		var r := rng.randi_range(1, total)
		var pick := "P"
		for k in keys:
			r -= int(w[k])
			if r <= 0:
				pick = k
				break
		tiles.append(pick)
	# Nodes sit on pentagons, spread apart
	var pents: Array[int] = []
	for i in geo.count():
		if geo.is_pentagon[i]:
			pents.append(i)
	var chosen: Array[int] = [pents[rng.randi_range(0, pents.size() - 1)]]
	while chosen.size() < mini(nodes, pents.size()):
		var best := -1
		var bd := -1.0
		for p in pents:
			if p in chosen:
				continue
			var dmin := 9.0
			for c in chosen:
				dmin = minf(dmin, geo.centers[p].distance_to(geo.centers[c]))
			dmin += rng.randf() * 0.3
			if dmin > bd:
				bd = dmin
				best = p
		chosen.append(best)
	for p in pents:
		if p in chosen:
			tiles[p] = "N"
		elif tiles[p] == "N":
			tiles[p] = "P"
	# guarantee a sensible start: no Barren cluster swallowing everything
	var buildable := 0
	for t in tiles:
		if t != "X" and t != "N":
			buildable += 1
	if buildable < geo.count() / 2:
		for i in geo.count():
			if tiles[i] == "X" and rng.randf() < 0.5:
				tiles[i] = "P"
	return tiles
