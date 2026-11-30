"""钟表店密室 0.7.0 (PICO 1130: 「部分场景的视觉表现还可以更真实，比如选齿轮的场景」): the music box's three gears
and the pinion they drive, as real wheels — cut teeth, a rim, spokes, a hub with its boss — in lathe-turned brass.

blender -b --factory-startup -P tools/build_gears.py -- <brass.jpg> <out dir>

All of one module (5 mm), so they mesh: the big wheel 30 teeth (pitch radius 75 mm), the middle 22 (55 mm), the small
15 (37.5 mm), the pinion 10 (25 mm). The axis is Blender's z (glTF y); tooth 0 points along +x. Sizes are the game's
(render.RoomView.GEAR_R): nothing is scaled when it is put on the spindle."""
import bpy, bmesh, math, os, sys
a = sys.argv[sys.argv.index("--") + 1:]
tex, out = a[0], a[1]
M = 0.005

def brass():
    m = bpy.data.materials.new("brass_turned")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    t = m.node_tree.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(tex)
    m.node_tree.links.new(t.outputs[0], b.inputs["Base Color"])
    b.inputs["Metallic"].default_value = 0.95
    b.inputs["Roughness"].default_value = 0.34
    # A share of its own colour as light: the workshop is dim at night, and the gears must still read as brass.
    m.node_tree.links.new(t.outputs[0], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 0.28
    return m

def outline(n, rp):
    """The teeth, counter-clockwise: per tooth root, flank, tip, tip, flank, root (angles as shares of the pitch)."""
    rr, ra = rp - 1.15 * M, rp + 0.9 * M
    pitch = 2 * math.pi / n
    pts = []
    for i in range(n):
        c = i * pitch
        for share, r in ((-0.40, rr), (-0.29, rr + 0.25 * M), (-0.235, rp), (-0.15, ra - 0.12 * M), (-0.10, ra), (0.10, ra), (0.15, ra - 0.12 * M), (0.235, rp), (0.29, rr + 0.25 * M), (0.40, rr)):
            ang = c + share * pitch
            pts.append((r * math.cos(ang), r * math.sin(ang)))
    return pts

def ring(bm, outer, r_in, z0, z1, chamfer=0.0006):
    """The toothed rim: between the teeth's outline and a circle of radius [r_in], from [z0] to [z1], its edges eased."""
    n = len(outer)
    def loop(scale_outer, z):
        o = [bm.verts.new((x * scale_outer, y * scale_outer, z)) for x, y in outer]
        return o
    inner_pts = [(r_in * math.cos(math.atan2(y, x)), r_in * math.sin(math.atan2(y, x))) for x, y in outer]
    ra = max(math.hypot(x, y) for x, y in outer)
    k = (ra - chamfer) / ra
    ot0, ot1 = loop(k, z0), loop(1.0, z0 + chamfer)
    ot2, ot3 = loop(1.0, z1 - chamfer), loop(k, z1)
    ib = [bm.verts.new((x, y, z0)) for x, y in inner_pts]
    it = [bm.verts.new((x, y, z1)) for x, y in inner_pts]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([ot0[i], ot0[j], ot1[j], ot1[i]])
        bm.faces.new([ot1[i], ot1[j], ot2[j], ot2[i]])
        bm.faces.new([ot2[i], ot2[j], ot3[j], ot3[i]])
        bm.faces.new([ot3[i], ot3[j], it[j], it[i]])       # top
        bm.faces.new([ib[i], ib[j], ot0[j], ot0[i]])       # bottom
        bm.faces.new([it[i], it[j], ib[j], ib[i]])         # inner wall

def lathe(bm, profile, seg=40):
    rings = []
    for s in range(seg):
        th = 2 * math.pi * s / seg
        rings.append([bm.verts.new((r * math.cos(th), r * math.sin(th), z)) for r, z in profile])
    n = len(profile)
    for s in range(seg):
        ra_, rb = rings[s], rings[(s + 1) % seg]
        for i in range(n):
            j = (i + 1) % n
            if profile[i][0] < 1e-9 and profile[j][0] < 1e-9:
                continue
            bm.faces.new([ra_[i], rb[i], rb[j], ra_[j]])

def spoke(bm, ang, r0, r1, w0, w1, z0, z1):
    c, s = math.cos(ang), math.sin(ang)
    def p(r, w, z):
        return (r * c - w * s, r * s + w * c, z)
    v = [bm.verts.new(q) for q in (p(r0, -w0, z0), p(r1, -w1, z0), p(r1, w1, z0), p(r0, w0, z0), p(r0, -w0, z1), p(r1, -w1, z1), p(r1, w1, z1), p(r0, w0, z1))]
    for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        bm.faces.new([v[i] for i in f])

def wheel(name, n, spokes, t, arbor=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mat = brass()
    rp = M * n / 2
    rr = rp - 1.15 * M
    ra = rp + 0.9 * M
    bm = bmesh.new()
    solid = spokes == 0
    r_in = 0.004 if solid else rr - 0.0065
    ring(bm, outline(n, rp), r_in, -t / 2, t / 2)
    hub = max(0.0085, rp * 0.2)
    if not solid:
        for k in range(spokes):
            ang = 2 * math.pi * (k + 0.5) / spokes
            spoke(bm, ang, hub * 0.8, r_in + 0.0015, rp * 0.105, rp * 0.075, -t * 0.36, t * 0.36)
        # A ring of light relief inside the rim, as on a turned wheel.
        lathe(bm, [(r_in, -t * 0.5), (r_in + 0.0022, -t * 0.5), (r_in + 0.0022, t * 0.5), (r_in, t * 0.5)], 48)
    # The hub: a boss both sides, eased, with the square of the arbor showing on top.
    lathe(bm, [(0.0, -t * 0.85), (hub * 0.85, -t * 0.85), (hub, -t * 0.7), (hub, t * 0.7), (hub * 0.85, t * 0.85), (0.0, t * 0.85)], 32)
    q = hub * 0.42
    sq = [bm.verts.new(p) for p in ((-q, -q, t * 0.85), (q, -q, t * 0.85), (q, q, t * 0.85), (-q, q, t * 0.85), (-q, -q, t * 1.05), (q, -q, t * 1.05), (q, q, t * 1.05), (-q, q, t * 1.05))]
    for f in ((4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        bm.faces.new([sq[i] for i in f])
    if arbor:
        lathe(bm, [(0.0, arbor[0]), (0.0032, arbor[0]), (0.0032, arbor[1]), (0.0, arbor[1])], 16)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    uv = bm.loops.layers.uv.new("UV")
    for f in bm.faces:
        for l in f.loops:
            c = l.vert.co
            l[uv].uv = (0.5 + c.x / (2.2 * ra) + c.z * 2.0, 0.5 + c.y / (2.2 * ra) + c.z * 2.0)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = False
    path = os.path.join(out, name + ".glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", export_yup=True, export_image_format="JPEG", export_jpeg_quality=88)
    print("wrote", path, len(me.polygons), "faces, pitch radius", rp)

wheel("gear_l", 30, 6, 0.009)
wheel("gear_m", 22, 5, 0.009)
wheel("gear_s", 15, 4, 0.009)
wheel("pinion", 10, 0, 0.011, arbor=(-0.05, 0.035))
