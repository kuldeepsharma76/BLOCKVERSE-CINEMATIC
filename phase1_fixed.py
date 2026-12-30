"""BLOCKVERSE Phase 1: one hero, one environment. blender -b -P phase1.py -- still|anim"""
import bpy, math, random, sys, os
from mathutils import Vector, noise
# GitHub Actions runs this script from the repository root. Use an explicit
# output path so Blender's // path handling cannot silently target elsewhere.
MODE = sys.argv[-1] if sys.argv else "still"
if MODE not in {"still", "anim"}:
    raise ValueError(f"Unsupported mode: {MODE!r}; expected still or anim")
OUT_DIR = os.path.abspath(os.path.join(os.getcwd(), "out"))
os.makedirs(OUT_DIR, exist_ok=True)
random.seed(4)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def link(o): sc.collection.objects.link(o); return o

def mat(name, col, rough=.55, glow=0.0, metal=0.0, bump=0.0, scale=4.0, col2=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    for k, v in (("Base Color", (*col, 1)), ("Roughness", rough), ("Metallic", metal), ("Emission Color", (*col, 1)), ("Emission Strength", glow)):
        b.inputs[k].default_value = v
    if bump or col2:
        tex = nt.nodes.new("ShaderNodeTexNoise"); tex.inputs["Scale"].default_value = scale; tex.inputs["Detail"].default_value = 8
        co = nt.nodes.new("ShaderNodeNewGeometry"); nt.links.new(co.outputs["Position"], tex.inputs["Vector"])
        if col2:
            r = nt.nodes.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].position = .38; r.color_ramp.elements[1].position = .65
            r.color_ramp.elements[0].color = (*col, 1); r.color_ramp.elements[1].color = (*col2, 1)
            nt.links.new(tex.outputs["Fac"], r.inputs["Fac"]); nt.links.new(r.outputs["Color"], b.inputs["Base Color"])
        if bump:
            bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump
            nt.links.new(tex.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m
SKIN = mat("skin", (.72, .36, .17), .48); HAIR = mat("hair", (.075, .022, .008), .32, bump=.15, scale=30)
CLOTH = mat("cloth", (.008, .009, .014), .75, bump=.25, scale=45); BLUE = mat("blue", (.0, .32, 1), .3, 5)
WHITE = mat("white", (.82, .83, .85), .35); EYE = mat("eye", (.018, .006, .003), .08); MOUTH = mat("mouth", (.09, .006, .008), .6)
ROCK = mat("rock", (.07, .065, .085), .85, bump=.8, scale=2.5, col2=(.2, .16, .15))
STONE = mat("stone", (.2, .19, .24), .8, bump=.5, scale=5, col2=(.36, .31, .32))
ROOF = mat("roof", (.025, .045, .15), .5, bump=.3, scale=12); LEAF = mat("leaf", (.018, .09, .015), .65, col2=(.13, .25, .02), scale=1.3)
WOOD = mat("wood", (.12, .045, .012), .7, bump=.5, scale=14); LAMP = mat("lamp", (1, .48, .08), .5, 9)
FALL = mat("fall", (.25, .55, .8), .2, .6, col2=(.95, .98, 1), scale=1.0)

def finish(o, m, smooth=True):
    o.data.materials.append(m)
    if smooth and o.type == "MESH":
        for p in o.data.polygons: p.use_smooth = True
    return o
def box(size, loc, m, r=.15, rot=(0, 0, 0), taper=1.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); o = bpy.context.object
    for v in o.data.vertices:
        k = taper if v.co.z < 0 else 1
        v.co = (v.co.x*size[0]*k, v.co.y*size[1]*k, v.co.z*size[2])
    md = o.modifiers.new("b", "BEVEL"); md.width = min(r, min(size)*.48); md.segments = 6; md.harden_normals = False
    return finish(o, m)
def ball(loc, scale, m, sub=3, rough=0.0):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, location=loc); o = bpy.context.object
    for v in o.data.vertices: v.co *= 1 + rough*noise.fractal(v.co*1.7 + Vector(loc), 1, 2, 4)
    o.scale = scale; return finish(o, m, rough == 0)
def cone(loc, r1, h, m, n=24, r2=0):
    bpy.ops.mesh.primitive_cone_add(vertices=n, radius1=r1, radius2=r2, depth=h, location=loc); return finish(bpy.context.object, m, False)
def tube(pts, r, m, radii=None):
    c = bpy.data.curves.new("t", "CURVE"); c.dimensions = "3D"; c.bevel_depth = r; c.bevel_resolution = 5; c.use_fill_caps = True
    s = c.splines.new("BEZIER"); s.bezier_points.add(len(pts)-1)
    for i, (bp, p) in enumerate(zip(s.bezier_points, pts)):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = "AUTO"; bp.radius = radii[i] if radii else 1
    return finish(link(bpy.data.objects.new("t", c)), m)

# ---- rig: armature, every body part is bound to one bone (faces -Y) ----
arm = link(bpy.data.objects.new("rig", bpy.data.armatures.new("rig"))); bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT"); eb = arm.data.edit_bones
def bone(n, h, t, parent=None):
    b = eb.new(n); b.head, b.tail = h, t
    if parent: b.parent = eb[parent]
bone("hips", (0, 0, 2.3), (0, 0, 2.6)); bone("chest", (0, 0, 2.6), (0, 0, 3.9), "hips"); bone("head", (0, 0, 3.95), (0, 0, 5), "chest")
for s, n in ((-1, "R"), (1, "L")):
    bone("arm"+n, (s*1.0, 0, 3.7), (s*1.15, 0, 2.3), "chest"); bone("leg"+n, (s*.4, 0, 2.3), (s*.75, 0, .1), "hips")
bpy.ops.object.mode_set(mode="OBJECT")
def bind(name, *objs):
    bpy.context.view_layer.update()
    for o in objs:
        w = o.matrix_world.copy(); o.parent = arm; o.parent_type = "BONE"; o.parent_bone = name; o.matrix_world = w

bind("chest", box((1.55, .82, 1.5), (0, 0, 3.15), CLOTH, .3, taper=.86),
     tube([(-.55, -.2, 3.9), (-.4, .42, 4.05), (.4, .42, 4.05), (.55, -.2, 3.9)], .17, CLOTH),
     tube([(0, -.44, 3.72), (0, -.43, 2.5)], .022, BLUE),
     tube([(-.62, -.42, 3.75), (-.34, -.46, 3.2), (-.5, -.41, 2.6)], .035, BLUE), tube([(.62, -.42, 3.75), (.34, -.46, 3.2), (.5, -.41, 2.6)], .035, BLUE),
     tube([(.38, -.47, 3.55), (.54, -.47, 3.37), (.38, -.47, 3.19), (.22, -.47, 3.37), (.38, -.47, 3.55)], .032, BLUE))
bind("hips", box((1.32, .76, .46), (0, 0, 2.3), CLOTH, .16))
for s, n in ((-1, "R"), (1, "L")):
    top, foot = Vector((s*.4, 0, 2.3)), Vector((s*.75, 0, .45)); d = foot-top; tilt = (0, -math.atan2(d.x, -d.z), 0)
    bind("leg"+n, box((.66, .72, d.length+.15), (top+foot)/2, CLOTH, .24, tilt, .88),
         tube([top+Vector((s*.34, -.2, 0)), foot+Vector((s*.3, -.2, .1))], .028, BLUE),
         box((.78, 1.18, .38), (s*.77, -.18, .36), CLOTH, .18), box((.82, 1.24, .17), (s*.77, -.19, .13), WHITE, .08),
         box((.8, .5, .2), (s*.77, -.56, .3), WHITE, .1), tube([(s*.45, -.77, .42), (s*.77, -.8, .48), (s*1.09, -.77, .42)], .028, BLUE))
    a, b = Vector((s*1.05, 0, 3.6)), Vector((s*1.2, 0, 2.45))
    bind("arm"+n, box((.56, .64, 1.35), (a+b)/2+Vector((0, 0, .05)), CLOTH, .24, (0, -s*.13, 0)),
         box((.5, .56, .5), (s*1.23, 0, 2.18), SKIN, .2), box((.6, .68, .14), (s*1.2, 0, 2.48), BLUE, .05, (0, -s*.13, 0)))

H = [box((1.32, 1.14, 1.18), (0, 0, 4.55), SKIN, .42)]
for s in (-1, 1):
    H += [ball((s*.29, -.565, 4.58), (.14, .05, .17), EYE), ball((s*.29+.045, -.615, 4.65), (.04, .02, .045), WHITE),
          tube([(s*.1, -.6, 4.8), (s*.3, -.62, 4.88), (s*.5, -.58, 4.86)], .042, HAIR, (.8, 1.2, .5))]
H += [tube([(-.29, -.58, 4.3), (-.08, -.6, 4.17), (.17, -.6, 4.19), (.34, -.58, 4.36)], .065, MOUTH, (.3, 1.2, 1.2, .3)),
      tube([(-.2, -.645, 4.265), (.02, -.66, 4.23), (.24, -.645, 4.28)], .026, WHITE),
      box((1.4, 1.1, .5), (0, .1, 5.05), HAIR, .24), box((1.38, .4, .9), (0, .45, 4.75), HAIR, .18)]
for i in range(70):   # swept, tapered locks
    u, v = random.uniform(-1, 1), random.uniform(-1, 1)
    root = Vector((u*.62, v*.5+.08, 5.18+.12*(1-u*u)))
    front = v < -.35
    mid = root + Vector((u*.18+.14, -.3 if front else v*.2, .28 if not front else .14))
    tip = mid + Vector((u*.14+.24, -.16 if front else v*.2+.08, -.34 if front else random.uniform(-.12, .28)))
    H.append(tube([root, mid, tip], random.uniform(.1, .15), HAIR, (1, .75, .03)))
bind("head", *H)

# pose: confident stance, right arm points at camera; keys give breathing and a head turn
pb = arm.pose.bones
for p in pb: p.rotation_mode = "XYZ"
def key(n, f, rot): pb[n].rotation_euler = rot; pb[n].keyframe_insert("rotation_euler", frame=f)
for f, k in ((1, 0), (24, 1), (48, 0), (72, 1)):
    key("chest", f, (.025*k-.04, 0, 0)); key("head", f, (-.02*k, .1-.07*k, .03*k)); key("armL", f, (.05*k, 0, -.12))
    bpy.context.view_layer.update()
    want = Vector((-.28, -1, .12)).normalized()          # arm direction in world space
    rest = arm.data.bones["armR"].matrix_local.to_3x3()
    q = (rest @ Vector((0, 1, 0))).rotation_difference(want)
    key("armR", f, (rest.inverted() @ q.to_matrix() @ rest).to_euler())

# ---- world: hero rock, cliffs, waterfall, castle, foliage, lantern ----
ball((0, .4, -1.75), (3.6, 2.8, 1.75), ROCK, 6, .22)
box((2.4, 1.7, .3), (0, -.05, -.14), ROCK, .12)
box((200, 200, 1), (0, 60, -16), mat("land", (.02, .07, .03), .9, col2=(.09, .13, .04), scale=.15), 0)
for x, y, z, sx, sz in ((-17, 30, -5, 8, 11), (-9, 40, -6, 7, 12), (2, 46, -6, 11, 13), (16, 34, -6, 7, 12), (23, 30, -4, 6, 14)):
    ball((x, y, z), (sx, 6, sz), ROCK, 6, .28)
    for i in range(14): ball((x+random.uniform(-.8, .8)*sx, y-random.uniform(1, 4), z+sz*random.uniform(.75, 1.05)), (1.3, 1.3, 1.1), LEAF, 4, .5)
for i in range(11):
    x = 13.5+random.uniform(-1.1, 1.1); tube([(x, 27.3, 6), (x+.1, 26.6, 0), (x+.2, 26.2, -12)], random.uniform(.12, .42), FALL)
for i in range(30): ball((13.5+random.uniform(-3, 3), 26, -10+random.uniform(-1, 1)), (1, .7, .6), FALL, 3, .6)
def tower(x, y, z, r, h):
    cone((x, y, z+h/2), r, h, STONE, 24, r*.94); cone((x, y, z+h+r*1.6), r*1.35, r*3.2, ROOF)
    cone((x, y, z+h), r*1.18, .35, STONE, 24, r*1.18)
    for k in range(3): box((r*.28, .2, r*.6), (x, y-r, z+h*(.35+.22*k)), LAMP, .08)
for x, y, h, r in ((-6, 42, 8, 1.2), (-2.5, 44, 12, 1.5), (1.5, 43, 17, 1.9), (5.5, 44, 11, 1.4), (9, 42, 7, 1.1), (-9, 41, 5, 1), (-.8, 41, 9, .8), (4, 41, 8, .8)):
    tower(x, y, 6, r, h)
box((17, 3, 6), (0, 43, 8), STONE, .3); box((3, .4, 4), (1.2, 41.4, 7), LAMP, 1.4)
for i in range(18): box((.55, .2, 1), (-7.5+i*.9, 41.4, 9.4), LAMP if i % 3 else STONE, .25)
def tree(x, y, z, k):
    cone((x, y, z+k*.6), k*.16, k*1.2, WOOD, 8, k*.1)
    for i in range(5): cone((x, y, z+k*(1.1+i*.38)), k*(.8-i*.13), k*.75, LEAF, 11)
for i in range(70):
    x = random.choice((-1, 1))*random.uniform(5, 22); tree(x, random.uniform(12, 30), -9+random.uniform(-2, 3), random.uniform(1.6, 3.2))
for i in range(420):   # bushes and grass around the hero rock
    a = random.uniform(0, 6.28); x, y = math.cos(a)*random.uniform(1.8, 3.4), .4+math.sin(a)*random.uniform(1.4, 2.6)
    cone((x, y, -.55+random.random()*.3), .035, random.uniform(.25, .65), LEAF, 5)
for x in (-3, 2.9, -3.4):
    for i in range(30): ball((x+random.uniform(-.6, .6), 1+random.uniform(-.6, .6), -.6+random.uniform(0, .7)), (.2, .2, .13), LEAF, 2, .6)
box((.24, .24, 4.6), (-2.7, 1.4, 1.5), WOOD, .05); box((1.3, .2, .2), (-2.15, 1.4, 3.6), WOOD, .05)
box((.42, .42, .6), (-1.65, 1.4, 3.05), LAMP, .08); box((.62, .62, .14), (-1.65, 1.4, 3.42), WOOD, .04)

# ---- sky, sunset sun, blue fill, camera ----
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; nt = w.node_tree; N = nt.nodes.new
co = N("ShaderNodeTexCoord"); sep = N("ShaderNodeSeparateXYZ"); nt.links.new(co.outputs["Generated"], sep.inputs[0])
def ramp(stops, src):
    r = N("ShaderNodeValToRGB"); e = r.color_ramp.elements
    for i, (p, c) in enumerate(stops):
        el = e[i] if i < 2 else e.new(p); el.position = p; el.color = (*c, 1)
    nt.links.new(src, r.inputs["Fac"]); return r.outputs["Color"]
sky = ramp(((0, (.9, .36, .2)), (.22, (.45, .3, .5)), (.6, (.035, .09, .36))), sep.outputs["Z"])
nz = N("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.2; nz.inputs["Detail"].default_value = 12; nz.inputs["Roughness"].default_value = .65
mp = N("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 1, 2.6); nt.links.new(co.outputs["Generated"], mp.inputs[0]); nt.links.new(mp.outputs[0], nz.inputs["Vector"])
mix = N("ShaderNodeMixRGB"); nt.links.new(ramp(((.5, (0, 0, 0)), (.68, (1, 1, 1))), nz.outputs["Fac"]), mix.inputs[0])
nt.links.new(sky, mix.inputs[1]); mix.inputs[2].default_value = (1.3, .66, .4, 1)
nt.links.new(mix.outputs[0], nt.nodes["Background"].inputs[0]); nt.nodes["Background"].inputs[1].default_value = .85
def light(kind, loc, col, power, size=None, aim=(0, 0, 3)):
    l = bpy.data.lights.new("l", kind); l.color, l.energy = col, power
    if size: l.size = size
    o = link(bpy.data.objects.new("l", l)); o.location = loc; o.rotation_euler = (Vector(aim)-Vector(loc)).to_track_quat("-Z", "Y").to_euler()
light("SUN", (20, -6, 14), (1, .58, .28), 4.2)
light("AREA", (-8, -7, 5), (.18, .35, 1), 500, 6); light("AREA", (3.5, 4, 6), (1, .5, .2), 700, 2.5)
light("AREA", (1.5, -7, 3), (1, .82, .68), 160, 4); light("POINT", (-1.65, 1, 3), (1, .5, .1), 90)
cam = bpy.data.cameras.new("c"); cam.lens = 38; co_ = link(bpy.data.objects.new("c", cam)); sc.camera = co_
aim = link(bpy.data.objects.new("aim", None)); aim.location = (0, 0, 3.6)
c = co_.constraints.new("TRACK_TO"); c.target = aim; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
cam.dof.use_dof = True; cam.dof.focus_object = H[0]; cam.dof.aperture_fstop = .5
for f, p in ((1, (2.3, -12.6, .9)), (72, (.7, -10.8, 1.2))): co_.location = p; co_.keyframe_insert("location", frame=f)

r = sc.render; r.engine = "CYCLES"; sc.cycles.use_denoising = True
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
sc.frame_start, sc.frame_end, r.fps = 1, 72, 24
if MODE == "anim":
    r.resolution_x, r.resolution_y, sc.cycles.samples = 540, 960, 24
    r.image_settings.file_format = "FFMPEG"; r.ffmpeg.format = "MPEG4"; r.ffmpeg.codec = "H264"
    r.filepath = os.path.join(OUT_DIR, "phase1.mp4"); bpy.ops.render.render(animation=True)
else:
    r.resolution_x, r.resolution_y, sc.cycles.samples = 720, 1280, 32
    for name, frame, loc, at, lens in (("hero", 48, None, None, 38), ("face", 24, (.9, -6.5, 4.3), (0, 0, 4.4), 70)):
        sc.frame_set(frame); cam.lens = lens
        if loc: co_.animation_data_clear(); co_.location = loc; aim.location = at
        r.filepath = os.path.join(OUT_DIR, f"{name}.png"); bpy.ops.render.render(write_still=True)
