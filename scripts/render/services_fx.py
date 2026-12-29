# Подключается из scene.py при services=1: сцены ролика «Услуги» поверх детализированного крана (hero_detail.py).
# Ключи кадра: scan — где проходит линия осмотра (мировая X, кабина в −X), hot — подсветка узлов под ремонт,
# door — угол двери кабины оператора, road — разметка дороги 0…1, roll — поворот колёс.
S.cycles.transparent_max_bounces = 16
ctl = {'scan': [], 'glow': []}


def patch(m):
    """Материал → глина слева от линии осмотра, на самой линии оранжевое свечение"""
    t = m.node_tree
    out = next((x for x in t.nodes if x.type == 'OUTPUT_MATERIAL'), None)
    if not out or not out.inputs[0].links: return
    src = out.inputs[0].links[0].from_socket; n = N(t)
    x = n('ShaderNodeSeparateXYZ', _0=n('ShaderNodeNewGeometry').outputs['Position']).outputs['X']
    v = {}
    for k in ctl: q = n('ShaderNodeValue'); q.label = k; ctl[k].append(q); v[k] = q.outputs[0]
    d = n.math('SUBTRACT', v['scan'], x)
    k = n.math('GREATER_THAN', d, 0)
    hot = n.math('SUBTRACT', 1, n('ShaderNodeSeparateColor', _0=n('ShaderNodeObjectInfo').outputs['Color']).outputs[0], clamp=True)
    bev = n('ShaderNodeBevel', {'samples': 4}, Radius=.009).outputs[0]
    ao = n('ShaderNodeAmbientOcclusion', {'samples': 6}, Distance=.35).outputs['AO']
    c = n.mix(hot, col('#d9d5d0'), col('#f07800'))
    c = n.mix(n.math('MULTIPLY', n.math('SUBTRACT', 1, ao), .7), c, col('#5a4a42'))
    clay = n('ShaderNodeBsdfPrincipled', Base_Color=c, Roughness=.55, Normal=bev).outputs[0]
    s = n('ShaderNodeMixShader', _0=k, _1=src, _2=clay).outputs[0]
    band = n.math('MULTIPLY', n.math('SUBTRACT', 1, n.ramp(n.math('ABSOLUTE', d), .015, .09)), v['glow'])
    s = n('ShaderNodeMixShader', _0=band, _1=s, _2=n('ShaderNodeEmission', Color=col('#ff8a10'), Strength=5.0).outputs[0]).outputs[0]
    t.links.new(s, out.inputs[0])


paint('paint', '#ee9200', .3, coat=.8, dust=.3, chips=.6, var=.12)
# Люки моторного отсека стоят на раме, а не на кабине водителя: при разборе остаются на месте
bpy.context.view_layer.update()
for o in list(cab.children):
    if not o.name.startswith('cab_') and o.type in ('MESH', 'CURVE') and o.name[0] == 'd':
        c = RI @ o.matrix_world @ (sum((Vector(v) for v in o.bound_box), Vector()) / 8)
        if -c.y > -11.02:
            w_ = o.matrix_world.copy(); o.parent = chs; o.matrix_parent_inverse.identity(); o.matrix_world = w_

# Дверь кабины оператора: вырезаем проём в борту, тот же кусок борта вешаем на петлю
DOOR = dict(x=-2.2, y=(4.42, 7.02), z=(6.36, 8.3))
hinge = bpy.data.objects.new('hinge', None); S.collection.objects.link(hinge); hinge.rotation_mode = 'XYZ'
hinge.parent = tur; hinge.matrix_world = RW @ Matrix.Translation(P(-2.5, 0, DOOR['z'][1]))


def split(o, inside):
    """Режет меш по плоскостям проёма и оставляет либо сам проём (дверь), либо всё остальное"""
    import bmesh
    T = RI @ o.matrix_world; TI = T.inverted(); R3 = T.to_3x3().transposed()
    (y0, y1), (z0, z1), x1 = DOOR['y'], DOOR['z'], DOOR['x']
    bm = bmesh.new(); bm.from_mesh(o.data)
    for pt, nr in ((P(x1, 0, 0), P(1, 0, 0)), (P(0, y0, 0), P(0, 1, 0)), (P(0, y1, 0), P(0, 1, 0)), (P(0, 0, z0), P(0, 0, 1)), (P(0, 0, z1), P(0, 0, 1))):
        bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces], dist=1e-5, plane_co=TI @ pt, plane_no=(R3 @ nr).normalized())
    def within(c):
        c = T @ c
        return c.x < x1 and y0 < c.z < y1 and z0 < -c.y < z1
    bmesh.ops.delete(bm, geom=[q for q in bm.faces if within(q.calc_center_median()) != inside], context='FACES')
    bm.to_mesh(o.data); bm.free()


bpy.context.view_layer.update()
leaf_z = lambda o: -(RI @ o.matrix_world @ (sum((Vector(v) for v in o.bound_box), Vector()) / 8)).y
for o in list(tur.children):
    if o.type != 'MESH': continue
    if o.name.startswith('turret_') and o.data.materials[0].name in ('paint', 'dark'):
        d = o.copy(); d.data = o.data.copy(); S.collection.objects.link(d)
        d.parent = hinge; d.matrix_parent_inverse.identity(); d.matrix_world = o.matrix_world
        bpy.context.view_layer.update(); o.data = o.data.copy(); split(d, True); split(o, False)
    elif o.name.startswith('pane') and leaf_z(o) > 6.9:
        w_ = o.matrix_world.copy(); o.parent = hinge; o.matrix_parent_inverse.identity(); o.matrix_world = w_

# Каска на кресле
def lathe(prof, mat, parent, seg=40, sx=1.0, sz=1.0):
    v = [P(r * sx * math.cos(i * math.tau / seg), y, r * sz * math.sin(i * math.tau / seg)) for r, y in prof for i in range(seg)]
    fc = [(j * seg + i, j * seg + (i + 1) % seg, (j + 1) * seg + (i + 1) % seg, (j + 1) * seg + i) for j in range(len(prof) - 1) for i in range(seg)]
    o = mesh('hat', v, fc, mat, parent)
    for f in o.data.polygons: f.use_smooth = True
    return o
hat = bpy.data.objects.new('hatrig', None); S.collection.objects.link(hat); hat.parent = tur; hat.rotation_mode = 'XYZ'
seat = next(o for o in tur.children if o.type == 'MESH' and o.data.materials[0].name == 'seat')
si = seat.matrix_world.inverted()
ok, hit, *_ = seat.ray_cast(si @ (RW @ P(-1.65, 5.7, 7.25)), (si.to_3x3() @ RW.to_3x3() @ P(0, -1, 0)).normalized())
top = (RI @ seat.matrix_world @ hit).z if ok else 5.35
hat.matrix_world = RW @ Matrix.Translation(P(-1.65, top, 7.25)); hat.scale = [q * 1.25 for q in hat.scale]
HAT = paint('hat', '#f4f1ea', .25, coat=.6, dust=0)
lathe([(.42, 0), (.4, .03), (.31, .05), (.305, .14), (.27, .25), (.19, .33), (.09, .37), (.001, .38)], HAT, hat, sz=1.12)
for x in (-.08, 0, .08): rodpts = [(x, .06 + .335 * math.sin(a * math.pi / 12), -.35 * math.cos(a * math.pi / 12)) for a in range(1, 12)]; c = rod(rodpts, .022, HAT, tur); c.parent = hat; c.matrix_local = Matrix.Identity(4)
l = bpy.data.lights.new('cablamp', 'POINT'); l.energy = 9; l.color = (1, .8, .55); l.shadow_soft_size = .08
o = bpy.data.objects.new('cablamp', l); S.collection.objects.link(o); o.parent = tur; o.matrix_world = RW @ Matrix.Translation(P(-1.7, 6.75, 6.7)); cablamp = l; o.visible_glossy = False

# Разметка: штрихи едут назад вместе с колёсами
dash = bpy.data.materials.new('dash'); dash.use_nodes = True
b = dash.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = col('#f49301'); b.inputs['Roughness'].default_value = .6
b.inputs['Emission Color'].default_value = col('#f49301'); b.inputs['Emission Strength'].default_value = .35
dashes = []
for side in (-2.6, 2.6):
    for i in range(9):
        o = mesh('dash', [(-.7, -.05, .004), (.7, -.05, .004), (.7, .05, .004), (-.7, .05, .004)], [(0, 1, 2, 3)], dash)
        dashes.append((o, side, i * 2.6))

for m in list(M):
    if m.users and m.use_nodes and m is not dash: patch(m)
hot_parts = [g['cyl'], *g['cyl'].children_recursive]
for q in wheels: hot_parts += q.children_recursive
base_pose = pose
WHEEL = J.get('wheel', .37)


def pose(scan=-30, hot=0, road=0, door=0, roll=0, **k):
    base_pose(roll=-roll, **k)  # вперёд, к кабине
    for q in ctl['scan']: q.outputs[0].default_value = scan
    for q in ctl['glow']: q.outputs[0].default_value = 1
    for o in hot_parts: o.color = (1 - hot, 1, 1, 1)
    hinge.rotation_euler.z = rad(door); cablamp.energy = 9 * min(1, abs(door) / 40)
    way = abs(roll) * WHEEL
    for o, side, x0 in dashes:
        o.hide_render = road < .02
        o.location = ((x0 + way) % 23.4 - 11.7, side, 0)
        f = max(0, min(1, (11.7 - abs(o.location.x)) / 4)); o.scale = (road * f, road, 1)
