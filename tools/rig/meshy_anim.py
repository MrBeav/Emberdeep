# Emberdeep: shrink and animate a Meshy-rigged creature. Blender as a Python module (pip install bpy).
# python anim.py <kind> <in.glb> <out.glb>   kind: scuttler gnarl cinderwisp mothwitch gravewight cindermonk bonewarden ashdrake
import bpy, sys, math
from mathutils import Vector, Quaternion, Matrix
KIND, SRC, OUT = sys.argv[-3:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
ao = [o for o in bpy.context.scene.objects if o.type == 'ARMATURE'][0]
me = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
arm = ao.data
# ---- shrink the mesh (collapse keeps the skin weights)
bpy.context.view_layer.objects.active = me; me.select_set(True)
tris = sum(len(p.vertices) - 2 for p in me.data.polygons)
dm = me.modifiers.new('dec', 'DECIMATE'); dm.ratio = min(1, 6000 / tris)
while me.modifiers[0] != dm: bpy.ops.object.modifier_move_up(modifier='dec')
bpy.ops.object.modifier_apply(modifier='dec')
print('tris', tris, '->', sum(len(p.vertices) - 2 for p in me.data.polygons))
# ---- old clips: keep Meshy's walk, drop the rest
keep = None
for a in list(bpy.data.actions):
    if a.name.lower().startswith('walking'): keep = a
    else: bpy.data.actions.remove(a)
if ao.animation_data:
    for t in list(ao.animation_data.nla_tracks): ao.animation_data.nla_tracks.remove(t)
    ao.animation_data.action = None
B = arm.bones; PB = ao.pose.bones
AW = ao.matrix_world.to_quaternion(); ASC = ao.matrix_world.to_scale()[0]
def W(b): return ao.matrix_world @ B[b].head_local
def chain(b, stop=None):
    out = [b]
    while True:
        ch = [c for c in B[out[-1]].children if c.name != stop]
        if len(ch) != 1: break
        out.append(ch[0].name)
    return out
# ---- roles
R = {}
names = set(B.keys())
pre = 'mixamorig:' if 'mixamorig:Hips' in names else ''
if pre + 'Hips' in names:
    n = lambda s: pre + s
    R['hips'] = n('Hips')
    sp = [c.name for c in B[n('Hips')].children if 'Spine' in c.name][0]
    spine = [sp]
    while True:
        ch = [c.name for c in B[spine[-1]].children if 'Spine' in c.name]
        if not ch: break
        spine.append(ch[0])
    R['spine'] = spine
    neck = [c.name for c in B[spine[-1]].children if 'eck' in c.name][0]
    R['neck'] = [neck]; R['head'] = [c.name for c in B[neck].children if 'Head' in c.name][0]
    for s, side in (('L', 'Left'), ('R', 'Right')):
        R['arm' + s] = [n(side + 'Shoulder'), n(side + 'Arm'), n(side + 'ForeArm'), n(side + 'Hand')]
        R['leg' + s] = [n(side + 'UpLeg'), n(side + 'Leg'), n(side + 'Foot')]
else:
    MAP = {
     'gravewight': dict(hips='Bone_000', spine=['Bone_001', 'Bone_005', 'Bone_004', 'Bone_003', 'Bone_002'], neck=['Bone_018'], head='Bone_017',
        armL=['Bone_028', 'Bone_027', 'Bone_026', 'Bone_025'], armR=['Bone_023', 'Bone_022', 'Bone_021', 'Bone_020'],
        legL=['Bone_015', 'Bone_014', 'Bone_013'], legR=['Bone_010', 'Bone_009', 'Bone_008']),
     'cinderwisp': dict(hips='Bone_000', spine=['Bone_009', 'Bone_008', 'Bone_007', 'Bone_006'], neck=['Bone_017'], head='Bone_016',
        armL=['Bone_021', 'Bone_021', 'Bone_020', 'Bone_019'], armR=['Bone_025', 'Bone_025', 'Bone_024', 'Bone_023'],
        tails=[['Bone_001', 'Bone_005', 'Bone_004'], ['Bone_014', 'Bone_013', 'Bone_012']]),
     'ashdrake': dict(hips='Bone_000', hip2='Bone_001', spine=['Bone_015', 'Bone_014', 'Bone_013', 'Bone_012'],
        neck=['Bone_028', 'Bone_027', 'Bone_026', 'Bone_025'], head='Bone_024',
        legL=['Bone_006', 'Bone_005', 'Bone_004'], legR=['Bone_011', 'Bone_010', 'Bone_009'],
        frontL=['Bone_033', 'Bone_032', 'Bone_031'], frontR=['Bone_038', 'Bone_037', 'Bone_036'],
        wingL=['Bone_041', 'Bone_040', 'Bone_039'], wingR=['Bone_044', 'Bone_043', 'Bone_042'],
        tails=[['Bone_022', 'Bone_021', 'Bone_020', 'Bone_019', 'Bone_018']]),
    }
    R = MAP[KIND]
# which side is "left": +X in Blender is the creature's left when it faces -Y
SIDE = {}
for k in ('armL', 'armR', 'legL', 'legR', 'frontL', 'frontR', 'wingL', 'wingR'):
    if k in R:
        for b in R[k]: SIDE[b] = 1 if W(R[k][-1]).x > 0 else -1
HH = W(R['hips']).z  # hip height, to scale moves
print('hips height', round(HH, 3), 'roles', {k: v for k, v in R.items() if k in ('hips', 'head')})
AX = {'x': Vector((1, 0, 0)), 'y': Vector((0, 1, 0)), 'z': Vector((0, 0, 1))}
def restq(b): return (AW @ B[b].matrix_local.to_quaternion()).normalized()
def lq(b, rots):
    Q = Quaternion()
    s = SIDE.get(b, 1)
    for a, d in rots:
        Q = Quaternion(AX[a], math.radians(d * (s if a != 'x' else 1))) @ Q
    M = restq(b)
    return M.inverted() @ Q @ M
def pose_set(P):
    rot = {}
    def add(b, r): rot.setdefault(b, []).extend(r)
    for k, v in P.items():
        if k == 'loc': continue
        if '.' in k:                       # role.index  e.g. arm*.1  (* = both sides, R mirrored)
            role, i = k.split('.'); i = int(i)
            for s in ('L', 'R') if '*' in role else (role[-1],):
                rr = role.replace('*', s)
                if rr in R and i < len(R[rr]): add(R[rr][i], v)
        elif k in ('spine', 'neck'):
            for b in R.get(k, []): add(b, [(a, d / len(R[k])) for a, d in v])
        elif k == 'tail':
            for c in R.get('tails', []):
                for j, b in enumerate(c): add(b, [(a, d) for a, d in v])
        elif k in R and isinstance(R[k], str): add(R[k], v)
    return rot
def make(name, frames, fn, loop=True):
    act = bpy.data.actions.new(name); act.use_fake_user = True
    ao.animation_data_create(); ao.animation_data.action = act
    for f in range(frames + 1):
        t = f / frames; P = fn(t); rot = pose_set(P)
        for p in PB:
            p.rotation_mode = 'QUATERNION'
            p.rotation_quaternion = lq(p.name, rot.get(p.name, [])); p.location = (0, 0, 0)
            p.keyframe_insert('rotation_quaternion', frame=f + 1)
        d = Vector(P.get('loc', (0, 0, 0))) * HH
        hp = PB[R['hips']]; hp.location = restq(R['hips']).inverted() @ d / ASC
        hp.keyframe_insert('location', frame=f + 1)
    tr = ao.animation_data.nla_tracks.new(); tr.name = name; tr.strips.new(name, 1, act); ao.animation_data.action = None
S = math.sin; C = math.cos; TAU = 2 * math.pi
def swing(t, up=0.6, hit=0.15):
    return t / up if t < up else max(0, 1 - (t - up) / hit)
def ease(t): t = max(0, min(1, t)); return t * t * (3 - 2 * t)
QUAD = KIND == 'ashdrake'
FLOAT = KIND in ('cinderwisp',)
# ---- clips
def idle(t):
    b = S(t * TAU)
    P = {'spine': [('x', 3 * b)], 'neck': [('x', -2 * b), ('z', 5 * S(t * TAU + 1))], 'head': [('x', -2 * b)],
         'arm*.1': [('x', -3 * b)], 'arm*.2': [('x', -6 - 3 * b)], 'tail': [('z', 6 * S(t * TAU - 0.5))],
         'wing*.0': [('y', 4 * b)], 'wing*.1': [('y', 3 * b)], 'loc': (0, 0, (0.06 * b) if FLOAT else -0.008 * (1 + b))}
    if QUAD: P.update({'neck': [('x', 4 * b), ('z', 8 * S(t * TAU + 1))]})
    return P
def walk(t):
    a = S(t * TAU); c = C(t * TAU)
    if FLOAT:
        return {'spine': [('x', -8)], 'arm*.1': [('x', 15 + 6 * a), ('y', -10)], 'arm*.2': [('x', -10)], 'tail': [('x', 18 + 8 * a), ('z', 10 * c)],
                'neck': [('x', 5)], 'loc': (0, 0, 0.05 * a)}
    if QUAD:
        return {'legL.0': [('x', -25 * a)], 'legR.0': [('x', 25 * a)], 'legL.1': [('x', 20 * max(0, c))], 'legR.1': [('x', 20 * max(0, -c))],
                'frontL.0': [('x', 25 * a)], 'frontR.0': [('x', -25 * a)], 'frontL.1': [('x', -20 * max(0, -c))], 'frontR.1': [('x', -20 * max(0, c))],
                'spine': [('z', 6 * a)], 'neck': [('z', -6 * a), ('x', 3 * abs(a))], 'tail': [('z', -8 * a)],
                'wing*.0': [('y', 6 * abs(a))], 'loc': (0, 0, 0.03 * abs(S(t * TAU)))}
    return {'hips': [('z', 6 * a)], 'spine': [('x', -6), ('z', -5 * a)], 'neck': [('x', 4)],
            'legL.0': [('x', -28 * a)], 'legR.0': [('x', 28 * a)], 'legL.1': [('x', 30 * max(0, c))], 'legR.1': [('x', 30 * max(0, -c))],
            'legL.2': [('x', 10 * a)], 'legR.2': [('x', -10 * a)],
            'armL.1': [('x', 22 * a)], 'armR.1': [('x', -22 * a)], 'arm*.2': [('x', -15)], 'tail': [('z', -10 * a)],
            'loc': (0, 0, 0.025 * abs(S(t * TAU)) - 0.012)}
def attack(t):
    s = swing(min(1, t * 1.1)); r = 1 - s
    if QUAD:
        return {'neck': [('x', 25 * s - 30 * r)], 'head': [('x', -10 * r)], 'spine': [('x', 5 * s)], 'wing*.0': [('y', -20 * s + 15 * r)], 'tail': [('z', 10 * s)]}
    return {'spine': [('z', -20 * s + 25 * r), ('x', -8)], 'armR.1': [('x', -110 * s - 30 * r), ('y', -25 * s)], 'armR.2': [('x', -40 * s)],
            'armL.1': [('x', -30)], 'armL.2': [('x', -30)], 'neck': [('x', 5)]}
def death(t):
    e = ease(t / 0.7)
    if QUAD:
        return {'hips': [('y', 75 * e)], 'neck': [('x', 25 * e), ('z', 20 * e)], 'leg*.0': [('x', -20 * e)], 'front*.0': [('x', 20 * e)],
                'wing*.0': [('y', 30 * e)], 'tail': [('z', 8 * e)], 'loc': (0, 0, -0.62 * e)}
    return {'hips': [('x', 80 * e)], 'spine': [('x', 8 * e)], 'neck': [('x', 20 * e)], 'arm*.1': [('x', -30 * e)],
            'leg*.0': [('x', -40 * e)], 'leg*.1': [('x', 30 * e)], 'tail': [('x', -20 * e)], 'loc': (0, 0.1 * e, -0.7 * e if not FLOAT else -0.5 * e)}
def slam(t):  # GroundSlam: both fists overhead, then smash down in a crouch
    s = swing(t, 0.55, 0.12); r = 1 - s
    return {'spine': [('x', 10 * s - 30 * r)], 'arm*.1': [('x', -160 * s - 60 * r)], 'arm*.2': [('x', -20 * s)], 'neck': [('x', 10 * r)],
            'leg*.0': [('x', -30 * r)], 'leg*.1': [('x', 40 * r)], 'loc': (0, 0, -0.12 * r)}
def burst(t):  # FireBurst: gather, then fling the arms wide
    s = ease(t / 0.45) if t < 0.45 else 1 - ease((t - 0.45) / 0.15); r = ease((t - 0.45) / 0.15) * (1 - ease((t - 0.75) / 0.25))
    return {'spine': [('x', -15 * s + 10 * r)], 'arm*.1': [('x', -40 * s - 60 * r), ('y', 20 * s - 70 * r)], 'arm*.2': [('x', -60 * s)], 'tail': [('x', 25 * r)],
            'neck': [('x', 15 * s - 15 * r)], 'loc': (0, 0, 0.08 * r)}
def dust(t):  # SleepDust: arms sweep out in a slow wave
    a = S(t * TAU)
    return {'spine': [('z', 15 * a)], 'arm*.1': [('x', -70), ('y', -40 + 20 * a)], 'arm*.2': [('x', -20 + 15 * a)], 'arm*.3': [('x', 20 * a)], 'neck': [('z', -10 * a)]}
def drain(t):  # SoulDrain: lean in, claws reaching forward, shaking
    e = ease(t / 0.3) * (1 - ease((t - 0.8) / 0.2)); j = S(t * 40) * 3
    return {'spine': [('x', -25 * e)], 'arm*.1': [('x', (-85 + j) * e), ('y', -10 * e)], 'arm*.2': [('x', -10 * e)], 'arm*.3': [('x', 25 * e)], 'neck': [('x', 15 * e)]}
def kindle(t):  # Kindle: palms raised to the sky
    e = ease(t / 0.35) * (1 - ease((t - 0.8) / 0.2))
    return {'spine': [('x', 12 * e)], 'arm*.1': [('x', -150 * e), ('y', -20 * e)], 'arm*.2': [('x', -15 * e)], 'neck': [('x', -25 * e)], 'loc': (0, 0, 0.03 * e)}
def guard(t):  # BoneGuard: arms crossed in front, braced
    e = ease(t / 0.25) * (1 - ease((t - 0.8) / 0.2))
    return {'spine': [('x', -10 * e)], 'arm*.1': [('x', -80 * e), ('z', 45 * e)], 'arm*.2': [('x', -70 * e)], 'leg*.0': [('x', -20 * e)], 'leg*.1': [('x', 25 * e)],
            'loc': (0, 0, -0.08 * e)}
def breath(t):  # FireBreath: rear back, then thrust the head forward and hold
    a = ease(t / 0.35); b = ease((t - 0.35) / 0.15) * (1 - ease((t - 0.85) / 0.15))
    return {'neck': [('x', -25 * a * (1 - b) + 30 * b)], 'head': [('x', 15 * b)], 'spine': [('x', -8 * a * (1 - b) + 6 * b)],
            'wing*.0': [('y', -25 * a * (1 - b) + 10 * b)], 'front*.0': [('x', 10 * a * (1 - b))], 'loc': (0, 0, 0.04 * a * (1 - b))}
def mine(t):
    s = swing(t); h = 1 - s
    return {'spine': [('x', -18 * h + 6 * s)], 'arm*.1': [('x', -150 * s - 40 * h)], 'arm*.2': [('x', -30 * s - 20 * h)], 'neck': [('x', 8 * h)],
            'leg*.0': [('x', -15)], 'leg*.1': [('x', 20)], 'loc': (0, 0, -0.04)}
def claim(t):
    a = S(t * TAU)
    return {'spine': [('x', -30)], 'neck': [('x', 15)], 'armL.1': [('x', -55 - 25 * max(0, a))], 'armR.1': [('x', -55 - 25 * max(0, -a))], 'arm*.2': [('x', -25)],
            'leg*.0': [('x', -45)], 'leg*.1': [('x', 60)], 'leg*.2': [('x', -15)], 'loc': (0, 0, -0.18)}
def fortify(t):
    a = abs(S(t * TAU)); c = abs(C(t * TAU))
    return {'spine': [('x', -10)], 'armL.1': [('x', -80 - 15 * a), ('z', -10)], 'armR.1': [('x', -80 - 15 * c), ('z', -10)], 'arm*.2': [('x', -30 + 25 * a)],
            'neck': [('x', 6)], 'leg*.0': [('x', -10)], 'leg*.1': [('x', 12)]}
SPECIAL = {'gnarl': ('GroundSlam', slam), 'cinderwisp': ('FireBurst', burst), 'mothwitch': ('SleepDust', dust), 'gravewight': ('SoulDrain', drain),
           'cindermonk': ('Kindle', kindle), 'bonewarden': ('BoneGuard', guard), 'ashdrake': ('FireBreath', breath)}
make('Idle', 60, idle)
if keep:
    # Meshy's walk: keep it, but take out the travel so the game moves the unit (keep only the hips' up and down)
    hp = R['hips']; path = 'pose.bones["%s"].location' % hp
    fcs = [fc for fc in keep.fcurves if fc.data_path == path] if hasattr(keep, 'fcurves') else []
    if not fcs:
        for lay in getattr(keep, 'layers', []):
            for st in lay.strips:
                for cb in st.channelbags: fcs += [fc for fc in cb.fcurves if fc.data_path == path]
    if len(fcs) == 3:
        fcs.sort(key=lambda f: f.array_index); n = len(fcs[0].keyframe_points); M = restq(hp)
        Ws = [M @ Vector([fcs[i].keyframe_points[k].co[1] for i in range(3)]) for k in range(n)]
        z0 = sum(w.z for w in Ws) / n
        for k, w in enumerate(Ws):
            loc = M.inverted() @ Vector((0, 0, w.z - z0 * 0 - (Ws[0].z if False else 0)))
            # keep the rest offset of x/y as the first frame's, so it doesn't drift
            loc = M.inverted() @ Vector((Ws[0].x, Ws[0].y, w.z))
            for i in range(3): fcs[i].keyframe_points[k].co[1] = loc[i]; fcs[i].keyframe_points[k].handle_left_type = fcs[i].keyframe_points[k].handle_right_type = 'AUTO'
        print('walk: travel removed from', n, 'keys')
    keep.name = 'Walk'; keep.use_fake_user = True
    ao.animation_data_create(); tr = ao.animation_data.nla_tracks.new(); tr.name = 'Walk'; tr.strips.new('Walk', int(keep.frame_range[0]), keep)
else:
    make('Walk', 30, walk)
make('Attack', 18, attack, False)
make('Death', 36, death, False)
if KIND in SPECIAL: n, f = SPECIAL[KIND]; make(n, 36, f, False)
if KIND == 'scuttler':
    make('Mine', 36, mine); make('Claim', 30, claim); make('Fortify', 30, fortify)
bpy.context.scene.render.fps = 30
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animation_mode='NLA_TRACKS', export_force_sampling=True,
    export_def_bones=True, export_skins=True, export_image_format='JPEG', export_jpeg_quality=85, export_apply=False)
print('exported', OUT)
