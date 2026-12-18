# Prison models (December 2026), made with Blender as a Python module (pip install bpy):
#   python tools/blender/prison.py assets/models/sculta
# Writes cp_prison.glb (the centerpiece) and the Prison props: wall_chains, straw_pallet, bucket, chain_post, stocks.
# Same conventions as the Sculta scripts: Z up, 1 unit = 1 tile, origin on the floor at the tile's middle, a wall prop's
# front faces -y (its back goes against the wall). Colours are written as authored (sRGB) and stored linear, as Sculta does,
# so cpMat/scMerge get the authored values back. Node names drive animation in the game (CP_ANIM): "grand", "sway", "flick".
import bpy, bmesh, math, sys, os, random
from mathutils import Vector, Matrix

OUT = sys.argv[-1] if len(sys.argv) > 1 and not sys.argv[-1].endswith(".py") else "assets/models/sculta"
MATS = {}

def lin(c): return tuple(((v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c)

def mat(name, col, glow=False):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); pass
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = lin(col) + (1,)
    b.inputs["Roughness"].default_value = 0.9
    if glow:
        b.inputs["Emission Color"].default_value = lin(col) + (1,)
        b.inputs["Emission Strength"].default_value = 1.0
    MATS[name] = m; return m

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); MATS.clear()

def finish(o, m, smooth=True, parent=None):
    o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = smooth
    if parent: o.parent = parent
    return o

def empty(name, loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None); e.location = loc; bpy.context.scene.collection.objects.link(e)
    if parent: e.parent = parent
    return e

def mesh_from_bm(bm, name):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o

def box(sx, sy, sz, loc, m, rot=(0, 0, 0), parent=None, smooth=False):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(rot[0], 3, "X") @ Matrix.Rotation(rot[1], 3, "Y") @ Matrix.Rotation(rot[2], 3, "Z"), verts=bm.verts)
    bmesh.ops.translate(bm, vec=loc, verts=bm.verts)
    return finish(mesh_from_bm(bm, "box"), m, smooth, parent)

def tube(p0, p1, r, m, segs=6, r1=None, parent=None, smooth=True, cap=True):
    """a tapered cylinder between two points"""
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0; L = d.length
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=cap, segments=segs, radius1=r, radius2=r if r1 is None else r1, depth=L)
    bmesh.ops.translate(bm, vec=(0, 0, L / 2), verts=bm.verts)
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=q.to_matrix(), verts=bm.verts)
    bmesh.ops.translate(bm, vec=p0, verts=bm.verts)
    return finish(mesh_from_bm(bm, "tube"), m, smooth, parent)

def blob(r, loc, m, scale=(1, 1, 1), subdiv=1, parent=None, jitter=0.0, seed=0):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=r)
    rnd = random.Random(seed)
    for v in bm.verts:
        v.co = Vector((v.co.x * scale[0], v.co.y * scale[1], v.co.z * scale[2])) * (1 + (rnd.random() - 0.5) * jitter)
    bmesh.ops.translate(bm, vec=loc, verts=bm.verts)
    return finish(mesh_from_bm(bm, "blob"), m, True, parent)

def ring(R, r, loc, m, segs=12, rsegs=4, rot=(0, 0, 0), parent=None):
    bm = bmesh.new()
    verts = []
    for i in range(segs):
        a = i / segs * 2 * math.pi; ca, sa = math.cos(a), math.sin(a)
        row = []
        for j in range(rsegs):
            b = j / rsegs * 2 * math.pi
            row.append(bm.verts.new(((R + r * math.cos(b)) * ca, (R + r * math.cos(b)) * sa, r * math.sin(b))))
        verts.append(row)
    for i in range(segs):
        for j in range(rsegs):
            bm.faces.new((verts[i][j], verts[(i + 1) % segs][j], verts[(i + 1) % segs][(j + 1) % rsegs], verts[i][(j + 1) % rsegs]))
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(rot[0], 3, "X") @ Matrix.Rotation(rot[1], 3, "Y") @ Matrix.Rotation(rot[2], 3, "Z"), verts=bm.verts)
    bmesh.ops.translate(bm, vec=loc, verts=bm.verts)
    return finish(mesh_from_bm(bm, "ring"), m, True, parent)

def lathe(profile, m, segs=12, loc=(0, 0, 0), parent=None, smooth=True):
    """profile: [(radius, z), ...] bottom to top, revolved round z"""
    bm = bmesh.new(); rows = []
    for (rr, z) in profile:
        if rr < 1e-4: rows.append([bm.verts.new((0, 0, z))]); continue
        rows.append([bm.verts.new((rr * math.cos(i / segs * 2 * math.pi), rr * math.sin(i / segs * 2 * math.pi), z)) for i in range(segs)])
    for k in range(len(rows) - 1):
        A, B = rows[k], rows[k + 1]
        for i in range(segs):
            if len(A) == 1: bm.faces.new((A[0], B[i], B[(i + 1) % segs]))
            elif len(B) == 1: bm.faces.new((A[i], A[(i + 1) % segs], B[0]))
            else: bm.faces.new((A[i], A[(i + 1) % segs], B[(i + 1) % segs], B[i]))
    if len(rows[0]) > 1: bm.faces.new(list(reversed(rows[0])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.translate(bm, vec=loc, verts=bm.verts)
    return finish(mesh_from_bm(bm, "lathe"), m, smooth, parent)

def chain(pts, m, link=0.035, wire=0.008, parent=None):
    """links along a polyline, each turned 90 degrees from the last"""
    k = 0
    for a, b in zip(pts, pts[1:]):
        a, b = Vector(a), Vector(b); d = b - a; n = max(1, int(d.length / (link * 1.5)))
        for i in range(n):
            p = a + d * ((i + 0.5) / n)
            q = Vector((1, 0, 0)).rotation_difference(d.normalized())
            o = ring(link * 0.5, wire, (0, 0, 0), m, segs=6, rsegs=3, parent=parent)
            o.rotation_mode = "QUATERNION"
            o.rotation_quaternion = q @ (Matrix.Rotation(math.pi / 2 * (k % 2), 4, "X").to_quaternion()) @ Matrix.Rotation(math.pi / 2, 4, "X").to_quaternion()
            o.location = p; k += 1

def export(name):
    path = os.path.join(OUT, name + ".glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", export_yup=True, export_apply=True, export_materials="EXPORT", export_texcoords=False, export_animations=False)
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
    print(name, tris, "triangles", os.path.getsize(path) // 1024, "KB")

# palette: light stones and iron on the dark Prison floor (the owner found dark props read as black blobs)
STONE, STONE2, IRON, IRON2, WOOD, WOODD, ROPE, STRAW, CLOTH = (0.52, 0.5, 0.47), (0.44, 0.42, 0.4), (0.46, 0.47, 0.5), (0.36, 0.37, 0.4), (0.45, 0.31, 0.18), (0.33, 0.22, 0.13), (0.62, 0.5, 0.33), (0.66, 0.55, 0.32), (0.42, 0.32, 0.28)

def cp_prison():
    """The oubliette: a ring of rough stones round a pit with an iron grate and a dim red glow below, a crooked timber gallows
    arm over it with a gibbet cage that sways on its chain, a slop bucket and a stool. Grand: a pair of stocks and an iron brazier."""
    reset(); rnd = random.Random(7)
    st, st2, ir, ir2, wd, wdd = mat("pr_stone", STONE), mat("pr_stone2", STONE2), mat("pr_iron", IRON), mat("pr_iron2", IRON2), mat("pr_wood", WOOD), mat("pr_woodd", WOODD)
    for i in range(9):
        a = i / 9 * 2 * math.pi + rnd.uniform(-0.1, 0.1)
        blob(0.12, (0.4 * math.cos(a), 0.4 * math.sin(a), 0.06), st if i % 2 else st2, scale=(1.25, 0.85, 0.7), jitter=0.25, seed=i)
    lathe([(0.34, 0.005), (0.3, 0.02), (0, 0.02)], mat("pr_pit", (0.06, 0.05, 0.05)), segs=14)
    lathe([(0.2, 0.025), (0, 0.025)], mat("pr_glow", (0.55, 0.13, 0.06), True), segs=10)
    for k in range(5):
        o = -0.24 + k * 0.12
        box(0.62, 0.025, 0.03, (0, o, 0.14), ir); box(0.025, 0.62, 0.03, (o, 0, 0.15), ir2)
    # the gallows: a crooked post, an arm reaching over the pit, a brace
    tube((-0.62, 0.42, 0), (-0.6, 0.4, 1.3), 0.055, wd, segs=7, r1=0.045)
    tube((-0.64, 0.42, 1.25), (0.06, 0.02, 1.31), 0.045, wd, segs=6, r1=0.038)
    tube((-0.6, 0.4, 0.85), (-0.3, 0.24, 1.28), 0.03, wdd, segs=5)
    blob(0.09, (-0.62, 0.42, 0.04), st2, scale=(1.3, 1.3, 0.5), seed=40)
    tube((0.04, 0.03, 1.25), (0.04, 0.03, 1.35), 0.05, ir2, segs=8)  # iron collar on the arm's end
    sw = empty("sway", (0.04, 0.03, 1.27))  # pivot at the arm's end: the cage hangs from here
    chain([(0, 0, 0), (0, 0, -0.2)], ir, link=0.05, wire=0.01, parent=sw)
    cz = -0.2  # cage top, below the pivot
    lathe([(0.17, cz - 0.02), (0.12, cz + 0.04), (0.04, cz + 0.07), (0, cz + 0.08)], ir2, segs=10, parent=sw, smooth=False)
    for i in range(10):
        a = i / 10 * 2 * math.pi
        tube((0.165 * math.cos(a), 0.165 * math.sin(a), cz - 0.5), (0.165 * math.cos(a), 0.165 * math.sin(a), cz - 0.02), 0.011, ir, segs=4, parent=sw)
    for z in (cz - 0.5, cz - 0.25):
        ring(0.165, 0.014, (0, 0, z), ir2, segs=16, rsegs=4, parent=sw)
    lathe([(0.17, cz - 0.53), (0.17, cz - 0.5), (0, cz - 0.5)], ir2, segs=10, parent=sw, smooth=False)
    # a slop bucket and a stool
    lathe([(0.075, 0), (0.09, 0.15), (0.085, 0.16), (0.07, 0.03), (0, 0.03)], wdd, segs=10, loc=(0.12, -0.64, 0))
    ring(0.083, 0.008, (0.12, -0.64, 0.05), ir2, segs=12, rsegs=3); ring(0.088, 0.008, (0.12, -0.64, 0.12), ir2, segs=12, rsegs=3)
    box(0.22, 0.2, 0.04, (-0.48, -0.42, 0.24), wd, rot=(0, 0, 0.3))
    for (dx, dy) in ((-0.08, -0.07), (0.08, -0.07), (-0.08, 0.07), (0.08, 0.07)):
        tube((-0.48 + dx * 1.15, -0.42 + dy * 1.15, 0), (-0.48 + dx, -0.42 + dy, 0.22), 0.016, wdd, segs=5)
    chain([(0.1, -0.5, 0.012), (0.25, -0.58, 0.012), (0.33, -0.5, 0.012)], ir, link=0.04, wire=0.008)
    g = empty("grand")
    # stocks: two posts, a split board with three holes (a pair for the hands, one for the head)
    for x in (-0.24, 0.24): tube((0.7 + x * 0.3, -0.5 + x, 0), (0.7 + x * 0.3, -0.5 + x, 0.62), 0.03, wd, segs=6, parent=g)
    box(0.07, 0.56, 0.08, (0.7, -0.5, 0.48), wd, rot=(0, 0, -0.3), parent=g); box(0.07, 0.56, 0.08, (0.7, -0.5, 0.57), wdd, rot=(0, 0, -0.3), parent=g)
    # an iron brazier on three legs, with flames
    for i in range(3):
        a = i / 3 * 2 * math.pi
        tube((0.72 + 0.12 * math.cos(a), 0.45 + 0.12 * math.sin(a), 0), (0.72 + 0.06 * math.cos(a), 0.45 + 0.06 * math.sin(a), 0.38), 0.012, ir2, segs=4, parent=g)
    lathe([(0.05, 0.36), (0.13, 0.44), (0.12, 0.46), (0, 0.42)], ir, segs=10, loc=(0.72, 0.45, 0), parent=g)
    blob(0.05, (0.72, 0.45, 0.45), mat("pr_coal", (1, 0.42, 0.12), True), scale=(1.6, 1.6, 0.5), seed=50, parent=g)
    fl = empty("flick", (0.72, 0.45, 0.44), parent=g)
    lathe([(0.07, 0), (0.05, 0.12), (0, 0.26)], mat("pr_flame", (1, 0.45, 0.1), True), segs=7, parent=fl)
    export("cp_prison")

def wall_chains():
    """wall prop: an iron plate with two chains hanging from rings, ending in open manacles (front faces -y)"""
    reset(); ir, ir2, st = mat("wc_iron", IRON), mat("wc_iron2", IRON2), mat("wc_stone", STONE2)
    box(0.34, 0.03, 0.1, (0, 0.02, 0.62), ir2)
    for x in (-0.11, 0.11):
        ring(0.03, 0.008, (x, -0.005, 0.6), ir, segs=10, rsegs=3, rot=(math.pi / 2, 0, 0))
        sag = -0.03 if x < 0 else -0.06
        chain([(x, -0.01, 0.57), (x * 0.9, -0.05, 0.38), (x * 0.8 + sag, -0.08, 0.2)], ir, link=0.034, wire=0.008)
        ring(0.045, 0.012, (x * 0.8 + sag, -0.08, 0.17), ir2, segs=12, rsegs=4, rot=(math.pi / 2, 0, 0.4))
    blob(0.06, (0.12, -0.08, 0.03), st, scale=(1.4, 1, 0.6), jitter=0.3, seed=3)
    export("wall_chains")

def straw_pallet():
    """floor: a low plank pallet with a mound of straw and a rumpled blanket"""
    reset(); wd, wdd, sw, cl = mat("sp_wood", WOOD), mat("sp_woodd", WOODD), mat("sp_straw", STRAW), mat("sp_cloth", CLOTH)
    for k in range(4): box(0.15, 0.62, 0.025, (-0.22 + k * 0.148, 0, 0.04), wd if k % 2 else wdd, rot=(0, 0, 0.02 * (k - 1.5)))
    for y in (-0.25, 0.25): box(0.62, 0.05, 0.035, (0, y, 0.015), wdd)
    blob(0.2, (-0.02, 0.05, 0.08), sw, scale=(1.4, 1.5, 0.35), subdiv=2, jitter=0.3, seed=11)
    blob(0.16, (0.06, -0.14, 0.1), cl, scale=(1.5, 1.0, 0.28), subdiv=2, jitter=0.35, seed=12)
    for i in range(6):
        a = i * 1.1; tube((0.3 * math.cos(a) * 0.9, 0.34 * math.sin(a), 0.01), (0.36 * math.cos(a + 0.2), 0.4 * math.sin(a + 0.2), 0.008), 0.006, sw, segs=3, cap=False)
    export("straw_pallet")

def bucket():
    """floor: a wooden slop bucket with iron bands and a rope handle, a ladle beside it"""
    reset(); wd, ir, rp = mat("bk_wood", WOODD), mat("bk_iron", IRON2), mat("bk_rope", ROPE)
    lathe([(0.085, 0), (0.1, 0.2), (0.093, 0.205), (0.08, 0.03), (0, 0.03)], wd, segs=12)
    ring(0.092, 0.009, (0, 0, 0.05), ir, segs=14, rsegs=3); ring(0.099, 0.009, (0, 0, 0.16), ir, segs=14, rsegs=3)
    lathe([(0.085, 0.17), (0, 0.17)], mat("bk_water", (0.18, 0.2, 0.17)), segs=12)
    pts = [(0.098 * math.cos(a), 0.0, 0.2 + 0.1 * math.sin(a)) for a in [i / 6 * math.pi for i in range(7)]]
    for a, b in zip(pts, pts[1:]): tube(a, b, 0.006, rp, segs=4)
    tube((0.16, -0.06, 0.012), (0.3, -0.12, 0.03), 0.009, wd, segs=4); blob(0.03, (0.14, -0.05, 0.02), wd, scale=(1, 1, 0.5), seed=2)
    export("bucket")

def chain_post():
    """floor: a stout weathered post set in a stone foot, an iron ring on it and a chain trailing across the floor"""
    reset(); wd, ir, ir2, st = mat("cp_wood", WOOD), mat("cpo_iron", IRON), mat("cpo_iron2", IRON2), mat("cpo_stone", STONE)
    blob(0.12, (0, 0, 0.03), st, scale=(1.2, 1.2, 0.45), jitter=0.25, seed=5)
    tube((0, 0, 0), (0.02, 0.01, 0.62), 0.055, wd, segs=7, r1=0.045)
    tube((0.02, 0.01, 0.6), (0.02, 0.01, 0.66), 0.05, ir2, segs=8)
    ring(0.06, 0.012, (0, 0, 0.36), ir2, segs=14, rsegs=4)
    ring(0.045, 0.01, (0.06, -0.05, 0.3), ir, segs=10, rsegs=3, rot=(math.pi / 2, 0, 0.7))
    chain([(0.06, -0.05, 0.27), (0.12, -0.12, 0.05), (0.28, -0.2, 0.012), (0.4, -0.12, 0.012)], ir, link=0.04, wire=0.009)
    ring(0.045, 0.012, (0.44, -0.1, 0.012), ir2, segs=12, rsegs=4)
    export("chain_post")

def stocks():
    """floor: a pair of stocks, two posts holding a split board with holes for the head and hands"""
    reset(); wd, wdd, ir = mat("sk_wood", WOOD), mat("sk_woodd", WOODD), mat("sk_iron", IRON2)
    for x in (-0.28, 0.28): tube((x, 0, 0), (x * 0.96, 0, 0.66), 0.035, wd, segs=6)
    box(0.62, 0.07, 0.08, (0, 0, 0.47), wdd); box(0.62, 0.07, 0.08, (0, 0, 0.56), wd)
    for x in (-0.18, 0, 0.18): box(0.06 if x else 0.08, 0.006, 0.06 if x else 0.08, (x, -0.037, 0.515), mat("sk_hole", (0.1, 0.07, 0.05)))
    for x in (-0.3, 0.3): box(0.04, 0.075, 0.03, (x * 0.95, 0, 0.6), ir)
    for x in (-0.3, 0.3): box(0.12, 0.12, 0.03, (x, 0, 0.015), wdd)
    export("stocks")

if __name__ == "__main__":
    for f in (cp_prison, wall_chains, straw_pallet, bucket, chain_post, stocks): f()
