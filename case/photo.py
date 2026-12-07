"""Product photos: procedural materials, desk props, studio and wires. Units in mm.

Nothing here touches printed parts or the collision check: it is used after exporting.
"""
import bpy, bmesh, math
from mathutils import Vector, Matrix
import scene
from geo import link, box, cyl, apply, boolean


# ---------- materials ----------

def principled(name, color, rough=0.5, metal=0.0, **inputs):
    """Principled material; other values go by input name with '_' instead of a space."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    for k, v in inputs.items():
        b.inputs[k.replace('_', ' ')].default_value = v
    m.diffuse_color = (*color, 1)
    return m


def paint(ob, m):
    ob.data.materials.clear()
    ob.data.materials.append(m)
    return ob


def _nodes(m):
    nt = m.node_tree
    return nt.nodes, nt.links, nt.nodes['Principled BSDF']


def _coords(m, scale=(1, 1, 1)):
    n, l, _ = _nodes(m)
    tc, mp = n.new('ShaderNodeTexCoord'), n.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = scale
    l.new(tc.outputs['Object'], mp.inputs['Vector'])
    return mp.outputs['Vector']


def bump(m, height, strength, distance=0.1):
    n, l, b = _nodes(m)
    bp = n.new('ShaderNodeBump')
    bp.inputs['Strength'].default_value = strength
    bp.inputs['Distance'].default_value = distance
    l.new(height, bp.inputs['Height'])
    l.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def noise_bump(m, scale, strength, detail=6.0, distance=0.1):
    n, l, _ = _nodes(m)
    tex = n.new('ShaderNodeTexNoise')
    tex.inputs['Scale'].default_value = scale
    tex.inputs['Detail'].default_value = detail
    l.new(_coords(m), tex.inputs['Vector'])
    return bump(m, tex.outputs['Fac'], strength, distance)


def layer_lines(m, axis, step=0.2, strength=0.15):
    """Print layer lines, perpendicular to axis in object coordinates."""
    n, l, _ = _nodes(m)
    wave = n.new('ShaderNodeTexWave')
    wave.wave_type, wave.bands_direction, wave.wave_profile = 'BANDS', axis.upper(), 'SIN'
    wave.inputs['Scale'].default_value = 2 * math.pi / (20 * step)
    l.new(_coords(m), wave.inputs['Vector'])
    return bump(m, wave.outputs['Fac'], strength, 0.02)


def wood():
    """Light oak: long grain along x and soft rings."""
    m = principled('oak', (0.5, 0.33, 0.18), 0.45, Coat_Weight=0.2, Coat_Roughness=0.3)
    n, l, b = _nodes(m)
    streak = n.new('ShaderNodeTexNoise')
    streak.inputs['Scale'].default_value = 1.0
    streak.inputs['Detail'].default_value = 10.0
    streak.inputs['Roughness'].default_value = 0.62
    l.new(_coords(m, (0.004, 0.7, 0.7)), streak.inputs['Vector'])
    wave = n.new('ShaderNodeTexWave')
    wave.wave_type, wave.bands_direction = 'BANDS', 'Y'
    wave.inputs['Scale'].default_value = 0.012
    wave.inputs['Distortion'].default_value = 22.0
    wave.inputs['Detail'].default_value = 3.0
    wave.inputs['Detail Scale'].default_value = 0.8
    l.new(_coords(m, (0.12, 1, 1)), wave.inputs['Vector'])
    mix = n.new('ShaderNodeMix')
    mix.data_type = 'FLOAT'
    mix.inputs['Factor'].default_value = 0.25
    l.new(streak.outputs['Fac'], mix.inputs['A'])
    l.new(wave.outputs['Fac'], mix.inputs['B'])
    ramp = n.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.3, 0.7
    ramp.color_ramp.elements[0].color = (0.36, 0.21, 0.10, 1)
    ramp.color_ramp.elements[1].color = (0.54, 0.36, 0.20, 1)
    l.new(mix.outputs['Result'], ramp.inputs['Fac'])
    l.new(ramp.outputs['Color'], b.inputs['Base Color'])
    return bump(m, mix.outputs['Result'], 0.03, 0.3)


def plaster():
    return noise_bump(principled('plaster', (0.80, 0.75, 0.68), 0.9), 0.06, 0.06, 12.0, 1.0)


def pcb(name, color):
    """Glossy solder mask."""
    return principled(name, color, 0.28, Coat_Weight=0.6, Coat_Roughness=0.15)


def wire_material(color):
    return principled('wire_%.2f_%.2f_%.2f' % color, color, 0.35, Coat_Weight=0.3)


PALETTE = {
    'gold': dict(color=(0.95, 0.72, 0.38), rough=0.22, metal=1.0),
    'solder': dict(color=(0.82, 0.82, 0.83), rough=0.2, metal=1.0),
    'sheet_metal': dict(color=(0.80, 0.80, 0.82), rough=0.18, metal=1.0),
    'chip': dict(color=(0.025, 0.025, 0.03), rough=0.45),
    'nylon': dict(color=(0.88, 0.86, 0.80), rough=0.55, Subsurface_Weight=0.15),
    'black_plastic': dict(color=(0.02, 0.02, 0.02), rough=0.5),
    'led_red': dict(color=(0.9, 0.05, 0.03), rough=0.05, Transmission_Weight=0.85, IOR=1.5),
    'led_blue': dict(color=(0.1, 0.3, 0.9), rough=0.1),
    'smd_brown': dict(color=(0.35, 0.22, 0.12), rough=0.4),
    'kapton': dict(color=(0.85, 0.45, 0.05), rough=0.2, Transmission_Weight=0.4, Coat_Weight=0.5),
    'motor_cap_blue': dict(color=(0.06, 0.22, 0.65), rough=0.45),
    'ceramic': dict(color=(0.86, 0.84, 0.78), rough=0.35),
}


def mat(name):
    p = dict(PALETTE[name])
    return principled(name, p.pop('color'), p.pop('rough'), p.pop('metal', 0.0), **p)


def part(name, lo, hi, m, r=0.0):
    """Box with a palette material (or a ready-made material) and edges rounded by r."""
    ob = paint(box(name, lo, hi), mat(m) if isinstance(m, str) else m)
    if r:
        mod = ob.modifiers.new('bevel', 'BEVEL')
        mod.width, mod.segments, mod.limit_method = r, 3, 'ANGLE'
    return ob


def ball(name, center, r, m):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=r)
    bmesh.ops.translate(bm, vec=Vector(center), verts=bm.verts)
    ob = paint(link(name, bm), mat(m) if isinstance(m, str) else m)
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def rod(name, center, r, h, axis, m, seg=24):
    return paint(cyl(name, Vector(center), r, h, axis, seg=seg), mat(m) if isinstance(m, str) else m)


def smooth(ob, angle=40):
    with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob], selected_editable_objects=[ob]):
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle))
    return ob


def slab(name, section, a0, a1, M=Matrix()):
    """Prism with a polygonal section in xy between z=a0 and z=a1, moved by M."""
    bm = bmesh.new()
    low = [bm.verts.new((x, y, a0)) for x, y in section]
    high = [bm.verts.new((x, y, a1)) for x, y in section]
    bm.faces.new(low[::-1])
    bm.faces.new(high)
    k = len(section)
    for i in range(k):
        bm.faces.new((low[i], low[(i + 1) % k], high[(i + 1) % k], high[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.transform(M)
    return link(name, bm)


def rounded_rect(w, h, r, seg=6):
    pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        pts += [(cx + r * math.cos(math.radians(a0 + 90 * i / seg)), cy + r * math.sin(math.radians(a0 + 90 * i / seg))) for i in range(seg + 1)]
    return pts


def usb_c(name, mouth, axis, sign, across):
    """Sheet metal USB-C receptacle (8.9 x 3.2 x 7.4) with its mouth at mouth facing sign*axis; across is the width axis."""
    w, h, L = 8.9, 3.2, 7.4
    dirs = {'x': Vector((1, 0, 0)), 'y': Vector((0, 1, 0)), 'z': Vector((0, 0, 1))}
    a, c = dirs[axis] * sign, dirs[across]
    b = a.cross(c)
    R = Matrix((c, b, a)).transposed().to_4x4()
    T = Matrix.Translation(Vector(mouth))
    shell = paint(slab(name, rounded_rect(w, h, 1.5), -L, 0, T @ R), mat('sheet_metal'))
    hole = slab(name + '_mouth', rounded_rect(w - 0.8, h - 0.7, 1.1), -L + 0.6, 0.5, T @ R)
    boolean(shell, [hole])
    paint(slab(name + '_floor', rounded_rect(w - 0.8, h - 0.7, 1.1), -L + 0.6, -L + 0.8, T @ R), mat('black_plastic'))
    paint(slab(name + '_tongue', rounded_rect(6.6, 0.7, 0.3), -L + 0.6, -1.2, T @ R), mat('black_plastic'))
    return [shell] + [bpy.data.objects[name + s] for s in ('_floor', '_tongue')]


def wire(name, points, r, color, res=12):
    """Wire shaped as a smooth curve through the given points."""
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.resolution_u = '3D', r, 4, res
    cu.use_fill_caps = True
    sp = cu.splines.new('BEZIER')
    sp.bezier_points.add(len(points) - 1)
    for bp, p in zip(sp.bezier_points, points):
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = 'AUTO'
    ob = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(ob)
    cu.materials.append(wire_material(color))
    return ob


def harness(name, path, colors, side0, side1, pitch, r=0.55):
    """Several parallel wires along path; the fan runs along side0 at the start and side1 at the end."""
    out = []
    k = len(path)
    for i, c in enumerate(colors):
        off = (i - (len(colors) - 1) / 2) * pitch
        pts = [Vector(p) + off * Vector(side0).lerp(Vector(side1), j / (k - 1)) for j, p in enumerate(path)]
        out.append(wire(f'{name}{i}', pts, r, c))
    return out


# ---------- props ----------

def book(name, w, d, h, color, M):
    """Book lying flat: U-shaped cover (section in yz, along x) with the spine at y=0 and the page block; w is the spine length."""
    t = 2.2
    cover = slab(name + '_cover', [(0, 0), (d, 0), (d, t), (t + 1, t), (t + 1, h - t), (d, h - t), (d, h), (0, h)],
                 0, w, Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))))
    mod = cover.modifiers.new('bevel', 'BEVEL')
    mod.width, mod.segments, mod.limit_method = 0.8, 3, 'ANGLE'
    paint(cover, noise_bump(principled(name + '_cloth', color, 0.8), 1.5, 0.15, 4))
    pages = part(name + '_pages', (1.5, t, t), (w - 1.5, d - 1.8, h - t), principled('pages', (0.86, 0.80, 0.66), 0.85), 0.3)
    for o in (cover, pages):
        o.matrix_world = M @ o.matrix_world
    return [cover, pages]


def mug(loc, color, turn=0.0):
    """Glazed ceramic mug with coffee; turn rotates the handle in degrees."""
    R, H, wall, floor_ = 41.0, 92.0, 3.5, 7.0
    body = cyl('mug', Vector((0, 0, H / 2)), R, H, seg=96)
    handle = bpy.data.objects.new('mug_handle', bpy.data.meshes.new('handle'))
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, segments=24, radius=5.0)
    bmesh.ops.spin(bm, geom=bm.verts[:] + bm.edges[:], cent=(-20, 0, 0), axis=(0, 1, 0), angle=math.radians(360), steps=64)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.01)
    bm.transform(Matrix.Translation((R + 13, 0, H * 0.52)) @ Matrix.Diagonal((0.85, 1, 1.25, 1)) @ Matrix.Translation((20, 0, 0)))
    bm.to_mesh(handle.data)
    bm.free()
    bpy.context.scene.collection.objects.link(handle)
    boolean(body, [handle], 'UNION')
    boolean(body, [cyl('mug_hollow', Vector((0, 0, floor_ + H)), R - wall, 2 * H, seg=96)])
    mod = body.modifiers.new('bevel', 'BEVEL')
    mod.width, mod.segments, mod.limit_method = 1.4, 4, 'ANGLE'
    apply(body, mod)
    smooth(body, 35)
    paint(body, principled('glaze', color, 0.12, Coat_Weight=1.0, Coat_Roughness=0.05))
    coffee = paint(cyl('coffee', Vector((0, 0, H - 14)), R - wall - 0.05, 0.5, seg=96), principled('coffee', (0.06, 0.025, 0.01), 0.05))
    for o in (body, coffee):
        o.matrix_world = Matrix.Translation(loc) @ Matrix.Rotation(math.radians(turn), 4, 'Z')
    return [body, coffee]


def plant(loc):
    """Clay pot with a rosette succulent."""
    clay = noise_bump(principled('clay', (0.60, 0.28, 0.16), 0.85), 0.4, 0.2, 8)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=96, radius1=30, radius2=37, depth=58)
    bmesh.ops.translate(bm, vec=(0, 0, 29), verts=bm.verts)
    pot = link('pot', bm)
    rim = cyl('pot_rim', Vector((0, 0, 64)), 41, 16, seg=96)
    boolean(pot, [rim], 'UNION')
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=96, radius1=26, radius2=37, depth=70)
    bmesh.ops.translate(bm, vec=(0, 0, 41), verts=bm.verts)
    boolean(pot, [link('pot_hollow', bm)])
    mod = pot.modifiers.new('bevel', 'BEVEL')
    mod.width, mod.segments, mod.limit_method = 1.2, 3, 'ANGLE'
    apply(pot, mod)
    smooth(paint(pot, clay), 35)
    soil = paint(cyl('soil', Vector((0, 0, 62)), 36, 2, seg=64), noise_bump(principled('soil', (0.09, 0.06, 0.04), 0.95), 0.5, 0.8, 8))
    leaf_m = principled('leaf', (0.32, 0.47, 0.38), 0.45, Subsurface_Weight=0.2, Coat_Weight=0.3)
    leaves = []
    golden = math.radians(137.5)
    for i in range(34):
        f = i / 33
        length = 34 - 22 * f
        tilt = math.radians(12 + 62 * f)
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=1)
        bmesh.ops.scale(bm, vec=(length / 2, length / 4.2, length / 11), verts=bm.verts)
        bmesh.ops.translate(bm, vec=(length / 2 - 2, 0, 0), verts=bm.verts)
        M = (Matrix.Translation((0, 0, 64 + 3 * f)) @ Matrix.Rotation(i * golden, 4, 'Z') @ Matrix.Rotation(-tilt, 4, 'Y'))
        bm.transform(M)
        leaf = link(f'leaf{i}', bm)
        for p in leaf.data.polygons:
            p.use_smooth = True
        leaves.append(paint(leaf, leaf_m))
    objs = [pot, soil] + leaves
    for o in objs:
        o.location += Vector(loc)
    return objs


# ---------- scenes ----------

def clear_stage():
    """Removes the table, the wall and the lights from scene.stage()."""
    for n in ('table', 'wall', 'key', 'fill', 'rim'):
        if n in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[n])


def area(name, loc, target, energy, size, color=(1, 1, 1), size_y=None):
    light = bpy.data.lights.new(name, 'AREA')
    light.energy, light.color = energy, color
    if size_y:
        light.shape, light.size, light.size_y = 'RECTANGLE', size, size_y
    else:
        light.size = size
    ob = bpy.data.objects.new(name, light)
    bpy.context.scene.collection.objects.link(ob)
    scene.look_at(ob, loc, target)
    return ob


def render_setup(size, samples):
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.resolution_percentage = 100
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.max_bounces, sc.cycles.transmission_bounces = 12, 12
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'


def world(color, strength):
    w = bpy.data.worlds.new('photo_world')
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (*color, 1)
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = strength
    bpy.context.scene.world = w


def room(wall_y, spot, sun_dir=(-0.62, -0.62, 0.48)):
    """Plastered wall with window sunlight from the front left and a soft fill.

    spot is the point on the wall where the center of the window falls.
    """
    wall = paint(box('photo_wall', (-1800, wall_y, -1800), (1800, wall_y + 20, 1800)), plaster())
    world((0.55, 0.50, 0.45), 0.35)
    d = Vector(sun_dir).normalized()
    sun = bpy.data.lights.new('window', 'SUN')
    sun.energy, sun.angle, sun.color = 4.5, math.radians(2.5), (1.0, 0.86, 0.70)
    sun_ob = bpy.data.objects.new('window', sun)
    bpy.context.scene.collection.objects.link(sun_ob)
    scene.look_at(sun_ob, d * 1000, (0, 0, 0))
    # Window frame between the sun and the scene: casts the shadow of the mullions on the wall.
    M = Matrix.Translation(Vector(spot) + d * 1300) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    frame = []
    W, H, bar = 620, 820, 26
    for lo, hi in (((-3000, -3000), (-W / 2, 3000)), ((W / 2, -3000), (3000, 3000)), ((-W / 2, H / 2), (W / 2, 3000)),
                   ((-W / 2, -3000), (W / 2, -H / 2)), ((-bar / 2, -H / 2), (bar / 2, H / 2)), ((-W / 2, 90), (W / 2, 90 + bar))):
        o = box('window_frame', (lo[0], lo[1], -2), (hi[0], hi[1], 2))
        o.matrix_world = M @ o.matrix_world
        o.visible_camera = o.visible_glossy = o.visible_diffuse = False
        frame.append(o)
    c = Vector((spot[0], 0, spot[2]))
    fill = [area('bounce', c + Vector((700, -500, 100)), c - Vector((0, 0, 100)), 2.2e6, 900, (0.92, 0.95, 1.0)),
            area('ceiling', c + Vector((0, -200, 1150)), c - Vector((0, 0, 250)), 1.2e6, 1500, (1.0, 0.95, 0.88))]
    return [wall, sun_ob] + frame + fill


def desk(wall_y, spot):
    """Oak desk against the wall of room()."""
    return [paint(box('desk', (-1200, -800, -28), (1200, wall_y, 0)), wood())] + room(wall_y, spot)


def shelf(lo, hi):
    return part('shelf', lo, hi, wood(), 1.5)


def framed_print(center, w, h, wall_y):
    """Hanging picture: dark wood frame, mat board and a print of two soft shapes."""
    x, z = center
    d = 22
    frame = part('print_frame', (x - w / 2, wall_y - d, z - h / 2), (x + w / 2, wall_y, z + h / 2),
                 principled('walnut', (0.12, 0.07, 0.04), 0.5), 1.0)
    mat_ = part('print_mat', (x - w / 2 + 16, wall_y - d - 0.5, z - h / 2 + 16), (x + w / 2 - 16, wall_y - d + 4, z + h / 2 - 16),
                principled('mat_board', (0.88, 0.85, 0.79), 0.9))
    sun = part('print_sun', (x - w / 2 + 50, wall_y - d - 1, z - 10), (x + w / 2 - 50, wall_y - d, z + h / 2 - 55),
               principled('ochre', (0.78, 0.52, 0.24), 0.9))
    hill = part('print_hill', (x - w / 2 + 50, wall_y - d - 1.2, z - h / 2 + 55), (x + w / 2 - 50, wall_y - d, z - 10),
                principled('sage', (0.40, 0.48, 0.38), 0.9))
    return [frame, mat_, sun, hill]


def studio(target, toward, dist=600):
    """Warm seamless backdrop behind target (opposite the camera) and soft box lights."""
    t, d = Vector(target), Vector(toward).normalized()
    back = paint(cyl('backdrop', Vector(), 3000, 4, seg=64), principled('backdrop', (0.66, 0.63, 0.58), 0.9))
    back.matrix_world = Matrix.Translation(t - d * dist) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    world((0.6, 0.6, 0.62), 0.25)
    return [back]


def camera(cam, loc, target, lens, focus=None, fstop=None):
    scene.look_at(cam, loc, target)
    cam.data.lens = lens
    cam.data.sensor_width = 36
    cam.data.dof.use_dof = fstop is not None
    if fstop:
        cam.data.dof.focus_distance = (Vector(focus or target) - Vector(loc)).length
        cam.data.dof.aperture_fstop = fstop
        cam.data.dof.aperture_blades, cam.data.dof.aperture_rotation = 7, math.radians(10)


def shoot(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print('photo:', path)
