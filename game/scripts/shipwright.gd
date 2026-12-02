extends Control
## Shipwright prototype (risk question 2): drag shaped parts into a hull grid, see the ship
## assembled in 3D with live stats, save/share designs, build a fleet and test it in battle.

const SR := preload("res://sim/ship_rules.gd")
const UI_BG := Color(0.05, 0.075, 0.13, 0.9)
const UI_EDGE := Color(0.6, 0.72, 0.95, 0.28)
const INK := Color("e6ecf7")
const DIM := Color("97a2b8")
const GOOD := Color("6dff9e")
const BAD := Color("ff6b6b")
const SAVE_PATH := "user://designs.json"

var design: ShipDesign
var saved: Array = []          # Array of Dictionaries (ShipDesign.to_dict)
var fleet := {}                # saved index -> count
var selected := -1             # index into design.parts

# drag state
var drag_part := ""
var drag_rot := 0
var drag_flip := false
var drag_pos := Vector2.ZERO
var drag_from := {}            # original entry when moving a placed part
var drag_active := false
var press_cell := Vector2i(-99, -99)
var press_pos := Vector2.ZERO
var press_down := false

# nodes
var grid: HullGrid
var hull_btns := {}
var name_edit: LineEdit
var stats_txt: RichTextLabel
var sel_bar: HBoxContainer
var hint_lbl: Label
var toast_lbl: Label
var toast_left := 0.0
var modal: Control
var modal_box: VBoxContainer
var preview_vp: SubViewport
var ship_root: Node3D
var preview_spin := 0.0
var preview_drag := false
var mats := {}
var shot_path := ""
var shot_frames := -1


# ================================================================ grid control
class HullGrid extends Control:
	var sw  # owner Shipwright
	var cell_px := 90.0
	var origin := Vector2.ZERO

	func _cell_at(p: Vector2) -> Vector2i:
		var q := (p - origin) / cell_px
		return Vector2i(floori(q.x), floori(q.y))

	func layout() -> void:
		var h: Dictionary = sw.SR.HULLS[sw.design.hull]
		var w := 0
		var hh := 0
		for c in h["cells"]:
			w = maxi(w, c.x + 1)
			hh = maxi(hh, c.y + 1)
		cell_px = minf((size.x - 20.0) / w, (size.y - 20.0) / hh)
		cell_px = minf(cell_px, 120.0)
		origin = (size - Vector2(w, hh) * cell_px) * 0.5

	func _draw() -> void:
		layout()
		var d: ShipDesign = sw.design
		var hull_cells: Array = sw.SR.HULLS[d.hull]["cells"]
		var font := get_theme_default_font()
		# bow marker
		draw_string(font, origin + Vector2(0, -8), "▲ bow", HORIZONTAL_ALIGNMENT_LEFT, -1, 18, sw.DIM)
		for c in hull_cells:
			var r := Rect2(origin + Vector2(c) * cell_px, Vector2.ONE * cell_px)
			draw_rect(r.grow(-2), Color(0.09, 0.12, 0.2, 0.95))
			draw_rect(r.grow(-2), Color(0.45, 0.55, 0.75, 0.35), false, 2.0)
		for i in d.parts.size():
			var e: Dictionary = d.parts[i]
			_draw_part(e["part"], d.cells_of(e), i == sw.selected, 1.0, font)
		if sw.drag_active and sw.drag_part != "":
			var at: Vector2i = sw.drag_anchor()
			var cells := []
			for c in sw.SR.shape(sw.drag_part, sw.drag_rot, sw.drag_flip):
				cells.append(at + c)
			var ok: bool = d.place_error(sw.drag_part, at, sw.drag_rot, sw.drag_flip) == ""
			for c in cells:
				var r := Rect2(origin + Vector2(c) * cell_px, Vector2.ONE * cell_px).grow(-5)
				draw_rect(r, (Color(0.4, 1.0, 0.6, 0.35) if ok else Color(1.0, 0.35, 0.35, 0.35)))
				draw_rect(r, (sw.GOOD if ok else sw.BAD), false, 3.0)

	func _draw_part(part: String, cells: Array, sel: bool, alpha: float, font: Font) -> void:
		var fam: String = sw.SR.PARTS[part]["fam"]
		var col: Color = sw.SR.FAMILY_COLOR[fam]
		var set := {}
		for c in cells:
			set[c] = true
		for c in cells:
			var r := Rect2(origin + Vector2(c) * cell_px, Vector2.ONE * cell_px).grow(-4)
			draw_rect(r, Color(col.r * 0.45, col.g * 0.45, col.b * 0.45, 0.95 * alpha))
			# merge with neighbouring cells of the same part
			var e := r.grow(4)
			if set.has(c + Vector2i(1, 0)):
				draw_rect(Rect2(r.end.x, r.position.y, 8, r.size.y), Color(col.r * 0.45, col.g * 0.45, col.b * 0.45, 0.95))
			if set.has(c + Vector2i(0, 1)):
				draw_rect(Rect2(r.position.x, r.end.y, r.size.x, 8), Color(col.r * 0.45, col.g * 0.45, col.b * 0.45, 0.95))
			var edge := col.lightened(0.3) if sel else col
			if not set.has(c + Vector2i(0, -1)):
				draw_line(e.position + Vector2(4, 4), Vector2(e.end.x - 4, e.position.y + 4), edge, 3.0)
			if not set.has(c + Vector2i(0, 1)):
				draw_line(Vector2(e.position.x + 4, e.end.y - 4), e.end - Vector2(4, 4), edge, 3.0)
			if not set.has(c + Vector2i(-1, 0)):
				draw_line(e.position + Vector2(4, 4), Vector2(e.position.x + 4, e.end.y - 4), edge, 3.0)
			if not set.has(c + Vector2i(1, 0)):
				draw_line(Vector2(e.end.x - 4, e.position.y + 4), e.end - Vector2(4, 4), edge, 3.0)
		var first: Vector2i = cells[0]
		var label: String = part.replace(" ", "\n") if cell_px < 110 else part
		draw_multiline_string(font, origin + Vector2(first) * cell_px + Vector2(10, 26), label,
			HORIZONTAL_ALIGNMENT_LEFT, cell_px * 1.8, 17, -1, sw.INK)
		if sel:
			for c in cells:
				draw_rect(Rect2(origin + Vector2(c) * cell_px, Vector2.ONE * cell_px).grow(-2), Color.WHITE, false, 2.0)


# ================================================================ setup
func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	theme = _make_theme()
	_load_saved()
	design = ShipDesign.new("Frigate", "My Frigate")
	_build_ui()
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--shot="):
			shot_path = a.substr(7)
	if shot_path != "":
		_demo()
		shot_frames = 45
	_refresh()
	if "--smoke" in OS.get_cmdline_user_args():
		_smoke.call_deferred()


func _smoke() -> void:
	# Click through every screen once; any script error fails the run.
	_demo()
	drag_part = ""
	drag_active = false
	_refresh()
	_show_help()
	_show_designs()
	saved.append(design.to_dict())
	_write_saved()
	_show_designs()
	fleet[saved.size() - 1] = 1
	_show_fleet()
	var mine := _fleet_list()
	for k in Battle.rivals():
		_watch(mine, k)
		_test(mine, k)
	_set_hull("Skiff")
	_set_hull("Cruiser")
	selected = -1
	_tap_part(0) if design.parts.size() > 0 else null
	_rotate_sel()
	_flip_sel()
	_remove_sel()
	_clear_all()
	var code := ShipDesign.from_code(design.to_code())
	print("SMOKE OK ", code != null, " fleet ", mine.size(), " saved ", saved.size())
	get_tree().quit()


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
	th.default_font_size = 21
	th.set_stylebox("normal", "Button", _style(UI_BG, UI_EDGE))
	th.set_stylebox("hover", "Button", _style(Color(0.09, 0.13, 0.22, 0.95), Color(0.5, 0.86, 1.0, 0.5)))
	th.set_stylebox("pressed", "Button", _style(Color(0.13, 0.2, 0.33, 0.95), Color(0.5, 0.86, 1.0, 0.9)))
	th.set_stylebox("disabled", "Button", _style(Color(0.04, 0.05, 0.09, 0.7), Color(0.4, 0.45, 0.55, 0.15)))
	th.set_stylebox("focus", "Button", StyleBoxEmpty.new())
	th.set_color("font_color", "Button", INK)
	th.set_color("font_hover_color", "Button", Color.WHITE)
	th.set_color("font_pressed_color", "Button", Color.WHITE)
	th.set_stylebox("panel", "PanelContainer", _style(UI_BG, UI_EDGE, 16, 14))
	th.set_stylebox("normal", "LineEdit", _style(Color(0.03, 0.05, 0.1, 0.95), UI_EDGE, 10, 10))
	th.set_color("font_color", "Label", INK)
	th.set_color("default_color", "RichTextLabel", INK)
	th.set_font_size("normal_font_size", "RichTextLabel", 20)
	th.set_font_size("bold_font_size", "RichTextLabel", 22)
	return th


func _build_ui() -> void:
	var bg := ColorRect.new()
	bg.color = Color("03050b")
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(bg)

	# top bar
	var top := HBoxContainer.new()
	top.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	top.offset_left = 18
	top.offset_right = -18
	top.offset_top = 14
	top.offset_bottom = 78
	top.add_theme_constant_override("separation", 10)
	add_child(top)
	var back := Button.new()
	back.text = "◂ Planet"
	back.pressed.connect(func(): get_tree().change_scene_to_file("res://scenes/main.tscn"))
	top.add_child(back)
	for h in SR.HULL_ORDER:
		var b := Button.new()
		b.text = h
		b.custom_minimum_size = Vector2(120, 0)
		b.pressed.connect(_set_hull.bind(h))
		top.add_child(b)
		hull_btns[h] = b
	name_edit = LineEdit.new()
	name_edit.custom_minimum_size = Vector2(260, 0)
	name_edit.text_changed.connect(func(t): design.name = t)
	top.add_child(name_edit)
	var sp := Control.new()
	sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	top.add_child(sp)
	for it in [["Designs", _show_designs], ["Fleet & Battle", _show_fleet], ["Help", _show_help]]:
		var b := Button.new()
		b.text = it[0]
		b.pressed.connect(it[1])
		top.add_child(b)

	# parts palette (left)
	var pal_panel := PanelContainer.new()
	pal_panel.position = Vector2(18, 92)
	pal_panel.size = Vector2(420, 890)
	pal_panel.anchor_bottom = 1.0
	pal_panel.offset_bottom = -18
	add_child(pal_panel)
	var scroll := ScrollContainer.new()
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	pal_panel.add_child(scroll)
	var pal := GridContainer.new()
	pal.columns = 2
	pal.add_theme_constant_override("h_separation", 8)
	pal.add_theme_constant_override("v_separation", 8)
	scroll.add_child(pal)
	for p in SR.PART_ORDER:
		var b := Button.new()
		var d: Dictionary = SR.PARTS[p]
		b.text = "%s\n$%d · P%+d · H%+d" % [p, int(d["cost"]), int(d["power"]), int(d["heat"])]
		b.icon = _shape_icon(p)
		b.vertical_icon_alignment = VERTICAL_ALIGNMENT_TOP
		b.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
		b.add_theme_font_size_override("font_size", 16)
		b.custom_minimum_size = Vector2(186, 150)
		b.tooltip_text = d["text"]
		b.button_down.connect(_palette_down.bind(p))
		pal.add_child(b)

	# hull grid (centre)
	hint_lbl = Label.new()
	hint_lbl.position = Vector2(456, 90)
	hint_lbl.size = Vector2(560, 60)
	hint_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	hint_lbl.add_theme_color_override("font_color", DIM)
	hint_lbl.add_theme_font_size_override("font_size", 18)
	add_child(hint_lbl)
	grid = HullGrid.new()
	grid.sw = self
	grid.position = Vector2(456, 150)
	grid.size = Vector2(560, 720)
	grid.mouse_filter = Control.MOUSE_FILTER_STOP
	grid.gui_input.connect(_grid_input)
	add_child(grid)
	sel_bar = HBoxContainer.new()
	sel_bar.position = Vector2(456, 890)
	sel_bar.size = Vector2(560, 80)
	sel_bar.add_theme_constant_override("separation", 10)
	add_child(sel_bar)
	for it in [["Rotate", _rotate_sel], ["Flip", _flip_sel], ["Remove", _remove_sel], ["Clear all", _clear_all]]:
		var b := Button.new()
		b.text = it[0]
		b.custom_minimum_size = Vector2(128, 70)
		b.pressed.connect(it[1])
		sel_bar.add_child(b)

	# 3D preview (right top)
	var pv := SubViewportContainer.new()
	pv.anchor_left = 1.0
	pv.anchor_right = 1.0
	pv.offset_left = -560
	pv.offset_right = -18
	pv.offset_top = 92
	pv.offset_bottom = 482
	pv.stretch = true
	pv.gui_input.connect(_preview_input)
	add_child(pv)
	preview_vp = SubViewport.new()
	preview_vp.own_world_3d = true
	preview_vp.msaa_3d = Viewport.MSAA_2X
	pv.add_child(preview_vp)
	_build_preview_world()

	# stats (right bottom)
	var sp_panel := PanelContainer.new()
	sp_panel.anchor_left = 1.0
	sp_panel.anchor_right = 1.0
	sp_panel.anchor_bottom = 1.0
	sp_panel.offset_left = -560
	sp_panel.offset_right = -18
	sp_panel.offset_top = 496
	sp_panel.offset_bottom = -18
	add_child(sp_panel)
	stats_txt = RichTextLabel.new()
	stats_txt.bbcode_enabled = true
	stats_txt.scroll_active = true
	stats_txt.mouse_filter = Control.MOUSE_FILTER_PASS
	sp_panel.add_child(stats_txt)

	toast_lbl = Label.new()
	toast_lbl.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	toast_lbl.offset_top = -170
	toast_lbl.offset_bottom = -130
	toast_lbl.offset_left = -500
	toast_lbl.offset_right = 500
	toast_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	toast_lbl.add_theme_font_size_override("font_size", 22)
	toast_lbl.add_theme_constant_override("outline_size", 10)
	toast_lbl.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.9))
	toast_lbl.modulate.a = 0.0
	toast_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(toast_lbl)

	modal = Control.new()
	modal.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	modal.visible = false
	add_child(modal)
	var dim := ColorRect.new()
	dim.color = Color(0.01, 0.02, 0.05, 0.75)
	dim.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	modal.add_child(dim)
	var center := CenterContainer.new()
	center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	modal.add_child(center)
	var box := PanelContainer.new()
	box.custom_minimum_size = Vector2(820, 0)
	box.add_theme_stylebox_override("panel", _style(Color(0.045, 0.065, 0.12, 0.98), UI_EDGE, 20, 26))
	center.add_child(box)
	modal_box = VBoxContainer.new()
	modal_box.add_theme_constant_override("separation", 12)
	box.add_child(modal_box)


func _shape_icon(part: String) -> ImageTexture:
	var cells: Array = SR.PARTS[part]["cells"]
	var col: Color = SR.FAMILY_COLOR[SR.PARTS[part]["fam"]]
	var s := 18
	var img := Image.create(4 * s + 4, 3 * s + 4, false, Image.FORMAT_RGBA8)
	img.fill(Color(0, 0, 0, 0))
	for c in cells:
		img.fill_rect(Rect2i(c.x * s + 3, c.y * s + 3, s - 2, s - 2), col)
	return ImageTexture.create_from_image(img)


# ================================================================ 3D preview
func _build_preview_world() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.008, 0.012, 0.028)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.4, 0.48, 0.7)
	env.ambient_light_energy = 0.5
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.glow_enabled = true
	env.glow_intensity = 0.6
	env.glow_hdr_threshold = 1.1
	var we := WorldEnvironment.new()
	we.environment = env
	preview_vp.add_child(we)
	var key := DirectionalLight3D.new()
	preview_vp.add_child(key)
	key.look_at_from_position(Vector3(-3, 4, 3), Vector3.ZERO)
	key.light_energy = 1.4
	var rim := DirectionalLight3D.new()
	preview_vp.add_child(rim)
	rim.look_at_from_position(Vector3(3, 1.5, -4), Vector3.ZERO)
	rim.light_color = Color("5b8cff")
	rim.light_energy = 1.1
	var cam := Camera3D.new()
	cam.fov = 35
	preview_vp.add_child(cam)
	cam.look_at_from_position(Vector3(2.0, 1.55, 2.3), Vector3(0, -0.05, 0))
	var fill := DirectionalLight3D.new()
	preview_vp.add_child(fill)
	fill.look_at_from_position(Vector3(2, -1, 3), Vector3.ZERO)
	fill.light_energy = 0.45
	ship_root = Node3D.new()
	preview_vp.add_child(ship_root)
	ship_root.rotation.y = PI * 0.8
	mats = {
		"hull": _mat(Color("4a5b7d"), 0.6, 0.35),
		"dark": _mat(Color("141a26"), 0.85, 0.45),
		"light": _mat(Color("8a96ad"), 0.7, 0.3),
		"accent": _emit(Color("6dff9e"), 2.5),
		"beam": _emit(Color("7fdcff"), 5.0),
		"core": _emit(Color("ffe7a8"), 4.0),
		"heat": _emit(Color("ff7a3d"), 3.0),
		"engine": _emit(Color("9fe9ff"), 5.0),
		"exotic": _emit(Color("b388ff"), 4.0),
		"gold": _emit(Color("f2c94c"), 3.0),
		"shield": _glass(Color(0.5, 0.85, 1.0, 0.35)),
	}


func _mat(c: Color, metal: float, rough: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.metallic = metal
	m.roughness = rough
	return m


func _emit(c: Color, e: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.emission_enabled = true
	m.emission = c
	m.emission_energy_multiplier = e
	return m


func _glass(c: Color) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.emission_enabled = true
	m.emission = Color(c.r, c.g, c.b)
	m.emission_energy_multiplier = 0.6
	return m


const CELL := 0.3


func _cell_pos(c: Vector2, dims: Vector2i) -> Vector3:
	return Vector3((c.x - (dims.x - 1) * 0.5) * CELL, 0.0, (c.y - (dims.y - 1) * 0.5) * CELL)


func _rebuild_preview() -> void:
	for ch in ship_root.get_children():
		ch.queue_free()
	var h: Dictionary = SR.HULLS[design.hull]
	var dims := Vector2i.ZERO
	var row_w := {}
	for c in h["cells"]:
		dims = Vector2i(maxi(dims.x, c.x + 1), maxi(dims.y, c.y + 1))
		row_w[c.y] = int(row_w.get(c.y, 0)) + 1
	# lofted hull: rows run bow (row 0, -Z) to stern
	var half_len := dims.y * CELL * 0.5 + 0.25
	var rings := 28
	var seg := 24
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var pts: Array = []
	for i in rings + 1:
		var t := float(i) / rings
		var z := -half_len + 2.0 * half_len * t
		var row := clampf((z / CELL) + (dims.y - 1) * 0.5, 0.0, dims.y - 1.0)
		var r0 := int(floor(row))
		var r1 := mini(r0 + 1, dims.y - 1)
		var wv := lerpf(float(row_w.get(r0, 1)), float(row_w.get(r1, 1)), row - r0) * CELL * 0.5 + 0.05
		var taper := sin(PI * clampf(t * 1.05, 0.0, 1.0)) ** 0.5
		if t < 0.25:
			taper *= 0.35 + 0.65 * (t / 0.25)
		var w := maxf(0.03, wv * taper)
		var hh := 0.38 * w + 0.04
		var ring := []
		for j in seg:
			var a := TAU * j / seg
			var cx := cos(a)
			var sy := sin(a)
			var x := w * signf(cx) * pow(absf(cx), 2.0 / 4.0)
			var y := hh * signf(sy) * pow(absf(sy), 2.0 / 2.4) * (1.0 if sy > 0 else 0.6)
			ring.append(Vector3(x, y, z))
		pts.append(ring)
	for i in rings:
		for j in seg:
			var a: Vector3 = pts[i][j]
			var b: Vector3 = pts[i][(j + 1) % seg]
			var c: Vector3 = pts[i + 1][(j + 1) % seg]
			var d: Vector3 = pts[i + 1][j]
			for v in [a, c, b, a, d, c]:
				st.add_vertex(v)
	st.generate_normals()
	var hull_mi := MeshInstance3D.new()
	hull_mi.mesh = st.commit()
	hull_mi.material_override = mats["hull"]
	ship_root.add_child(hull_mi)
	var top_y := func(z: float) -> float:
		var t := (z + half_len) / (2.0 * half_len)
		var row := clampf((z / CELL) + (dims.y - 1) * 0.5, 0.0, dims.y - 1.0)
		var wv := float(row_w.get(int(round(row)), 1)) * CELL * 0.5 + 0.05
		var taper := sin(PI * clampf(t * 1.05, 0.0, 1.0)) ** 0.5
		return (0.38 * wv * taper + 0.04) * 0.9
	# parts
	for e in design.parts:
		var cells: Array = design.cells_of(e)
		var cen := Vector2.ZERO
		var mn := Vector2(99, 99)
		var mx := Vector2(-99, -99)
		for c in cells:
			cen += Vector2(c)
			mn = Vector2(minf(mn.x, c.x), minf(mn.y, c.y))
			mx = Vector2(maxf(mx.x, c.x), maxf(mx.y, c.y))
		cen /= cells.size()
		var p := _cell_pos(cen, dims)
		p.y = top_y.call(p.z)
		var ext := (mx - mn + Vector2.ONE) * CELL
		_add_part_mesh(e["part"], p, ext)
	# engines at the stern
	for x in [-0.12, 0.12]:
		var noz := _cyl(0.08, 0.06, 0.18, mats["dark"])
		noz.rotation = Vector3(PI / 2, 0, 0)
		noz.position = Vector3(x, 0.0, half_len + 0.02)
		ship_root.add_child(noz)
		var glow := _cyl(0.06, 0.06, 0.01, mats["engine"])
		glow.rotation = Vector3(PI / 2, 0, 0)
		glow.position = Vector3(x, 0.0, half_len + 0.12)
		ship_root.add_child(glow)
	var sc := 2.4 / maxf(2.0 * half_len, 1.2)
	ship_root.scale = Vector3.ONE * sc


func _box(size: Vector3, m: Material) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.material_override = m
	return mi


func _cyl(r1: float, r2: float, h: float, m: Material, seg := 16) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = r1
	cm.bottom_radius = r2
	cm.height = h
	cm.radial_segments = seg
	mi.mesh = cm
	mi.material_override = m
	return mi


func _ball(r: float, m: Material) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var sm := SphereMesh.new()
	sm.radius = r
	sm.height = r * 2.0
	mi.mesh = sm
	mi.material_override = m
	return mi


func _torus(r: float, m: Material) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var tm := TorusMesh.new()
	tm.inner_radius = r * 0.7
	tm.outer_radius = r
	mi.mesh = tm
	mi.material_override = m
	return mi


func _add_part_mesh(part: String, p: Vector3, ext: Vector2) -> void:
	var n := Node3D.new()
	n.position = p
	ship_root.add_child(n)
	var long := maxf(ext.x, ext.y)
	match part:
		"Reactor", "Fusion Core":
			var r := 0.07 if part == "Reactor" else 0.12
			var ring := _torus(r * 1.35, mats["dark"])
			ring.position.y = r * 0.6
			n.add_child(ring)
			var core := _ball(r, mats["core"])
			core.position.y = r * 0.6
			n.add_child(core)
		"Radiator":
			var along_z := ext.y >= ext.x
			var fin := _box(Vector3(0.015, 0.22, long * 0.85) if along_z else Vector3(long * 0.85, 0.22, 0.015), mats["dark"])
			fin.position.y = 0.12
			n.add_child(fin)
			for k in 3:
				var bar := _box(Vector3(0.02, 0.18, 0.02), mats["heat"])
				var off := (k - 1) * long * 0.25
				bar.position = Vector3(0.0, 0.12, off) if along_z else Vector3(off, 0.12, 0.0)
				n.add_child(bar)
		"Thruster":
			var noz := _cyl(0.06, 0.045, 0.14, mats["dark"])
			noz.rotation = Vector3(PI / 2, 0, 0)
			noz.position = Vector3(0, 0.05, 0.08)
			n.add_child(noz)
			var g := _cyl(0.045, 0.045, 0.01, mats["engine"])
			g.rotation = Vector3(PI / 2, 0, 0)
			g.position = Vector3(0, 0.05, 0.16)
			n.add_child(g)
		"Railgun", "Beam Lance":
			var base := _cyl(0.07, 0.08, 0.06, mats["dark"])
			base.position.y = 0.03
			n.add_child(base)
			var length := 0.35 + long * 0.4
			var barrel := _cyl(0.022, 0.022, length, mats["light"] if part == "Railgun" else mats["hull"], 10)
			barrel.rotation = Vector3(PI / 2, 0, 0)
			barrel.position = Vector3(0, 0.08, -length * 0.5)
			n.add_child(barrel)
			if part == "Beam Lance":
				var tip := _ball(0.03, mats["beam"])
				tip.position = Vector3(0, 0.08, -length)
				n.add_child(tip)
			else:
				for k in 2:
					var rail := _box(Vector3(0.008, 0.008, length * 0.9), mats["heat"])
					rail.position = Vector3(-0.03 + 0.06 * k, 0.08, -length * 0.5)
					n.add_child(rail)
		"Void Ripper":
			var t := _torus(0.11, mats["exotic"])
			t.rotation = Vector3(PI / 2, 0, 0)
			t.position = Vector3(0, 0.13, -0.05)
			n.add_child(t)
			for k in 3:
				var prong := _cyl(0.0, 0.02, 0.22, mats["dark"], 6)
				prong.rotation = Vector3(-PI / 2, 0, 0)
				var a := TAU * k / 3.0
				prong.position = Vector3(cos(a) * 0.08, 0.13 + sin(a) * 0.08, -0.2)
				n.add_child(prong)
		"Plating", "Armor Block":
			var thick := 0.035 if part == "Plating" else 0.09
			var plate := _box(Vector3(ext.x * 0.9, thick, ext.y * 0.9), mats["dark"])
			plate.position.y = thick * 0.5
			n.add_child(plate)
		"Shield Emitter":
			var dome := MeshInstance3D.new()
			var sm := SphereMesh.new()
			sm.radius = 0.14
			sm.height = 0.14
			sm.is_hemisphere = true
			dome.mesh = sm
			dome.material_override = mats["shield"]
			n.add_child(dome)
			var post := _cyl(0.02, 0.03, 0.08, mats["light"])
			post.position.y = 0.04
			n.add_child(post)
		"Point Defense":
			var tur := _ball(0.05, mats["light"])
			tur.position.y = 0.05
			n.add_child(tur)
			var gun := _cyl(0.012, 0.012, 0.12, mats["dark"], 6)
			gun.rotation = Vector3(PI / 2.6, 0, 0)
			gun.position = Vector3(0, 0.09, -0.05)
			n.add_child(gun)
		"Mirror Lattice":
			var hexm := _cyl(0.12, 0.12, 0.05, mats["gold"], 6)
			hexm.position.y = 0.12
			hexm.rotation = Vector3(0.5, 0, 0)
			n.add_child(hexm)
		"Tether Lance":
			var spike := _cyl(0.0, 0.035, 0.45, mats["gold"], 6)
			spike.rotation = Vector3(-PI / 2, 0, 0)
			spike.position = Vector3(0, 0.08, -0.2)
			n.add_child(spike)
		"Quiet Hull":
			var vane := _box(Vector3(0.02, 0.16, long * 0.8), mats["dark"])
			vane.position.y = 0.08
			n.add_child(vane)
			var edge := _box(Vector3(0.024, 0.01, long * 0.8), mats["exotic"])
			edge.position.y = 0.165
			n.add_child(edge)
		"Swap Knot":
			var k1 := _torus(0.07, mats["gold"])
			k1.position.y = 0.1
			n.add_child(k1)
			var k2 := _torus(0.07, mats["gold"])
			k2.position.y = 0.1
			k2.rotation = Vector3(PI / 2, 0, 0)
			n.add_child(k2)


# ================================================================ refresh & stats
func _refresh() -> void:
	name_edit.text = design.name
	for h in hull_btns:
		var b: Button = hull_btns[h]
		b.add_theme_stylebox_override("normal", _style(Color(0.12, 0.2, 0.32, 0.96), Color("7fdcff"), 14, 12) if h == design.hull else _style(UI_BG, UI_EDGE))
	sel_bar.get_child(0).disabled = selected < 0
	sel_bar.get_child(1).disabled = selected < 0
	sel_bar.get_child(2).disabled = selected < 0
	hint_lbl.text = "Drag parts from the left onto the hull. While dragging, tap with a second finger to rotate. Tap a placed part to select it; tap again to rotate; drag it to move it, or off the hull to remove it."
	grid.queue_redraw()
	_rebuild_preview()
	_update_stats()


func _bar(v: int, mx: int, col: String) -> String:
	var n := clampi(v, 0, 20)
	return "[color=#%s]%s[/color][color=#2a3348]%s[/color]" % [col, "█".repeat(mini(n, mx)), "█".repeat(maxi(0, mx - n))]


func _update_stats() -> void:
	var s := design.stats()
	var t := "[b]%s[/b]  [color=#97a2b8]%s · %s[/color]\n" % [design.name, design.hull, SR.HULLS[design.hull]["note"]]
	t += "Cost [b]%d[/b]   HP [b]%d[/b]   Speed [b]%d[/b]   Hit on [b]%d+[/b]   Cells %d/%d\n" % [s["cost"], s["hp"], s["speed"], s["hit"], s["cells_used"], s["cells"]]
	var pcol := "6dff9e" if s["power_ok"] else "ff6b6b"
	t += "Power  [color=#%s]%d used / %d supplied[/color]\n" % [pcol, s["draw"], s["supply"]]
	var hcol := "6dff9e" if s["overheat"] == 0 else "ffb35c"
	t += "Heat   [color=#%s]%s[/color]\n" % [hcol, ("balanced (%d spare cooling)" % -int(s["heat"])) if s["overheat"] == 0 else ("overheats: -%d HP every round" % s["overheat"])]
	var w := {"Kinetic": 0, "Beam": 0, "Exotic": 0}
	for x in s["weapons"]:
		w[x["fam"]] += int(x["dice"])
	t += "Weapons  [color=#e0714a]Kinetic %d[/color] · [color=#4a8fe0]Beam %d[/color] · [color=#a070e0]Exotic %d[/color] dice\n" % [w["Kinetic"], w["Beam"], w["Exotic"]]
	t += "Defence  Plating soaks %d · Shields soak %d · Point defence %d/round\n" % [int(s["plating"]) * SR.PLATING_BLOCKS, int(s["shields"]) * SR.SHIELD_BLOCKS, s["pd"]]
	if s["odd"] != "":
		t += "Oddity  [color=#f2c94c]%s[/color]: %s\n" % [s["odd"], SR.PARTS[s["odd"]]["text"]]
	var probs := design.problems()
	if probs.size() > 0:
		t += "\n[color=#ff6b6b]" + "\n".join(probs) + "[/color]"
	else:
		t += "\n[color=#6dff9e]Ready to fly.[/color] Save it under Designs, then add it to a fleet."
	if selected >= 0 and selected < design.parts.size():
		var e: Dictionary = design.parts[selected]
		var pd: Dictionary = SR.PARTS[e["part"]]
		t += "\n\n[b]Selected: %s[/b]  $%d · P%+d · H%+d\n[color=#97a2b8]%s[/color]" % [e["part"], pd["cost"], pd["power"], pd["heat"], pd["text"]]
	stats_txt.text = t


# ================================================================ input
func drag_anchor() -> Vector2i:
	var cells := SR.shape(drag_part, drag_rot, drag_flip)
	var mx := Vector2i.ZERO
	for c in cells:
		mx = Vector2i(maxi(mx.x, c.x), maxi(mx.y, c.y))
	var local := drag_pos - grid.global_position
	var q := (local - grid.origin) / grid.cell_px - Vector2(mx) * 0.5 - Vector2(0.5, 0.5)
	return Vector2i(roundi(q.x), roundi(q.y))


func _palette_down(part: String) -> void:
	drag_part = part
	drag_rot = 0
	drag_flip = false
	drag_from = {}
	drag_active = false
	drag_pos = get_viewport().get_mouse_position()
	press_pos = drag_pos


func _input(e: InputEvent) -> void:
	if drag_part == "":
		return
	var pos := Vector2.INF
	var released := false
	if e is InputEventScreenTouch:
		if e.index > 0 and e.pressed:
			drag_rot = (drag_rot + 1) % 4      # second finger rotates while dragging
			grid.queue_redraw()
			return
		if e.index == 0 and not e.pressed:
			pos = e.position
			released = true
	elif e is InputEventScreenDrag and e.index == 0:
		pos = e.position
	elif e is InputEventMouseMotion and e.device != InputEvent.DEVICE_ID_EMULATION:
		pos = e.position
	elif e is InputEventMouseButton and e.device != InputEvent.DEVICE_ID_EMULATION and not e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
		pos = e.position
		released = true
	elif e is InputEventKey and e.pressed and e.keycode == KEY_R:
		drag_rot = (drag_rot + 1) % 4
		grid.queue_redraw()
		return
	if pos == Vector2.INF:
		return
	drag_pos = pos
	if not drag_active and pos.distance_to(press_pos) > 14.0:
		drag_active = true
	grid.queue_redraw()
	if released:
		_drop()


func _drop() -> void:
	var part := drag_part
	drag_part = ""
	var was_active := drag_active
	drag_active = false
	if not was_active:
		if drag_from.is_empty():
			_toast("Drag the part onto the hull")
		else:
			design.parts.insert(int(drag_from["index"]), drag_from["entry"])
			_tap_part(int(drag_from["index"]))
		drag_from = {}
		_refresh()
		return
	var on_grid := Rect2(grid.global_position, grid.size).has_point(drag_pos)
	var at := drag_anchor()
	var err := design.place_error(part, at, drag_rot, drag_flip) if on_grid else "off"
	if err == "":
		design.parts.append({"part": part, "at": at, "rot": drag_rot, "flip": drag_flip})
		selected = design.parts.size() - 1
	elif not drag_from.is_empty():
		if err == "off":
			_toast("%s removed" % part)
			selected = -1
		else:
			design.parts.insert(int(drag_from["index"]), drag_from["entry"])
			_toast(err)
	else:
		if err != "off":
			_toast(err)
	drag_from = {}
	_refresh()


func _grid_input(e: InputEvent) -> void:
	var pressed := false
	var pos := Vector2.ZERO
	if e is InputEventScreenTouch and e.index == 0:
		pressed = e.pressed
		pos = e.position
	elif e is InputEventMouseButton and e.device != InputEvent.DEVICE_ID_EMULATION and e.button_index == MOUSE_BUTTON_LEFT:
		pressed = e.pressed
		pos = e.position
	elif (e is InputEventScreenDrag and e.index == 0) or (e is InputEventMouseMotion and e.device != InputEvent.DEVICE_ID_EMULATION and press_down):
		if press_down and drag_part == "" and e.position.distance_to(press_pos - grid.global_position) > 14.0:
			var i := design.part_at(press_cell)
			if i >= 0:                         # start moving a placed part
				var entry: Dictionary = design.parts[i]
				drag_from = {"index": i, "entry": entry}
				design.parts.remove_at(i)
				selected = -1
				drag_part = entry["part"]
				drag_rot = entry["rot"]
				drag_flip = entry["flip"]
				drag_active = true
				drag_pos = grid.global_position + e.position
				press_pos = drag_pos
				_refresh()
		return
	else:
		return
	if pressed:
		press_down = true
		press_pos = grid.global_position + pos
		grid.layout()
		press_cell = grid._cell_at(pos)
	else:
		if press_down and drag_part == "":
			var i := design.part_at(press_cell)
			if i >= 0:
				_tap_part(i)
			else:
				selected = -1
			_refresh()
		press_down = false


func _tap_part(i: int) -> void:
	if selected == i:
		var cell: Vector2i = design.cells_of(design.parts[i])[0]
		var err := design.rotate_at(cell)
		if err != "":
			_toast(err)
	selected = i


func _rotate_sel() -> void:
	if selected >= 0:
		var err := design.rotate_at(design.cells_of(design.parts[selected])[0])
		if err != "":
			_toast(err)
		_refresh()


func _flip_sel() -> void:
	if selected < 0:
		return
	var e: Dictionary = design.parts[selected]
	if design.place_error(e["part"], e["at"], e["rot"], not e["flip"], selected) == "":
		e["flip"] = not e["flip"]
	else:
		_toast("No room to flip here")
	_refresh()


func _remove_sel() -> void:
	if selected >= 0:
		design.parts.remove_at(selected)
		selected = -1
		_refresh()


func _clear_all() -> void:
	design.parts.clear()
	selected = -1
	_refresh()


func _set_hull(h: String) -> void:
	if h == design.hull:
		return
	var old := design
	design = ShipDesign.new(h, "My %s" % h)
	var kept := 0
	for e in old.parts:
		if design.add(e["part"], e["at"], e["rot"], e["flip"]) == "":
			kept += 1
	selected = -1
	_toast("%s hull · kept %d of %d parts" % [h, kept, old.parts.size()])
	_refresh()


func _preview_input(e: InputEvent) -> void:
	if e is InputEventScreenDrag or (e is InputEventMouseMotion and e.device != InputEvent.DEVICE_ID_EMULATION and (e.button_mask & MOUSE_BUTTON_MASK_LEFT)):
		ship_root.rotate_y(e.relative.x * 0.01)
		preview_drag = true


func _process(delta: float) -> void:
	if not preview_drag:
		ship_root.rotate_y(delta * 0.35)
	if toast_left > 0.0:
		toast_left -= delta
		toast_lbl.modulate.a = clampf(toast_left * 2.0, 0.0, 1.0)
	if shot_frames > 0:
		shot_frames -= 1
		if shot_frames == 0:
			get_viewport().get_texture().get_image().save_png(shot_path)
			get_tree().quit()


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_GO_BACK_REQUEST:
		if modal.visible:
			modal.visible = false
		else:
			get_tree().change_scene_to_file("res://scenes/main.tscn")


func _toast(msg: String) -> void:
	toast_lbl.text = msg
	toast_left = 2.5
	toast_lbl.modulate.a = 1.0


# ================================================================ saving
func _load_saved() -> void:
	saved = []
	if FileAccess.file_exists(SAVE_PATH):
		var data = JSON.parse_string(FileAccess.get_file_as_string(SAVE_PATH))
		if typeof(data) == TYPE_DICTIONARY:
			saved = data.get("designs", [])
			var f: Dictionary = data.get("fleet", {})
			for k in f:
				fleet[int(k)] = int(f[k])


func _write_saved() -> void:
	var f := FileAccess.open(SAVE_PATH, FileAccess.WRITE)
	if f:
		var fl := {}
		for k in fleet:
			fl[str(k)] = fleet[k]
		f.store_string(JSON.stringify({"designs": saved, "fleet": fl}))


# ================================================================ modals
func _clear_modal() -> void:
	for ch in modal_box.get_children():
		ch.queue_free()


func _m_title(t: String) -> void:
	var l := Label.new()
	l.text = t
	l.add_theme_font_size_override("font_size", 34)
	modal_box.add_child(l)


func _m_text(bb: String) -> RichTextLabel:
	var r := RichTextLabel.new()
	r.bbcode_enabled = true
	r.fit_content = true
	r.scroll_active = false
	r.custom_minimum_size = Vector2(760, 0)
	r.text = bb
	modal_box.add_child(r)
	return r


func _m_row(items: Array) -> HFlowContainer:
	var row := HFlowContainer.new()
	row.add_theme_constant_override("h_separation", 10)
	row.add_theme_constant_override("v_separation", 10)
	for it in items:
		var b := Button.new()
		b.text = it[0]
		b.custom_minimum_size = Vector2(0, 60)
		b.pressed.connect(it[1])
		if it.size() > 2 and it[2]:
			b.disabled = true
		row.add_child(b)
	modal_box.add_child(row)
	return row


func _show_help() -> void:
	_clear_modal()
	_m_title("The Shipwright")
	_m_text("""Design ships by fitting shaped parts into a hull, the [b]v0.2 paper rules[/b].

[b]Power:[/b] weapons and gadgets draw power; Reactors and Fusion Cores supply it. A design must have enough.
[b]Heat:[/b] weapons and reactors make heat; Radiators remove it. Leftover heat damages the ship every round.
[b]Weapons:[/b] Kinetic (blocked by Plating), Beam (hits 1 easier, blocked by Shields), Exotic (ignores both, only Point Defense stops it).
[b]Hulls:[/b] small hulls are cheap and hard to hit; big ones carry more. One Oddity per ship.

[b]Touch:[/b] drag a part onto the hull · second-finger tap rotates while dragging · tap a part to select, tap again to rotate · drag a placed part to move it, or off the hull to remove it · spin the 3D preview with your finger.

Then [b]Designs → Save[/b], and [b]Fleet & Battle[/b] to fight the three rival fleets with a 30-point budget.""")
	_m_row([["Close", func(): modal.visible = false]])
	modal.visible = true


func _show_designs() -> void:
	_clear_modal()
	_m_title("Designs")
	_m_row([
		["Save \"%s\"" % design.name, func():
			var idx := -1
			for i in saved.size():
				if saved[i]["name"] == design.name:
					idx = i
			if idx >= 0:
				saved[idx] = design.to_dict()
			else:
				saved.append(design.to_dict())
			_write_saved()
			_toast("Saved %s" % design.name)
			_show_designs()],
		["New design", func():
			design = ShipDesign.new(design.hull, "My %s" % design.hull)
			selected = -1
			modal.visible = false
			_refresh()],
	])
	if saved.is_empty():
		_m_text("[color=#97a2b8]No saved designs yet.[/color]")
	for i in saved.size():
		var d := ShipDesign.from_dict(saved[i])
		var st := d.stats()
		_m_text("[b]%s[/b] · %s · cost %d · HP %d · %d dice%s" % [d.name, d.hull, st["cost"], st["hp"], st["dice"],
			"" if d.legal() else " · [color=#ff6b6b]not enough power[/color]"])
		_m_row([
			["Load", func():
				design = ShipDesign.from_dict(saved[i])
				selected = -1
				modal.visible = false
				_refresh()],
			["Delete", func():
				saved.remove_at(i)
				fleet.erase(i)
				_write_saved()
				_show_designs()],
		])
	_m_text("\n[b]Share[/b]: this code describes the current design. Copy it, or paste a friend's code below.")
	var code := LineEdit.new()
	code.text = design.to_code()
	code.custom_minimum_size = Vector2(760, 56)
	modal_box.add_child(code)
	_m_row([
		["Copy code", func():
			DisplayServer.clipboard_set(design.to_code())
			_toast("Design code copied")],
		["Load pasted code", func():
			var d := ShipDesign.from_code(code.text)
			if d == null:
				_toast("That isn't a valid design code")
			else:
				design = d
				selected = -1
				modal.visible = false
				_refresh()],
		["Close", func(): modal.visible = false],
	])
	modal.visible = true


func _fleet_list() -> Array:
	var out := []
	for i in fleet:
		if i < saved.size():
			for k in int(fleet[i]):
				out.append(ShipDesign.from_dict(saved[i]))
	return out


func _fleet_cost() -> int:
	var c := 0
	for d in _fleet_list():
		c += int(d.stats()["cost"])
	return c


func _show_fleet() -> void:
	_clear_modal()
	_m_title("Fleet & Battle")
	if saved.is_empty():
		_m_text("Save at least one design first (Designs → Save).")
		_m_row([["Close", func(): modal.visible = false]])
		modal.visible = true
		return
	var cost := _fleet_cost()
	_m_text("Budget [b]%d / %d[/b]  %s" % [cost, ShipRules.BUDGET, "[color=#ff6b6b]over budget[/color]" if cost > ShipRules.BUDGET else ""])
	for i in saved.size():
		var d := ShipDesign.from_dict(saved[i])
		var st := d.stats()
		var n := int(fleet.get(i, 0))
		_m_text("[b]%s[/b] (%s, cost %d) × [b]%d[/b]" % [d.name, d.hull, st["cost"], n])
		_m_row([
			["−", func():
				fleet[i] = maxi(0, int(fleet.get(i, 0)) - 1)
				_write_saved()
				_show_fleet(), n == 0],
			["+", func():
				fleet[i] = int(fleet.get(i, 0)) + 1
				_write_saved()
				_show_fleet(), cost + int(st["cost"]) > ShipRules.BUDGET or not d.legal()],
		])
	var mine := _fleet_list()
	if mine.is_empty():
		_m_text("[color=#97a2b8]Add ships with + to build a fleet.[/color]")
	else:
		var rv := Battle.rivals()
		_m_text("\n[b]Fight a rival fleet[/b] (Watch = one battle with a log · Test = 200 battles)")
		for k in rv:
			_m_row([
				["Watch vs %s" % k, func(): _watch(mine, k)],
				["Test vs %s" % k, func(): _test(mine, k)],
			])
	_m_row([["Close", func(): modal.visible = false]])
	modal.visible = true


func _watch(mine: Array, rival: String) -> void:
	var rng := RandomNumberGenerator.new()
	rng.randomize()
	var r := Battle.fight(mine, Battle.rivals()[rival]["fleet"], rng, true)
	_clear_modal()
	var verdict := "Victory" if r["result"] == 1.0 else ("Draw" if r["result"] == 0.5 else "Defeat")
	_m_title("%s vs %s" % [verdict, rival])
	_m_text("Damage value dealt: you [b]%.1f[/b] · %s [b]%.1f[/b]" % [r["score_a"], rival, r["score_b"]])
	var log_box := RichTextLabel.new()
	log_box.bbcode_enabled = false
	log_box.custom_minimum_size = Vector2(760, 420)
	log_box.text = "\n".join(r["log"])
	modal_box.add_child(log_box)
	_m_row([["Fight again", func(): _watch(mine, rival)], ["Back to fleet", _show_fleet]])


func _test(mine: Array, rival: String) -> void:
	var wr := Battle.win_rate(mine, Battle.rivals()[rival]["fleet"], 200, randi())
	_toast("vs %s: you win %d%% of 200 battles" % [rival, roundi(wr * 100)])


# ================================================================ screenshot demo
func _demo() -> void:
	design = ShipDesign.new("Frigate", "Lancer")
	for p in [["Beam Lance", Vector2i(1, 0), 0], ["Beam Lance", Vector2i(2, 1), 1], ["Fusion Core", Vector2i(1, 2), 0],
			["Radiator", Vector2i(0, 1), 1], ["Radiator", Vector2i(1, 4), 0], ["Plating", Vector2i(0, 3), 0], ["Point Defense", Vector2i(3, 3), 0]]:
		var err := design.add(p[0], p[1], p[2])
		if err != "":
			push_error("demo %s: %s" % [p[0], err])
	selected = 2
	drag_part = "Railgun"
	drag_rot = 1
	drag_active = true
	drag_pos = Vector2(940, 700)
