"""Colony building kit: 8 buildings as diorama miniatures on hex pads.

Run:  blender -b -P art/blender/buildings_kit.py -- OUT_DIR [--preview]
Writes OUT_DIR/<KEY>.glb (for Godot), OUT_DIR/icons/<KEY>.png (tray icons)
and OUT_DIR/buildings_sheet.png (catalogue render).
Footprint radius ~1, origin at the base centre, Z up (glTF converts to Y up).
"""
import math
import os
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else "/tmp/buildings"
PREVIEW = "--preview" in argv
os.makedirs(os.path.join(OUT, "icons"), exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def hexcol(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)


_mats = {}


def mat(name, base, metal=0.0, rough=0.4, emit=None, estr=0.0, alpha=1.0):
    if name in _mats:
        return _mats[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*hexcol(base), 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = (*hexcol(emit), 1)
        b.inputs["Emission Strength"].default_value = estr
    if alpha < 1.0:
        b.inputs["Alpha"].default_value = alpha
    _mats[name] = m
    return m


METAL = lambda: mat("metal", "#3a465e", 0.75, 0.33)
DARK = lambda: mat("dark", "#141a27", 0.8, 0.5)
LIGHT = lambda: mat("light_metal", "#8a96ad", 0.7, 0.3)
GLASS = lambda: mat("glass", "#9fd7ff", 0.0, 0.05, None, 0.0, 0.35)
GLOW = {
    "HUB": "#bfeeff", "HAB": "#ffd9a0", "FND": "#ff7a3d", "LAB": "#7fdcff",
    "FLT": "#7fe0d0", "ARC": "#b388ff", "DIG": "#f2c94c", "SPR": "#ffe27a",
}


def glow(key, strength=6.0):
    return mat(f"glow_{key}", GLOW[key], 0.0, 0.3, GLOW[key], strength)


class Kit:
    def __init__(self, key, offset):
        self.key = key
        self.root = bpy.data.objects.new(key, None)
        scene.collection.objects.link(self.root)
        self.root.location = offset
        self.objs = [self.root]

    def add(self, op, material, smooth=False, **kw):
        getattr(bpy.ops.mesh, op)(**kw)
        o = bpy.context.object
        o.data.materials.append(material)
        if smooth:
            o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
        o.parent = self.root
        self.objs.append(o)
        return o

    def cyl(self, r, h, z, material, verts=6, r2=None, xy=(0, 0), smooth=False, rot=(0, 0, 0)):
        if r2 is None:
            return self.add("primitive_cylinder_add", material, smooth, radius=r, depth=h, vertices=verts,
                            location=(xy[0], xy[1], z + h / 2), rotation=rot)
        return self.add("primitive_cone_add", material, smooth, radius1=r, radius2=r2, depth=h, vertices=verts,
                        location=(xy[0], xy[1], z + h / 2), rotation=rot)

    def box(self, size, loc, material, rot=(0, 0, 0)):
        o = self.add("primitive_cube_add", material, size=1, location=loc, rotation=rot)
        o.scale = size
        return o

    def ball(self, r, loc, material, seg=20):
        return self.add("primitive_uv_sphere_add", material, True, radius=r, location=loc, segments=seg,
                        ring_count=seg // 2)

    def ring(self, R, r, z, material, seg=48, xy=(0, 0)):
        return self.add("primitive_torus_add", material, True, major_radius=R, minor_radius=r,
                        major_segments=seg, minor_segments=10, location=(xy[0], xy[1], z))

    def pad(self):
        self.cyl(0.95, 0.07, 0.0, DARK())
        self.cyl(0.97, 0.02, 0.025, glow(self.key, 3.0))
        self.cyl(0.88, 0.03, 0.07, METAL())


def hub(k):
    k.pad()
    k.cyl(0.42, 0.25, 0.1, METAL())
    k.cyl(0.3, 0.85, 0.35, LIGHT())
    for a in range(6):
        ang = a * math.pi / 3 + math.pi / 6
        k.box((0.03, 0.1, 0.55), (math.cos(ang) * 0.27, math.sin(ang) * 0.27, 0.72), glow("HUB", 5.0),
              rot=(0, 0, ang))
    k.cyl(0.62, 0.06, 1.2, METAL())
    k.cyl(0.5, 0.02, 1.26, DARK())
    k.ring(0.32, 0.015, 1.285, glow("HUB", 8.0))
    for a in range(3):
        ang = a * 2 * math.pi / 3
        k.box((0.05, 0.05, 0.9), (math.cos(ang) * 0.5, math.sin(ang) * 0.5, 0.65), DARK())
    k.cyl(0.02, 0.4, 1.27, LIGHT(), verts=8, xy=(0.45, 0.0))
    k.ball(0.045, (0.45, 0.0, 1.7), glow("HUB", 20.0))


def hab(k):
    k.pad()
    for (x, y, r) in [(-0.3, -0.2, 0.42), (0.38, -0.12, 0.33), (0.0, 0.42, 0.3)]:
        k.cyl(r * 1.05, 0.08, 0.1, METAL(), verts=24, xy=(x, y))
        d = k.add("primitive_uv_sphere_add", GLASS(), True, radius=r, location=(x, y, 0.18), segments=24,
                  ring_count=12)
        for v in d.data.vertices:
            v.co.z = max(v.co.z, 0.0)
        k.ball(r * 0.45, (x, y, 0.25), glow("HAB", 6.0), seg=12)
        k.cyl(r * 0.6, 0.05, 0.18, mat("garden", "#2f7a3c", 0.0, 0.8), verts=16, xy=(x, y))
    for (a, b) in [((-0.3, -0.2), (0.38, -0.12)), ((-0.3, -0.2), (0.0, 0.42))]:
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        ang = math.atan2(b[1] - a[1], b[0] - a[0])
        ln = math.dist(a, b)
        k.cyl(0.06, ln, 0.0, LIGHT(), verts=12, xy=mid, smooth=True, rot=(0, math.pi / 2, ang))
        k.root.children[-1].location.z = 0.2


def fnd(k):
    k.pad()
    k.box((1.1, 0.75, 0.5), (0.0, -0.05, 0.35), METAL())
    k.box((1.14, 0.79, 0.05), (0.0, -0.05, 0.62), DARK())
    for i in range(4):
        k.box((0.18, 0.02, 0.06), (-0.4 + 0.27 * i, -0.44, 0.3), glow("FND", 7.0))
    for x in (-0.3, 0.25):
        k.cyl(0.13, 1.05, 0.6, LIGHT(), verts=16, xy=(x, 0.15), smooth=True)
        k.cyl(0.145, 0.06, 1.62, glow("FND", 9.0), verts=16, xy=(x, 0.15))
        k.cyl(0.15, 0.04, 1.0, DARK(), verts=16, xy=(x, 0.15))
    k.box((0.5, 0.3, 0.22), (0.55, -0.35, 0.21), DARK(), rot=(0, 0, 0.5))


def lab(k):
    k.pad()
    k.cyl(0.45, 0.35, 0.1, METAL(), verts=12)
    k.cyl(0.3, 0.12, 0.45, DARK(), verts=12)
    k.cyl(0.18, 1.15, 0.57, LIGHT(), verts=12, r2=0.02, smooth=True)
    k.ring(0.32, 0.025, 1.0, glow("LAB", 9.0))
    k.ring(0.22, 0.02, 1.3, glow("LAB", 9.0))
    k.ball(0.05, (0, 0, 1.75), glow("LAB", 20.0))
    dish = k.add("primitive_uv_sphere_add", LIGHT(), True, radius=0.28, location=(0.55, 0.35, 0.5), segments=24,
                 ring_count=12)
    for v in dish.data.vertices:
        v.co.z = min(v.co.z, -0.1)
    dish.rotation_euler = (0.9, 0.0, 2.3)
    k.cyl(0.04, 0.4, 0.1, DARK(), verts=8, xy=(0.55, 0.35))


def flt(k):
    k.pad()
    for a in range(3):
        ang = a * 2 * math.pi / 3
        k.box((0.5, 0.05, 0.45), (math.cos(ang) * 0.25, math.sin(ang) * 0.25, 0.32), METAL(), rot=(0, 0, ang))
    k.cyl(0.14, 1.9, 0.1, LIGHT(), verts=12, r2=0.06, smooth=True)
    for i in range(4):
        k.ring(0.22 - 0.03 * i, 0.03, 0.75 + 0.3 * i, glow("FLT", 7.0))
    k.ball(0.06, (0, 0, 2.05), glow("FLT", 14.0))


def arc(k):
    k.pad()
    z = 0.1
    for i, (r, h) in enumerate([(0.82, 0.25), (0.62, 0.25), (0.42, 0.25)]):
        k.cyl(r, h, z, METAL() if i % 2 == 0 else LIGHT())
        k.cyl(r + 0.02, 0.025, z + h - 0.01, glow("ARC", 6.0))
        z += h
    crystal = k.add("primitive_ico_sphere_add", glow("ARC", 10.0), False, radius=0.22, subdivisions=1,
                    location=(0, 0, z + 0.45))
    crystal.scale = (0.7, 0.7, 1.4)
    k.ring(0.32, 0.012, z + 0.45, glow("ARC", 4.0))


def dig(k):
    k.cyl(0.95, 0.07, 0.0, DARK())
    k.cyl(0.97, 0.02, 0.025, glow("DIG", 3.0))
    k.cyl(0.6, 0.02, 0.075, glow("DIG", 12.0), verts=24)
    k.ring(0.68, 0.06, 0.1, METAL())
    top = Vector((0.0, 0.0, 1.45))
    for a in range(4):
        ang = a * math.pi / 2 + math.pi / 4
        foot = Vector((math.cos(ang) * 0.8, math.sin(ang) * 0.8, 0.07))
        mid = (foot + top) / 2
        d = top - foot
        o = k.cyl(0.035, d.length, 0.0, LIGHT(), verts=8, xy=(mid.x, mid.y))
        o.location.z = mid.z
        o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    k.box((0.25, 0.25, 0.12), (0, 0, 1.48), DARK())
    k.cyl(0.008, 0.7, 0.7, DARK(), verts=6)
    k.box((0.16, 0.16, 0.14), (0, 0, 0.66), METAL())
    k.ball(0.05, (0, 0, 1.6), glow("DIG", 18.0))


def spr(k):
    k.pad()
    k.cyl(0.6, 0.18, 0.1, METAL(), verts=6)
    for a in range(6):
        ang = a * math.pi / 3
        c = k.add("primitive_cone_add", GLASS(), False, radius1=0.12, radius2=0.0, depth=0.55, vertices=6,
                  location=(math.cos(ang) * 0.48, math.sin(ang) * 0.48, 0.5))
        c.rotation_euler = (math.cos(ang + math.pi / 2) * 0.35, math.sin(ang + math.pi / 2) * -0.35, 0)
    k.cyl(0.32, 2.4, 0.28, GLASS(), verts=6, r2=0.0)
    k.cyl(0.07, 2.1, 0.28, glow("SPR", 16.0), verts=6, r2=0.0)
    k.ball(0.09, (0, 0, 2.75), glow("SPR", 30.0))


BUILD = {"HUB": hub, "HAB": hab, "FND": fnd, "LAB": lab, "FLT": flt, "ARC": arc, "DIG": dig, "SPR": spr}
kits = {}
for i, (key, fn) in enumerate(BUILD.items()):
    k = Kit(key, (0, 0, 0))
    fn(k)
    kits[key] = k

# export each building on its own, at the origin
for key, k in kits.items():
    bpy.ops.object.select_all(action="DESELECT")
    for o in k.objs:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, f"{key}.glb"), export_format="GLB",
                              use_selection=True, export_apply=True)

# ------------------------------------------------------------------ renders
world = bpy.data.worlds.new("studio")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (*hexcol("#070b16"), 1)


def area(name, loc, target, energy, size, color):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy, ld.size, ld.color = energy, size, color
    o = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


r = scene.render
r.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.use_denoising = True
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
cam_d = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_d)
scene.collection.objects.link(cam)
scene.camera = cam

# icons: one building at a time, transparent background
lights = [area("key", (-3, -3, 4), (0, 0, 0.6), 500, 3, hexcol("#fff3e6")),
          area("rim", (2.5, 3, 2.5), (0, 0, 0.6), 400, 3, hexcol("#5b8cff"))]
r.film_transparent = True
r.resolution_x = r.resolution_y = 192
scene.cycles.samples = 12 if PREVIEW else 48
cam_d.type = "ORTHO"
for key, k in kits.items():
    for kk in kits.values():
        for o in kk.objs:
            o.hide_render = kk is not k
    tall = 3.0 if key == "SPR" else 2.3
    cam_d.ortho_scale = tall
    target = Vector((0, 0, tall * 0.36))
    cam.location = target + Vector((-3.2, -3.2, 2.6))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    r.filepath = os.path.join(OUT, "icons", f"{key}.png")
    bpy.ops.render.render(write_still=True)

# catalogue sheet: all eight in two rows
for i, (key, k) in enumerate(kits.items()):
    for o in k.objs:
        o.hide_render = False
    k.root.location = ((i % 4) * 2.4 - 3.6, (i // 4) * 2.6, 0)
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 1, -0.01))
bpy.context.object.data.materials.append(mat("ground", "#05070d", 0.2, 0.6))
r.film_transparent = False
r.resolution_x, r.resolution_y = (800, 450) if PREVIEW else (1920, 1080)
scene.cycles.samples = 16 if PREVIEW else 96
cam_d.type = "PERSP"
cam_d.lens = 40
cam.location = (0.0, -8.5, 6.0)
cam.rotation_euler = (Vector((0, 1.6, 0.6)) - cam.location).to_track_quat("-Z", "Y").to_euler()
lights[0].location = (-6, -6, 8)
lights[0].data.energy = 2500
lights[0].data.size = 8
lights[1].location = (5, 8, 5)
lights[1].data.energy = 1800
lights[1].data.size = 8
r.filepath = os.path.join(OUT, "buildings_sheet.png")
bpy.ops.render.render(write_still=True)
print("RENDERED", OUT)
