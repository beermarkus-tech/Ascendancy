extends Node3D
## Hex-globe colony prototype: touch controls, drag-to-build with live yield
## preview, HUD and end-of-game summary. Rules live in res://sim/.

const R := preload("res://sim/planet_rules.gd")

const TILE_COL := {
	"F": Color("5fbf6a"), "R": Color("d9603b"), "B": Color("4a8fe0"),
	"P": Color("8c95a8"), "X": Color("262a33"), "N": Color("f2c94c"),
}
const BLD_COL := {
	"HUB": Color("e8f4ff"), "HAB": Color("6dff9e"), "FND": Color("ff8a4d"), "LAB": Color("7fdcff"),
	"FLT": Color("7fe0d0"), "ARC": Color("b388ff"), "DIG": Color("f2c94c"), "SPR": Color("ffe27a"),
}
const RES := ["G", "I", "S", "X"]
const RES_NAME := {"G": "Growth", "I": "Industry", "S": "Insight", "X": "Exotic"}
const RES_COL := {"G": Color("6dff9e"), "I": Color("ffa25e"), "S": Color("7fdcff"), "X": Color("f2c94c")}
const UI_BG := Color(0.05, 0.075, 0.13, 0.88)
const UI_EDGE := Color(0.6, 0.72, 0.95, 0.28)
const INK := Color("e6ecf7")
const DIM := Color("97a2b8")

var game: PlanetGame
var geo: Goldberg
var planet_name := ""
var profile := "garden"
var freq := 2
var seed_val := 7
var bscale := 1.0

# 3D
var cam: Camera3D
var cam_dist := 3.7
var globe: Node3D
var tile_mi: MeshInstance3D
var tile_mat: ShaderMaterial
var bld_root: Node3D
var fx_root: Node3D
var ghost: Node3D
var bscenes := {}
var idle_cache := {}
var tile_rad := 0.3
var ghost_ok_mat: StandardMaterial3D
var ghost_bad_mat: StandardMaterial3D
var bmesh := {}
var bmat := {}
var bmat_idle := {}
var sun_dir := Vector3(-0.7, 0.4, 0.55)
var cloud_mat: ShaderMaterial
var orbit: Node3D
var build_mode := 0.0
var clouds: MeshInstance3D
var atmo: MeshInstance3D
var amat: ShaderMaterial
var atmo_level := 1      # 0 off, 1 subtle (default), 2 normal
var clouds_on := true
var gallery: Control
var gallery_img: TextureRect
var gallery_cap: Label
var gallery_i := 0
const ATMO_NAMES := ["Off", "Subtle", "Normal"]
const ATMO_STRENGTH := [0.0, 0.22, 0.55]
const GALLERY := [
	["res://assets/gallery/lumenwyrm_neutral.jpg", "Lumenwyrm Deep · neutral"],
	["res://assets/gallery/lumenwyrm_pleased.jpg", "Lumenwyrm Deep · pleased: frills spread, brighter glow"],
	["res://assets/gallery/lumenwyrm_threatened.jpg", "Lumenwyrm Deep · threatened: jaw open, crest raised, warning glow"],
	["res://assets/gallery/frigate_sheet.jpg", "Your Frigate, assembled from its Shipwright parts"],
	["res://assets/gallery/buildings_sheet.jpg", "The eight colony buildings"],
]

# input state
var touches := {}
var press_pos := Vector2.ZERO
var press_ms := 0
var moved := false
var long_fired := false
var pinch_d := 0.0
var rot_vel := Vector2.ZERO
var tray_drag := ""
var tray_start := Vector2.ZERO
var tray_moved := false
var selected := ""          # tool chosen by tapping a tray button ("TFM" = terraform)
var hover_tile := -1
var legal := {}

# UI
var ui_root: Control
var chips := {}
var prompt_lbl: Label
var tray: HBoxContainer
var tray_btns := {}
var undo_btn: Button
var end_btn: Button
var info_panel: PanelContainer
var info_txt: RichTextLabel
var toast_lbl: Label
var toast_left := 0.0
var modal: Control
var modal_box: VBoxContainer
var shot_path := ""
var shot_frames := -1
var plain_shot := false


func _ready() -> void:
	if "--shipwright" in OS.get_cmdline_user_args():
		get_tree().change_scene_to_file.call_deferred("res://scenes/shipwright.tscn")
		return
	_build_world()
	_build_ui()
	var args := OS.get_cmdline_user_args()
	for a in args:
		if a.begins_with("--shot="):
			shot_path = a.substr(7)
		if a == "--plain":
			plain_shot = true
	start_game(7, "garden", 2)
	if shot_path != "":
		_demo_setup()
		shot_frames = 40
		if "--gallery" in args:
			_show_gallery()
			_gallery_step(2)
	elif not _seen_help():
		_show_help()


# ================================================================ world
func _build_world() -> void:
	var dbg := OS.get_cmdline_user_args()
	var env := Environment.new()
	# Plain black background + star sphere: the Sky pipeline renders much brighter on the
	# mobile renderer and reflects off every surface as a milky haze.
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.004, 0.006, 0.014)
	env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.45, 0.52, 0.72)
	env.ambient_light_energy = 0.45
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.glow_enabled = true
	env.glow_intensity = 0.55
	env.glow_bloom = 0.0
	env.glow_hdr_threshold = 1.2
	if "--noglow" in dbg:
		env.glow_enabled = false
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)

	var sun := DirectionalLight3D.new()
	add_child(sun)
	sun.look_at_from_position(Vector3(-4.0, 2.2, 3.0), Vector3.ZERO)
	sun.light_energy = 1.45
	sun.light_color = Color(1.0, 0.96, 0.9)
	sun_dir = sun.global_transform.basis.z.normalized()

	var stars := MeshInstance3D.new()
	var ssm := SphereMesh.new()
	ssm.radius = 400.0
	ssm.height = 800.0
	ssm.radial_segments = 32
	ssm.rings = 16
	stars.mesh = ssm
	var stm := ShaderMaterial.new()
	stm.shader = _sky_shader()
	stars.material_override = stm
	add_child(stars)
	stars.visible = not ("--nostars" in dbg)

	cam = Camera3D.new()
	cam.fov = 40.0
	add_child(cam)
	_update_camera()

	globe = Node3D.new()
	add_child(globe)
	globe.rotation = Vector3(0.35, -0.5, 0.0)

	var core := MeshInstance3D.new()
	var sm := SphereMesh.new()
	sm.radius = 0.963
	sm.height = 1.926
	core.mesh = sm
	var cm := StandardMaterial3D.new()
	cm.albedo_color = Color("080b14")
	cm.roughness = 1.0
	core.material_override = cm
	globe.add_child(core)

	tile_mi = MeshInstance3D.new()
	tile_mat = ShaderMaterial.new()
	tile_mat.shader = _tile_shader()
	tile_mat.set_shader_parameter("sun_dir", sun_dir)
	tile_mi.material_override = tile_mat
	globe.add_child(tile_mi)

	clouds = MeshInstance3D.new()
	var clm := SphereMesh.new()
	clm.radius = 1.055
	clm.height = 2.11
	clm.radial_segments = 96
	clm.rings = 48
	clouds.mesh = clm
	cloud_mat = ShaderMaterial.new()
	cloud_mat.shader = _cloud_shader()
	clouds.material_override = cloud_mat
	globe.add_child(clouds)
	clouds.visible = not ("--noclouds" in dbg)

	atmo = MeshInstance3D.new()
	var am := SphereMesh.new()
	am.radius = 1.07
	am.height = 2.14
	atmo.mesh = am
	amat = ShaderMaterial.new()
	amat.shader = _atmo_shader()
	amat.set_shader_parameter("sun_dir", sun_dir)
	atmo.material_override = amat
	add_child(atmo)
	atmo.visible = not ("--noatmo" in dbg)
	_apply_view_settings()

	bld_root = Node3D.new()
	globe.add_child(bld_root)
	fx_root = Node3D.new()
	globe.add_child(fx_root)

	ghost = Node3D.new()
	ghost.visible = false
	globe.add_child(ghost)
	ghost_ok_mat = StandardMaterial3D.new()
	ghost_ok_mat.albedo_color = Color(0.75, 1.0, 0.85, 0.55)
	ghost_ok_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	ghost_ok_mat.emission_enabled = true
	ghost_ok_mat.emission = Color(0.4, 1.0, 0.6)
	ghost_bad_mat = ghost_ok_mat.duplicate()
	ghost_bad_mat.albedo_color = Color(1.0, 0.4, 0.4, 0.55)
	ghost_bad_mat.emission = Color(1.0, 0.25, 0.25)
	_make_building_meshes()
	_add_orbiting_ship()


func _add_orbiting_ship() -> void:
	var path := "res://assets/ships/frigate.glb"
	if not ResourceLoader.exists(path):
		return
	var packed: PackedScene = load(path)
	orbit = Node3D.new()
	orbit.rotation = Vector3(0.35, 0.0, 0.18)
	add_child(orbit)
	var ship := packed.instantiate() as Node3D
	ship.scale = Vector3.ONE * 0.22
	ship.position = Vector3(1.7, 0.0, 0.0)
	ship.rotation = Vector3(0.0, PI, 0.0)  # bow (+Y in Blender, -Z here) along the orbit
	orbit.add_child(ship)


func _sky_shader() -> Shader:
	var s := Shader.new()
	s.code = """
shader_type spatial;
render_mode unshaded, cull_front, depth_draw_never, fog_disabled;
varying vec3 dir;
float h(vec3 p3) { p3 = fract(p3 * 0.1031); p3 += dot(p3, p3.zyx + 31.32); return fract((p3.x + p3.y) * p3.z); }
void vertex() { dir = normalize(VERTEX); }
void fragment() {
	vec3 d = normalize(dir);
	vec3 c = vec3(0.0004, 0.0006, 0.0014) + vec3(0.004, 0.003, 0.011) * pow(max(0.0, dot(d, normalize(vec3(0.6, 0.3, -0.7)))), 6.0);
	vec3 g = floor(d * 260.0);
	float n = h(g);
	c += step(0.9975, n) * vec3(0.75, 0.8, 1.0) * (0.4 + 0.6 * h(g + 3.1));
	ALBEDO = c;
}
"""
	return s


const NOISE_GLSL := """
float hash3(vec3 p) { p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
float vnoise(vec3 x) {
	vec3 i = floor(x); vec3 f = fract(x); f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(hash3(i), hash3(i + vec3(1,0,0)), f.x), mix(hash3(i + vec3(0,1,0)), hash3(i + vec3(1,1,0)), f.x), f.y),
		mix(mix(hash3(i + vec3(0,0,1)), hash3(i + vec3(1,0,1)), f.x), mix(hash3(i + vec3(0,1,1)), hash3(i + vec3(1,1,1)), f.x), f.y), f.z);
}
float fbm(vec3 p) { float a = 0.5; float s = 0.0; for (int i = 0; i < 5; i++) { s += a * vnoise(p); p = p * 2.03 + vec3(1.7, 9.2, 3.1); a *= 0.5; } return s; }
"""


func _tile_shader() -> Shader:
	var s := Shader.new()
	s.code = """
shader_type spatial;
render_mode cull_disabled;
uniform vec3 sun_dir = vec3(-0.7, 0.4, 0.55);
uniform float build_mode = 0.0;
varying vec3 lp;
""" + NOISE_GLSL + """
void vertex() { lp = VERTEX; }
void fragment() {
	int type = int(UV2.x + 0.5);
	vec3 p = normalize(lp);
	float n = fbm(p * 7.0);
	float n2 = fbm(p * 22.0 + 5.0);
	vec3 alb = vec3(0.3);
	float rough = 0.85;
	float metal = 0.0;
	vec3 emit = vec3(0.0);
	if (type == 0) {        // Fertile: forest and meadow
		alb = mix(vec3(0.03, 0.11, 0.035), vec3(0.16, 0.32, 0.08), n);
		alb = mix(alb, vec3(0.015, 0.06, 0.025), smoothstep(0.5, 0.7, n2));
	} else if (type == 1) { // Forge: basalt with lava veins
		alb = mix(vec3(0.05, 0.035, 0.03), vec3(0.16, 0.08, 0.05), n);
		float crack = 1.0 - smoothstep(0.0, 0.03, abs(n2 - 0.5));
		emit = vec3(1.0, 0.32, 0.06) * crack * 1.5;
		rough = 0.9;
	} else if (type == 2) { // Resonant: ice and crystal
		alb = mix(vec3(0.35, 0.52, 0.72), vec3(0.82, 0.92, 1.0), n);
		rough = 0.22;
		emit = vec3(0.25, 0.65, 1.0) * smoothstep(0.68, 0.82, n2) * 0.8;
	} else if (type == 3) { // Plain: dust and stone
		alb = mix(vec3(0.22, 0.19, 0.15), vec3(0.42, 0.37, 0.29), n);
	} else if (type == 4) { // Barren: dead rock
		alb = mix(vec3(0.02, 0.02, 0.025), vec3(0.075, 0.07, 0.075), n);
		rough = 0.97;
	} else {                // Node: ancient gold ruin with glowing rings
		alb = mix(vec3(0.1, 0.075, 0.03), vec3(0.28, 0.2, 0.07), n);
		metal = 0.6;
		rough = 0.35;
		float ring = 1.0 - smoothstep(0.0, 0.07, abs(fract(UV.y * 3.0) - 0.5));
		emit = vec3(1.0, 0.75, 0.28) * ring * 1.6;
	}
	float state = COLOR.a;                  // 1 = allowed/neutral, lower = not allowed (build mode only)
	alb = mix(alb, COLOR.rgb, build_mode * 0.5);
	alb *= mix(1.0, state, build_mode);
	emit *= mix(1.0, state, build_mode);
	vec3 wn = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	float night = 1.0 - smoothstep(-0.3, 0.05, dot(wn, normalize(sun_dir)));
	float city = UV2.y * step(0.74, vnoise(p * 110.0)) * night;
	emit += vec3(1.0, 0.78, 0.42) * city * 2.2;
	float edge = 1.0 - smoothstep(0.0, 0.09, UV.y);
	emit += vec3(0.5, 0.86, 1.0) * edge * mix(0.05, 0.55, build_mode) * mix(1.0, state, build_mode);
	emit += COLOR.rgb * UV.x;
	ALBEDO = alb;
	ROUGHNESS = rough;
	METALLIC = metal;
	EMISSION = emit;
}
"""
	return s


func _cloud_shader() -> Shader:
	var s := Shader.new()
	s.code = """
shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_back, specular_disabled;
uniform float opacity = 0.92;
uniform vec3 sun_dir = vec3(-0.7, 0.4, 0.55);
varying vec3 lp;
""" + NOISE_GLSL + """
void vertex() { lp = VERTEX; }
void fragment() {
	vec3 p = normalize(lp);
	float t = TIME * 0.012;
	vec3 q = vec3(p.x * cos(t) - p.z * sin(t), p.y, p.x * sin(t) + p.z * cos(t));
	float warp = fbm(q * 1.6);
	float c = fbm(q * 2.6 + vec3(warp) * 1.8);
	float cover = smoothstep(0.5, 0.6, c);                 // defined cloud banks with soft edges
	float core = smoothstep(0.6, 0.78, c);                 // dense, bright centres
	float tex = fbm(q * 14.0 + 3.0);
	ALBEDO = mix(vec3(0.62, 0.68, 0.78), vec3(0.97, 0.98, 1.0), core) * (0.85 + 0.3 * tex);
	ROUGHNESS = 1.0;
	ALPHA = clamp(cover * (0.55 + 0.45 * core) * (0.8 + 0.4 * tex), 0.0, 1.0) * opacity;
}
"""
	return s


func _atmo_shader() -> Shader:
	var s := Shader.new()
	s.code = """
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_back;
uniform vec3 sun_dir = vec3(-0.7, 0.4, 0.55);
uniform float atmo_strength = 0.55;
void fragment() {
	float f = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 5.0);
	vec3 wn = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	float d = dot(wn, normalize(sun_dir));
	vec3 col = mix(vec3(1.0, 0.45, 0.2), vec3(0.35, 0.65, 1.0), smoothstep(-0.1, 0.45, d));
	ALBEDO = col * f * smoothstep(-0.45, 0.25, d) * atmo_strength;
}
"""
	return s


func _make_building_meshes() -> void:
	for k in BLD_COL:
		var path := "res://assets/buildings/%s.glb" % k
		if ResourceLoader.exists(path):
			bscenes[k] = load(path)
	var m: Dictionary = {}
	var hub := CylinderMesh.new(); hub.top_radius = 0.07; hub.bottom_radius = 0.095; hub.height = 0.16; hub.radial_segments = 6
	var hab := SphereMesh.new(); hab.radius = 0.08; hab.height = 0.08; hab.is_hemisphere = true; hab.radial_segments = 12; hab.rings = 6
	var fnd := BoxMesh.new(); fnd.size = Vector3(0.13, 0.08, 0.11)
	var lab := CylinderMesh.new(); lab.top_radius = 0.015; lab.bottom_radius = 0.06; lab.height = 0.15; lab.radial_segments = 10
	var flt := CylinderMesh.new(); flt.top_radius = 0.008; flt.bottom_radius = 0.03; flt.height = 0.2; flt.radial_segments = 6
	var arc := PrismMesh.new(); arc.size = Vector3(0.13, 0.11, 0.1)
	var dig := CylinderMesh.new(); dig.top_radius = 0.0; dig.bottom_radius = 0.08; dig.height = 0.1; dig.radial_segments = 4
	var spr := CylinderMesh.new(); spr.top_radius = 0.004; spr.bottom_radius = 0.05; spr.height = 0.38; spr.radial_segments = 8
	m = {"HUB": hub, "HAB": hab, "FND": fnd, "LAB": lab, "FLT": flt, "ARC": arc, "DIG": dig, "SPR": spr}
	bmesh = m
	for k in m:
		var mat := StandardMaterial3D.new()
		mat.albedo_color = BLD_COL[k].darkened(0.15)
		mat.roughness = 0.45
		mat.emission_enabled = true
		mat.emission = BLD_COL[k]
		mat.emission_energy_multiplier = 1.1 if k != "SPR" else 2.2
		bmat[k] = mat
		var idle := StandardMaterial3D.new()
		idle.albedo_color = BLD_COL[k].darkened(0.6)
		idle.roughness = 0.8
		bmat_idle[k] = idle


func _mesh_height(key: String) -> float:
	var mm = bmesh[key]
	if mm is BoxMesh or mm is PrismMesh:
		return mm.size.y
	if mm is SphereMesh:
		return 0.0
	return mm.height


func _tile_xform(t: int, lift: float) -> Transform3D:
	var n: Vector3 = geo.centers[t]
	var b := Basis(Quaternion(Vector3.UP, n)).scaled(Vector3.ONE * bscale)
	return Transform3D(b, n * (_top_r(t) + lift * bscale))


# ================================================================ game
func start_game(p_seed: int, p_profile: String, p_freq: int) -> void:
	seed_val = p_seed
	profile = p_profile
	freq = p_freq
	bscale = 1.0 if freq <= 2 else 0.72
	geo = Goldberg.create(freq)
	var nodes := 3 if freq <= 2 else 5
	var tiles := PlanetGen.generate(geo, seed_val, profile, nodes)
	game = PlanetGame.new(tiles, geo.neighbors)
	var acc := 0.0
	for t in geo.count():
		acc += geo.centers[t].distance_to(geo.corners[t][0])
	tile_rad = acc / geo.count()
	planet_name = PlanetGen.NAMES[seed_val % PlanetGen.NAMES.size()]
	selected = "HUB"
	hover_tile = -1
	_close_modal()
	refresh()


func refresh() -> void:
	_compute_legal()
	_rebuild_tiles()
	_rebuild_buildings()
	_update_ui()


func _active_tool() -> String:
	if tray_drag != "":
		return tray_drag
	return selected


func _compute_legal() -> void:
	legal.clear()
	var tool := _active_tool()
	if tool == "":
		return
	for t in geo.count():
		var err := game.terraform_error(t) if tool == "TFM" else game.place_error(tool, t)
		legal[t] = err == ""


func _rebuild_tiles() -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var tool := _active_tool()
	for t in geo.count():
		var tt: String = game.tiles[t]
		var col: Color = TILE_COL[tt]
		var glow := 0.0
		if tool != "":
			if legal.get(t, false):
				glow = 0.12
			else:
				col = col.darkened(0.4)
		if t == hover_tile:
			glow = 0.45
		var lin := col.srgb_to_linear()
		lin.a = 1.0 if (tool == "" or legal.get(t, false)) else 0.35
		var tid := float(TYPE_ID[tt])
		var city := 0.0
		if game.bld.has(t):
			city = 1.0
		else:
			for nb in geo.neighbors[t]:
				if game.bld.has(nb):
					city = 0.35
		var hr := _top_r(t)
		var c: Vector3 = geo.centers[t]
		var cs: PackedVector3Array = geo.corners[t]
		var m := cs.size()
		for k in m:
			var a: Vector3 = cs[k] * hr
			var b: Vector3 = cs[(k + 1) % m] * hr
			_v(st, c * hr, c, lin, glow, 1.0, tid, city)
			_v(st, b, cs[(k + 1) % m], lin, glow, 0.0, tid, city)
			_v(st, a, cs[k], lin, glow, 0.0, tid, city)
			var a2: Vector3 = cs[k] * 0.985
			var b2: Vector3 = cs[(k + 1) % m] * 0.985
			var sn := ((a + b) * 0.5 - c * hr).normalized()
			var wall := lin.darkened(0.35)
			_v(st, a, sn, wall, 0.0, 0.0, tid, 0.0)
			_v(st, b2, sn, wall, 0.0, 0.0, tid, 0.0)
			_v(st, a2, sn, wall, 0.0, 0.0, tid, 0.0)
			_v(st, a, sn, wall, 0.0, 0.0, tid, 0.0)
			_v(st, b, sn, wall, 0.0, 0.0, tid, 0.0)
			_v(st, b2, sn, wall, 0.0, 0.0, tid, 0.0)
	tile_mi.mesh = st.commit()


func _v(st: SurfaceTool, p: Vector3, n: Vector3, col: Color, glow: float, edge: float, tid: float, city: float) -> void:
	st.set_color(col)
	st.set_normal(n)
	st.set_uv(Vector2(glow, edge))
	st.set_uv2(Vector2(tid, city))
	st.add_vertex(p)


const TYPE_ID := {"F": 0, "R": 1, "B": 2, "P": 3, "X": 4, "N": 5}
const RELIEF := {"F": 0.008, "R": 0.02, "B": 0.013, "P": 0.004, "X": 0.026, "N": 0.016}


func _top_r(t: int) -> float:
	return 1.0 + float(RELIEF[game.tiles[t]])


func _rebuild_buildings() -> void:
	for ch in bld_root.get_children():
		ch.queue_free()
	for t in game.bld:
		var k: String = game.bld[t]
		var working: bool = game.staffed.has(t) or game.cycle == 0
		if k == "DIG" and int(game.dug.get(t, 0)) >= R.DIG_MAX:
			working = false
		bld_root.add_child(_make_bnode(k, t, "" if working else "idle"))


## A building on tile t. mode: "" normal, "idle" (dimmed), "ok"/"bad" (drag ghost)
func _make_bnode(k: String, t: int, mode: String) -> Node3D:
	if bscenes.has(k):
		var node := (bscenes[k] as PackedScene).instantiate() as Node3D
		var n: Vector3 = geo.centers[t]
		var yaw := float((t * 37) % 6) * PI / 3.0 + 0.3
		var b := Basis(Quaternion(Vector3.UP, n)) * Basis(Vector3.UP, yaw)
		node.transform = Transform3D(b.scaled(Vector3.ONE * tile_rad * 0.52), n * _top_r(t))
		if mode != "":
			_override_mats(node, mode)
		return node
	var mi := MeshInstance3D.new()
	mi.mesh = bmesh[k]
	mi.material_override = {"": bmat[k], "idle": bmat_idle[k], "ok": ghost_ok_mat, "bad": ghost_bad_mat}[mode]
	mi.transform = _tile_xform(t, _mesh_height(k) * 0.5)
	return mi


func _override_mats(node: Node, mode: String) -> void:
	if node is MeshInstance3D and node.mesh:
		var mi := node as MeshInstance3D
		for i in mi.mesh.get_surface_count():
			var m := mi.mesh.surface_get_material(i)
			var o: Material
			if mode == "ok":
				o = ghost_ok_mat
			elif mode == "bad":
				o = ghost_bad_mat
			else:
				o = _idle_version(m)
			mi.set_surface_override_material(i, o)
	for ch in node.get_children():
		_override_mats(ch, mode)


func _idle_version(m: Material) -> Material:
	if m == null:
		return null
	var id := m.get_instance_id()
	if not idle_cache.has(id):
		var d := m.duplicate() as Material
		if d is BaseMaterial3D:
			var bm := d as BaseMaterial3D
			bm.albedo_color = bm.albedo_color.darkened(0.55)
			bm.emission_energy_multiplier *= 0.05
		idle_cache[id] = d
	return idle_cache[id]


# ================================================================ picking & preview
func _pick(pos: Vector2) -> int:
	var o := cam.project_ray_origin(pos)
	var d := cam.project_ray_normal(pos)
	var b := o.dot(d)
	var c := o.dot(o) - 1.0
	var disc := b * b - c
	if disc < 0.0:
		return -1
	var hit := o + d * (-b - sqrt(disc))
	return geo.nearest_tile(globe.global_transform.basis.inverse() * hit.normalized())


func _hover(pos: Vector2, key: String) -> void:
	var t := _pick(pos)
	if t == hover_tile:
		return
	hover_tile = t
	_show_preview(key, t)


func _show_preview(key: String, t: int) -> void:
	_clear_fx()
	_rebuild_tiles()
	if t < 0:
		ghost.visible = false
		_hide_info()
		return
	if key == "TFM":
		var err := game.terraform_error(t)
		_info("[b]Terraform[/b] → Plain\n" + ("[color=#6dff9e]Allowed · costs %d Industry[/color]" % R.TERRAFORM_COST if err == "" else "[color=#ff7a7a]%s[/color]" % err))
		ghost.visible = false
		return
	var err := game.place_error(key, t)
	ghost.visible = true
	for ch in ghost.get_children():
		ch.queue_free()
	ghost.add_child(_make_bnode(key, t, "ok" if err == "" else "bad"))
	var bdef: Dictionary = R.BUILDINGS[key]
	var txt := "[b]%s[/b] on %s\n" % [bdef["name"], R.TILE_NAMES[game.tiles[t]]]
	if err != "":
		_info(txt + "[color=#ff7a7a]%s[/color]" % err)
		return
	var deltas := game.preview(key, t)
	var own: Vector4 = deltas.get(t, Vector4.ZERO)
	txt += "This building: " + _fmt_yields(own, true) + "\n"
	var others := Vector4.ZERO
	for u in deltas:
		if u != t:
			others += deltas[u]
		_label_deltas(u, deltas[u])
	if others != Vector4.ZERO:
		txt += "Neighbours: " + _fmt_yields(others, true) + "\n"
	var staff := int(bdef["staff"])
	if staff > 0:
		var free := game.pop - game.staff_needed()
		txt += "Needs %d staff · %d free now%s\n" % [staff, maxi(free, 0), "" if free >= staff else " [color=#ffb35c](will idle until Population grows)[/color]"]
	if key == "HUB":
		txt += "Cap +3 · your colony grows from here"
	elif key == "HAB":
		txt += "Pop cap +2"
	_info(txt + "\n[color=#97a2b8]" + str(bdef["desc"]) + "[/color]")


func _label_deltas(t: int, d: Vector4) -> void:
	var k := 0
	for i in 4:
		var v := int(d[i])
		if v == 0:
			continue
		var l := Label3D.new()
		l.text = ("+%d %s" if v > 0 else "%d %s") % [v, RES[i]]
		l.modulate = RES_COL[RES[i]] if v > 0 else Color("ff6b6b")
		l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		l.no_depth_test = true
		l.fixed_size = true
		l.pixel_size = 0.0011
		l.font_size = 40
		l.outline_size = 14
		l.outline_modulate = Color(0, 0, 0, 0.9)
		l.position = geo.centers[t] * (1.13 + 0.07 * k)
		fx_root.add_child(l)
		k += 1


func _clear_fx() -> void:
	for ch in fx_root.get_children():
		ch.queue_free()


func _clear_preview() -> void:
	_clear_fx()
	ghost.visible = false
	hover_tile = -1
	_hide_info()


func _fmt_yields(v: Vector4, signed: bool) -> String:
	var parts: Array[String] = []
	for i in 4:
		var n := int(v[i])
		if n == 0:
			continue
		var col: String = RES_COL[RES[i]].to_html(false) if n > 0 else "ff6b6b"
		parts.append("[color=#%s]%s%d %s[/color]" % [col, "+" if (signed and n > 0) else "", n, RES_NAME[RES[i]]])
	return ", ".join(parts) if parts.size() > 0 else "no change"


# ================================================================ actions
func _try(key: String, t: int) -> void:
	if t < 0:
		return
	var err := game.terraform(t) if key == "TFM" else game.place(key, t)
	if err != "":
		_toast(err)
		return
	if key == "HUB":
		selected = ""
		_toast("Colony founded on %s. Cycle 1 produced %s." % [R.TILE_NAMES[game.tiles[t]], _plain_yields(game.last)])
	elif key != "TFM" and selected == key and game.industry < int(R.BUILDINGS[key]["cost"]):
		selected = ""
	refresh()


func _plain_yields(v: Vector4) -> String:
	return "G%d I%d S%d%s" % [int(v.x), int(v.y), int(v.z), (" X%d" % int(v.w)) if v.w > 0 else ""]


func _end_cycle() -> void:
	if game.cycle == 0 or game.over:
		return
	var before_pop := game.pop
	game.end_cycle()
	selected = ""
	_clear_preview()
	refresh()
	if game.over:
		_show_end()
	else:
		_toast("Cycle %d: %s · Population %d → %d" % [game.cycle, _plain_yields(game.last), before_pop, game.pop])


func _select_tool(key: String) -> void:
	if key != "HUB" and game.cycle == 0:
		_toast("Place your Colony Hub first")
		return
	selected = "" if selected == key else key
	_clear_preview()
	refresh()
	if selected != "":
		_toast("Tap a glowing tile to build. Long-press a tile to preview.")


# ================================================================ input
func _input(e: InputEvent) -> void:
	if tray_drag == "":
		return
	var pos := Vector2.ZERO
	var released := false
	if e is InputEventScreenDrag:
		pos = e.position
	elif e is InputEventScreenTouch and not e.pressed:
		pos = e.position
		released = true
	elif e is InputEventMouseMotion and e.device != InputEvent.DEVICE_ID_EMULATION:
		pos = e.position
	elif e is InputEventMouseButton and e.device != InputEvent.DEVICE_ID_EMULATION and e.button_index == MOUSE_BUTTON_LEFT and not e.pressed:
		pos = e.position
		released = true
	else:
		return
	if not tray_moved and pos.distance_to(tray_start) > 28.0:
		tray_moved = true
		_compute_legal()
		_rebuild_tiles()
	if tray_moved and not released:
		_hover(pos, tray_drag)
	if released:
		var key := tray_drag
		var t := _pick(pos) if tray_moved else -1
		tray_drag = ""
		_clear_preview()
		if tray_moved:
			_try(key, t)
			refresh()
		else:
			_select_tool(key)


func _tray_down(key: String) -> void:
	if game.over:
		return
	tray_drag = key
	tray_moved = false
	tray_start = get_viewport().get_mouse_position()


func _unhandled_input(e: InputEvent) -> void:
	if tray_drag != "" or modal.visible or (gallery and gallery.visible):
		return
	if e is InputEventScreenTouch:
		_touch(e.index, e.position, e.pressed)
	elif e is InputEventScreenDrag:
		_drag(e.index, e.position, e.relative)
	elif e is InputEventMouseButton and e.device != InputEvent.DEVICE_ID_EMULATION:
		if e.button_index == MOUSE_BUTTON_LEFT:
			_touch(0, e.position, e.pressed)
		elif e.button_index == MOUSE_BUTTON_WHEEL_UP and e.pressed:
			_zoom(0.92)
		elif e.button_index == MOUSE_BUTTON_WHEEL_DOWN and e.pressed:
			_zoom(1.08)
	elif e is InputEventMouseMotion and e.device != InputEvent.DEVICE_ID_EMULATION and touches.has(0):
		_drag(0, e.position, e.relative)


func _touch(i: int, pos: Vector2, pressed: bool) -> void:
	if pressed:
		touches[i] = pos
		if touches.size() == 1:
			press_pos = pos
			press_ms = Time.get_ticks_msec()
			moved = false
			long_fired = false
			rot_vel = Vector2.ZERO
		elif touches.size() == 2:
			var v: Array = touches.values()
			pinch_d = (v[0] as Vector2).distance_to(v[1])
			moved = true
	else:
		var was := touches.size()
		touches.erase(i)
		if was == 1 and not moved and not long_fired:
			_tap(pos)


func _drag(i: int, pos: Vector2, rel: Vector2) -> void:
	if not touches.has(i):
		return
	touches[i] = pos
	if touches.size() == 1:
		if not moved and pos.distance_to(press_pos) > 12.0:
			moved = true
		if moved:
			_rotate(rel)
			rot_vel = rel
	elif touches.size() >= 2:
		var v: Array = touches.values()
		var d := (v[0] as Vector2).distance_to(v[1])
		if pinch_d > 0.0 and d > 0.0:
			_zoom(pinch_d / d)
		pinch_d = d


func _rotate(rel: Vector2) -> void:
	var k := 0.0055 * (cam_dist / 3.7)
	var q := Quaternion(Vector3.UP, rel.x * k) * Quaternion(Vector3.RIGHT, rel.y * k)
	globe.quaternion = (q * globe.quaternion).normalized()


func _zoom(f: float) -> void:
	cam_dist = clampf(cam_dist * f, 1.9, 6.0)
	_update_camera()


func _update_camera() -> void:
	cam.position = Vector3(0.0, -0.08, cam_dist)
	cam.look_at(Vector3(0.0, -0.08, 0.0))


func _tap(pos: Vector2) -> void:
	var t := _pick(pos)
	if selected != "":
		if t >= 0:
			_try(selected, t)
		return
	if t < 0:
		_hide_info()
		return
	_show_tile(t)


func _long_press(pos: Vector2) -> void:
	var t := _pick(pos)
	if t < 0:
		return
	if selected != "":
		hover_tile = -1
		_show_preview(selected, t)
	else:
		_show_tile(t)


func _show_tile(t: int) -> void:
	_clear_fx()
	var tt: String = game.tiles[t]
	var txt := "[b]%s tile[/b]\n[color=#97a2b8]%s[/color]\n" % [R.TILE_NAMES[tt], R.TILE_HELP[tt]]
	if game.bld.has(t):
		var k: String = game.bld[t]
		var y := game.yields_at(t, k, game.bld)
		var working := game.staffed.has(t)
		if k == "DIG" and int(game.dug.get(t, 0)) >= R.DIG_MAX:
			working = false
		txt += "\n[b]%s[/b] %s\nYields %s" % [R.BUILDINGS[k]["name"], "" if working else "[color=#ffb35c](idle: no staff)[/color]", _fmt_yields(y, false)]
		if k == "DIG":
			txt += "\nExotics dug: %d / %d" % [int(game.dug.get(t, 0)), R.DIG_MAX]
	_info(txt)


func _process(delta: float) -> void:
	var target := 1.0 if _active_tool() != "" and (tray_moved or selected != "") else 0.0
	if absf(build_mode - target) > 0.001:
		build_mode = move_toward(build_mode, target, delta * 4.0)
		tile_mat.set_shader_parameter("build_mode", build_mode)
		cloud_mat.set_shader_parameter("opacity", 0.92 * (1.0 - build_mode * 0.85))
	if orbit:
		orbit.rotate_object_local(Vector3.UP, delta * 0.12)
	if touches.size() == 1 and not moved and not long_fired and Time.get_ticks_msec() - press_ms > 450:
		long_fired = true
		_long_press(press_pos)
	if touches.is_empty() and rot_vel.length() > 0.05:
		_rotate(rot_vel)
		rot_vel *= 0.92
	if toast_left > 0.0:
		toast_left -= delta
		toast_lbl.modulate.a = clampf(toast_left * 2.0, 0.0, 1.0)
	if shot_frames > 0:
		shot_frames -= 1
		if shot_frames == 0:
			var img := get_viewport().get_texture().get_image()
			img.save_png(shot_path)
			get_tree().quit()


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_GO_BACK_REQUEST:
		if gallery and gallery.visible:
			gallery.visible = false
		elif modal.visible:
			_close_modal()


# ================================================================ UI
func _style(bg: Color, edge: Color, radius := 14, pad := 12) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = bg
	s.border_color = edge
	s.set_border_width_all(2)
	s.set_corner_radius_all(radius)
	s.content_margin_left = pad
	s.content_margin_right = pad
	s.content_margin_top = pad * 0.6
	s.content_margin_bottom = pad * 0.6
	return s


func _make_theme() -> Theme:
	var th := Theme.new()
	th.default_font_size = 22
	th.set_stylebox("normal", "Button", _style(UI_BG, UI_EDGE))
	th.set_stylebox("hover", "Button", _style(Color(0.09, 0.13, 0.22, 0.92), Color(0.5, 0.86, 1.0, 0.5)))
	th.set_stylebox("pressed", "Button", _style(Color(0.13, 0.2, 0.33, 0.95), Color(0.5, 0.86, 1.0, 0.9)))
	th.set_stylebox("disabled", "Button", _style(Color(0.04, 0.05, 0.09, 0.7), Color(0.4, 0.45, 0.55, 0.15)))
	th.set_stylebox("focus", "Button", StyleBoxEmpty.new())
	th.set_color("font_color", "Button", INK)
	th.set_color("font_disabled_color", "Button", Color(0.55, 0.6, 0.7, 0.6))
	th.set_color("font_hover_color", "Button", Color.WHITE)
	th.set_color("font_pressed_color", "Button", Color.WHITE)
	th.set_stylebox("panel", "PanelContainer", _style(UI_BG, UI_EDGE, 16, 16))
	th.set_color("font_color", "Label", INK)
	th.set_color("default_color", "RichTextLabel", INK)
	th.set_font_size("normal_font_size", "RichTextLabel", 21)
	th.set_font_size("bold_font_size", "RichTextLabel", 23)
	return th


func _build_ui() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	ui_root = Control.new()
	ui_root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	ui_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui_root.theme = _make_theme()
	layer.add_child(ui_root)

	# top bar
	var top := HBoxContainer.new()
	top.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	top.offset_left = 18
	top.offset_right = -18
	top.offset_top = 14
	top.add_theme_constant_override("separation", 10)
	top.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui_root.add_child(top)
	for k in ["planet", "cycle", "pop", "ind", "ins", "exo", "score"]:
		var p := PanelContainer.new()
		p.mouse_filter = Control.MOUSE_FILTER_IGNORE
		var l := Label.new()
		l.add_theme_font_size_override("font_size", 21)
		p.add_child(l)
		top.add_child(p)
		chips[k] = l
	var sp := Control.new()
	sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	sp.mouse_filter = Control.MOUSE_FILTER_IGNORE
	top.add_child(sp)
	var menu := Button.new()
	menu.text = "Menu"
	menu.custom_minimum_size = Vector2(110, 56)
	menu.pressed.connect(_show_menu)
	top.add_child(menu)

	prompt_lbl = Label.new()
	prompt_lbl.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	prompt_lbl.offset_top = 84
	prompt_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	prompt_lbl.add_theme_color_override("font_color", Color("cfd8ea"))
	prompt_lbl.add_theme_constant_override("outline_size", 8)
	prompt_lbl.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.8))
	ui_root.add_child(prompt_lbl)

	# bottom tray
	var bottom := HBoxContainer.new()
	bottom.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	bottom.offset_left = 18
	bottom.offset_right = -18
	bottom.offset_top = -188
	bottom.offset_bottom = -16
	bottom.add_theme_constant_override("separation", 10)
	bottom.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui_root.add_child(bottom)
	tray = HBoxContainer.new()
	tray.add_theme_constant_override("separation", 8)
	tray.mouse_filter = Control.MOUSE_FILTER_IGNORE
	bottom.add_child(tray)
	for k in ["HUB"] + R.BUILD_ORDER + ["TFM"]:
		var b := Button.new()
		b.custom_minimum_size = Vector2(124, 172)
		var icon_path := "res://assets/buildings/icons/%s.png" % k
		if ResourceLoader.exists(icon_path):
			b.icon = load(icon_path)
			b.vertical_icon_alignment = VERTICAL_ALIGNMENT_TOP
			b.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
			b.add_theme_constant_override("icon_max_width", 76)
		b.add_theme_font_size_override("font_size", 18)
		b.button_down.connect(_tray_down.bind(k))
		b.clip_text = false
		tray.add_child(b)
		tray_btns[k] = b
	var sp2 := Control.new()
	sp2.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	sp2.mouse_filter = Control.MOUSE_FILTER_IGNORE
	bottom.add_child(sp2)
	undo_btn = Button.new()
	undo_btn.text = "Undo"
	undo_btn.custom_minimum_size = Vector2(110, 110)
	undo_btn.pressed.connect(func(): game.undo(); _clear_preview(); refresh())
	bottom.add_child(undo_btn)
	end_btn = Button.new()
	end_btn.custom_minimum_size = Vector2(180, 110)
	end_btn.add_theme_font_size_override("font_size", 24)
	end_btn.add_theme_stylebox_override("normal", _style(Color(0.05, 0.12, 0.18, 0.92), Color("7fdcff"), 18))
	end_btn.pressed.connect(_end_cycle)
	bottom.add_child(end_btn)

	# info panel (right)
	info_panel = PanelContainer.new()
	info_panel.anchor_left = 1.0
	info_panel.anchor_right = 1.0
	info_panel.offset_left = -400
	info_panel.offset_right = -18
	info_panel.offset_top = 150
	info_panel.custom_minimum_size = Vector2(382, 0)
	info_panel.visible = false
	ui_root.add_child(info_panel)
	info_txt = RichTextLabel.new()
	info_txt.bbcode_enabled = true
	info_txt.fit_content = true
	info_txt.scroll_active = false
	info_txt.custom_minimum_size = Vector2(350, 0)
	info_txt.mouse_filter = Control.MOUSE_FILTER_IGNORE
	info_panel.add_child(info_txt)

	toast_lbl = Label.new()
	toast_lbl.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	toast_lbl.offset_top = -250
	toast_lbl.offset_bottom = -210
	toast_lbl.offset_left = -600
	toast_lbl.offset_right = 600
	toast_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	toast_lbl.add_theme_font_size_override("font_size", 22)
	toast_lbl.add_theme_constant_override("outline_size", 10)
	toast_lbl.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.9))
	toast_lbl.modulate.a = 0.0
	ui_root.add_child(toast_lbl)

	# modal
	modal = Control.new()
	modal.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	modal.visible = false
	ui_root.add_child(modal)
	var dim := ColorRect.new()
	dim.color = Color(0.01, 0.02, 0.05, 0.7)
	dim.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	modal.add_child(dim)
	var center := CenterContainer.new()
	center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	modal.add_child(center)
	var box := PanelContainer.new()
	box.custom_minimum_size = Vector2(720, 0)
	box.add_theme_stylebox_override("panel", _style(Color(0.045, 0.065, 0.12, 0.98), UI_EDGE, 20, 28))
	center.add_child(box)
	modal_box = VBoxContainer.new()
	modal_box.add_theme_constant_override("separation", 14)
	box.add_child(modal_box)


func _update_ui() -> void:
	chips["planet"].text = "%s · %s" % [planet_name, PlanetGen.PROFILES[profile]["label"]]
	chips["cycle"].text = "Cycle %d / %d" % [maxi(game.cycle, 0), R.CYCLES]
	var proj := game.production(game.bld, game.pop)
	chips["pop"].text = "Population %d / %d" % [game.pop, game.cap()]
	chips["ind"].text = "Industry %d  (+%d)" % [game.industry, int(proj.y)]
	var nm := game.next_milestone()
	chips["ins"].text = "Insight %d%s" % [game.insight, ("  → %d" % nm) if nm > 0 else "  (all milestones)"]
	chips["exo"].text = "Exotics %d" % game.exotics
	chips["score"].text = "Score %d" % game.score()
	chips["ind"].add_theme_color_override("font_color", RES_COL["I"])
	chips["ins"].add_theme_color_override("font_color", RES_COL["S"])
	chips["pop"].add_theme_color_override("font_color", RES_COL["G"])
	chips["exo"].add_theme_color_override("font_color", RES_COL["X"])

	for k in tray_btns:
		var b: Button = tray_btns[k]
		var show: bool = (k == "HUB") == (game.cycle == 0)
		b.visible = show
		if not show:
			continue
		var on: bool = selected == k
		if k == "TFM":
			b.text = "Terraform\ncost %d\n%s" % [R.TERRAFORM_COST, "Barren → Plain" if game.can_terraform_now() else "at %d Insight" % R.TERRAFORM_AT]
			b.disabled = not game.can_terraform_now() or game.over
		else:
			var d: Dictionary = R.BUILDINGS[k]
			var unlocked := game.unlocked(k)
			b.text = "%s\n%s\n%s" % [d["name"], "free" if int(d["cost"]) == 0 else "cost %d" % int(d["cost"]), d["short"] if unlocked else "at %d Insight" % int(d["unlock"])]
			b.disabled = game.over or not unlocked or (k == "SPR" and game.count_of("SPR") > 0)
		var col: Color = BLD_COL.get(k, Color("9aa3b5"))
		var sb := _style(Color(0.12, 0.2, 0.32, 0.96) if on else UI_BG, col if on else col.darkened(0.35), 14, 8)
		sb.border_width_bottom = 6
		b.add_theme_stylebox_override("normal", sb)

	undo_btn.disabled = not game.can_undo()
	undo_btn.visible = game.cycle > 0
	end_btn.visible = game.cycle > 0
	end_btn.text = "Finish" if game.cycle >= R.CYCLES else "End cycle"
	end_btn.disabled = game.over

	if game.cycle == 0:
		prompt_lbl.text = "Drag the Colony Hub onto any glowing tile. Its tile colour boosts it."
	elif game.over:
		prompt_lbl.text = "Game over. Score %d." % game.score()
	elif selected == "TFM":
		prompt_lbl.text = "Terraform: tap a glowing Barren tile."
	elif selected != "":
		prompt_lbl.text = "%s selected: tap a glowing tile. Long-press to preview. Tap the button again to cancel." % R.BUILDINGS[selected]["name"]
	else:
		var idle := game.bld.size() - game.staffed.size()
		prompt_lbl.text = "Drag buildings onto the globe, or tap one then tap a tile.%s" % ("  %d building(s) idle for lack of staff." % idle if idle > 0 else "")


func _info(bb: String) -> void:
	info_txt.text = bb
	info_panel.visible = true
	info_panel.reset_size()


func _hide_info() -> void:
	info_panel.visible = false


func _toast(msg: String) -> void:
	toast_lbl.text = msg
	toast_left = 3.0
	toast_lbl.modulate.a = 1.0


# ---------------------------------------------------------------- modals
func _clear_modal() -> void:
	for ch in modal_box.get_children():
		ch.queue_free()


func _close_modal() -> void:
	if modal:
		modal.visible = false


func _modal_title(t: String) -> void:
	var l := Label.new()
	l.text = t
	l.add_theme_font_size_override("font_size", 36)
	modal_box.add_child(l)


func _modal_text(bb: String) -> void:
	var r := RichTextLabel.new()
	r.bbcode_enabled = true
	r.fit_content = true
	r.scroll_active = false
	r.custom_minimum_size = Vector2(660, 0)
	r.text = bb
	modal_box.add_child(r)


func _modal_buttons(items: Array) -> void:
	var row := HFlowContainer.new()
	row.add_theme_constant_override("h_separation", 10)
	row.add_theme_constant_override("v_separation", 10)
	for it in items:
		var b := Button.new()
		b.text = it[0]
		b.custom_minimum_size = Vector2(0, 64)
		b.pressed.connect(it[1])
		row.add_child(b)
	modal_box.add_child(row)


func _show_help() -> void:
	_clear_modal()
	_modal_title("Grow a world, tile by tile")
	_modal_text("""Prototype of the planet puzzle, using the [b]v0.2 paper rules[/b].

[b]Goal:[/b] the best score after 12 cycles. Population ×1, research milestones (8 · 15 · 25 · 35 · 50 Insight) ×3, Exotics ×3, Lumen Spire +12.

[b]Each cycle[/b] your working buildings produce Growth, Industry and Insight, and Population grows (+1, more with Growth ≥ 3 and ≥ 6). Then you build with Industry. New buildings must touch your colony. Buildings that need staff sit idle if Population is short.

[b]Tile colour boosts:[/b] green +Growth, red +Industry, blue +Insight. Gold pentagons are Nodes.

[b]Touch:[/b] drag to spin · pinch to zoom · drag a building from the tray onto the globe and read the preview before letting go · or tap a building, then tap tiles · long-press a tile for details.""")
	_modal_buttons([["Start", func(): _close_modal(); _mark_help_seen()]])
	modal.visible = true


func _show_menu() -> void:
	_clear_modal()
	_modal_title("Menu")
	_modal_text("Planet: [b]%s[/b] · %s · %d tiles · seed %d" % [planet_name, PlanetGen.PROFILES[profile]["label"], geo.count(), seed_val])
	_modal_buttons([
		["Restart this planet", func(): start_game(seed_val, profile, freq)],
		["New garden world", func(): start_game(randi() % 100000, "garden", 2)],
		["New scorched world", func(): start_game(randi() % 100000, "scorched", 2)],
		["New relic world (large)", func(): start_game(randi() % 100000, "relic", 3)],
		["Shipwright: design ships & battle", func(): get_tree().change_scene_to_file("res://scenes/shipwright.tscn")],
		["Gallery: aliens, ships, buildings", _show_gallery],
		["Atmosphere: %s" % ATMO_NAMES[atmo_level], func():
			atmo_level = (atmo_level + 1) % 3
			_save_view_settings()
			_show_menu()],
		["Clouds: %s" % ("On" if clouds_on else "Off"), func():
			clouds_on = not clouds_on
			_save_view_settings()
			_show_menu()],
		["How to play", _show_help],
		["Close", _close_modal],
	])
	modal.visible = true


func _apply_view_settings() -> void:
	var cf := ConfigFile.new()
	if cf.load("user://settings.cfg") == OK:
		atmo_level = int(cf.get_value("view", "atmosphere", 1))
		clouds_on = bool(cf.get_value("view", "clouds", true))
	_refresh_view()


func _refresh_view() -> void:
	if atmo:
		atmo.visible = atmo_level > 0
		amat.set_shader_parameter("atmo_strength", ATMO_STRENGTH[atmo_level])
	if clouds:
		clouds.visible = clouds_on


func _save_view_settings() -> void:
	var cf := ConfigFile.new()
	cf.load("user://settings.cfg")
	cf.set_value("view", "atmosphere", atmo_level)
	cf.set_value("view", "clouds", clouds_on)
	cf.save("user://settings.cfg")
	_refresh_view()


# ---------------------------------------------------------------- gallery
func _build_gallery() -> void:
	gallery = Control.new()
	gallery.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	gallery.visible = false
	ui_root.add_child(gallery)
	var bg := ColorRect.new()
	bg.color = Color(0.008, 0.012, 0.03, 0.98)
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	gallery.add_child(bg)
	gallery_img = TextureRect.new()
	gallery_img.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	gallery_img.offset_left = 40
	gallery_img.offset_right = -40
	gallery_img.offset_top = 30
	gallery_img.offset_bottom = -120
	gallery_img.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	gallery_img.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	gallery.add_child(gallery_img)
	var row := HBoxContainer.new()
	row.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	row.offset_left = 40
	row.offset_right = -40
	row.offset_top = -100
	row.offset_bottom = -24
	row.add_theme_constant_override("separation", 12)
	gallery.add_child(row)
	gallery_cap = Label.new()
	gallery_cap.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	gallery_cap.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	gallery_cap.add_theme_font_size_override("font_size", 24)
	row.add_child(gallery_cap)
	for it in [["‹ Previous", -1], ["Next ›", 1]]:
		var b := Button.new()
		b.text = it[0]
		b.custom_minimum_size = Vector2(170, 70)
		b.pressed.connect(_gallery_step.bind(it[1]))
		row.add_child(b)
	var close := Button.new()
	close.text = "Close"
	close.custom_minimum_size = Vector2(140, 70)
	close.pressed.connect(func(): gallery.visible = false)
	row.add_child(close)


func _show_gallery() -> void:
	_close_modal()
	if gallery == null:
		_build_gallery()
	gallery.visible = true
	_gallery_step(0)


func _gallery_step(d: int) -> void:
	gallery_i = posmod(gallery_i + d, GALLERY.size())
	var it: Array = GALLERY[gallery_i]
	gallery_img.texture = load(it[0]) if ResourceLoader.exists(it[0]) else null
	gallery_cap.text = "%s   (%d / %d)" % [it[1], gallery_i + 1, GALLERY.size()]


func _show_end() -> void:
	_clear_modal()
	var s := game.score()
	var medal := "No medal yet"
	for m in ["Gold", "Silver", "Bronze"]:
		if s >= int(R.TARGETS[m]):
			medal = m
			break
	_modal_title("%s · %d points" % [medal, s])
	var b := game.score_breakdown()
	var txt := ""
	for k in b:
		txt += "%s: [b]%d[/b]\n" % [k, int(b[k])]
	txt += "\nTargets (from the simulator): Bronze %d · Silver %d · Gold %d\n" % [R.TARGETS["Bronze"], R.TARGETS["Silver"], R.TARGETS["Gold"]]
	txt += "Buildings: %d on %d tiles · Population %d / %d · Insight %d" % [game.bld.size(), geo.count(), game.pop, game.cap(), game.insight]
	_modal_text(txt)
	_modal_buttons([
		["Play this planet again", func(): start_game(seed_val, profile, freq)],
		["New planet", _show_menu],
		["Look at my planet", _close_modal],
	])
	modal.visible = true


func _seen_help() -> bool:
	var cf := ConfigFile.new()
	return cf.load("user://settings.cfg") == OK and cf.get_value("ui", "help_seen", false)


func _mark_help_seen() -> void:
	var cf := ConfigFile.new()
	cf.load("user://settings.cfg")
	cf.set_value("ui", "help_seen", true)
	cf.save("user://settings.cfg")


# ---------------------------------------------------------------- screenshot demo
func _demo_setup() -> void:
	var start := -1
	for t in geo.count():
		if game.tiles[t] == "R":
			start = t
			break
	game.place("HUB", start)
	game.industry = 40
	var placed := 0
	for k in ["FND", "HAB", "LAB", "FND", "FLT", "HAB"]:
		for t in geo.count():
			if game.place_error(k, t) == "":
				game.place(k, t)
				placed += 1
				break
	game.end_cycle()
	globe.quaternion = Quaternion(geo.centers[start], Vector3(0.25, 0.25, 1.0).normalized())
	if plain_shot:
		selected = ""
		refresh()
		return
	selected = "FND"
	refresh()
	for t in geo.count():
		if game.place_error("FND", t) == "":
			hover_tile = -1
			_show_preview("FND", t)
			break
