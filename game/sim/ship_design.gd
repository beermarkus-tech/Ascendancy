class_name ShipDesign
extends RefCounted
## A ship design: a hull plus placed parts. Placement rules are enforced here.

const SR := preload("res://sim/ship_rules.gd")

var name := "New design"
var hull := "Frigate"
var parts: Array = []      # [{part, at: Vector2i, rot, flip}]


func _init(p_hull := "Frigate", p_name := "") -> void:
	hull = p_hull
	if p_name != "":
		name = p_name


func cells_of(entry: Dictionary) -> Array:
	var out := []
	for c in SR.shape(entry["part"], entry["rot"], entry["flip"]):
		out.append(entry["at"] + c)
	return out


func occupancy() -> Dictionary:
	var occ := {}
	for i in parts.size():
		for c in cells_of(parts[i]):
			occ[c] = i
	return occ


func place_error(part: String, at: Vector2i, rot: int, flip: bool, ignore := -1) -> String:
	var hull_cells: Array = SR.HULLS[hull]["cells"]
	var occ := occupancy()
	for c in SR.shape(part, rot, flip):
		var cell: Vector2i = at + c
		if not (cell in hull_cells):
			return "Doesn't fit inside the hull"
		if occ.has(cell) and occ[cell] != ignore:
			return "Overlaps another part"
	if SR.PARTS[part]["fam"] == "Oddity":
		for i in parts.size():
			if i != ignore and SR.PARTS[parts[i]["part"]]["fam"] == "Oddity":
				return "Only one Oddity per ship"
	return ""


func add(part: String, at: Vector2i, rot := 0, flip := false) -> String:
	var err := place_error(part, at, rot, flip)
	if err == "":
		parts.append({"part": part, "at": at, "rot": rot, "flip": flip})
	return err


func part_at(cell: Vector2i) -> int:
	return int(occupancy().get(cell, -1))


func remove_at(cell: Vector2i) -> void:
	var i := part_at(cell)
	if i >= 0:
		parts.remove_at(i)


## Try rotating the part at `cell` by a quarter turn, keeping its anchor if it still fits.
func rotate_at(cell: Vector2i) -> String:
	var i := part_at(cell)
	if i < 0:
		return ""
	var e: Dictionary = parts[i]
	for tries in 4:
		var r: int = (int(e["rot"]) + 1 + tries) % 4
		for shift in [Vector2i.ZERO, Vector2i(-1, 0), Vector2i(0, -1), Vector2i(-1, -1), Vector2i(1, 0), Vector2i(0, 1)]:
			if place_error(e["part"], e["at"] + shift, r, e["flip"], i) == "":
				e["rot"] = r
				e["at"] = e["at"] + shift
				return ""
	return "No room to rotate here"


# ---------------------------------------------------------------- stats
func stats() -> Dictionary:
	var h: Dictionary = SR.HULLS[hull]
	var s := {"cost": int(h["cost"]), "hp": int(h["hp"]), "speed": int(h["speed"]), "hit": int(h["hit"]),
		"mass": int(h["mass"]), "supply": 0, "draw": 0, "heat": 0, "weapons": [], "plating": 0, "shields": 0,
		"pd": 0, "odd": "", "cells_used": 0, "cells": (h["cells"] as Array).size()}
	for e in parts:
		var p: Dictionary = SR.PARTS[e["part"]]
		s["cost"] += int(p["cost"])
		s["cells_used"] += (p["cells"] as Array).size()
		if int(p["power"]) > 0:
			s["supply"] += int(p["power"])
		else:
			s["draw"] -= int(p["power"])
		s["heat"] += int(p["heat"])
		match e["part"]:
			"Thruster":
				s["speed"] += 1
			"Plating":
				s["plating"] += 1
			"Shield Emitter":
				s["shields"] += 1
			"Point Defense":
				s["pd"] += 1
			"Armor Block":
				s["hp"] += 4
		if p.has("dice"):
			s["weapons"].append({"fam": p["fam"], "dice": int(p["dice"])})
		if p["fam"] == "Oddity":
			s["odd"] = e["part"]
	s["overheat"] = maxi(0, int(s["heat"]))
	s["power_ok"] = int(s["draw"]) <= int(s["supply"])
	var dice := 0
	for w in s["weapons"]:
		dice += int(w["dice"])
	s["dice"] = dice
	return s


func problems() -> Array:
	var s := stats()
	var out := []
	if not s["power_ok"]:
		out.append("Power: needs %d, supplies %d. Add a Reactor or Fusion Core." % [s["draw"], s["supply"]])
	if s["dice"] == 0:
		out.append("No weapons: this ship can't hurt anything.")
	return out


func legal() -> bool:
	return stats()["power_ok"]


# ---------------------------------------------------------------- save / share
func to_dict() -> Dictionary:
	var ps := []
	for e in parts:
		ps.append([e["part"], e["at"].x, e["at"].y, e["rot"], 1 if e["flip"] else 0])
	return {"name": name, "hull": hull, "parts": ps}


static func from_dict(d: Dictionary) -> ShipDesign:
	var sd := ShipDesign.new(d.get("hull", "Frigate"), d.get("name", "Design"))
	for p in d.get("parts", []):
		sd.parts.append({"part": p[0], "at": Vector2i(int(p[1]), int(p[2])), "rot": int(p[3]), "flip": int(p[4]) == 1})
	return sd


## Short shareable code, e.g. "LR1-…" (base64 of compact JSON).
func to_code() -> String:
	return "LR1-" + Marshalls.utf8_to_base64(JSON.stringify(to_dict())).replace("=", "")


static func from_code(code: String) -> ShipDesign:
	var c := code.strip_edges()
	if not c.begins_with("LR1-"):
		return null
	c = c.substr(4)
	while c.length() % 4 != 0:
		c += "="
	var parsed = JSON.parse_string(Marshalls.base64_to_utf8(c))
	if typeof(parsed) != TYPE_DICTIONARY:
		return null
	var sd := from_dict(parsed)
	for e in sd.parts:
		if not SR.PARTS.has(e["part"]):
			return null
	return sd
