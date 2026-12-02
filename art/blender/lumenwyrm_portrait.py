"""Lumenwyrm Deep faction portrait (v2), built and rendered entirely from code.

Run:  blender -b -P art/blender/lumenwyrm_portrait.py -- OUT.png [--preview] [--mood neutral|pleased|threatened]
"""
import math
import random
import sys

import bmesh
import bpy
from mathutils import Quaternion, Vector, kdtree

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else "/tmp/lumenwyrm.png"
PREVIEW = "--preview" in argv
MOOD = argv[argv.index("--mood") + 1] if "--mood" in argv else "neutral"
rng = random.Random(7)

MOODS = {
    #            jaw   crest  frill  glow colour  glow  eye
    "neutral":    (0.00, 0.00, 0.00, "#5b8cff", 1.0, "#bfeeff"),
    "pleased":    (0.03, -0.1, 0.35, "#7fdcff", 1.5, "#e6fbff"),
    "threatened": (0.22, 0.55, 0.7, "#ff5fb8", 1.3, "#ffd0ee"),
}
JAW, CREST, FRILL, GLOW_HEX, GLOW_K, EYE_HEX = MOODS[MOOD]

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def link(obj):
    scene.collection.objects.link(obj)
    return obj


def hexcol(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)


def node_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    return m, nt, nt.nodes.new("ShaderNodeOutputMaterial")


def emission_mat(name, color, strength):
    m, nt, out = node_mat(name)
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = (*color, 1)
    e.inputs["Strength"].default_value = strength
    nt.links.new(e.outputs[0], out.inputs["Surface"])
    return m


GLOW = hexcol(GLOW_HEX)
CYAN = hexcol("#7fdcff") if MOOD != "threatened" else hexcol("#ff9ad6")


# ------------------------------------------------------------------ anatomy frame
def body_point(t):
    x = 0.9 * math.sin(t * 2.6 + 0.4) * (1 - t) + 0.05 * t
    y = 0.9 - 1.1 * t + 0.25 * math.sin(t * 4.0)
    z = -2.6 + 3.9 * t
    return Vector((x, y, z))


neck = body_point(1.0)
fwd = Vector((-1.0, -0.35, 0.12)).normalized()
side = fwd.cross(Vector((0, 0, 1))).normalized()
upv = side.cross(fwd).normalized()
qhead = Vector((1, 0, 0)).rotation_difference(fwd)
skull = neck + fwd * 0.36 + upv * 0.16

# ------------------------------------------------------------------ metaball sculpt
mb = bpy.data.metaballs.new("wyrm")
mb.resolution = 0.05
mb.render_resolution = 0.05 if PREVIEW else 0.02
wyrm = link(bpy.data.objects.new("wyrm", mb))


def ball(co, r, stiff=2.0, neg=False):
    e = mb.elements.new(type="BALL")
    e.co, e.radius, e.stiffness = co, r, stiff
    e.use_negative = neg
    return e


def ellip(co, size, r=1.0, stiff=2.0, quat=qhead):
    e = mb.elements.new(type="ELLIPSOID")
    e.co, e.radius, e.stiffness, e.rotation = co, r, stiff, quat
    e.size_x, e.size_y, e.size_z = size
    return e


for i in range(71):
    t = i / 70
    ball(body_point(t), 0.55 - 0.2 * t + 0.05 * math.sin(t * 9), 2.2)
for k in range(4):                                         # neck flows into the skull
    ball(neck + fwd * 0.09 * k + upv * 0.04 * k, 0.4 - 0.02 * k, 2.0)
ellip(skull, (0.8, 0.5, 0.42), 1.0, 2.6)                   # cranium
for k in range(1, 7):                                      # snout, curving slightly down
    ball(skull + fwd * (0.19 * k) - upv * (0.03 * k ** 1.35), 0.4 - 0.05 * k, 2.4)
jaw_c = skull + fwd * 0.55 - upv * (0.24 + JAW * 1.2)
qjaw = Quaternion(side, JAW * 1.4) @ qhead
ellip(jaw_c, (0.62, 0.3, 0.15), 0.95, 2.1, qjaw)           # lower jaw (drops when threatened)
for s in (-1, 1):
    ball(skull + side * s * 0.3 - upv * 0.06 + fwd * 0.05, 0.22, 1.8)                     # cheekbones
    ellip(skull + side * s * 0.2 + upv * 0.24 + fwd * 0.2, (0.38, 0.13, 0.11), 0.85, 1.6)  # brow ridge
EYES = []
for s in (-1, 1):                                          # three eye sockets per side, carved out
    for j in range(3):
        p = skull + fwd * (0.46 - 0.15 * j) + side * s * (0.36 - 0.03 * j) + upv * (0.04 - 0.015 * j)
        ball(p + side * s * 0.05, 0.07 - 0.012 * j, 3.0, neg=True)
        EYES.append((p, 0.033 - 0.006 * j))

dg = bpy.context.evaluated_depsgraph_get()
me = bpy.data.meshes.new_from_object(wyrm.evaluated_get(dg))
body = link(bpy.data.objects.new("wyrm_mesh", me))
bpy.data.objects.remove(wyrm)
for p in me.polygons:
    p.use_smooth = True
body.modifiers.new("smooth", "CORRECTIVE_SMOOTH").iterations = 4

# ------------------------------------------------------------------ markings from anatomy ("lum" attribute)
samples = []
for i in range(81):
    t = i / 80
    p = body_point(t)
    tan = (body_point(min(1, t + 0.01)) - body_point(max(0, t - 0.01))).normalized()
    samples.append((p, tan, t * 3.9))
for k in range(1, 16):
    samples.append((neck + fwd * (0.1 * k), fwd, 3.9 + 0.1 * k))
kd = kdtree.KDTree(len(samples))
for i, (p, _, _) in enumerate(samples):
    kd.insert(p, i)
kd.balance()
lum = me.color_attributes.new("lum", "FLOAT_COLOR", "POINT")
for v in me.vertices:
    _, i, _ = kd.find(v.co)
    p, tan, s_len = samples[i]
    sd = tan.cross(Vector((0, 0, 1)))
    sd = sd.normalized() if sd.length > 1e-4 else side
    up = sd.cross(tan).normalized()
    r = v.co - p
    r -= tan * r.dot(tan)
    a = math.atan2(r.dot(up), r.dot(sd))
    lateral = max(0.0, 1 - abs(abs(math.cos(a)) - 1) / 0.035)        # both flanks
    dorsal = max(0.0, 1 - (1 - math.sin(a)) / 0.025)                  # along the spine
    jawline = max(0.0, 1 - abs(a + 0.45) / 0.08) if s_len > 3.95 else 0.0
    pores = 0.55 + 0.45 * math.cos(s_len * 34)                       # beads along the lines
    val = min(1.0, lateral * pores + dorsal * 0.7 + jawline)
    lum.data[v.index].color = (val, val, val, 1)

# ------------------------------------------------------------------ skin material
m, nt, out = node_mat("wyrm_skin")
bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
tc = nt.nodes.new("ShaderNodeTexCoord")
noise = nt.nodes.new("ShaderNodeTexNoise")
noise.inputs["Scale"].default_value = 2.5
noise.inputs["Detail"].default_value = 6
ramp = nt.nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].color = (*hexcol("#070d1a"), 1)
ramp.color_ramp.elements[1].color = (*hexcol("#1c355d"), 1)
nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 0.3
bsdf.inputs["Subsurface Weight"].default_value = 0.35
bsdf.inputs["Subsurface Radius"].default_value = (0.2, 0.45, 1.0)
bsdf.inputs["Subsurface Scale"].default_value = 0.08
bsdf.inputs["Coat Weight"].default_value = 0.8
bsdf.inputs["Coat Roughness"].default_value = 0.06
scales = nt.nodes.new("ShaderNodeTexVoronoi")              # fine scale relief
scales.inputs["Scale"].default_value = 70.0
nt.links.new(tc.outputs["Object"], scales.inputs["Vector"])
bump = nt.nodes.new("ShaderNodeBump")
bump.inputs["Strength"].default_value = 0.22
bump.inputs["Distance"].default_value = 0.01
nt.links.new(scales.outputs["Distance"], bump.inputs["Height"])
nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
attr = nt.nodes.new("ShaderNodeAttribute")
attr.attribute_name = "lum"
spots = nt.nodes.new("ShaderNodeTexVoronoi")
spots.inputs["Scale"].default_value = 26.0
nt.links.new(tc.outputs["Object"], spots.inputs["Vector"])
spotm = nt.nodes.new("ShaderNodeMapRange")
spotm.inputs["From Min"].default_value = 0.08
spotm.inputs["From Max"].default_value = 0.2
spotm.inputs["To Min"].default_value = 1.0
spotm.inputs["To Max"].default_value = 0.25
nt.links.new(spots.outputs["Distance"], spotm.inputs["Value"])
mul = nt.nodes.new("ShaderNodeMath")
mul.operation = "MULTIPLY"
nt.links.new(attr.outputs["Fac"], mul.inputs[0])
nt.links.new(spotm.outputs["Result"], mul.inputs[1])
strength = nt.nodes.new("ShaderNodeMath")
strength.operation = "MULTIPLY"
strength.inputs[1].default_value = 16.0 * GLOW_K
nt.links.new(mul.outputs[0], strength.inputs[0])
bsdf.inputs["Emission Color"].default_value = (*GLOW, 1)
nt.links.new(strength.outputs[0], bsdf.inputs["Emission Strength"])
nt.links.new(bsdf.outputs[0], out.inputs["Surface"])
body.data.materials.append(m)

# ------------------------------------------------------------------ eyes
eye_mat = emission_mat("eye", hexcol(EYE_HEX), 9.0)
for p, r in EYES:
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=p, segments=16, ring_count=8)
    bpy.context.object.data.materials.append(eye_mat)

# ------------------------------------------------------------------ teeth (visible when the jaw opens)
if JAW > 0.1:
    tooth = bpy.data.materials.new("tooth")
    tooth.use_nodes = True
    tb = tooth.node_tree.nodes["Principled BSDF"]
    tb.inputs["Base Color"].default_value = (0.8, 0.85, 1.0, 1)
    tb.inputs["Transmission Weight"].default_value = 0.6
    tb.inputs["Roughness"].default_value = 0.15
    tb.inputs["Emission Color"].default_value = (*CYAN, 1)
    tb.inputs["Emission Strength"].default_value = 0.6
    for s in (-1, 1):
        for j in range(6):
            base = skull + fwd * (0.42 + 0.1 * j) + side * s * (0.17 - 0.015 * j) - upv * (0.1 + 0.03 * j)
            bpy.ops.mesh.primitive_cone_add(radius1=0.022, radius2=0.0, depth=0.1, vertices=8,
                                            location=base - upv * 0.05)
            o = bpy.context.object
            o.rotation_euler = (-upv).to_track_quat("Z", "Y").to_euler()
            o.data.materials.append(tooth)

# ------------------------------------------------------------------ gill frills: translucent fans with glowing rims
fm, fnt, fout = node_mat("frill")
fb = fnt.nodes.new("ShaderNodeBsdfPrincipled")
fb.inputs["Base Color"].default_value = (*hexcol("#08111f"), 1)
fb.inputs["Transmission Weight"].default_value = 0.0
fb.inputs["Roughness"].default_value = 0.35
fb.inputs["Coat Weight"].default_value = 0.6
fattr = fnt.nodes.new("ShaderNodeAttribute")
fattr.attribute_name = "lum"
fstr = fnt.nodes.new("ShaderNodeMath")
fstr.operation = "MULTIPLY"
fstr.inputs[1].default_value = 5.0 * GLOW_K
fnt.links.new(fattr.outputs["Fac"], fstr.inputs[0])
fb.inputs["Emission Color"].default_value = (*CYAN, 1)
fnt.links.new(fstr.outputs[0], fb.inputs["Emission Strength"])
fnt.links.new(fb.outputs[0], fout.inputs["Surface"])
for s in (-1, 1):
    bm = bmesh.new()
    origin = skull - fwd * 0.12 + side * s * 0.36 - upv * 0.02
    rings, rays = 6, 14
    R = 0.42 + 0.14 * FRILL
    grid = []
    for i in range(rings + 1):
        row = []
        rr = R * i / rings
        for j in range(rays + 1):
            ang = (-0.2 - 0.6 * FRILL) + (1.9 + 0.6 * FRILL) * j / rays    # fan sweeps back and up
            d = (-fwd * math.cos(ang) + upv * math.sin(ang)) * rr
            d += side * s * (0.12 * rr + 0.25 * FRILL * rr)                 # flare outward
            scallop = 1.0 - 0.12 * (1 - math.cos(j * math.pi * 2 / rays * 3)) * (i / rings)
            row.append(bm.verts.new(origin + d * scallop))
        grid.append(row)
    for i in range(rings):
        for j in range(rays):
            f = [grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]]
            bm.faces.new(f if s > 0 else list(reversed(f)))
    fme = bpy.data.meshes.new(f"frill{s}")
    bm.to_mesh(fme)
    bm.free()
    fl = fme.color_attributes.new("lum", "FLOAT_COLOR", "POINT")
    for v in fme.vertices:
        i, j = divmod(v.index, rays + 1)
        rim = (i / rings) ** 4
        vein = max(0.0, 1 - abs(((j + 0.5) % 2) - 1.0) / 0.25) * 0.35 * (i / rings)
        val = min(1.0, rim + vein)
        fl.data[v.index].color = (val, val, val, 1)
    for p in fme.polygons:
        p.use_smooth = True
    fo = link(bpy.data.objects.new(f"frill{s}", fme))
    fo.data.materials.append(fm)
    sol = fo.modifiers.new("thick", "SOLIDIFY")
    sol.thickness = 0.008
    fo.modifiers.new("sub", "SUBSURF").levels = 1

# ------------------------------------------------------------------ dorsal crest
crest_mat, cnt, cout = node_mat("crest")
cb = cnt.nodes.new("ShaderNodeBsdfPrincipled")
cb.inputs["Base Color"].default_value = (*hexcol("#0d1a33"), 1)
cb.inputs["Transmission Weight"].default_value = 0.6
cb.inputs["Roughness"].default_value = 0.2
cb.inputs["Emission Color"].default_value = (*CYAN, 1)
cb.inputs["Emission Strength"].default_value = 1.4 * GLOW_K
cnt.links.new(cb.outputs[0], cout.inputs["Surface"])
tip_mat = emission_mat("tip", CYAN, 9.0 * GLOW_K)
for k in range(11):
    t = k / 10
    root = skull + fwd * (0.32 - 0.95 * t) + upv * (0.38 - 0.12 * t)
    if t > 0.55:
        root = body_point(1.0 - (t - 0.55) * 0.5) + upv * 0.3
    h = (0.55 * (1 - abs(t - 0.3)) + 0.12) * (1 + 0.5 * CREST)
    lean = 0.7 - 0.6 * CREST                                   # raised crest stands upright
    cd = bpy.data.curves.new(f"spine{k}", "CURVE")
    cd.dimensions = "3D"
    cd.bevel_depth = 0.02
    cd.bevel_resolution = 2
    sp = cd.splines.new("BEZIER")
    sp.bezier_points.add(2)
    pts = [root, root + upv * h * 0.55 - fwd * h * lean * 0.35, root + upv * h - fwd * h * lean]
    for i, bp in enumerate(sp.bezier_points):
        bp.co = pts[i]
        bp.handle_left_type = bp.handle_right_type = "AUTO"
        bp.radius = [1.0, 0.55, 0.08][i]
    link(bpy.data.objects.new(f"spine{k}", cd)).data.materials.append(crest_mat)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.016, location=pts[2], segments=12, ring_count=6)
    bpy.context.object.data.materials.append(tip_mat)

# ------------------------------------------------------------------ whisker filaments
fil_mat = emission_mat("filament", CYAN, 3.0)
for k in range(4):
    s = -1 if k % 2 else 1
    base = skull + fwd * (0.85 + 0.05 * (k // 2)) + side * s * 0.1 - upv * 0.16
    cd = bpy.data.curves.new(f"fil{k}", "CURVE")
    cd.dimensions = "3D"
    cd.bevel_depth = 0.004
    sp = cd.splines.new("BEZIER")
    sp.bezier_points.add(4)
    drift = Vector((rng.uniform(-0.3, 0.3), rng.uniform(0.2, 0.6), rng.uniform(-0.6, 0.1)))
    for i, bp in enumerate(sp.bezier_points):
        t = i / 4
        bp.co = base + side * s * (0.22 * t) - fwd * (1.3 * t) - upv * (0.9 * t * t) + drift * 0.4 * t
        bp.handle_left_type = bp.handle_right_type = "AUTO"
        bp.radius = 1.0 - 0.9 * t
    link(bpy.data.objects.new(f"fil{k}", cd)).data.materials.append(fil_mat)

# ------------------------------------------------------------------ marine snow
snow = bpy.data.meshes.new("snow")
verts, faces = [], []
for i in range(500):
    c = Vector((rng.uniform(-3, 3), rng.uniform(-3.5, 3), rng.uniform(-2.5, 3.5)))
    r = rng.uniform(0.004, 0.012)
    b0 = len(verts)
    for d in [(r, 0, 0), (-r, 0, 0), (0, r, 0), (0, -r, 0), (0, 0, r), (0, 0, -r)]:
        verts.append(c + Vector(d))
    for f in [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]:
        faces.append(tuple(b0 + x for x in f))
snow.from_pydata(verts, [], faces)
link(bpy.data.objects.new("snow", snow)).data.materials.append(emission_mat("snow", (0.6, 0.75, 1.0), 1.0))

# ------------------------------------------------------------------ light, world, camera
world = bpy.data.worlds.new("abyss")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (*hexcol("#02040a"), 1)


def area(name, loc, target, energy, size, color):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy, ld.size, ld.color = energy, size, color
    o = link(bpy.data.objects.new(name, ld))
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


area("rim", (1.8, 2.2, 2.4), skull, 1300, 2.5, GLOW)
area("top", (-0.6, -1.2, 4.2), skull, 650, 3.0, hexcol("#9fe6ff"))
area("fill", (-2.5, -3.5, 0.4), skull, 110, 4.0, hexcol("#5f6f9a"))
if not PREVIEW:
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
cam.location = skull + Vector((-1.4, -5.4, -0.35))
look = skull + Vector((0.15, 0.2, -0.65))
cam.rotation_euler = (look - cam.location).to_track_quat("-Z", "Y").to_euler()
cam_d.dof.use_dof = True
cam_d.dof.focus_distance = (skull + fwd * 0.3 - cam.location).length
cam_d.dof.aperture_fstop = 2.4
scene.camera = cam

r = scene.render
r.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 24 if PREVIEW else 96
scene.cycles.use_denoising = True
scene.cycles.volume_step_rate = 2.0
r.resolution_x = r.resolution_y = 512 if PREVIEW else 1024
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
r.filepath = OUT
bpy.ops.render.render(write_still=True)
print("RENDERED", OUT)
