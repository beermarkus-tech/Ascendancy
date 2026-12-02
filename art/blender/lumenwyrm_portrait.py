"""Lumenwyrm Deep faction portrait, built and rendered entirely from code.

Run:  blender -b -P art/blender/lumenwyrm_portrait.py -- OUT.png [--preview] [--mood neutral|pleased|threatened]
"""
import math
import random
import sys

import bpy
from mathutils import Quaternion, Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else "/tmp/lumenwyrm.png"
PREVIEW = "--preview" in argv
MOOD = argv[argv.index("--mood") + 1] if "--mood" in argv else "neutral"
rng = random.Random(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ------------------------------------------------------------------ helpers
def link(obj):
    scene.collection.objects.link(obj)
    return obj


def node_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    return m, nt, out


def emission_mat(name, color, strength):
    m, nt, out = node_mat(name)
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = (*color, 1)
    e.inputs["Strength"].default_value = strength
    nt.links.new(e.outputs[0], out.inputs["Surface"])
    return m


def hexcol(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)


GLOW = hexcol("#5b8cff")
CYAN = hexcol("#7fdcff")

# ------------------------------------------------------------------ body (metaballs)
mb = bpy.data.metaballs.new("wyrm")
mb.resolution = 0.05
mb.render_resolution = 0.05 if PREVIEW else 0.022
mb.threshold = 0.6
wyrm = link(bpy.data.objects.new("wyrm", mb))


def ball(co, r, stiff=2.0):
    e = mb.elements.new(type="BALL")
    e.co = co
    e.radius = r
    e.stiffness = stiff
    return e


def ellip(co, size, quat=Quaternion(), r=1.0, stiff=2.0):
    e = mb.elements.new(type="ELLIPSOID")
    e.co = co
    e.radius = r
    e.size_x, e.size_y, e.size_z = size
    e.rotation = quat
    e.stiffness = stiff
    return e


def body_point(t):
    # S-curve rising out of the dark toward the head
    x = 0.9 * math.sin(t * 2.6 + 0.4) * (1 - t) + 0.05 * t
    y = 0.9 - 1.1 * t + 0.25 * math.sin(t * 4.0)
    z = -2.6 + 3.9 * t
    return Vector((x, y, z))


N = 70
for i in range(N + 1):
    t = i / N
    r = 0.55 - 0.22 * t + 0.05 * math.sin(t * 9)
    ball(body_point(t), r, 2.2)

neck = body_point(1.0)
fwd = Vector((-1.0, -0.35, 0.12)).normalized()          # head points left, slightly toward camera
up = Vector((0, 0, 1))
side = fwd.cross(up).normalized()
upv = side.cross(fwd).normalized()
qhead = Vector((1, 0, 0)).rotation_difference(fwd)

skull = neck + fwd * 0.38 + upv * 0.12
jaw_open = {"neutral": 0.0, "pleased": 0.04, "threatened": 0.18}[MOOD]
ellip(skull, (0.85, 0.46, 0.42), qhead, 1.0, 2.6)
for k in range(1, 6):                                      # tapering snout
    ball(skull + fwd * (0.22 * k) - upv * 0.025 * k, 0.40 - 0.05 * k, 2.4)
ellip(skull + fwd * 0.42 - upv * (0.2 + jaw_open), (0.5, 0.26, 0.14), qhead, 0.9, 2.0)   # jaw
for s in (-1, 1):                                          # brow ridges and gill frills
    ellip(skull + side * s * 0.2 + upv * 0.18 + fwd * 0.12, (0.32, 0.12, 0.1), qhead, 0.8, 1.6)
    for j in range(4):
        ball(skull - fwd * (0.15 + 0.12 * j) + side * s * (0.33 + 0.05 * j) + upv * (0.05 - 0.04 * j),
             0.16 - 0.025 * j, 1.4)

# convert to mesh and smooth
dg = bpy.context.evaluated_depsgraph_get()
me = bpy.data.meshes.new_from_object(wyrm.evaluated_get(dg))
body = link(bpy.data.objects.new("wyrm_mesh", me))
bpy.data.objects.remove(wyrm)
for p in me.polygons:
    p.use_smooth = True
sub = body.modifiers.new("smooth", "CORRECTIVE_SMOOTH")
sub.iterations = 4

# body material: dark translucent skin with bioluminescent spot patterns
m, nt, out = node_mat("wyrm_skin")
bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
tc = nt.nodes.new("ShaderNodeTexCoord")
noise = nt.nodes.new("ShaderNodeTexNoise")
noise.inputs["Scale"].default_value = 2.5
noise.inputs["Detail"].default_value = 6
ramp = nt.nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].color = (*hexcol("#0a1222"), 1)
ramp.color_ramp.elements[1].color = (*hexcol("#22406e"), 1)
nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 0.28
bsdf.inputs["Subsurface Weight"].default_value = 0.35
bsdf.inputs["Subsurface Radius"].default_value = (0.2, 0.45, 1.0)
bsdf.inputs["Subsurface Scale"].default_value = 0.08
bsdf.inputs["Coat Weight"].default_value = 0.7
bsdf.inputs["Coat Roughness"].default_value = 0.08
# spots: voronoi cells, kept where a slow noise band allows
vor = nt.nodes.new("ShaderNodeTexVoronoi")
vor.inputs["Scale"].default_value = 9.0
vor.inputs["Randomness"].default_value = 0.9
nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
spot = nt.nodes.new("ShaderNodeMapRange")
spot.inputs["From Min"].default_value = 0.05
spot.inputs["From Max"].default_value = 0.2
spot.inputs["To Min"].default_value = 1.0
spot.inputs["To Max"].default_value = 0.0
nt.links.new(vor.outputs["Distance"], spot.inputs["Value"])
band_noise = nt.nodes.new("ShaderNodeTexNoise")
band_noise.inputs["Scale"].default_value = 1.6
band_noise.inputs["Detail"].default_value = 3
band = nt.nodes.new("ShaderNodeMapRange")
band.inputs["From Min"].default_value = 0.4
band.inputs["From Max"].default_value = 0.55
nt.links.new(tc.outputs["Object"], band_noise.inputs["Vector"])
nt.links.new(band_noise.outputs["Fac"], band.inputs["Value"])
mask = nt.nodes.new("ShaderNodeMath")
mask.operation = "MULTIPLY"
nt.links.new(spot.outputs["Result"], mask.inputs[0])
nt.links.new(band.outputs["Result"], mask.inputs[1])
strength = nt.nodes.new("ShaderNodeMath")
strength.operation = "MULTIPLY"
strength.inputs[1].default_value = {"neutral": 14.0, "pleased": 20.0, "threatened": 9.0}[MOOD]
rings = nt.nodes.new("ShaderNodeTexWave")
rings.wave_type = "RINGS"
rings.rings_direction = "Z"
rings.inputs["Scale"].default_value = 3.2
rings.inputs["Distortion"].default_value = 2.0
rings.inputs["Detail"].default_value = 2
nt.links.new(tc.outputs["Object"], rings.inputs["Vector"])
ringm = nt.nodes.new("ShaderNodeMapRange")
ringm.inputs["From Min"].default_value = 0.965
ringm.inputs["From Max"].default_value = 1.0
ringm.inputs["To Max"].default_value = 0.045
nt.links.new(rings.outputs["Fac"], ringm.inputs["Value"])
both = nt.nodes.new("ShaderNodeMath")
both.operation = "ADD"
nt.links.new(mask.outputs[0], both.inputs[0])
nt.links.new(ringm.outputs["Result"], both.inputs[1])
nt.links.new(both.outputs[0], strength.inputs[0])
bsdf.inputs["Emission Color"].default_value = (*(GLOW if MOOD != "threatened" else hexcol("#ff6ec7")), 1)
nt.links.new(strength.outputs[0], bsdf.inputs["Emission Strength"])
nt.links.new(bsdf.outputs[0], out.inputs["Surface"])
body.data.materials.append(m)

# ------------------------------------------------------------------ eyes: a row of three luminous pits per side
eye_mat = emission_mat("eye", hexcol("#bfeeff"), 7.0 if MOOD != "threatened" else 12.0)
for s in (-1, 1):
    for j in range(3):
        p = skull + fwd * (0.42 - 0.15 * j) + side * s * (0.30 - 0.02 * j) + upv * (0.17 - 0.015 * j)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.026 - 0.005 * j, location=p, segments=16, ring_count=8)
        bpy.context.object.data.materials.append(eye_mat)

# ------------------------------------------------------------------ whisker filaments
fil_mat = emission_mat("filament", CYAN, 3.5)
for k in range(4):
    s = -1 if k % 2 else 1
    base = skull + fwd * (0.75 + 0.05 * (k // 2)) + side * s * 0.12 - upv * 0.12
    cd = bpy.data.curves.new(f"fil{k}", "CURVE")
    cd.dimensions = "3D"
    cd.bevel_depth = 0.0045
    cd.bevel_resolution = 2
    sp = cd.splines.new("BEZIER")
    npts = 5
    sp.bezier_points.add(npts - 1)
    drift = Vector((rng.uniform(-0.3, 0.3), rng.uniform(0.2, 0.6), rng.uniform(-0.6, 0.1)))
    for i, bp in enumerate(sp.bezier_points):
        t = i / (npts - 1)
        p = base + side * s * (0.22 * t) - fwd * (1.4 * t) - upv * (0.9 * t * t) + drift * 0.4 * t + upv * (0.12 * math.sin(t * 3 + k))
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = "AUTO"
        bp.radius = 1.0 - 0.9 * t
    link(bpy.data.objects.new(f"fil{k}", cd)).data.materials.append(fil_mat)

# ------------------------------------------------------------------ dorsal crest
crest_mat, cnt, cout = node_mat("crest")
cb = cnt.nodes.new("ShaderNodeBsdfPrincipled")
cb.inputs["Base Color"].default_value = (*hexcol("#0d1a33"), 1)
cb.inputs["Transmission Weight"].default_value = 0.6
cb.inputs["Roughness"].default_value = 0.2
cb.inputs["Emission Color"].default_value = (*CYAN, 1)
cb.inputs["Emission Strength"].default_value = 1.6
cnt.links.new(cb.outputs[0], cout.inputs["Surface"])
for k in range(11):
    t = k / 10
    root = skull + fwd * (0.35 - 0.95 * t) + upv * (0.36 - 0.12 * t)
    if t > 0.55:
        root = body_point(1.0 - (t - 0.55) * 0.5) + upv * 0.28
    h = 0.55 * (1 - abs(t - 0.3)) + 0.12
    cd = bpy.data.curves.new(f"spine{k}", "CURVE")
    cd.dimensions = "3D"
    cd.bevel_depth = 0.022
    cd.bevel_resolution = 2
    sp = cd.splines.new("BEZIER")
    sp.bezier_points.add(2)
    pts = [root, root + upv * h * 0.55 - fwd * h * 0.25, root + upv * h - fwd * h * 0.7]
    for i, bp in enumerate(sp.bezier_points):
        bp.co = pts[i]
        bp.handle_left_type = bp.handle_right_type = "AUTO"
        bp.radius = [1.0, 0.55, 0.08][i]
    link(bpy.data.objects.new(f"spine{k}", cd)).data.materials.append(crest_mat)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.018, location=pts[2], segments=12, ring_count=6)
    bpy.context.object.data.materials.append(emission_mat(f"tip{k}", CYAN, 10.0))

# ------------------------------------------------------------------ marine snow
snow = bpy.data.meshes.new("snow")
verts, faces = [], []
for i in range(500):
    c = Vector((rng.uniform(-3, 3), rng.uniform(-3.5, 3), rng.uniform(-2.5, 3.5)))
    r = rng.uniform(0.004, 0.012)
    base = len(verts)
    for d in [(r, 0, 0), (-r, 0, 0), (0, r, 0), (0, -r, 0), (0, 0, r), (0, 0, -r)]:
        verts.append(c + Vector(d))
    for f in [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]:
        faces.append(tuple(base + x for x in f))
snow.from_pydata(verts, [], faces)
link(bpy.data.objects.new("snow", snow)).data.materials.append(emission_mat("snow", (0.6, 0.75, 1.0), 1.2))

# ------------------------------------------------------------------ light, world, camera
world = bpy.data.worlds.new("abyss")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (*hexcol("#03050b"), 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0

def area(name, loc, target, energy, size, color):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy
    ld.size = size
    ld.color = color
    o = link(bpy.data.objects.new(name, ld))
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

area("rim", (1.8, 2.2, 2.4), skull, 1400, 2.5, hexcol("#5b8cff"))
area("top", (-0.6, -1.2, 4.2), skull, 700, 3.0, hexcol("#9fe6ff"))
area("fill", (-2.5, -3.5, 0.4), skull, 120, 4.0, hexcol("#5f6f9a"))

if not PREVIEW:  # soft volumetric haze for depth
    bpy.ops.mesh.primitive_cube_add(size=12, location=(0, 0, 0.5))
    haze = bpy.context.object
    hm, hnt, hout = node_mat("haze")
    vol = hnt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Density"].default_value = 0.006
    vol.inputs["Color"].default_value = (*hexcol("#2c4680"), 1)
    hnt.links.new(vol.outputs[0], hout.inputs["Volume"])
    haze.data.materials.append(hm)

cam_d = bpy.data.cameras.new("cam")
cam_d.lens = 55
cam = link(bpy.data.objects.new("cam", cam_d))
cam.location = skull + Vector((-1.4, -5.6, -0.4))
look = skull + Vector((0.2, 0.2, -0.75))
cam.rotation_euler = (look - cam.location).to_track_quat("-Z", "Y").to_euler()
cam_d.dof.use_dof = True
cam_d.dof.focus_distance = (skull + fwd * 0.3 - cam.location).length
cam_d.dof.aperture_fstop = 2.2
scene.camera = cam

# ------------------------------------------------------------------ render settings
r = scene.render
r.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 24 if PREVIEW else 96
scene.cycles.use_denoising = True
scene.cycles.volume_step_rate = 2.0
r.resolution_x = r.resolution_y = 512 if PREVIEW else 1024
r.film_transparent = False
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
r.image_settings.file_format = "PNG"
r.filepath = OUT
bpy.ops.render.render(write_still=True)
if not PREVIEW:
    bpy.ops.wm.save_as_mainfile(filepath=OUT.rsplit(".", 1)[0] + ".blend")
print("RENDERED", OUT)
