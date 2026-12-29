# Подключается из scene.py: материалы и посадка на землю для кранов карусели.
# Исходные цвета и текстуры сохраняются, поверх ложатся лак, пыль, грязь в щелях и потёртости.
OVERRIDE = {  # материал: (цвет, шероховатость, металл, лак)
    'at-160': {'Object_3': ('#e6e8ea', .32, 0, .7), 'Object_4': ('#e6e8ea', .32, 0, .7), 'Object_5': 'glass', 'Object_6': 'glass', 'Object_7': ('#24272c', .6, 0, 0),
               'Object_8': ('#e09a00', .35, 0, .6), 'Object_9': ('#1c1b1a', .85, 0, 0), 'Object_10': ('#22365c', .38, 0, .5), 'Object_11': ('#24272c', .6, 0, 0),
               'Object_12': ('#4a4f57', .5, .2, 0), 'Object_13': ('#9298a0', .35, .8, 0)},
}[ID] if ID == 'at-160' else {}
for m in list(M):
    if not m.use_nodes or not m.users: continue
    p = next((x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'), None)
    if not p: continue
    key = m.name.split('.')[0]
    inp = p.inputs['Base Color']
    color, image, alpha = tuple(inp.default_value), None, p.inputs['Alpha'].default_value
    todo = [l.from_node for l in inp.links]
    while todo:  # ищем картинку цвета за промежуточными узлами
        x = todo.pop()
        if x.type == 'TEX_IMAGE': image = x.image; break
        todo += [l.from_node for i in x.inputs for l in i.links]
    o = OVERRIDE.get(key)
    if o == 'glass' or key.lower().startswith(('transl', 'transp')) or alpha < .9:
        glass(m); continue
    if o: grime(m, col(o[0]), o[1], o[2], o[3], wear=.4)
    else:
        lum = max(color[:3]); sat = lum - min(color[:3])
        steel = key.startswith('Metal')
        body = image is not None or sat > .15 or lum > .5
        grime(m, color, .34 if body else .6, .7 if steel else 0, .55 if body else 0, wear=.3)
    if image:
        n = N(m.node_tree); tx = n('ShaderNodeTexImage', Vector=n('ShaderNodeTexCoord').outputs['UV']); tx.image = image
        mx = next(x for x in m.node_tree.nodes if x.type == 'MIX' and x.data_type == 'RGBA')
        m.node_tree.links.new(tx.outputs[0], mx.inputs[6]); m.node_tree.links.new(tx.outputs[0], mx.inputs[7])

if ID == 'ltm-1060':  # шины и диски в исходнике одним материалом: делим по расстоянию до оси колеса
    rubber, hub = new('rubber', col('#1c1b1a'), .85, dust=.9), new('hub', col('#9a9ea4'), .4, metal=.4)
    for o in [o for o in bpy.data.objects if o.type == 'MESH' and any(m and m.name.startswith('Charcoa') for m in o.data.materials)]:
        w3 = [o.matrix_world @ v.co for v in o.data.vertices]
        xs = sorted(p.x for p in w3); groups = [[xs[0]]]
        for x in xs[1:]: groups[-1].append(x) if x - groups[-1][-1] < .12 else groups.append([x])
        wheels_x = [(g_[0] + g_[-1]) / 2 for g_ in groups if g_[-1] - g_[0] > .8]
        zs = [p.z for p in w3]; R0 = (max(zs) - min(zs)) / 2; cz = min(zs) + R0
        print('колёса', [round(x, 2) for x in wheels_x], round(R0, 2), [round(g_[-1] - g_[0], 2) for g_ in groups])
        o.data.materials.clear(); o.data.materials.append(rubber); o.data.materials.append(hub)
        for f in o.data.polygons:
            far = max(min(math.hypot(w3[i].x - x, w3[i].z - cz) for x in wheels_x) for i in f.vertices) if wheels_x else 9
            f.material_index = 1 if far < R0 * .62 else 0

if ID == 'rt-30':  # модель со скелетом: масштаб и посадка по габаритам
    for o in list(bpy.data.objects):
        if o.type == 'MESH' and o.name.startswith('Icosphere'): bpy.data.objects.remove(o)
    dg = bpy.context.evaluated_depsgraph_get(); pts = []
    for o in bpy.data.objects:
        if o.type == 'MESH' and len(o.data.vertices):
            e = o.evaluated_get(dg); pts += [e.matrix_world @ v.co for v in e.data.vertices]
    lo, hi = [min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)]
    k = 11 / (hi[0] - lo[0])
    root = bpy.data.objects.new('root', None); S.collection.objects.link(root)
    for o in list(bpy.data.objects):
        if o.parent is None and o != root: o.parent = root
    root.scale = (k,) * 3; root.location = (-(lo[0] + hi[0]) / 2 * k, -(lo[1] + hi[1]) / 2 * k, -lo[2] * k)
