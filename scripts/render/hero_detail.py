# Подключается из scene.py при real=1: детализация крана at-400 для первого экрана.
# Координаты рига: x — поперёк (борта −2.6 и 2.95), y — вверх, z — вдоль (кабина −14, корма 15.7). 1 единица ≈ 0.6 м.
import random
from mathutils import Euler
random.seed(4)
bpy.context.view_layer.update()
RW = rig.matrix_world.copy(); RI = RW.inverted()
DG = bpy.context.evaluated_depsgraph_get()


for c in clay_nodes: c.outputs[0].default_value = 0
clay_nodes.clear()  # узлы старых материалов дальше удаляются


def paint(name, c, rough=.3, metal=0.0, coat=0.0, dust=.5, chips=0.0, var=.1):
    """Краска без пятен: пыль — плавная вуаль снизу, потёки, сколы только на кромках, лёгкая волна листа"""
    m = M.get(name) or bpy.data.materials.new(name); m.use_nodes = True
    t = m.node_tree; t.nodes.clear(); n = N(t)
    geo = n('ShaderNodeNewGeometry'); pos = geo.outputs['Position']
    # грязь привязана к крану, а не к миру: считаем в осях кузова (кран в мире неподвижен, крутится камера)
    z = n('ShaderNodeSeparateXYZ', _0=pos).outputs['Z']; nz = n('ShaderNodeSeparateXYZ', _0=geo.outputs['Normal']).outputs['Z']
    big, mid, fine = n.noise(.8, 4, pos), n.noise(5, 8, pos, .65), n.noise(45, 5, pos, .7)
    streak = n.noise(1, 6, n('ShaderNodeVectorMath', {'operation': 'MULTIPLY'}, _0=pos, _1=(22, 22, .9)).outputs[0], .65)
    ao = n('ShaderNodeAmbientOcclusion', {'samples': 6}, Distance=.09).outputs['AO']
    base = n.mix(n.math('MULTIPLY', n.ramp(big, .25, .75), var), col(c), tuple(v * .55 for v in col(c)[:3]) + (1,))
    crev = n.math('MULTIPLY', n.ramp(n.math('SUBTRACT', 1, ao), .3, .9), .75)
    low = n.math('POWER', n.math('SUBTRACT', 1, n.ramp(z, .15, 1.25)), 1.6)
    veil = n.math('MULTIPLY', low, n.math('ADD', .45, n.math('MULTIPLY', mid, .5)))
    veil = n.math('ADD', veil, n.math('MULTIPLY', n.ramp(nz, .7, 1), n.math('ADD', .1, n.math('MULTIPLY', n.ramp(mid, .4, .75), .25))))
    veil = n.math('ADD', veil, n.math('MULTIPLY', n.ramp(streak, .52, .78), .16))
    veil = n.math('MULTIPLY', veil, dust, clamp=True)
    bev = n('ShaderNodeBevel', {'samples': 6}, Radius=.009).outputs[0]
    c_ = n.mix(crev, base, col('#17130f'))
    if chips:
        dot = n('ShaderNodeVectorMath', {'operation': 'DOT_PRODUCT'}, _0=bev, _1=geo.outputs['Normal']).outputs['Value']
        e = n.math('MULTIPLY', n.math('MULTIPLY', n.ramp(n.math('SUBTRACT', 1, dot), .015, .1), n.ramp(n.noise(18, 8, pos, .75), .54, .62)), chips)
        c_ = n.mix(e, c_, col('#3b332d'))
    c_ = n.mix(n.math('MULTIPLY', veil, .75), c_, col('#8d7a63'))
    r = n.math('ADD', n.math('ADD', rough, n.math('MULTIPLY', n.math('SUBTRACT', mid, .5), .22)), n.math('MULTIPLY', veil, .5), clamp=True)
    wave = n('ShaderNodeBump', Strength=.35, Distance=.012, Height=n.noise(2.6, 1, pos), Normal=bev).outputs[0] if coat else bev
    nrm = n('ShaderNodeBump', Strength=.12, Distance=.002, Height=fine, Normal=wave).outputs[0]
    b = n('ShaderNodeBsdfPrincipled', Base_Color=c_, Roughness=r, Metallic=metal, Normal=nrm)
    if coat:
        t.links.new(n.math('MULTIPLY', coat, n.math('SUBTRACT', 1, veil)), b.inputs['Coat Weight'])
        t.links.new(n.math('ADD', .06, n.math('MULTIPLY', mid, .14)), b.inputs['Coat Roughness']); t.links.new(wave, b.inputs['Coat Normal'])
    t.links.new(b.outputs[0], n('ShaderNodeOutputMaterial').inputs[0])
    return m


paint('paint', '#dd7a00', .3, coat=.8, dust=.42, chips=.8, var=.16)
paint('dark', '#1d1f22', .5, dust=.7, chips=.25)
paint('steel', '#8d9197', .27, metal=.95, dust=.35)
paint('chassis', '#1b1d20', .48, coat=.1, dust=.5, chips=.3)
paint('rim', '#a4a8ad', .36, metal=.7, dust=.45, chips=.4)
paint('bolt', '#6a6d71', .4, metal=.9, dust=.5)
paint('ink', '#15161a', .4, dust=.4)
paint('black', '#101113', .45, dust=.6)
grime(M['tyre'], col('#131313'), .72, dust=.16, tyre=True)
WHITE, RED = paint('decal', '#dcdcd6', .4, dust=.5), paint('hookred', '#9c1518', .4, coat=.3, chips=.9, dust=.5)
YEL, RUB, CHROME = paint('tape', '#e0b000', .4, dust=.6), paint('hose', '#0c0c0d', .55, dust=.5), paint('chrome', '#c9ccd0', .1, metal=1, dust=.15)
STEEL, INK, DARK, PNT, CH, BOLT = M['steel'], M['ink'], M['dark'], M['paint'], M['chassis'], M['bolt']
REFL_R, REFL_W = lamp('tapeR', '#a80f14', .06), lamp('tapeW', '#d8d8d8', .04)

# Тонированное стекло: снаружи видно отражение, а не пустоту за кабиной
t = gl.node_tree; t.nodes.clear(); n = N(t)
wav = n('ShaderNodeBump', Strength=.15, Distance=.01, Height=n.noise(1.4, 1, n('ShaderNodeNewGeometry').outputs['Position'])).outputs[0]
body = n('ShaderNodeMixShader', _0=.16, _1=n('ShaderNodeBsdfDiffuse', Color=(.006, .008, .009, 1)).outputs[0], _2=n('ShaderNodeBsdfTransparent', Color=(.5, .55, .55, 1)).outputs[0]).outputs[0]
fr = n('ShaderNodeFresnel', IOR=1.75, Normal=wav).outputs[0]
sh = n('ShaderNodeMixShader', _0=fr, _1=body, _2=n('ShaderNodeBsdfGlossy', Color=(.9, .95, 1, 1), Roughness=.02, Normal=wav).outputs[0]).outputs[0]
t.links.new(sh, n('ShaderNodeOutputMaterial').inputs[0])


# ---------- сборка ----------
def put(o, parent):
    m = o.matrix_basis.copy()  # до привязки: положение в осях рига
    o.parent = parent; o.matrix_local = parent.matrix_world.inverted() @ RW @ m
    return o


def bx(a, b, mat, parent): return put(box('d', a, b, mat), parent)


def rod(pts, r, mat, parent, closed=False, smooth=False):
    c = bpy.data.curves.new('rod', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = 3; c.use_fill_caps = True
    s = c.splines.new('NURBS' if smooth else 'POLY'); s.points.add(len(pts) - 1)
    for p, q in zip(s.points, pts): p.co = (*P(*q), 1)
    if smooth: s.use_endpoint_u = True; s.order_u = 4; c.resolution_u = 8
    s.use_cyclic_u = closed
    o = bpy.data.objects.new('rod', c); S.collection.objects.link(o); c.materials.append(mat)
    return put(o, parent)


def mesh_cap(o, z, seg):
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    bm.faces.new([bm.verts[z * seg + i] for i in range(seg)]); bm.to_mesh(o.data); bm.free()


def side_x(s, y, z):
    """x поверхности борта в точке (y, z); None — там нет ровной стенки"""
    o, d = RW @ P(s * 6, y, z), (RW.to_3x3() @ P(-s, 0, 0)).normalized()
    ok, hit, nr, *_ = S.ray_cast(DG, o, d)
    if not ok or abs((RI.to_3x3() @ nr).normalized().x) < .93: return None
    return (RI @ hit).x


def stick(s, y, z, h, w, mat, parent, t=.02):
    """Накладка h×w на борту s, центр (y, z)"""
    x = side_x(s, y, z)
    if x is None or abs(x) < 1: return
    return bx((x - s * .02, y - h / 2, z - w / 2), (x + s * t, y + h / 2, z + w / 2), mat, parent)


def seam_v(s, z, y0, y1, p):
    k = max(1, round((y1 - y0) / .5)); d = (y1 - y0) / k
    for i in range(k): stick(s, y0 + d * (i + .5), z, d, .022, INK, p, .003)


def seam_h(s, y, z0, z1, p):
    k = max(1, round((z1 - z0) / .5)); d = (z1 - z0) / k
    for i in range(k): stick(s, y, z0 + d * (i + .5), .022, d, INK, p, .003)


def bolts(s, y, z0, z1, step, p):
    for i in range(int((z1 - z0) / step) + 1): stick(s, y, z0 + i * step, .05, .05, BOLT, p, .02)


def door(s, y0, y1, z0, z1, p):
    """Технологический люк: щель по контуру, петли, замок"""
    seam_v(s, z0, y0, y1, p); seam_v(s, z1, y0, y1, p); seam_h(s, y0, z0, z1, p); seam_h(s, y1, z0, z1, p)
    for y in (y0 + .22, y1 - .22): stick(s, y, z0, .16, .07, INK, p, .035)
    stick(s, (y0 + y1) / 2, z1 - .16, .2, .1, INK, p, .02); stick(s, (y0 + y1) / 2, z1 - .16, .07, .14, CHROME, p, .045)


def louvre(s, y0, y1, z0, z1, p):
    stick(s, (y0 + y1) / 2, (z0 + z1) / 2, y1 - y0, z1 - z0, INK, p, .006)
    k = int((y1 - y0) / .1)
    for i in range(k): stick(s, y0 + (i + .5) * (y1 - y0) / k, (z0 + z1) / 2, .035, z1 - z0 - .06, DARK, p, .05)


def label(s, y, z, p, w=.3, h=.2, mat=None):
    stick(s, y, z, h, w, mat or WHITE, p, .004)
    x = side_x(s, y, z)
    if x is None: return
    for i in range(3): bx((x + s * .003, y + h * .28 - i * h * .26, z - w * .38), (x + s * .007, y + h * .18 - i * h * .26, z + w * (.38 - .2 * (i == 2))), INK, p)


def lettering(s, body, size, y, z, p, mat=INK):
    x = side_x(s, y, z)
    if x is None: return
    c = bpy.data.curves.new('t', 'FONT'); c.body = body; c.size = size; c.extrude = .002; c.align_x = c.align_y = 'CENTER'
    c.font = bpy.data.fonts.load(J.get('font_narrow', J['font']), check_existing=True); c.space_character = 1.05
    o = bpy.data.objects.new('t', c); S.collection.objects.link(o); c.materials.append(mat)
    o.location, o.rotation_euler = P(x + s * .006, y, z), (rad(90), 0, rad(90 * s))
    bpy.context.view_layer.update()
    return put(o, p)


def rail(pts, p, h=.62, posts=None):
    """Леер: два прутка и стойки"""
    rod([(x, y + h, z) for x, y, z in pts], .032, YEL, p); rod([(x, y + h * .5, z) for x, y, z in pts], .022, YEL, p)
    for x, y, z in posts or pts: rod([(x, y - .02, z), (x, y + h, z)], .03, YEL, p)


# Старые грубые надписи и кирпич вместо крюка убираем
for o in list(bpy.data.objects):
    if o.type == 'FONT' and o.data.body in ('ВЫСОТА', '400'): bpy.data.objects.remove(o)
for o in list(g['hook'].children_recursive): bpy.data.objects.remove(o)
bpy.context.view_layer.update(); DG = bpy.context.evaluated_depsgraph_get()
cab, chs, tur, bm_ = g['cab'], g['chassis'], g['turret'], g['boom']

for s in (-1, 1):
    X = -2.6 if s < 0 else 2.95
    # Моторный отсек
    door(s, 2.98, 4.4, -10.9, -9.15, cab); door(s, 2.98, 4.4, -8.85, -7.1, cab); louvre(s, 3.1, 4.2, -6.85, -5.6, cab)
    bolts(s, 2.92, -10.9, -5.3, .4, cab); label(s, 4.1, -9.6, cab); label(s, 3.3, -7.5, cab, .22, .22, YEL)
    # Рама: светоотражающая лента, крышки, болты, лючки
    for i in range(52):
        z = -10.6 + i * .5
        stick(s, 2.72, z, .09, .24, REFL_R if i % 2 else REFL_W, chs, .008)
    seam_h(s, 2.84, -10.8, 15, chs); bolts(s, 2.6, -10.5, 15, .5, chs)
    for z in (-4.0, 13.9): door(s, 2.95, 3.55, z - .5, z + .5, chs)
    for z in (-3.6, 13.6): label(s, 3.45, z, chs, .24, .14)
    # Ящики, ресивер и шланги между осями
    sx = lambda a, b: (min(s * a + .17, s * b + .17), max(s * a + .17, s * b + .17))
    a, b = sx(1.9, 2.62)
    bx((a, 1.35, 3.75), (b, 2.35, 4.6), CH, chs); door(s, 1.42, 2.28, 3.82, 4.52, chs)
    o = tube('tank', .36, CHROME if s > 0 else CH, None, 32); mesh_cap(o, 0, 32); mesh_cap(o, 1, 32); stretch(o, P(s * 2.2 + .17, 1.7, -5.0), P(s * 2.2 + .17, 1.7, -2.6)); put(o, chs)
    for z in (-4.6, -3.0): rod([(s * 2.2 + .17 + .38 * math.cos(q * math.tau / 16), 1.7 + .38 * math.sin(q * math.tau / 16), z) for q in range(16)], .025, BOLT, chs, True)
    for dy in (0, .1, .2): rod([(X - s * .1, 2.42 - dy * .5, -2.4), (X - s * .12, 2.2 - dy, -1.2 + dy), (X - s * .3, 2.35 - dy, .6), (X - s * .1, 2.42 - dy * .5, 2.8)], .028, RUB, chs, smooth=True)
    # Брызговики
    for z in (-4.85, 3.55, 13.35): bx((X - s * .95, .55, z), (X - s * .05, 1.9, z + .04), RUB, chs)
    # Кабина: ручка, ступени, поручень, зеркала
    stick(s, 2.45, -11.75, .1, .34, CHROME, cab, .06)
    rod([(X - s * .02, 2.6, -11.32), (X + s * .1, 2.7, -11.32), (X + s * .1, 4.05, -11.32), (X - s * .05, 4.15, -11.32)], .028, INK, cab)
    for y in (.98, 1.4): bx((X - s * .35, y, -13.4), (X + s * .06, y + .05, -12.3), DARK, cab)
    rod([(X - s * .15, 4.25, -13.55), (X + s * .32, 4.3, -13.95), (X + s * .36, 3.0, -13.95), (X - s * .1, 2.75, -13.7)], .03, INK, cab)
    for y, h in ((3.62, .42), (2.98, .2)):
        bx((X + s * .14, y - h, -13.98), (X + s * .56, y + h, -13.86), INK, cab)
        bx((X + s * .17, y - h + .04, -13.86), (X + s * .53, y + h - .04, -13.85), CHROME, cab)
    # Поворотная часть
    if s < 0:
        door(s, 4.25, 6.3, 8.55, 10.0, tur); louvre(s, 4.4, 6.2, 10.25, 11.35, tur)
        rod([(X + .04, 4.5, 8.42), (X - .1, 4.6, 8.42), (X - .1, 6.5, 8.42), (X + .04, 6.6, 8.42)], .03, YEL, tur)
    else:
        door(s, 4.15, 5.7, 8.7, 10.3, tur); louvre(s, 4.3, 5.9, 10.5, 11.4, tur); door(s, 4.15, 4.85, 6.0, 8.3, tur)
    lettering(s, 'LTK 400', .42, 6.05 if s > 0 else 5.0, 9.6 if s > 0 else 13.2, tur)
    label(s, 4.2, 11.2, tur, .3, .2, YEL); label(s, 5.7, 13.4, tur); bolts(s, 4.02, 6, 11.4, .45, tur)
    for i in range(6): stick(s, 4.75 + i * .3, 11.95, .15, .5, YEL, tur, .008)
    # Стрела: надпись, шкала вылета, стыки, таблички, болты
    lettering(s, 'ВЫСОТА КРАН', J.get('brand_size', .62), J.get('brand_y', 5.62), -9.6, bm_)
    for i in range(24): stick(s, 5.16, -13.6 + i * .32, .16 if i % 4 == 0 else .08, .025, INK, bm_, .004)
    for z in (-14.2, -11.9, -5.6, -1.8, 2.2): seam_v(s, z, 5.02, 6.6, bm_)
    for z in (-12.9, -4.2, 3.4): label(s, 5.2, z, bm_, .34, .22)
    label(s, 6.1, -13.2, bm_, .3, .3, YEL); bolts(s, 6.72, -14.2, 5.5, .55, bm_)
    for i in range(5): stick(s, 5.1 + i * .34, -14.45, .17, .3, INK, bm_, .006)
    for dy, dx in ((0, 0), (.07, .02), (.14, 0)):
        rod([(s * 1.02 + .1, 4.98 + dy, -5), (s * 1.12 + .1, 4.86 + dy, 0), (s * 1.12 + .1, 4.8 + dy, 3.5), (s * 1.3 + .1, 4.5 + dy, 5.2)], .03, RUB, bm_, smooth=True)
    # Леера на палубе и корме
    rail([(X - s * .14, 3.05, -2), (X - s * .14, 3.05, .4), (X - s * .14, 3.05, 2.8)], chs)
    rail([(X - s * .14, 3.66, 13.3), (X - s * .14, 3.66, 14.9)], chs, .5)

# Лобовое: дворники, солнцезащитный козырёк, маячки, габариты, люстра
for x in (-1.3, .9):
    rod([(x, 2.68, -13.98), (x + .55, 3.45, -13.86), (x + .62, 3.62, -13.82)], .022, INK, cab); rod([(x + .18, 3.0, -13.93), (x + .98, 3.86, -13.75)], .018, RUB, cab)
bx((-2.2, 4.32, -14.25), (2.6, 4.38, -13.6), INK, cab)
for x in (-1.9, -.7, 1.1, 2.3): bx((x - .09, 4.5, -13.55), (x + .09, 4.58, -13.4), amber, cab)
rod([(-1.5, 4.72, -13.2), (1.9, 4.72, -13.2)], .035, INK, cab)
for x in (-1.2, -.5, .9, 1.6):
    for z0, z1, m in ((-13.3, -13.08, INK), (-13.31, -13.3, CHROME)):
        o = tube('lamp', .14, m, None, 20); mesh_cap(o, 0, 20); mesh_cap(o, 1, 20); stretch(o, P(x, 4.88, z0), P(x, 4.88, z1)); put(o, cab)
def beacon(x, y, z, p):
    for r, y0, y1, m in ((.15, 0, .08, INK), (.12, .08, .32, amber)):
        o = tube('beacon', r, m, None, 20); mesh_cap(o, 1, 20); stretch(o, P(x, y + y0, z), P(x, y + y1, z)); put(o, p)
beacon(-1.7, 4.55, -11.5, cab); beacon(2.1, 4.55, -11.5, cab); beacon(-1.7, 7.18, 8.1, tur)
# Бампер: противотуманки, буксирные проушины, полосы, номер уже есть
for x in (-.95, 1.35): rod([(x + .1 * math.cos(q * math.tau / 12), .9 + .1 * math.sin(q * math.tau / 12), -14.24) for q in range(12)], .035, BOLT, cab, True)
bx((-2.45, 1.32, -14.1), (2.85, 1.35, -13.98), INK, cab)
# Корма: фонари, полосы
for x in (-2.1, 2.5):
    for i, m in enumerate((red, amber, WHITE)): bx((x - .3 + i * .2, 1.42, 15.66), (x - .13 + i * .2, 1.58, 15.76), m, chs)
rail([(-2.3, 3.66, 14.95), (.1, 3.66, 14.95), (2.7, 3.66, 14.95)], chs, .5)
# Гидравлика к цилиндрам подъёма
for dx in (-.25, 0, .25): rod([(.1 + dx, 4.0, 5.2), (.1 + dx, 4.75, 4.2), (.2 + dx, 4.35, 2.4), (.15 + dx, 3.75, 1.2)], .045, RUB, tur, smooth=True)

# Крюковая подвеска: щёки с полосами, блоки, крюк. Начало координат — точка подвеса
hk = bpy.data.objects.new('hookrig', None); S.collection.objects.link(hk); hk.rotation_mode = 'XYZ'; hk.parent = g['hook']; hk.rotation_euler.x = -.5
def hb(o): o.parent = hk; return o
def plate(x0, x1, prof, mat):
    k = len(prof)
    return hb(mesh('plate', [P(x, y, z) for x in (x0, x1) for y, z in prof], [tuple(range(k)), tuple(range(k, 2 * k))[::-1], *[(i, k + i, k + (i + 1) % k, (i + 1) % k) for i in range(k)]], mat))
cheek = [(.12, -.3), (.12, .3), (-.1, .46), (-.75, .46), (-1.05, .26), (-1.05, -.26), (-.75, -.46), (-.1, -.46)]
for x in (-.36, .32): plate(x, x + .05, cheek, YEL)
for s in (-1, 1):
    for i in range(3):
        y = -.12 - i * .28; plate(s * .365 + (0 if s > 0 else -.004), s * .365 + .008 * s, [(y, -.45), (y - .13, -.45), (y - .38, .45), (y - .25, .45)], INK)
for x in (-.2, 0, .2):
    for r, d, m in ((.4, .035, STEEL), (.33, .1, INK)):
        o = tube('sheave', r, m, None, 32); mesh_cap(o, 0, 32); mesh_cap(o, 1, 32); stretch(o, P(x - d / 2, -.42, 0), P(x + d / 2, -.42, 0)); hb(o)
o = tube('pin', .09, BOLT, None, 16); mesh_cap(o, 0, 16); mesh_cap(o, 1, 16); stretch(o, P(-.46, -.42, 0), P(.46, -.42, 0)); hb(o)
hb(box('cross', (-.4, -1.18, -.16), (.4, -.98, .16), STEEL))
c = bpy.data.curves.new('hook', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = .1; c.bevel_resolution = 5; c.use_fill_caps = True
sp = c.splines.new('NURBS'); pts = [(-1.1, 0, .9), (-1.45, 0, .9), (-1.6, .1, 1.1), (-1.85, .28, 1.4), (-2.15, .12, 1.5), (-2.2, -.18, 1.3), (-1.95, -.36, .9), (-1.75, -.34, .5)]
sp.points.add(len(pts) - 1); sp.use_endpoint_u = True; sp.order_u = 4
for p, (y, z, r) in zip(sp.points, pts): p.co = (*P(0, y, z), 1); p.radius = r
o = bpy.data.objects.new('hookcurve', c); S.collection.objects.link(o); c.materials.append(RED); hb(o)
