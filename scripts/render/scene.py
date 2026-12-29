"""Фотореалистичный рендер кранов в Blender Cycles.
blender -b -P scene.py -- '<json>'
Ключи: model, assets (папка с hi/, hdri/, tex/), out, size [w,h], samples, env: studio|yard,
frames: [{az, el, w, h, t:[x,y,z], shift, angle, ext, drop, load, clay, explode, roll}], names: [...]
Координаты камеры и поз — как в three.js: Y вверх, кабина смотрит в −X."""
import bpy, json, math, os, sys
from mathutils import Vector, Matrix

J = json.loads(sys.argv[sys.argv.index('--') + 1]) if not sys.argv[-1].endswith('.json') else json.load(open(sys.argv[-1]))
A, ID, ENV = J['assets'], J['model'], J.get('env', 'studio')
rad = math.radians
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
P = lambda x, y, z: Vector((x, -z, y))  # Y вверх → Z вверх


# ---------- рендер ----------
S.render.engine = 'CYCLES'
pr = bpy.context.preferences.addons['cycles'].preferences
for kind in ('OPTIX', 'CUDA', 'NONE'):
    try:
        pr.compute_device_type = kind
        pr.get_devices()
        if kind == 'NONE' or any(d.type == kind for d in pr.devices): break
    except TypeError: pass
for d in pr.devices: d.use = d.type == pr.compute_device_type
S.cycles.device = 'GPU' if pr.compute_device_type != 'NONE' else 'CPU'
S.cycles.samples = J.get('samples', 96)
S.cycles.adaptive_threshold = 0.02
S.cycles.use_denoising = True
S.cycles.denoiser = 'OPTIX' if pr.compute_device_type == 'OPTIX' else 'OPENIMAGEDENOISE'
S.cycles.max_bounces = 6
S.cycles.sample_clamp_indirect = 4
S.render.use_persistent_data = True
S.render.resolution_x, S.render.resolution_y = J['size']
S.view_settings.view_transform = 'AgX' if ENV == 'yard' or J.get('real') else 'Khronos PBR Neutral'
if ENV == 'yard' or J.get('real'): S.view_settings.look = 'AgX - Punchy'
S.view_settings.exposure = J.get('exposure', .45 if ENV == 'yard' else 0)
S.render.film_transparent = ENV == 'studio'
S.render.image_settings.file_format = 'PNG'
S.render.image_settings.color_mode = 'RGBA' if ENV == 'studio' else 'RGB'


# ---------- материалы ----------
class N:
    """Короткая запись узлов: n('ShaderNodeX', вход=значение|сокет)"""
    def __init__(s, tree): s.t = tree
    def __call__(s, kind, props=None, **inp):
        x = s.t.nodes.new(kind)
        for k, v in (props or {}).items(): setattr(x, k, v)
        for k, v in inp.items():
            i = x.inputs[int(k[1:])] if k[0] == '_' and k[1:].isdigit() else x.inputs[k.replace('_', ' ')]
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, i)
            else: i.default_value = v
        return x
    def math(s, op, a, b=0.0, c=0.0, clamp=False):
        return s('ShaderNodeMath', {'operation': op, 'use_clamp': clamp}, _0=a, _1=b, _2=c).outputs[0]
    def noise(s, scale, detail=6, vec=None, rough=.6):
        x = s('ShaderNodeTexNoise', Scale=scale, Detail=detail, Roughness=rough)
        if vec: s.t.links.new(vec, x.inputs['Vector'])
        return x.outputs['Fac']
    def ramp(s, v, a, b): return s('ShaderNodeMapRange', {'interpolation_type': 'SMOOTHSTEP'}, Value=v, From_Min=a, From_Max=b).outputs[0]
    def mix(s, f, a, b): return s('ShaderNodeMix', {'data_type': 'RGBA'}, _0=f, _6=a, _7=b).outputs[2]


def col(h): return tuple((int(h[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)) + (1,)
DUST = col('#a08e74')
clay_nodes = []


def grime(m, base, rough, metal=0.0, coat=0.0, dust=1.0, wear=0.0, bump=0.0, tyre=False):
    """Общий материал: базовый цвет + грязь в щелях + пыль снизу + потёртые кромки + скруглённые рёбра"""
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    n = N(t)
    geo, obj = n('ShaderNodeNewGeometry'), n('ShaderNodeTexCoord').outputs['Object']
    pos = geo.outputs['Position']
    z = n('ShaderNodeSeparateXYZ', _0=pos).outputs['Z']
    big, mid, fine = n.noise(.55, 5, pos), n.noise(3.2, 8, pos), n.noise(26, 6, pos, .7)
    # вертикальные потёки
    streak = n.noise(1, 5, n('ShaderNodeVectorMath', {'operation': 'MULTIPLY'}, _0=pos, _1=(9, 9, .7)).outputs[0])
    ao = n('ShaderNodeAmbientOcclusion', {'samples': 4}, Distance=.16).outputs['AO']
    crev = n.math('MULTIPLY', n.ramp(n.math('SUBTRACT', 1, ao), .28, .85), n.ramp(mid, .25, .6))
    low = n.math('SUBTRACT', 1, n.ramp(z, .1, 1.15))
    up = n.ramp(n('ShaderNodeSeparateXYZ', _0=geo.outputs['Normal']).outputs['Z'], .75, 1)
    d = n.math('MULTIPLY', low, n.ramp(n.math('ADD', n.math('MULTIPLY', big, .55), n.math('MULTIPLY', fine, .45)), .34, .66))
    d = n.math('ADD', d, n.math('MULTIPLY', up, n.math('MULTIPLY', n.ramp(mid, .35, .8), .28)))
    d = n.math('ADD', d, n.math('MULTIPLY', n.ramp(streak, .55, .8), .13))
    d = n.math('MULTIPLY', d, dust, clamp=True)
    tone = n.mix(n.ramp(big, .3, .75), base, tuple(c * .82 for c in base[:3]) + (1,)) if not isinstance(base, bpy.types.NodeSocket) else base
    c = n.mix(n.math('MULTIPLY', crev, .7), tone, col('#2a241c'))
    bev = n('ShaderNodeBevel', {'samples': 4}, Radius=.013).outputs[0]
    edge = None
    if wear:
        dot = n('ShaderNodeVectorMath', {'operation': 'DOT_PRODUCT'}, _0=bev, _1=geo.outputs['Normal']).outputs['Value']
        edge = n.math('MULTIPLY', n.math('MULTIPLY', n.ramp(n.math('SUBTRACT', 1, dot), .02, .16), n.ramp(fine, .5, .68)), wear)
        c = n.mix(edge, c, col('#5b5650'))
    c = n.mix(n.math('MULTIPLY', d, .8), c, DUST)
    r = n.math('ADD', rough, n.math('MULTIPLY', n.math('SUBTRACT', mid, .5), .16))
    r = n.math('ADD', r, n.math('MULTIPLY', d, .55), clamp=True)
    nrm = bev
    if tyre:  # протектор и кольца на боковине; ось колеса — локальная X
        o = n('ShaderNodeSeparateXYZ', _0=obj)
        rr = n('ShaderNodeVectorMath', {'operation': 'LENGTH'}, _0=n('ShaderNodeCombineXYZ', X=0.0, Y=o.outputs['Y'], Z=o.outputs['Z']).outputs[0]).outputs['Value']
        an = n.math('ARCTAN2', o.outputs['Z'], o.outputs['Y'])
        ax = n.math('ABSOLUTE', o.outputs['X'])
        wave = n.math('SINE', n.math('ADD', n.math('MULTIPLY', an, 46), n.math('MULTIPLY', ax, 9)))
        groove = n.math('SINE', n.math('MULTIPLY', o.outputs['X'], 30))
        tread = n.math('MULTIPLY', n.math('MINIMUM', n.ramp(wave, -.75, -.35), n.ramp(groove, -.9, -.55)), n.ramp(rr, 1.12, 1.18))
        rings = n.math('MULTIPLY', n.ramp(n.math('SINE', n.math('MULTIPLY', rr, 95)), .5, .95), n.math('MULTIPLY', n.ramp(rr, .84, .88), n.math('SUBTRACT', 1, n.ramp(rr, 1.06, 1.1))))
        side = n.math('MULTIPLY', n.ramp(n.math('SINE', n.math('MULTIPLY', an, 90)), 0, .5), n.math('MULTIPLY', n.ramp(rr, 1.09, 1.1), n.math('SUBTRACT', 1, n.ramp(rr, 1.13, 1.15))))
        height = n.math('ADD', tread, n.math('ADD', n.math('MULTIPLY', rings, .25), n.math('MULTIPLY', side, .5)))
        nrm = n('ShaderNodeBump', Strength=1.0, Distance=.03, Height=height, Normal=bev).outputs[0]
        c = n.mix(n.math('MULTIPLY', n.math('SUBTRACT', 1, tread), n.math('MULTIPLY', n.ramp(rr, 1.12, 1.18), .75)), c, col('#0a0a0a'))
    if bump: nrm = n('ShaderNodeBump', Strength=bump, Distance=.004, Height=n.noise(60, 3, pos), Normal=nrm).outputs[0]
    clay = n('ShaderNodeValue'); clay.label = 'clay'; clay_nodes.append(clay); k = clay.outputs[0]
    c = n.mix(k, c, col('#a9afb8'))
    r = n('ShaderNodeMix', {'data_type': 'FLOAT'}, _0=k, _2=r, _3=.62).outputs[0]
    inv = n.math('SUBTRACT', 1, k)
    b = n('ShaderNodeBsdfPrincipled', Base_Color=c, Roughness=r, Normal=nrm, Metallic=n.math('MULTIPLY', inv, metal))
    if coat:
        t.links.new(n.math('MULTIPLY', n.math('MULTIPLY', inv, coat), n.math('SUBTRACT', 1, d)), b.inputs['Coat Weight'])
        b.inputs['Coat Roughness'].default_value = .07
    t.links.new(b.outputs[0], n('ShaderNodeOutputMaterial').inputs[0])
    return m


def new(name, *a, **k): return grime(bpy.data.materials.new(name), *a, **k)


def glass(m):
    m.use_nodes = True
    t = m.node_tree; t.nodes.clear(); n = N(t)
    f = n('ShaderNodeFresnel', IOR=1.5).outputs[0]
    pos = n('ShaderNodeNewGeometry').outputs['Position']
    dirt = n.math('MULTIPLY', n.ramp(n.noise(4, 6, pos), .45, .8), .12)
    s = n('ShaderNodeMixShader', _0=n.math('ADD', n.math('MULTIPLY', f, 1.0), .06, clamp=True), _1=n('ShaderNodeBsdfTransparent', Color=(.42, .5, .5, 1)).outputs[0], _2=n('ShaderNodeBsdfGlossy', Color=(.6, .65, .7, 1), Roughness=.03).outputs[0]).outputs[0]
    s = n('ShaderNodeMixShader', _0=dirt, _1=s, _2=n('ShaderNodeBsdfDiffuse', Color=DUST).outputs[0]).outputs[0]
    t.links.new(s, n('ShaderNodeOutputMaterial').inputs[0])
    return m


def lamp(name, c, e):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = col(c); b.inputs['Roughness'].default_value = .08
    b.inputs['Emission Color'].default_value = col(c); b.inputs['Emission Strength'].default_value = e
    b.inputs['Coat Weight'].default_value = 1
    return m


def stripes(name):
    m = new(name, (1, 1, 1, 1), .4, dust=.7)
    n = N(m.node_tree)
    o = n('ShaderNodeSeparateXYZ', _0=n('ShaderNodeTexCoord').outputs['Object'])
    v = n.math('ADD', n.math('ADD', o.outputs['X'], o.outputs['Y']), o.outputs['Z'])
    f = n.math('GREATER_THAN', n.math('FRACT', n.math('MULTIPLY', v, 1.9)), .5)
    mixer = next(x for x in m.node_tree.nodes if x.type == 'MIX' and x.data_type == 'RGBA')
    m.node_tree.links.new(n.mix(f, col('#d8d8d2'), col('#b3161b')), mixer.inputs[6]); m.node_tree.links.new(n.mix(f, col('#d8d8d2'), col('#b3161b')), mixer.inputs[7])
    return m


# ---------- объекты ----------
def mesh(name, verts, faces, mat, parent=None):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    o = bpy.data.objects.new(name, me); S.collection.objects.link(o)
    me.materials.append(mat); o.parent = parent
    return o


def box(name, a, b, mat, parent=None):
    """Параллелепипед по двум углам в координатах рига (Y вверх)"""
    p, q = P(*a), P(*b)
    lo, hi = [min(p[i], q[i]) for i in range(3)], [max(p[i], q[i]) for i in range(3)]
    v = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    return mesh(name, v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], mat, parent)


def tube(name, r, mat, parent=None, seg=12):
    v = [(r * math.cos(i * math.tau / seg), r * math.sin(i * math.tau / seg), z) for z in (0, 1) for i in range(seg)]
    o = mesh(name, v, [(i, (i + 1) % seg, seg + (i + 1) % seg, seg + i) for i in range(seg)], mat, parent)
    for f in o.data.polygons: f.use_smooth = True
    return o


def stretch(o, a, b):
    d = b - a
    o.matrix_local = Matrix.Translation(a) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Diagonal((1, 1, d.length, 1))


def text(s, size, mat, parent, loc, rot):
    c = bpy.data.curves.new('t', 'FONT'); c.body = s; c.size = size; c.extrude = .004; c.align_x = 'CENTER'; c.align_y = 'CENTER'
    if J.get('font'): c.font = bpy.data.fonts.load(J['font'])
    o = bpy.data.objects.new('t', c); S.collection.objects.link(o); c.materials.append(mat); o.parent = parent
    o.location, o.rotation_euler = loc, rot
    return o


bpy.ops.import_scene.gltf(filepath=f'{A}/hi/{ID}.glb')
M = bpy.data.materials
pose = lambda **k: None

if ID == 'at-400':
    grime(M['paint'], col('#f2a200'), .3, coat=.7, wear=.55)
    grime(M['dark'], col('#22252b'), .55, wear=.3, bump=.3)
    grime(M['steel'], col('#8b9098'), .34, metal=.85, dust=.6)
    grime(M['chassis'], col('#3b3f46'), .5, wear=.4)
    grime(M['tyre'], col('#1c1b1a'), .82, dust=1.1, tyre=True)
    grime(M['rim'], col('#a9adb2'), .42, metal=.35, dust=1.1)
    grime(M['seat'], col('#1d1f24'), .85, dust=0)
    grime(M['red'], col('#b0161b'), .4, coat=.4, wear=.8)
    O = bpy.data.objects
    g = {k: O[k] for k in ('rig', 'boom', 'tip', 'hook', 'cyl', 'turret', 'cab', 'chassis')}
    rig = g['rig']
    wheels = [o for o in O if o.name.startswith('wheel') and o.type == 'EMPTY' and o.parent == rig]
    for o in [rig, *rig.children_recursive]: o.rotation_mode = 'XYZ'
    dark_ink = new('ink', col('#0e1830'), .4, dust=.5)
    bolt = new('bolt', col('#5f646b'), .4, metal=.8)
    for w in wheels:  # болты ступицы
        side = 1 if w.location.x > 0 else -1
        for i in range(10):
            a = i * math.tau / 10
            c = Vector((side * .3, .43 * math.cos(a), .43 * math.sin(a)))
            b = tube('bolt', .045, bolt, w, 6)
            stretch(b, c, c + Vector((side * .14, 0, 0)))
    # Стёкла, фары, номера, отметки
    gl = glass(bpy.data.materials.new('glass'))
    def pane(q, parent): return mesh('pane', [P(*v) for v in q], [(0, 1, 2, 3)], gl, parent)
    for sx in (-1, 1):
        X = lambda v: .2 + sx * v
        pane([(X(2.58), 2.6, -13.55), (X(2.58), 2.6, -11.6), (X(2.48), 4.0, -11.6), (X(2.48), 4.0, -13.4)], g['cab'])
    pane([(-2.15, 2.72, -13.93), (2.55, 2.72, -13.93), (2.5, 3.9, -13.68), (-2.1, 3.9, -13.68)], g['cab'])
    pane([(-2.32, 4.9, 6.12), (-1.05, 4.9, 6.12), (-1.05, 7.0, 6.25), (-2.32, 7.0, 6.25)], g['turret'])
    pane([(-2.43, 5.3, 6.25), (-2.43, 5.3, 8.1), (-2.4, 7.0, 8.1), (-2.4, 7.0, 6.35)], g['turret'])
    white, amber, red = lamp('white', '#fff3da', J.get('lights', 1.5)), lamp('amber', '#ff8a10', .4), lamp('redl', '#c40f12', .5)
    for x in (-1.95, -1.6, 2.0, 2.35):
        o = tube('head', .15, white, g['cab'], 24); stretch(o, P(x, 1.0, -14.0), P(x, 1.0, -14.12))
        cap = mesh('cap', [P(x + .15 * math.cos(i * math.tau / 24), 1.0 + .15 * math.sin(i * math.tau / 24), -14.12) for i in range(24)], [tuple(range(24))], white, g['cab'])
    black = new('black', col('#15171a'), .45, dust=.8, coat=.2)
    for i in range(6): box('grille', (-.85, 1.52 + i * .13, -14.05), (1.25, 1.6 + i * .13, -13.7), black, g['cab'])
    box('plate', (-.42, .86, -14.32), (.82, 1.12, -14.29), new('plate', col('#dfe2e4'), .35, dust=.5), g['cab'])
    text('400 KZ 02', .19, black, g['cab'], P(.2, .99, -14.33), (rad(90), 0, 0))
    hz = stripes('hazard')
    for x0, x1 in ((-2.42, -1.3), (1.7, 2.82)): box('haz', (x0, 1.7, 15.62), (x1, 2.5, 15.68), hz, g['chassis'])
    for x in (-2.2, 2.6): box('tail', (x - .2, 1.62, 15.6), (x + .2, 1.38, 15.72), red, g['chassis'])
    for x in (-2.62, 2.98):
        for zz in (-8, -3, 2.0, 7, 12): box('side', (x - .02, 2.58, zz), (x + .02, 2.7, zz + .22), amber, g['chassis'])
    if J.get('brand', True):
        bpy.context.view_layer.update()
        skin = [o for o in g['boom'].children if o.type == 'MESH' and any(m and m.name == 'paint' for m in o.data.materials)]
        for side in (-1, 1):  # надпись кладём точно на борт стрелы
            best = 0
            for o in skin:
                inv = o.matrix_local.inverted()
                for zz in (-10, -8.6, -7):
                    ok, hit, _n, _i = o.ray_cast(inv @ P(.1 + side * 4, 5.62 - 5.5, zz - 9.6), inv.to_3x3() @ Vector((-side, 0, 0)))
                    if ok: best = max(best, side * ((o.matrix_local @ hit).x))
            text('ВЫСОТА', .82, dark_ink, g['boom'], P(side * (best + .012), 5.62 - 5.5, -8.6 - 9.6), (rad(90), 0, rad(90 * side)))
        text('400', .5, dark_ink, g['turret'], P(-2.42, 5.6, 10.6), (rad(90), 0, rad(-90)))
        text('400', .55, dark_ink, g['turret'], P(2.82, 5.6, 8.6), (rad(90), 0, rad(90)))

    bpy.context.view_layer.update()
    mw = g['tip'].matrix_world.copy(); g['tip'].parent = g['boom']; g['tip'].matrix_world = mw
    BOOM, CYL, LUG, TIP = (5.5, 9.6), (4.1, 4.5), (4.1, -3.7), (5.1, -15.9)
    def turn(y, z, a):
        y, z = y - BOOM[0], z - BOOM[1]
        return BOOM[0] + y * math.cos(a) - z * math.sin(a), BOOM[1] + y * math.sin(a) + z * math.cos(a)
    tubes = []
    for i, k in enumerate((.98, .9, .82, .74)):
        w, h, c = .95 * k, .88 * k, .4 * k
        pr2 = [(-w, h), (w, h), (w, -h + c), (w - c, -h), (-w + c, -h), (-w, -h + c)]
        v = [P(x, y, z) for z in (0, 20) for x, y in pr2]
        o = mesh('section', v, [(0, 1, 2, 3, 4, 5), *[(j, (j + 1) % 6, 6 + (j + 1) % 6, 6 + j) for j in range(6)]], M['paint'], g['boom'])
        r2 = [(x * 1.05, y * 1.05) for x, y in pr2]
        ring = mesh('collar', [P(x, y, z) for z in (-.02, .28) for x, y in r2], [(0, 1, 2, 3, 4, 5), *[(j, (j + 1) % 6, 6 + (j + 1) % 6, 6 + j) for j in range(6)]], M['dark'], o)
        tubes.append(o)
    ropes = [tube('rope', .035, M['steel'], rig) for _ in range(6)]
    # Контейнер с настоящей гофрой
    load = bpy.data.objects.new('load', None); S.collection.objects.link(load); load.parent = rig
    blue = new('container', col('#1d4f96'), .45, coat=.15, dust=.6, wear=.9)
    L, H, W = 4.0, 1.6, 1.7
    prof = []
    for i in range(23):
        z0 = -L + .2 + i * (2 * L - .4) / 23; s = (2 * L - .4) / 23
        prof += [(z0, 0), (z0 + s * .35, 0), (z0 + s * .5, .09), (z0 + s * .85, .09)]
    prof.append((L - .2, 0))
    for side in (-1, 1):
        v = [P(side * (W - d), y, z) for z, d in prof for y in (-6.6 - H + .15, -6.6 + H - .15)]
        mesh('wall', v, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(len(prof) - 1)], blue, load)
        box('rail', (side * W, -5.0, -L), (side * (W - .2), -5.2, L), blue, load); box('rail', (side * W, -8.2, -L), (side * (W - .2), -7.95, L), blue, load)
        for z in (-L, L - .2): box('post', (side * W, -8.2, z), (side * (W - .2), -5.0, z + .2), blue, load)
    box('roof', (-W, -5.03, -L), (W, -5.08, L), blue, load); box('floor', (-W, -8.15, -L), (W, -8.1, L), blue, load)
    for z in (-L + .08, L - .08): box('end', (-W + .1, -8.1, z - .03), (W - .1, -5.05, z + .03), blue, load)
    for z in (-L, L):
        for x in (-1.1, -.4, .4, 1.1): stretch(tube('bar', .04, M['steel'], load, 8), P(x, -8.05, z * 1.015), P(x, -5.1, z * 1.015))
    for x in (-W + .1, W - .1):
        for z in (-L + .1, L - .1): stretch(tube('sling', .04, M['steel'], load, 8), P(0, -1.4, 0), P(x, -5, z))
    rest = {o: o.location.copy() for o in (g['boom'], g['turret'], g['cab'], g['cyl'], g['tip'], *wheels)}

    def pose(angle=0, ext=0, drop=2.2, load=0, clay=0, explode=0, roll=0, **_):
        a = rad(angle)
        at = lambda o, x, y, z: setattr(o, 'location', rest[o] + P(x, y, z))
        g['boom'].rotation_euler.x = a
        at(g['boom'], 0, 6 * explode, 0); at(g['tip'], 0, 0, -ext)
        for i, t in enumerate(tubes):
            t.location = P(0, .36, TIP[1] + .75 - BOOM[1] - ext * (i + 1) / 4)
            for q in (t, *t.children): q.hide_render = ext < .05
        ly, lz = turn(*LUG, a)
        g['cyl'].rotation_euler.x = math.atan2(ly - CYL[0], CYL[1] - lz)
        g['cyl'].scale.y = math.hypot(ly - CYL[0], lz - CYL[1]) / (CYL[1] - LUG[1])
        at(g['cyl'], 0, 3.6 * explode, 0)
        ey, ez = turn(TIP[0], TIP[1] - ext, a)
        hang = explode < .02
        g['hook'].location = P(.1, ey - drop, ez); g['hook'].rotation_euler.x = .5
        for q in g['hook'].children_recursive: q.hide_render = not hang
        for i, r in enumerate(ropes):
            r.hide_render = not hang
            x = .1 + (i % 3 - 1) * .17; zz = ez + (i // 3 - .5) * .22
            stretch(r, P(x, ey - drop - .25, ez + (i // 3 - .5) * .1), P(x, ey + .2, zz))
        G = bpy.data.objects['load']
        G.location = P(.1, ey - drop, ez); G.scale = (max(.001, load * .85),) * 3
        for q in G.children: q.hide_render = not (hang and load > .01)
        at(g['turret'], 0, 2.6 * explode, 1.5 * explode); at(g['cab'], 0, .8 * explode, -4.5 * explode)
        for w in wheels:
            at(w, (1 if rest[w].x > 0 else -1) * 3 * explode, 0, 0); w.rotation_euler.x = roll
        for c in clay_nodes: c.outputs[0].default_value = clay
    if J.get('real'): exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hero_detail.py')).read())
    if J.get('services'): exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'services_fx.py')).read())
else:
    exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fleet_materials.py')).read())


# ---------- свет и земля ----------
w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True
n = N(w.node_tree)
hdr = {'studio': J.get('hdri', 'photo_studio_loft_hall'), 'yard': J.get('hdri', 'abandoned_tank_farm_03')}[ENV]
tc = n('ShaderNodeTexCoord').outputs['Generated']
mp = n('ShaderNodeMapping', Vector=tc, Rotation=(0, 0, rad(J.get('env_rot', 0))))
tx = n('ShaderNodeTexEnvironment', Vector=mp.outputs[0]); tx.image = bpy.data.images.load(f'{A}/hdri/{hdr}.hdr')
w.node_tree.links.new(tx.outputs[0], w.node_tree.nodes['Background'].inputs[0])
w.node_tree.nodes['Background'].inputs[1].default_value = J.get('env_strength', .55 if ENV == 'studio' else 1)


def sun(rot, e, angle, c):
    l = bpy.data.lights.new('sun', 'SUN'); l.energy = e; l.angle = rad(angle); l.color = c
    o = bpy.data.objects.new('sun', l); S.collection.objects.link(o); o.rotation_euler = [rad(v) for v in rot]
    return o


lights = []
if ENV == 'studio':
    def area(loc, size, e, c, at=(0, 0, 1)):
        l = bpy.data.lights.new('a', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = size; l.energy = e; l.color = c
        o = bpy.data.objects.new('a', l); S.collection.objects.link(o); o.location = loc
        o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); lights.append(o)
        return o
    k = J.get('key', .3)
    if J.get('real'):  # низкое тёплое солнце сбоку, холодный контровой
        area(J.get('sun_at', (-15, -5, 10)), (1.4, 1.4), J.get('sun', 1900), (1, .86, .68)); area((12, 13, 8), (5, 7), J.get('rim', 1300), (.75, .85, 1)); area((0, -1, 14), (12, 4), J.get('top', 200), (1, .97, .92))
    else:
        area((-9, -11, 9), (7, 5), 2600 * k, (1, .95, .88)); area((0, -2, 13), (14, 3), 1500 * k, (1, 1, 1)); area((11, 9, 6), (4, 8), 2200 * k, (.72, .83, 1)); area((-13, 5, 4), (3, 6), 900 * k, (.8, .88, 1))
    bpy.ops.mesh.primitive_plane_add(size=80); gnd = bpy.context.object; gnd.is_shadow_catcher = True
else:
    for s in J.get('suns', []): sun(*s)
    bpy.ops.mesh.primitive_circle_add(vertices=96, radius=J.get('ground_r', 60), fill_type='NGON'); gnd = bpy.context.object
    m = bpy.data.materials.new('ground'); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); n = N(t)
    pos = n('ShaderNodeNewGeometry').outputs['Position']
    def img(suffix, tex, scale, rot=0.0, data=True):
        x = n('ShaderNodeTexImage', Vector=n('ShaderNodeMapping', Vector=pos, Scale=(scale,) * 3, Rotation=(0, 0, rot)).outputs[0])
        x.image = bpy.data.images.load(f'{A}/tex/{tex}_{suffix}.jpg', check_existing=True)
        if data: x.image.colorspace_settings.name = 'Non-Color'
        return x.outputs[0]
    f = n.ramp(n.noise(.16, 8, pos), .44, .58)
    T1, T2 = 'gravelly_sand', 'brown_mud_dry'
    c = n.mix(f, img('d', T1, .32, 0, False), img('d', T2, .21, .7, False))
    c = n.mix(n.ramp(n.noise(.05, 4, pos), .3, .8), c, n('ShaderNodeHueSaturation', Saturation=.75, Value=.72, Color=c).outputs[0])
    # колеи от колёс
    s = n('ShaderNodeSeparateXYZ', _0=pos)
    tr = n.math('ABSOLUTE', n.math('SUBTRACT', n.math('ABSOLUTE', n.math('ADD', s.outputs['Y'], n.math('MULTIPLY', n.math('SUBTRACT', n.noise(.12, 2, pos), .5), .8))), .75))
    rut = n.math('MULTIPLY', n.math('SUBTRACT', 1, n.ramp(tr, .1, .24)), n.ramp(n.noise(1.6, 5, pos), .3, .55))
    c = n.mix(n.math('MULTIPLY', rut, .45), c, col('#5d4e3e'))
    c = n('ShaderNodeHueSaturation', Saturation=J.get('ground_sat', .8), Value=J.get('ground_val', 1.0), Color=c).outputs[0]
    nm = n('ShaderNodeNormalMap', Color=n.mix(f, img('n', T1, .32), img('n', T2, .21, .7)), Strength=1.2).outputs[0]
    cleat = n.math('MULTIPLY', rut, n.math('SINE', n.math('MULTIPLY', s.outputs['X'], 42)))
    nm = n('ShaderNodeBump', Strength=.5, Distance=.012, Height=cleat, Normal=nm).outputs[0]
    b = n('ShaderNodeBsdfPrincipled', Base_Color=c, Roughness=.95, Normal=nm)
    fade = n.ramp(n('ShaderNodeVectorMath', {'operation': 'LENGTH'}, _0=pos).outputs['Value'], *J.get('fade', [14, 34]))
    t.links.new(n('ShaderNodeMixShader', _0=fade, _1=b.outputs[0], _2=n('ShaderNodeBsdfTransparent').outputs[0]).outputs[0], n('ShaderNodeOutputMaterial').inputs[0])
    gnd.data.materials.append(m)


# ---------- камера ----------
cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); S.collection.objects.link(cam); S.camera = cam
FOV = J.get('fov', 26); cd.sensor_fit = 'VERTICAL'; cd.angle_y = rad(FOV); cd.clip_end = 500
if J.get('fstop'): cd.dof.use_dof = True; cd.dof.aperture_fstop = J['fstop']


bpy.context.view_layer.update()
home = [(o, o.matrix_world.copy()) for o in lights] if lights else []


def shoot(f):
    if ENV == 'studio':  # студийный свет поворачивается вместе с камерой: кран крутится на месте
        turn_z = f['az'] - 38
        for o, m0 in home: o.matrix_world = Matrix.Rotation(rad(-turn_z), 4, 'Z') @ m0
        mp.inputs['Rotation'].default_value = (0, 0, rad(turn_z))
    az, el, asp = rad(f['az']), rad(f['el']), J['size'][0] / J['size'][1]
    tan = math.tan(rad(FOV / 2)); dist = max(f['h'] / 2 / tan, f['w'] / 2 / tan / asp)
    at = P(*f['t'])
    cam.location = at + dist * Vector((-math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    cam.rotation_euler = (at - cam.location).to_track_quat('-Z', 'Y').to_euler()
    k = max(1, asp)
    cd.shift_x = -f.get('shift', 0) * asp if cd.sensor_fit == 'VERTICAL' else 0
    cd.shift_y = f.get('rise', 0)
    cd.dof.focus_distance = dist - f.get('near', 2)


os.makedirs(J['out'], exist_ok=True)
for i, f in enumerate(J['frames']):
    name = J['names'][i] if 'names' in J else f'{i:03d}'
    path = f"{J['out']}/{name}.png"
    if J.get('skip') and os.path.exists(path): continue
    pose(**f); shoot(f)
    S.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print('КАДР', i, flush=True)
