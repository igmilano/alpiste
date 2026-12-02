"""Mockup of the alpiste mini perch, with the components at real scale.

    blender -b --python case/perch.py [-- --no-render]

Renders the tower with the bird up and down, a cutaway to see the inside and a
collision check (build/report_perch.json).

Axes in mm: x to the right, -y toward the front (where the bird is), z up.
The bird is the one from the original BirDIY (CC BY-SA, jaycapy), scaled down; the 28BYJ-48 shaft
comes out the front and turns it 180 degrees: up it perches, down it hangs by its feet.
"""
import bpy, bmesh, json, math, os, sys
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene

HERE = os.path.dirname(os.path.abspath(__file__))
MESHES = os.path.join(HERE, 'meshes')
OUT = os.path.join(HERE, 'build')
os.makedirs(os.path.join(OUT, 'render'), exist_ok=True)

# ---------- parameters ----------

WALL = 2.0
IW, ID, IH = 52.0, 38.0, 75.0          # interior
OW, OD, OH = IW + 2 * WALL, ID + 2 * WALL, IH + 2 * WALL
FRONT_IN, FRONT_OUT = -ID / 2, -OD / 2
BACK_IN = ID / 2
FLOOR = WALL                            # top face of the floor
TOP_IN = WALL + IH
CORNER = 4.0                            # rounding of the vertical edges

SHAFT_Z = TOP_IN - 7.0                  # the motor body reaches 6 mm above the shaft
MOTOR_C = SHAFT_Z - 8.0                 # the 28BYJ-48 shaft is offset 8 mm from the body center
GAP = 0.3                               # clearance between components and walls for the check
TP_Z0, ESP_Z0, SW_Z0 = WALL + 13, WALL + 40, WALL + 36   # heights of the side boards and the switch

BIRD_XZ, BIRD_Y = 0.45, 0.7             # scale of the original bird: silhouette and thickness
HUB_R, HUB_Y0, HUB_Y1 = 6.0, FRONT_OUT - 0.8, FRONT_OUT - 7.5
SWEEP_STEPS = 18                        # intermediate positions to check the turn


# ---------- primitives ----------

def link(name, bm, mat=None):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if mat:
        scene.paint(ob, mat)
    return ob


def box(name, lo, hi, mat=None):
    lo, hi = Vector(map(min, lo, hi)), Vector(map(max, lo, hi))
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=hi - lo, verts=bm.verts)
    bmesh.ops.translate(bm, vec=(lo + hi) / 2, verts=bm.verts)
    return link(name, bm, mat)


def cyl(name, center, r, h, axis='z', mat=None, seg=48):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=h)
    rot = {'z': Matrix(), 'y': Matrix.Rotation(math.radians(90), 4, 'X'), 'x': Matrix.Rotation(math.radians(90), 4, 'Y')}[axis]
    bmesh.ops.transform(bm, matrix=Matrix.Translation(center) @ rot, verts=bm.verts)
    return link(name, bm, mat)


def bevel(ob, width, segments=4):
    mod = ob.modifiers.new('bevel', 'BEVEL')
    mod.width, mod.segments, mod.limit_method = width, segments, 'ANGLE'
    apply(ob, mod)
    return ob


def apply(ob, mod):
    with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob]):
        bpy.ops.object.modifier_apply(modifier=mod.name)


def boolean(ob, cutters, op='DIFFERENCE'):
    for c in cutters:
        mod = ob.modifiers.new('bool', 'BOOLEAN')
        mod.operation, mod.solver, mod.object = op, 'EXACT', c
        apply(ob, mod)
        bpy.data.objects.remove(c)
    return ob


def join(name, parts, mat=None):
    target = parts[0]
    for p in parts[1:]:
        boolean(target, [p], 'UNION')
    target.name = name
    if mat:
        scene.paint(target, mat)
    return target


def group(name, parts):
    """Groups without merging (each part keeps its material) under an empty."""
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    for p in parts:
        p.parent = root
    return root


# ---------- components (datasheet and caliper measurements) ----------

def motor():
    """28BYJ-48: body 28 mm dia x 19, ears 35 mm apart between holes, 5 mm shaft offset 8 mm."""
    y_face = FRONT_IN + GAP
    body = cyl('motor_body', Vector((0, y_face + 1 + 9.5, MOTOR_C)), 14, 19, 'y', 'metal')
    ears = box('motor_ears', (-21, y_face, MOTOR_C - 3.5), (21, y_face + 1, MOTOR_C + 3.5), 'metal')
    cover = box('motor_wire_cover', (-7.3, y_face + 2, MOTOR_C - 17), (7.3, y_face + 19.5, MOTOR_C - 9), 'motor_blue')
    boss = cyl('motor_hub', Vector((0, y_face - 0.75, SHAFT_Z)), 4.5, 1.5, 'y', 'metal')
    shaft = cyl('motor_shaft', Vector((0, y_face - 1.5 - 4.5, SHAFT_Z)), 2.5, 9, 'y', 'metal')
    wires = box('motor_wires', (-5, y_face + 8, MOTOR_C - 22), (5, y_face + 14, MOTOR_C - 17), 'motor_blue')
    return [body, ears, cover, boss, shaft, wires]


def uln2003():
    """Typical ULN2003 board: 35 x 32 PCB, components up to 13 mm, against the back wall."""
    y_pcb = BACK_IN - GAP
    z0 = TOP_IN - GAP - 32
    pcb = box('uln_pcb', (-17.5, y_pcb - 1.6, z0), (17.5, y_pcb, z0 + 32), 'pcb_green')
    chip = box('uln_chip', (-9.5, y_pcb - 1.6 - 4, z0 + 8), (9.5, y_pcb - 1.6, z0 + 14.5), 'chip')
    jst = box('uln_connector', (-6, y_pcb - 1.6 - 7.5, z0 + 24), (6, y_pcb - 1.6, z0 + 30), 'white_plastic')
    pins = box('uln_pins', (-12, y_pcb - 1.6 - 11, z0 + 1), (2, y_pcb - 1.6, z0 + 3.5), 'chip')
    leds = box('uln_leds', (11, y_pcb - 1.6 - 5, z0 + 6), (14, y_pcb - 1.6, z0 + 22), 'white_plastic')
    return [pcb, chip, jst, pins, leds]


def battery():
    """LiPo 103450: 50 x 34 x 10.5, lying on the floor."""
    b = box('battery', (-25, -17, FLOOR + GAP), (25, 17, FLOOR + GAP + 10.5), 'battery')
    return [bevel(b, 1.5)]


def board_on_wall(prefix, side, length, width, y_back, z0, pcb_mat, parts):
    """Board standing against a side wall, components facing in, USB-C at the back."""
    x_wall = side * (IW / 2 - GAP)
    x_in = x_wall - side * 1.2
    lo_x, hi_x = sorted((x_wall, x_in))
    out = [box(f'{prefix}_pcb', (lo_x, y_back - length, z0), (hi_x, y_back, z0 + width), pcb_mat)]
    for name, (dy0, dy1, dz0, dz1, h, mat) in parts.items():
        a, b = sorted((x_in, x_in - side * h))
        out.append(box(f'{prefix}_{name}', (a, y_back - dy1, z0 + dz0), (b, y_back - dy0, z0 + dz1), mat))
    return out


def esp32c3():
    """ESP32-C3 Super Mini: PCB 22.5 x 18 x 1.2, USB-C 3.2 mm tall sticking out 1 mm."""
    return board_on_wall('esp', -1, 22.5, 18, BACK_IN - GAP, ESP_Z0, 'pcb_blue', {
        'usb': (-1.0, 7.5, 4.5, 13.5, 3.2, 'metal'),
        'chip': (9, 14, 6, 11, 1.0, 'chip'),
        'buttons': (15, 20, 1.5, 16.5, 1.6, 'chip'),
    })


def tp4056():
    """TP4056 with protection (DW01 + 8205A): PCB 26 x 17.5 x 1.6, USB-C at the back."""
    return board_on_wall('tp', 1, 26, 17.5, BACK_IN - GAP, TP_Z0, 'pcb_blue', {
        'usb': (-1.0, 7.5, 4.5, 13.5, 3.2, 'metal'),
        'chip': (9, 14, 5, 10, 1.6, 'chip'),
        'mosfet': (16, 20, 9, 13, 1.2, 'chip'),
    })


def scd41():
    """SCD41 on its module (about 25 x 18 x 7), against the left wall."""
    return board_on_wall('scd41', -1, 18, 25, FRONT_IN + GAP + 18, FLOOR + 13, 'pcb_black', {
        'sensor': (4.5, 14.5, 7.5, 17.5, 6.5, 'chip'),
    })


def switch():
    """SS12D00: body 8.6 x 3.6 x 3.5 with the lever sticking out through the right wall."""
    x = IW / 2 - GAP
    body = box('switch_body', (x - 3.6, FRONT_IN + 6, SW_Z0), (x, FRONT_IN + 14.6, SW_Z0 + 3.5), 'metal')
    lever = box('switch_lever', (x, FRONT_IN + 9.3, SW_Z0 + 1), (x + WALL + 2.5, FRONT_IN + 11.3, SW_Z0 + 2.5), 'black')
    return [body, lever]


def endstop():
    """Low-profile 6 x 6 push button on a ledge at the front; the hub flag presses it with the bird up."""
    x0, z_top = 7.5, SHAFT_Z - 2.0
    body = box('endstop_body', (x0, HUB_Y0 - 6.5, z_top - 3.4), (x0 + 6, HUB_Y0 - 0.5, z_top), 'chip')
    plunger = cyl('endstop_button', Vector((x0 + 3, HUB_Y0 - 3.5, z_top + 0.4)), 1.75, 0.8, 'z', 'chip')
    return [body, plunger]


# ---------- printed parts ----------

def shell():
    outer = box('shell', (-OW / 2, -OD / 2, 0), (OW / 2, OD / 2, OH))
    bevel(outer, CORNER, 6)
    inner = box('cavity', (-IW / 2, -ID / 2, FLOOR), (IW / 2, ID / 2, TOP_IN))
    cutters = [inner,
               cyl('shaft_hole', Vector((0, FRONT_IN - WALL / 2, SHAFT_Z)), 5.2, WALL + 2, 'y'),
               box('usb_tp', (IW / 2 - 6.5, BACK_IN - 1, TP_Z0 + 3.8), (IW / 2 - 0.5, OD / 2 + 1, TP_Z0 + 14.2)),
               box('usb_esp', (-IW / 2 + 0.5, BACK_IN - 1, ESP_Z0 + 3.8), (-IW / 2 + 6.5, OD / 2 + 1, ESP_Z0 + 14.2)),
               box('switch_slot', (IW / 2 - 1, FRONT_IN + 8.3, SW_Z0 + 0.5), (OW / 2 + 1, FRONT_IN + 12.3, SW_Z0 + 3))]
    for i in range(5):
        z = FLOOR + 16 + i * 4
        cutters.append(box(f'vent_{i}', (-OW / 2 - 1, FRONT_IN + 3, z), (-IW / 2 + 1, FRONT_IN + 16, z + 1.6)))
    boolean(outer, cutters)
    scene.paint(outer, 'white')
    ledge = box('ledge', (6.5, FRONT_OUT - 7, SHAFT_Z - 9.5), (14.5, FRONT_OUT + 0.01, SHAFT_Z - 5.5))
    return join('shell', [outer, ledge], 'white')


def hub():
    """Hub with a D hole for the shaft and a flag that presses the endstop."""
    y_mid = (HUB_Y0 + HUB_Y1) / 2
    body = cyl('hub', Vector((0, y_mid, SHAFT_Z)), HUB_R, HUB_Y0 - HUB_Y1, 'y')
    # In the STEP the bird hangs: the flag points to -x and, turned 180 degrees, sits over the button.
    flag = box('flag', (-11.5, HUB_Y0 - 0.3, SHAFT_Z - 1.5), (0, HUB_Y1, SHAFT_Z + 1.5))
    return join('hub', [body, flag], 'yellow')


def bird():
    """Original bird, scaled down; in the STEP it comes hanging, with the shaft ring at the origin."""
    parts = []
    for base, name, mat in (('perch_bird_base', 'bird_body', 'yellow'),
                            ('perch_wing_back_base', 'bird_wing_back', 'orange'),
                            ('perch_wing_front_base', 'bird_wing_front', 'orange')):
        bpy.ops.wm.stl_import(filepath=os.path.join(MESHES, base + '.stl'))
        ob = bpy.context.object
        ob.name = name
        y_back = -15.0
        ob.matrix_world = (Matrix.Translation((0, HUB_Y1 - 0.2 - y_back * BIRD_Y, SHAFT_Z))
                           @ Matrix.Diagonal((BIRD_XZ, BIRD_Y, BIRD_XZ, 1)))
        scene.paint(ob, mat)
        parts.append(ob)
    return parts


# ---------- checks ----------

def bvh(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    bm = bmesh.new()
    bm.from_object(ob, dg)
    bm.transform(ob.matrix_world)
    tree = BVHTree.FromBMesh(bm)
    bm.free()
    return tree


def collisions(objs):
    trees = {o.name: bvh(o) for o in objs}
    names = sorted(trees)
    hits = []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if a.split('_')[0] == b.split('_')[0]:
                continue
            if trees[a].overlap(trees[b]):
                hits.append((a, b))
    return hits


def rotate(objs, base, angle):
    pivot = Vector((0, 0, SHAFT_Z))
    rot = Matrix.Translation(pivot) @ Matrix.Rotation(math.radians(angle), 4, 'Y') @ Matrix.Translation(-pivot)
    for o in objs:
        o.matrix_world = rot @ base[o.name]
    bpy.context.view_layer.update()


def zmin(objs):
    return min((o.matrix_world @ v.co).z for o in objs for v in o.data.vertices)


# ---------- assembly ----------

scene.reset()
cam = scene.stage(center=(0, 0, 70))
comps = motor() + uln2003() + battery() + esp32c3() + tp4056() + scd41() + switch() + endstop()
case = shell()
moving = [hub()] + bird()
coin = scene.coin((OW / 2 + 30, -OD / 2 - 15))
bpy.context.view_layer.update()

hanging = {o.name: o.matrix_world.copy() for o in moving}
report = {'exterior_mm': [OW, OD, OH], 'shaft_z_mm': SHAFT_Z}
report['component_collisions'] = collisions(comps + [case])
sweep = []
for k in range(SWEEP_STEPS + 1):
    angle = 180 * k / SWEEP_STEPS
    rotate(moving, hanging, angle)
    hits = [h for h in collisions(moving + [case] + comps) if any(n.startswith(('bird', 'hub')) for n in h)]
    sweep.append({'degrees': round(angle), 'collisions': hits, 'bird_min_height': round(zmin(moving[1:]), 1)})
report['turn'] = sweep
rotate(moving, hanging, 180)
report['total_height_up_mm'] = round(max((o.matrix_world @ v.co).z for o in moving for v in o.data.vertices), 1)
rotate(moving, hanging, 0)
report['min_height_hanging_mm'] = round(zmin(moving[1:]), 1)
json.dump(report, open(os.path.join(OUT, 'report_perch.json'), 'w'), indent=1)
print(json.dumps({k: v for k, v in report.items() if k != 'turn'}, indent=1))
print('turn with collisions:', [s for s in sweep if s['collisions']])

if '--no-render' not in sys.argv:
    R = os.path.join(OUT, 'render')
    FRONT, TARGET = (260, -470, 170), (0, 0, 62)
    rotate(moving, hanging, 180)
    scene.shot(cam, os.path.join(R, 'perch_up.png'), FRONT, TARGET)
    rotate(moving, hanging, 0)
    scene.shot(cam, os.path.join(R, 'perch_down.png'), FRONT, TARGET)

    # Cutaway: without the right wall, from the back right, to see how everything fits.
    cut = box('cutaway', (IW / 2 - 0.5, -OD, -1), (OW, OD, OH + 1))
    boolean(case, [cut])
    rotate(moving, hanging, 180)
    scene.shot(cam, os.path.join(R, 'perch_cutaway.png'), (330, 260, 180), (0, 0, 40))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'perch.blend'))
