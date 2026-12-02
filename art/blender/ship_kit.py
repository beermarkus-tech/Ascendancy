"""Modular ship kit: assembles a ship from parts placed on the Shipwright hull grid.

Run:  blender -b -P art/blender/ship_kit.py -- OUT_DIR [--preview]
Writes OUT_DIR/frigate_<view>.png for four views and OUT_DIR/frigate.glb for Godot.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else "/tmp/ship"
PREVIEW = "--preview" in argv
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
ship = bpy.data.objects.new("Frigate", None)
scene.collection.objects.link(ship)


def hexcol(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)


def mat(name, base, metal=0.0, rough=0.4, emit=None, estr=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*hexcol(base), 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = (*hexcol(emit), 1)
        b.inputs["Emission Strength"].default_value = estr
    return m


M_HULL = mat("hull", "#2c3850", 0.75, 0.32)
M_DARK = mat("dark_metal", "#141a26", 0.85, 0.45)
M_ACCENT = mat("faction_accent", "#6dff9e", 0.0, 0.3, "#6dff9e", 3.0)
M_BEAM = mat("beam_tip", "#7fdcff", 0.0, 0.2, "#7fdcff", 12.0)
M_CORE = mat("reactor_core", "#fff1c9", 0.0, 0.2, "#ffe7a8", 9.0)
M_HEAT = mat("radiator_glow", "#ff8a4d", 0.0, 0.3, "#ff7a3d", 5.0)
M_ENGINE = mat("engine_glow", "#7fdcff", 0.0, 0.2, "#9fe9ff", 14.0)


def obj_from_bm(name, bm, material, smooth=True):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    o = bpy.data.objects.new(name, me)
    scene.collection.objects.link(o)
    o.parent = ship
    me.materials.append(material)
    return o


def prim(op, name, material, parent=True, **kw):
    getattr(bpy.ops.mesh, op)(**kw)
    o = bpy.context.object
    o.name = name
    o.data.materials.append(material)
    if parent:
        o.parent = ship
    return o


# ------------------------------------------------------------------ hull (lofted superellipse rings)
LEN_F, LEN_B = 1.75, -1.25


def hull_w(y):
    t = (y - LEN_B) / (LEN_F - LEN_B)          # 0 at stern, 1 at bow
    body = 0.2 + 0.32 * math.sin(math.pi * min(1.0, 0.25 + t * 0.9)) ** 0.6
    return max(0.02, body * (1 - t ** 3.2))


def hull_h(y):
    return 0.38 * hull_w(y) + 0.05


def hull_top(y):
    return hull_h(y) * 0.92


bm = bmesh.new()
rings, seg = 36, 28
prev = None
first = None
for i in range(rings + 1):
    y = LEN_B + (LEN_F - LEN_B) * i / rings
    w, h = hull_w(y), hull_h(y)
    ring = []
    for j in range(seg):
        a = 2 * math.pi * j / seg
        c, s = math.cos(a), math.sin(a)
        x = w * math.copysign(abs(c) ** (2 / 4.0), c)
        z = h * math.copysign(abs(s) ** (2 / 2.4), s) * (1.0 if s > 0 else 0.6)
        ring.append(bm.verts.new((x, y, z)))
    if prev:
        for j in range(seg):
            bm.faces.new((prev[j], prev[(j + 1) % seg], ring[(j + 1) % seg], ring[j]))
    else:
        first = ring
    prev = ring
bm.faces.new(list(reversed(first)))
bm.faces.new(prev)
hull = obj_from_bm("hull", bm, M_HULL)
sub = hull.modifiers.new("sub", "SUBSURF")
sub.levels = sub.render_levels = 1

# faction accent stripes along both flanks and a dorsal spine
for s in (-1, 1):
    bm = bmesh.new()
    pts = []
    for i in range(30):
        y = LEN_B + 0.25 + (LEN_F - LEN_B - 0.6) * i / 29
        pts.append((s * (hull_w(y) + 0.004), y, 0.02))
    for i in range(len(pts) - 1):
        a, b = Vector(pts[i]), Vector(pts[i + 1])
        v = [bm.verts.new(a + Vector((0, 0, -0.012))), bm.verts.new(b + Vector((0, 0, -0.012))),
             bm.verts.new(b + Vector((0, 0, 0.012))), bm.verts.new(a + Vector((0, 0, 0.012)))]
        bm.faces.new(v if s > 0 else list(reversed(v)))
    obj_from_bm(f"accent{s}", bm, M_ACCENT, smooth=False)
spine = prim("primitive_cube_add", "spine", M_DARK, size=1)
spine.scale = (0.05, 1.6, 0.05)
spine.location = (0, 0.05, hull_top(0.05) + 0.02)

# side chines: thin swept plates that sharpen the silhouette
for s in (-1, 1):
    bm = bmesh.new()
    outer, inner = [], []
    for i in range(16):
        y = LEN_B + 0.1 + 2.0 * i / 15
        w = hull_w(y)
        flare = 0.16 * math.sin(math.pi * i / 15)
        inner.append(bm.verts.new((s * (w - 0.02), y, -0.03)))
        outer.append(bm.verts.new((s * (w + flare), y, -0.05)))
    for i in range(15):
        f = [inner[i], inner[i + 1], outer[i + 1], outer[i]]
        bm.faces.new(f if s > 0 else list(reversed(f)))
    ch = obj_from_bm(f"chine{s}", bm, M_DARK, smooth=False)
    sol = ch.modifiers.new("thick", "SOLIDIFY")
    sol.thickness = 0.025

# ------------------------------------------------------------------ grid → hull coordinates
GRID_COLS, GRID_ROWS = 4, 5


def cell_pos(col, row):
    y = 1.0 - row * 0.5
    x = (col - 1.5) / 1.5 * hull_w(y) * 0.78
    return Vector((x, y, hull_top(y)))


def part_center(cells):
    v = Vector()
    for c in cells:
        v += cell_pos(*c)
    return v / len(cells)


# Design = the simulator's best frigate: Beam Lance x2, Reactor x2, Radiator x3
DESIGN = [
    ("Beam Lance", [(1, 0), (1, 1), (0, 1)]),
    ("Beam Lance", [(2, 0), (2, 1), (3, 1)]),
    ("Reactor", [(1, 2)]),
    ("Reactor", [(2, 2)]),
    ("Radiator", [(0, 2), (0, 3)]),
    ("Radiator", [(3, 2), (3, 3)]),
    ("Radiator", [(1, 3), (2, 3)]),
]


def beam_lance(c, side):
    base = prim("primitive_cylinder_add", "lance_base", M_DARK, radius=0.11, depth=0.08, vertices=16,
                location=c + Vector((0, 0, 0.03)))
    barrel = prim("primitive_cylinder_add", "lance_barrel", M_HULL, radius=0.032, depth=0.62, vertices=12,
                  location=c + Vector((side * 0.02, 0.3, 0.1)), rotation=(math.pi / 2, 0, 0))
    collar = prim("primitive_torus_add", "lance_collar", M_DARK, major_radius=0.05, minor_radius=0.018,
                  location=c + Vector((side * 0.02, 0.12, 0.1)), rotation=(math.pi / 2, 0, 0))
    tip = prim("primitive_uv_sphere_add", "lance_tip", M_BEAM, radius=0.035, segments=16, ring_count=8,
               location=c + Vector((side * 0.02, 0.62, 0.1)))
    for o in (barrel, collar):
        o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))


def reactor(c):
    ring = prim("primitive_torus_add", "reactor_ring", M_DARK, major_radius=0.1, minor_radius=0.03,
                location=c + Vector((0, 0, 0.05)))
    core = prim("primitive_uv_sphere_add", "reactor_core", M_CORE, radius=0.075, segments=20, ring_count=10,
                location=c + Vector((0, 0, 0.05)))
    for o in (ring, core):
        o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))


def radiator(cells):
    c = part_center(cells)
    lateral = all(col == cells[0][0] for col, _ in cells)       # vertical pair on an edge column → side fin
    if lateral:
        s = -1 if cells[0][0] == 0 else 1
        fin = prim("primitive_cube_add", "radiator_fin", M_DARK, size=1,
                   location=(s * (hull_w(c.y) + 0.34), c.y, 0.04))
        fin.scale = (0.62, 0.42, 0.018)
        fin.rotation_euler = (0, s * 0.18, 0)
        for k in range(5):
            bar = prim("primitive_cube_add", "radiator_heat", M_HEAT, size=1,
                       location=(s * (hull_w(c.y) + 0.12 + 0.11 * k), c.y, 0.04 + s * 0.0 + 0.012 + 0.02 * k * 0.18))
            bar.scale = (0.03, 0.38, 0.012)
            bar.rotation_euler = (0, s * 0.18, 0)
    else:
        fin = prim("primitive_cube_add", "radiator_dorsal", M_DARK, size=1, location=c + Vector((0, 0, 0.16)))
        fin.scale = (0.02, 0.4, 0.3)
        for k in range(4):
            bar = prim("primitive_cube_add", "radiator_heat", M_HEAT, size=1,
                       location=c + Vector((0, -0.15 + 0.1 * k, 0.17)))
            bar.scale = (0.024, 0.025, 0.24)


for name, cells in DESIGN:
    c = part_center(cells)
    if name == "Beam Lance":
        beam_lance(c, -1 if cells[0][0] < 2 else 1)
    elif name == "Reactor":
        reactor(c)
    elif name == "Radiator":
        radiator(cells)

# engines at the stern
for x in (-0.15, 0.15):
    noz = prim("primitive_cone_add", "engine_nozzle", M_DARK, radius1=0.12, radius2=0.09, depth=0.26, vertices=24,
               location=(x, LEN_B - 0.03, 0.0), rotation=(-math.pi / 2, 0, 0))
    glow = prim("primitive_circle_add", "engine_glow", M_ENGINE, radius=0.105, vertices=24, fill_type="NGON",
                location=(x, LEN_B - 0.15, 0.0), rotation=(math.pi / 2, 0, 0))

# ------------------------------------------------------------------ export the model for Godot
bpy.ops.object.select_all(action="DESELECT")
for o in scene.objects:
    if o == ship or o.parent == ship:
        o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "frigate.glb"), export_format="GLB",
                          use_selection=True, export_apply=True)

# ------------------------------------------------------------------ studio and turnaround renders
world = bpy.data.worlds.new("studio")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (*hexcol("#070b16"), 1)
bg.inputs["Strength"].default_value = 1.0


def area(name, loc, energy, size, color):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy, ld.size, ld.color = energy, size, color
    o = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


area("key", (-3, -2, 3.5), 900, 3, hexcol("#fff3e6"))
area("rim", (2.5, 3, 1.5), 700, 3, hexcol("#5b8cff"))
area("fill", (3, -3, -1), 150, 4, hexcol("#8fa6d6"))

r = scene.render
r.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 16 if PREVIEW else 96
scene.cycles.use_denoising = True
r.resolution_x = r.resolution_y = 384 if PREVIEW else 900
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
cam_d = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_d)
scene.collection.objects.link(cam)
scene.camera = cam
VIEWS = {
    "hero": ((-4.2, 3.0, 2.3), 50, False),
    "side": ((-4.5, 0.15, 0.0), 1.0, True),
    "top": ((0.0, 0.15, 4.5), 1.0, True),
    "front": ((0.0, 4.5, 0.25), 1.0, True),
}
for name, (loc, lens_or_scale, ortho) in VIEWS.items():
    cam.location = loc
    cam.rotation_euler = (Vector((0, 0.1, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    if name == "top":
        cam.rotation_euler = (0, 0, 0)
    cam_d.type = "ORTHO" if ortho else "PERSP"
    if ortho:
        cam_d.ortho_scale = 3.4
    else:
        cam_d.lens = lens_or_scale
    r.filepath = os.path.join(OUT, f"frigate_{name}.png")
    bpy.ops.render.render(write_still=True)
print("RENDERED", OUT)
