class_name Goldberg
extends RefCounted
## Hex-and-pentagon tiling of a sphere (class-I Goldberg polyhedron GP(n,0)),
## built as the dual of a frequency-n geodesic icosphere.
## n=1 → 12 tiles, n=2 → 42, n=3 → 92, n=4 → 162. Always exactly 12 pentagons.

var centers: Array[Vector3] = []          # unit vectors, one per tile
var corners: Array[PackedVector3Array] = []  # unit vectors, ordered around the tile
var neighbors: Array[PackedInt32Array] = []
var is_pentagon: PackedByteArray = PackedByteArray()


static func create(freq: int) -> Goldberg:
	var g := Goldberg.new()
	g._build(freq)
	return g


func count() -> int:
	return centers.size()


func nearest_tile(dir: Vector3) -> int:
	var best := -1
	var bd := -2.0
	for i in centers.size():
		var d := centers[i].dot(dir)
		if d > bd:
			bd = d
			best = i
	return best


func _vertex(verts: Array[Vector3], p: Vector3) -> int:
	for i in verts.size():
		if verts[i].distance_squared_to(p) < 1e-8:
			return i
	verts.append(p)
	return verts.size() - 1


func _build(n: int) -> void:
	var t := (1.0 + sqrt(5.0)) / 2.0
	var iv: Array[Vector3] = [
		Vector3(-1, t, 0), Vector3(1, t, 0), Vector3(-1, -t, 0), Vector3(1, -t, 0),
		Vector3(0, -1, t), Vector3(0, 1, t), Vector3(0, -1, -t), Vector3(0, 1, -t),
		Vector3(t, 0, -1), Vector3(t, 0, 1), Vector3(-t, 0, -1), Vector3(-t, 0, 1)]
	var faces := [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4],
		[11, 10, 2], [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9],
		[4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]]
	var verts: Array[Vector3] = []
	var tris: Array = []
	for f in faces:
		var a: Vector3 = iv[f[0]].normalized()
		var b: Vector3 = iv[f[1]].normalized()
		var c: Vector3 = iv[f[2]].normalized()
		var grid := {}
		for i in range(n + 1):
			for j in range(n + 1 - i):
				var p := (a + (b - a) * float(i) / n + (c - a) * float(j) / n).normalized()
				grid[Vector2i(i, j)] = _vertex(verts, p)
		for i in range(n):
			for j in range(n - i):
				tris.append([grid[Vector2i(i, j)], grid[Vector2i(i + 1, j)], grid[Vector2i(i, j + 1)]])
				if i + j < n - 1:
					tris.append([grid[Vector2i(i + 1, j)], grid[Vector2i(i + 1, j + 1)], grid[Vector2i(i, j + 1)]])
	var incident: Array = []
	var nb: Array = []
	for i in verts.size():
		incident.append([])
		nb.append({})
	for tri in tris:
		var cen: Vector3 = ((verts[tri[0]] + verts[tri[1]] + verts[tri[2]]) / 3.0).normalized()
		for k in 3:
			incident[tri[k]].append(cen)
			nb[tri[k]][tri[(k + 1) % 3]] = true
			nb[tri[k]][tri[(k + 2) % 3]] = true
	for i in verts.size():
		var p := verts[i]
		var u := p.cross(Vector3.UP if absf(p.y) < 0.9 else Vector3.RIGHT).normalized()
		var v := p.cross(u)
		var cs: Array = incident[i]
		cs.sort_custom(func(x: Vector3, y: Vector3) -> bool:
			return atan2((x - p).dot(v), (x - p).dot(u)) < atan2((y - p).dot(v), (y - p).dot(u)))
		centers.append(p)
		corners.append(PackedVector3Array(cs))
		var ns := PackedInt32Array(nb[i].keys())
		neighbors.append(ns)
		is_pentagon.append(1 if ns.size() == 5 else 0)
