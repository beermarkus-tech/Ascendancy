class_name PlanetRules
extends RefCounted
## Planet Puzzle rules, v0.2 — identical to the printed paper prototype
## (prototypes/paper/make_prototypes.py) so digital and paper results compare.

const VERSION := "v0.2"
const CYCLES := 12
const START_POP := 2
const START_INDUSTRY := 5
const HUB_CAP := 3
const HAB_CAP := 2
const MILESTONES := [8, 15, 25, 35, 50]
const MILESTONE_POINTS := 3
const POP_POINTS := 1
const EXOTIC_POINTS := 3
const SPIRE_POINTS := 12
const DIG_MAX := 4
const TERRAFORM_AT := 15
const TERRAFORM_COST := 3
const TARGETS := {"Bronze": 20, "Silver": 35, "Gold": 50}

const TILE_NAMES := {
	"F": "Fertile", "R": "Forge", "B": "Resonant", "P": "Plain", "X": "Barren", "N": "Node",
}
const TILE_HELP := {
	"F": "+1 Growth to a building that already makes Growth",
	"R": "+1 Industry to a building that already makes Industry",
	"B": "+1 Insight to a building that already makes Insight",
	"P": "No bonus",
	"X": "Unbuildable. Terraform it once you reach 15 Insight",
	"N": "Ancient site. Relic Digs and the Lumen Spire go here; Labs next to it get +1 Insight",
}

const BUILDINGS := {
	"HUB": {"name": "Colony Hub", "cost": 0, "staff": 0, "unlock": 0,
		"short": "G1 I2 S1 · Cap +3", "desc": "Your first building. Any tile except Barren or Node."},
	"HAB": {"name": "Habitat", "cost": 3, "staff": 0, "unlock": 0,
		"short": "G1 · Cap +2", "desc": "Smog: −1 Growth next to a Foundry, unless a Filter Spire is also next to it."},
	"FND": {"name": "Foundry", "cost": 4, "staff": 1, "unlock": 0,
		"short": "I2", "desc": "+1 Industry if next to another Foundry."},
	"LAB": {"name": "Lab", "cost": 4, "staff": 1, "unlock": 0,
		"short": "S2", "desc": "+1 Insight if next to a Node."},
	"FLT": {"name": "Filter Spire", "cost": 2, "staff": 0, "unlock": 0,
		"short": "G1", "desc": "Protects adjacent Habitats from Smog."},
	"ARC": {"name": "Archive", "cost": 6, "staff": 1, "unlock": 8,
		"short": "S1", "desc": "+1 Insight for each adjacent Lab."},
	"DIG": {"name": "Relic Dig", "cost": 5, "staff": 1, "unlock": 0,
		"short": "+1 Exotic", "desc": "Node only. 1 Exotic per cycle, exhausted after 4."},
	"SPR": {"name": "Lumen Spire", "cost": 12, "staff": 2, "unlock": 25,
		"short": "+12 pts", "desc": "Wonder. Node only, one per game. Needs 2 staff at the end."},
}
const BUILD_ORDER := ["HAB", "FND", "LAB", "FLT", "ARC", "DIG", "SPR"]
