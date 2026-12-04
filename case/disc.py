"""Wall disc from the original BirDIY, as is, with the alpiste electronics inside.

STEP frame: front of the original at y=0, back (against the wall) at y=50, bird axis at the origin.
The front plate is thinned from 15 to 7 mm (front at y=FRONT_Y); the inner cavity stays the same.
The rear cavity is an r50 cylinder from y=15 to y=50, trimmed at z=-20 and x=-45.8, open toward the wall.

    blender -b --python case/disc.py [-- --no-render] [--stl]
"""
import bpy, bmesh, json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene
from geo import link, box, cyl, bevel, boolean, collisions
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
MESHES = os.path.join(HERE, 'meshes')
OUT = os.path.join(HERE, 'build')
os.makedirs(os.path.join(OUT, 'render'), exist_ok=True)

GAP = 0.3                       # clearance between components and walls for the check
CAV_FLOOR, CAV_ZMIN, CAV_XMIN = 15.0, -20.0, -45.8
BOSS_TOP = 30.0                 # posts for the motor ears, from y=15 to y=30
MOTOR_FACE = BOSS_TOP + GAP
MOTOR_C = 8.0                   # the 28BYJ-48 shaft is offset 8 mm from the body center
# Turned about the shaft with the wire cover toward the ULN2003: frees room for the SCD41.
# More than 40° pushes the lower ear into the battery.
MOTOR_TILT = 40.0
BATTERY_H = 10.5
EAR_R, POST_R = 3.5, 4.0        # lobe of each ear (hole 17.5 from the center) and the post that holds it
EAR_HOLE_R, RIVET_R = 2.1, 1.9  # ear hole and the post pin that goes through it
RIVET_HEAD = 2.0                # pin left behind the ear to heat-stake it with the soldering iron
SHAFT_HOLE_R = 8.0              # the original has Ø14 and the coupler measures Ø15.2
FRONT_Y = 8.0                   # front face: 8 mm of solid material is cut off the front of the original
POCKET_Y0 = FRONT_Y + 2.0       # the coupler pocket (y 7..15 in the original) keeps a 2 mm wall in front
SWEEP_STEPS = 18
# Mechanical stop to calibrate at power-on: a tab on the coupler hits a rib on the disc
# 3° past the up position (180°), inside the Ø28.5 pocket behind the front.
STOP_DEG = 183.0
TAB_R0, TAB_R1, TAB_HALF_W = 6.5, 11.3, 2.0
TAB_Y0, TAB_Y1 = POCKET_Y0 + 0.3, CAV_FLOOR   # inside the pocket (the battery starts at y 15.3); lower face at 45°
RIB_R0, RIB_R1 = 9.3, 14.6              # the rib rests on the pocket wall (r 14.25) and on its floor
RIB_Y1 = CAV_FLOOR
HEIGHT = 1100                   # disc center on the wall, only for the renders
BIRD_Y = FRONT_Y - 23.0         # offset of the printed bird: the back wing sits 10 mm from the front
WING_PIVOT = Vector((10.5, 0, -92.4))   # wing pin, in the hanging pose of the STEP
WING_GAP = 0.4                  # clearance between each wing and the body so they turn freely
WING_HOLE_R = 7.4               # pin hole in the body: the original has 7.1 (press fit)
PIN_LEN = 13.6                  # Ø14.2 pin that goes 4 mm blind into each wing and crosses the body (the original has 15)

BACK_Y = 50.0                   # back of the disc, resting on the wall
CH_DEPTH = 4.0                  # dovetail channel in the solid lower area, open toward the edge
CH_W_WALL, CH_W_IN = 44.0, 52.0  # channel width at the wall and at the bottom (the flare locks it)
CH_TOP = CAV_ZMIN - 3.0         # top of the channel: leaves 3 mm of plastic to the bottom of the cavity
PLATE_H, PLATE_GAP = 30.0, 0.4
SCREW_Z = CH_TOP - PLATE_GAP - PLATE_H / 2
# L-shaped desk stand: a base on the table that runs under the bird, a post behind the disc and on top
# the same tongue as the wall plate. The axis height comes from the real reach of the bird (AXIS_H).
STAND_GAP = 0.6                 # clearance between the back of the disc and the face of the post
STAND_T = 6.0                   # base thickness: in PLA less than 5 mm flexes when touched
POST_T, POST_W = 5.0, 50.0      # the post barely covers the neck of the tongue (43.2) and stays hidden behind the disc
STAND_FILLET, STAND_REAR_R = 14.0, 8.0   # corners of the L in front of and behind the post, spread the bending
STAND_CORNER = 10.0             # rounded corners of the base in plan view
POST_R = 3.0                    # top corners of the post: a larger radius would cut the neck of the tongue
STAND_CLEAR = 15.0              # minimum clearance of the bird, wings included, above the base over the whole turn
STAND_W = 120.0                 # base width
STAND_FRONT, STAND_BACK = -32.0, 80.0    # base edges in y; it continues behind the post to resist tipping backward
FOOT_R, FOOT_DEPTH, FOOT_INSET = 5.2, 1.0, 8.0   # recesses for Ø10 adhesive rubber feet
PLA_EFF = 1.24 * 0.6            # g/cm³: solid perimeters and 20 % infill leave ~60 % of solid PLA
PARTS_G = {'motor_body': 35, 'uln_pcb': 8, 'battery': 38, 'esp_pcb': 3, 'tp_pcb': 3, 'scd41_pcb': 3}
# Sensor bay: walls under the vent hole of the original; the SCD41 module closes it from behind.
BAY_X, BAY_Y1, BAY_Z0, BAY_WALL = 8.0, 30.0, 25.0, 1.6     # inner clearance ±x, back and floor of the bay
MOUNT_LIFT = 120                # how much higher the disc is shown in the render of how it hangs


# ---------- components (datasheet measurements) ----------

def motor():
    """28BYJ-48 resting on two posts, body toward the wall and shaft toward the front, turned MOTOR_TILT about the shaft."""
    f = MOTOR_FACE
    parts = [
        cyl('motor_body', Vector((0, f + 9.5, MOTOR_C)), 14, 19, 'y', 'metal'),
        box('motor_ears', (-17.5, f, MOTOR_C - EAR_R), (17.5, f + 1, MOTOR_C + EAR_R), 'metal'),
        cyl('motor_ear_left', Vector((-17.5, f + 0.5, MOTOR_C)), EAR_R, 1, 'y', 'metal'),
        cyl('motor_ear_right', Vector((17.5, f + 0.5, MOTOR_C)), EAR_R, 1, 'y', 'metal'),
        box('motor_wire_cover', (-7.3, f + 2, MOTOR_C + 9), (7.3, f + 19, MOTOR_C + 17), 'motor_blue'),
        box('motor_wires', (-5, f + 8, MOTOR_C + 17), (5, f + 14, MOTOR_C + 21), 'motor_blue'),
        cyl('motor_hub', Vector((0, f - 0.75, 0)), 4.5, 1.5, 'y', 'metal'),
        cyl('motor_shaft', Vector((0, f - 1.5 - 4.5, 0)), 2.5, 9, 'y', 'metal'),
    ]
    for o in parts[1:4]:
        boolean(o, [cyl(f'hole_{o.name}_{i}', Vector((x, f + 0.5, MOTOR_C)), EAR_HOLE_R, 2, 'y') for i, x in enumerate((-17.5, 17.5))])
    for o in parts:
        o.matrix_world = motor_turn()
    return parts


def motor_turn():
    return Matrix.Rotation(math.radians(-MOTOR_TILT), 4, 'Y')


def ear_centers():
    """Centers (x, z) of the ear holes, already turned."""
    return [(motor_turn() @ Vector((x, 0, MOTOR_C))).xz for x in (-17.5, 17.5)]


def motor_posts():
    """Ear posts, from the cavity floor to the motor face, trimmed above the battery, with the pin that gets staked."""
    battery_top = CAV_ZMIN + GAP + BATTERY_H + GAP
    posts = []
    for i, (x, z) in enumerate(ear_centers()):
        post = cyl(f'motor_post{i}', Vector((x, (CAV_FLOOR - 0.5 + BOSS_TOP) / 2, z)), POST_R, BOSS_TOP - CAV_FLOOR + 0.5, 'y')
        boolean(post, [box(f'above_battery{i}', (-70, 0, -70), (70, 50, battery_top))])
        tip = MOTOR_FACE + 1 + RIVET_HEAD
        rivet = cyl(f'motor_rivet{i}', Vector((x, (BOSS_TOP - 0.5 + tip) / 2, z)), RIVET_R, tip - BOSS_TOP + 0.5, 'y')
        posts.append(boolean(post, [rivet], 'UNION'))
    return posts


def uln2003():
    """ULN2003 board 31 × 35, 11 mm tall with components, standing against the flat left wall."""
    x = CAV_XMIN + GAP
    pcb = x + 1.6
    return [
        box('uln_pcb', (x, 17, -17.5), (pcb, 48, 17.5), 'pcb_green'),
        box('uln_chip', (pcb, 33, -9.5), (pcb + 4, 39.5, 9.5), 'chip'),
        box('uln_connector', (pcb, 18.5, -6), (pcb + 7.5, 24.5, 6), 'white_plastic'),
        box('uln_pins', (pcb, 30, -16.5), (x + 11, 44, -14), 'chip'),
        box('uln_leds', (pcb, 26, 11), (pcb + 5, 42, 14), 'white_plastic'),
    ]


def battery():
    """LiPo 103450 (50 × 34 × 10.5) lying on the flat floor of the cavity, deep inside."""
    b = box('battery', (-34.0, CAV_FLOOR + GAP, CAV_ZMIN + GAP), (16.0, CAV_FLOOR + GAP + 34, CAV_ZMIN + GAP + BATTERY_H), 'battery')
    return [bevel(b, 1.5)]


# Set into the solid rim: the USB-C mouth sits ~2 mm from the outer face.
# It sits 3 mm above the floor because lower down the curved rim leaves the wall very thin.
TP = dict(x0=33.3, x1=61.3, y0=22.0, y1=39.0, z0=-17.0)
USB_Z = TP['z0'] + 1.6 + 3.3 / 2   # center of the TP4056 USB-C connector


def tp4056():
    """TP4056 28 × 17 lying on the floor, USB-C (7.4 × 9 × 3.3) flush with the edge, toward the right rim."""
    z = TP['z0'] + 1.6
    yc = (TP['y0'] + TP['y1']) / 2
    return [
        box('tp_pcb', (TP['x0'], TP['y0'], TP['z0']), (TP['x1'], TP['y1'], z), 'pcb_blue'),
        box('tp_usb', (TP['x1'] - 7.4, yc - 4.5, z), (TP['x1'], yc + 4.5, z + 3.3), 'metal'),
        box('tp_chip', (TP['x0'] + 9, yc - 2.5, z), (TP['x0'] + 14, yc + 2.5, z + 1.6), 'chip'),
        box('tp_mosfet', (TP['x0'] + 3, yc - 2, z), (TP['x0'] + 7, yc + 2, z + 1.2), 'chip'),
    ]


ESP = dict(x1=28.0, y1=48.7, z0=21.0, h=18.0)   # top right (front view), away from the rim pockets


def esp32c3():
    """ESP32-C3 Super Mini standing at the top right, USB-C toward the wall to program it off the wall."""
    x1, y1, z0 = ESP['x1'], ESP['y1'], ESP['z0']
    x0 = x1 - 1.2
    return [
        box('esp_pcb', (x0, y1 - 22.5, z0), (x1, y1, z0 + ESP['h']), 'pcb_blue'),
        box('esp_usb', (x0 - 3.2, y1 - 7.5, z0 + 4.5), (x0, y1 + 1, z0 + 13.5), 'metal'),
        box('esp_chip', (x0 - 1, y1 - 14, z0 + 6), (x0, y1 - 9, z0 + 11), 'chip'),
        box('esp_buttons', (x0 - 1.6, y1 - 20, z0 + 1.5), (x0, y1 - 15, z0 + 16.5), 'chip'),
    ]


def scd41():
    """SCD41 module (18 × 25) standing as the lid of the bay: sensor facing in, pins toward the cavity."""
    y = BAY_Y1 + GAP
    return [
        box('scd41_pcb', (-9, y, BAY_Z0 - 1), (9, y + 1.6, BAY_Z0 + 24), 'pcb_black'),
        box('scd41_sensor', (-5, y - 6.5, BAY_Z0 + 6.5), (5, y, BAY_Z0 + 16.5), 'chip'),
        box('scd41_pins', (-5, y + 1.6, BAY_Z0 + 20), (5, y + 9.6, BAY_Z0 + 22.5), 'chip'),
    ]


def sensor_bay():
    """Bay walls: two sides and a floor, from the front face of the cavity to the module."""
    x0, x1, z0, w = BAY_X, BAY_X + BAY_WALL, BAY_Z0 - BAY_WALL, BAY_WALL
    return [box('bay_wall_left', (-x1, CAV_FLOOR - 0.5, z0), (-x0, BAY_Y1, 52)),
            box('bay_wall_right', (x0, CAV_FLOOR - 0.5, z0), (x1, BAY_Y1, 52)),
            box('bay_floor', (-x1, CAV_FLOOR - 0.5, z0), (x1, BAY_Y1, z0 + w))]


BTN = dict(y=26.0, z=0.0)       # right rim, where the original puts the button


def button():
    """6 × 6 push button on the right rim with a printed cap that sticks out 1 mm."""
    y, z = BTN['y'], BTN['z']
    return [
        box('button_body', (57.0, y - 3, z - 3), (60.5, y + 3, z + 3), 'chip'),
        cyl('button_stem', Vector((61.0, y, z)), 1.75, 1.0, 'x', 'chip'),
        # The inner flange keeps the cap from falling out through the rim hole.
        cyl('button_cap', Vector((61.9, y, z)), 3.2, 0.8, 'x', 'yellow'),
        cyl('button_cap_stem', Vector((63.95, y, z)), 2.4, 3.3, 'x', 'yellow'),
    ]


SW = dict(y=37.6, z=11.75)


def switch():
    """SS12D00 on the right rim, above the button; the lever sits inside a recess, without sticking out of the rim."""
    y, z = SW['y'], SW['z']
    return [
        box('switch_body', (57.2, y - 4.3, z - 1.75), (60.8, y + 4.3, z + 1.75), 'metal'),
        box('switch_lever', (60.8, y - 1.0, z - 0.75), (63.3, y + 1.0, z + 0.75), 'black'),
    ]


# ---------- original parts ----------

def stl(base, name, mat):
    bpy.ops.wm.stl_import(filepath=os.path.join(MESHES, base + '.stl'))
    ob = bpy.context.object
    ob.name = name
    return scene.paint(ob, mat)


def disc():
    """Original disc with the new features: wider shaft hole, charger USB, button, switch, plate channel and sensor bay."""
    d = stl('disc_base', 'disc', 'white')
    yc = (TP['y0'] + TP['y1']) / 2
    by, bz, sy, sz = BTN['y'], BTN['z'], SW['y'], SW['z']
    boolean(d, [
        box('solid_front', (-70, -1, -70), (70, FRONT_Y, 70)),
        box('tp_pocket', (40, TP['y0'] - 0.5, TP['z0'] - GAP), (TP['x1'] + 0.5, TP['y1'] + 0.5, TP['z0'] + 4.0)),
        # 13 × 8 oval slot for the cable plug, centered on the connector.
        box('usb_slot', (40, yc - 2.5, USB_Z - 4), (70, yc + 2.5, USB_Z + 4)),
        cyl('usb_slot_end1', Vector((55, yc - 2.5, USB_Z)), 4, 30, 'x'),
        cyl('usb_slot_end2', Vector((55, yc + 2.5, USB_Z)), 4, 30, 'x'),
        box('button_pocket', (45, by - 3.4, bz - 3.4), (62.4, by + 3.4, bz + 3.4)),
        cyl('button_hole', Vector((64.5, by, bz)), 2.7, 4.6, 'x'),
        box('switch_pocket', (45, sy - 4.7, sz - 2.1), (61.1, sy + 4.7, sz + 2.1)),
        box('lever_slot', (60.5, sy - 2.6, sz - 1.1), (62.4, sy + 2.6, sz + 1.1)),
        # 9 × 5 oval recess, like the USB slot: the round ends end up top and bottom when printing.
        box('switch_recess', (62.3, sy - 2, sz - 2.5), (70, sy + 2, sz + 2.5)),
        cyl('switch_recess_end1', Vector((66.15, sy - 2, sz)), 2.5, 7.7, 'x'),
        cyl('switch_recess_end2', Vector((66.15, sy + 2, sz)), 2.5, 7.7, 'x'),
        box('original_posts_left', (-25, CAV_FLOOR + 0.01, -0.5), (-11, BOSS_TOP + 0.1, 19.5)),
        box('original_posts_right', (7, CAV_FLOOR + 0.01, -0.5), (26, BOSS_TOP + 0.1, 19.5)),
        prism('channel', dovetail(0, BACK_Y - CH_DEPTH, BACK_Y + 1), -70, CH_TOP),
    ])
    front_wall = cyl('pocket_wall', Vector((0, (FRONT_Y + POCKET_Y0) / 2 + 0.05, 0)), 14.4, POCKET_Y0 - FRONT_Y + 0.1, 'y')
    tp_rest = box('tp_rest', (TP['x0'] - 1, TP['y0'], CAV_ZMIN - 0.5), (48.5, TP['y1'], TP['z0'] - GAP))
    # Flat pad to glue the ESP32 with silicone: only between the two pin rows, and from the cavity floor so it prints without supports.
    esp_pad = box('esp_pad', (ESP['x1'] + GAP, CAV_FLOOR - 0.5, ESP['z0'] + 3.5), (52, ESP['y1'], ESP['z0'] + ESP['h'] - 3.5))
    boolean(d, sensor_bay() + motor_posts() + [stop_rib(), front_wall, tp_rest, esp_pad], 'UNION')
    return boolean(d, [cyl('shaft_hole', Vector((0, (FRONT_Y + POCKET_Y0) / 2, 0)), SHAFT_HOLE_R, POCKET_Y0 - FRONT_Y + 2, 'y')])


def stop_rib():
    """Stop rib, placed so the tab touches it right at STOP_DEG (first contact is on its inner edge)."""
    rib = box('stop_rib', (RIB_R0, POCKET_Y0 - 0.1, -TAB_HALF_W), (RIB_R1, RIB_Y1, TAB_HALF_W))
    reach = 2 * math.degrees(math.atan(TAB_HALF_W / RIB_R0))
    rib.matrix_world = Matrix.Rotation(math.radians(STOP_DEG + reach), 4, 'Y')
    return rib


def prism(name, section, z0, z1, mat=None):
    """Vertical prism with a polygonal section in the xy plane."""
    bm = bmesh.new()
    low = [bm.verts.new((x, y, z0)) for x, y in section]
    high = [bm.verts.new((x, y, z1)) for x, y in section]
    bm.faces.new(low[::-1])
    bm.faces.new(high)
    n = len(section)
    for i in range(n):
        bm.faces.new((low[i], low[(i + 1) % n], high[(i + 1) % n], high[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return link(name, bm, mat)


def dovetail(inset, y_in, y_wall):
    return [(-CH_W_IN / 2 + inset, y_in), (CH_W_IN / 2 - inset, y_in), (CH_W_WALL / 2 - inset, y_wall), (-CH_W_WALL / 2 + inset, y_wall)]


def plate():
    """Printed wall plate with a single countersunk screw; the disc slides down onto it."""
    y_in = BACK_Y - CH_DEPTH + PLATE_GAP
    p = prism('wall_plate', dovetail(PLATE_GAP, y_in, BACK_Y), SCREW_Z - PLATE_H / 2, SCREW_Z + PLATE_H / 2)
    boolean(p, [cyl('plate_hole', Vector((0, BACK_Y - 1, SCREW_Z)), 2.2, 10, 'y'),
                cyl('plate_countersink', Vector((0, y_in + 0.7, SCREW_Z)), 4.2, 1.6, 'y')])
    head = cyl('wall_plate_screw', Vector((0, y_in + 0.6, SCREW_Z)), 4.0, 1.2, 'y', 'metal')
    return [scene.paint(p, 'gray'), head]


def extrude(name, section, a0, a1, axis):
    """Prism with a polygonal section: with axis 'x' the section is in yz, with 'y' in xz (a0, a1 is the span along the axis)."""
    if axis == 'x':
        ob = prism(name, section, a0, a1)
        ob.data.transform(Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))))
    else:
        ob = prism(name, section, -a1, -a0)
        ob.data.transform(Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1))))
    return ob


def arc(c, r, a0, a1, seg=8):
    return [(c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * i / seg)), c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * i / seg)))
            for i in range(seg + 1)]


def rounded(x0, y0, x1, y1, r, only_top=False):
    """Rectangle with rounded corners; only_top keeps the two bottom ones square."""
    low = [(x0, y0), (x1, y0)] if only_top else arc((x0 + r, y0 + r), r, 180, 270) + arc((x1 - r, y0 + r), r, 270, 360)
    return low + arc((x1 - r, y1 - r), r, 0, 90) + arc((x0 + r, y1 - r), r, 90, 180)


def desk_stand():
    """L-shaped desk stand printed upright: base, post behind the disc and the wall plate tongue on top.

    The tongue has the same profile, clearance and height as plate(), so the disc slides down the same way as on the
    wall and the top of the channel stops it. Under the tongue a 45° chamfer joins it to the post with no overhang when printing.
    """
    top, bot = CH_TOP - PLATE_GAP, -AXIS_H
    p0, p1, seat = BACK_Y + STAND_GAP, BACK_Y + STAND_GAP + POST_T, -AXIS_H + STAND_T
    body = prism('stand', rounded(-STAND_W / 2, STAND_FRONT, STAND_W / 2, STAND_BACK, STAND_CORNER), bot, seat)
    # Post with its two fillets, as wide as the post; it goes down to the bottom of the base so the union is a single solid.
    profile = ([(p0 - STAND_FILLET - 1, bot), (p1 + STAND_REAR_R + 1, bot), (p1 + STAND_REAR_R + 1, seat)]
               + arc((p1 + STAND_REAR_R, seat + STAND_REAR_R), STAND_REAR_R, 270, 180) + [(p1, top), (p0, top)]
               + arc((p0 - STAND_FILLET, seat + STAND_FILLET), STAND_FILLET, 0, -90) + [(p0 - STAND_FILLET - 1, seat)])
    post = extrude('stand_post', profile, -POST_W / 2, POST_W / 2, 'x')
    boolean(post, [extrude('stand_front', rounded(-POST_W / 2, bot - 1, POST_W / 2, top, POST_R, True), p0 - STAND_FILLET - 2, p1 + STAND_REAR_R + 2, 'y')],
            'INTERSECT')
    boolean(body, [post], 'UNION')
    y_in = BACK_Y - CH_DEPTH + PLATE_GAP
    d = dovetail(PLATE_GAP, y_in, BACK_Y)
    neck = d[:3] + [(d[2][0], p0 + 0.5), (d[3][0], p0 + 0.5)] + d[3:]
    z0 = SCREW_Z - PLATE_H / 2
    tongue = prism('stand_tongue', neck, z0 - 2 * CH_DEPTH, top)
    boolean(tongue, [extrude('stand_chamfer', [(y_in - 5, z0 + 5), (p0 + 1, z0 - (p0 + 1 - y_in)), (p0 + 1, bot), (y_in - 5, bot)], -40, 40, 'x')])
    boolean(body, [tongue], 'UNION')
    fx, fy = STAND_W / 2 - FOOT_INSET, (STAND_FRONT + FOOT_INSET, STAND_BACK - FOOT_INSET)
    boolean(body, [cyl(f'stand_foot{i}', Vector((sx * fx, y, bot)), FOOT_R, 2 * FOOT_DEPTH, 'z') for i, (sx, y) in
                   enumerate((sx, y) for sx in (-1, 1) for y in fy)])
    return scene.paint(body, 'gray')


def support():
    """Support polygon: the centers of the rubber feet (x0, x1, y0, y1), more conservative than the edge of the base."""
    fx = STAND_W / 2 - FOOT_INSET
    return -fx, fx, STAND_FRONT + FOOT_INSET, STAND_BACK - FOOT_INSET


def volume_center(o):
    """Volume (cm³) and world centroid of a closed mesh, summing tetrahedra against the origin."""
    bm = bmesh.new()
    bm.from_object(o, bpy.context.evaluated_depsgraph_get())
    bm.transform(o.matrix_world)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    vol, c = 0.0, Vector()
    for f in bm.faces:
        a, b, e = (v.co for v in f.verts)
        dv = a.dot(b.cross(e)) / 6
        vol += dv
        c += dv * (a + b + e) / 4
    bm.free()
    return abs(vol) / 1000, c / vol     # mirrored parts sum a negative volume; the centroid does not change


def lowest(objs):
    return min((o.matrix_world @ v.co).z for o in objs for v in o.data.vertices)


def overhangs(o, orient):
    """Worst overhang (degrees from vertical) of the downward faces off the bed; flat ceilings are bridges."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.transform(orient @ o.matrix_world)
    z0 = min(v.co.z for v in bm.verts)
    worst, bridge = 0.0, 0.0
    for f in bm.faces:
        if f.normal.z >= 0 or min(v.co.z for v in f.verts) < z0 + 0.01:
            continue
        if f.normal.z < -0.999:
            bridge += f.calc_area()
        else:
            worst = max(worst, math.degrees(math.asin(-f.normal.z)))
    bm.free()
    return {'max_overhang_degrees': round(worst, 1), 'bridges_mm2': round(bridge)}


def bird():
    """Printed bird from the original (mirrored into the assembly frame), hanging, and the coupler to the motor shaft.

    The original coupler is a solid Ø14 rod; the 28BYJ-48 double-flat hole is added to it (Ø5, flats at 3).

    The wings and the pin turn together as one part; the body, with the enlarged hole, sits in the middle.
    Returns (body and coupler, wings and pin).
    """
    mirror = Matrix.Translation((0, BIRD_Y, 0)) @ Matrix.Diagonal((-1, 1, 1, 1))
    body = stl('bird_base', 'bird_body', 'yellow')
    body.matrix_world = mirror
    p = mirror @ Vector((-WING_PIVOT.x, 0, WING_PIVOT.z))
    boolean(body, [cyl('pin_hole', Vector((p.x, BIRD_Y + 2.5, p.z)), WING_HOLE_R, 7, 'y')])
    wings = []
    for base, name, dy in (('wing_front_base', 'wing_front', -WING_GAP), ('wing_back_base', 'wing_back', WING_GAP)):
        ob = stl(base, name, 'orange')
        ob.matrix_world = Matrix.Translation((0, dy, 0)) @ mirror
        wings.append(ob)
    y0 = BIRD_Y - WING_GAP - 4
    wings.append(cyl('wing_pin', Vector((p.x, y0 + PIN_LEN / 2, p.z)), 7.1, PIN_LEN, 'y', 'orange'))
    coupler = stl('coupler_base', 'coupler', 'gray')
    boolean(coupler, [box('coupler_excess', (-10, -40, -10), (10, BIRD_Y - 7, 10))])   # 7 mm of the ring still sticks out
    shaft = MOTOR_FACE - 1.5        # tip of the hub: the shaft comes out of there toward the front
    d_hole = cyl('d_hole', Vector((0, shaft - 4.6, 0)), 2.6, 9.6, 'y')
    boolean(d_hole, [box('flats', (-1.6, shaft - 10, -3), (1.6, shaft + 1, 3))], 'INTERSECT')
    boolean(coupler, [d_hole])
    tab = prism('stop_tab', [(TAB_R0, TAB_Y0), (TAB_R1, TAB_Y1), (TAB_R0, TAB_Y1)], -TAB_HALF_W, TAB_HALF_W)
    boolean(coupler, [tab], 'UNION')
    return [body, coupler], wings


def wing_hang_angle(wings):
    """Fixed world angle at which the wings hang: their center of mass sits below the pin."""
    dg = bpy.context.evaluated_depsgraph_get()
    total, cm = 0.0, Vector()
    for o in wings[:2]:
        me = o.evaluated_get(dg).to_mesh()
        for poly in me.polygons:
            a, b, c = (o.matrix_world @ me.vertices[i].co for i in poly.vertices[:3])
            if len(poly.vertices) != 3:
                continue
            v = a.dot(b.cross(c)) / 6
            total += v
            cm += v * (a + b + c) / 4
        o.evaluated_get(dg).to_mesh_clear()
    d = cm / total - WING_PIVOT
    for a in (math.atan2(d.x, d.z), math.atan2(d.x, d.z) + math.pi):
        r = Matrix.Rotation(-a, 4, 'Y') @ d
        if abs(r.x) < 1e-6 and r.z < 0:
            return -a
    raise RuntimeError('no equilibrium angle')


def place(objs, base, angle, lift=0.0):
    """Turns the bird about the shaft; the wings follow the pin but keep their equilibrium angle."""
    rot = Matrix.Translation((0, 0, lift)) @ Matrix.Rotation(math.radians(angle), 4, 'Y')
    pivot = rot @ WING_PIVOT
    hang = Matrix.Translation(pivot) @ Matrix.Rotation(WING_ANGLE, 4, 'Y') @ Matrix.Translation(-WING_PIVOT)
    for o in objs:
        o.matrix_world = (hang if o.name.startswith('wing') else rot) @ base[o.name]
    bpy.context.view_layer.update()


# ---------- assembly and checks ----------

scene.reset()
cam = scene.stage(wall_y=BACK_Y + 0.05, center=(0, 0, HEIGHT))
comps = motor() + uln2003() + battery() + tp4056() + esp32c3() + scd41() + button() + switch()
body = disc()
mount = plate()
rigid, wings = bird()
bpy.context.view_layer.update()
WING_ANGLE = wing_hang_angle(wings)
moving = rigid + wings

hanging = {o.name: o.matrix_world.copy() for o in moving}
# The coupler grips the shaft and goes into the bird.
allowed = [{'coupler', 'motor_shaft'}, {'coupler', 'motor_hub'}, {'coupler', 'bird_body'}, {'wing_pin', 'bird_body'}]
report = {'component_collisions': collisions(comps + [body] + mount, allowed)}
dg = bpy.context.evaluated_depsgraph_get()
bird_cm3 = 0.0
for o in [rigid[0]] + wings[:2]:
    bm = bmesh.new()
    bm.from_object(o, dg)
    bird_cm3 += bm.calc_volume(signed=False) / 1000
    bm.free()
report['bird_cm3'] = round(bird_cm3, 1)
sweep = []
for k in range(SWEEP_STEPS + 1):
    angle = 180 * k / SWEEP_STEPS
    place(moving, hanging, angle)
    hits = [h for h in collisions(moving + [body] + comps, allowed) if any(n.startswith(('bird', 'coupler', 'wing')) for n in h)]
    sweep.append({'degrees': round(angle), 'collisions': hits})
report['turn'] = sweep
report['stop'] = {}
for angle in (181, STOP_DEG + 1):
    place(moving, hanging, angle)
    report['stop'][f'{angle:g}'] = [h for h in collisions(moving + [body], allowed) if 'coupler' in h]
print('stop:', report['stop'])
report['wing_angle_degrees'] = round(math.degrees(WING_ANGLE), 1)

# ---------- desk stand ----------

# The wings keep hanging below the pin, so the lowest point is not always the tip of the body: sweep the whole turn.
STAND_SWEEP = [180 * k / SWEEP_STEPS for k in range(SWEEP_STEPS + 1)] + [STOP_DEG]
reach = 0.0
for angle in STAND_SWEEP:
    place(moving, hanging, angle)
    reach = max(reach, -lowest(moving))
AXIS_H = math.ceil(STAND_T + STAND_CLEAR + reach)
stand = desk_stand()
x0, x1, y0, y1 = support()
fixed_g = [(v * PLA_EFF, c) for v, c in (volume_center(o) for o in (body, stand))]
fixed_g += [(g, sum((bpy.data.objects[n].matrix_world @ Vector(b) for b in bpy.data.objects[n].bound_box), Vector()) / 8)
            for n, g in PARTS_G.items()]
balance, hits = [], []
for angle in STAND_SWEEP:
    place(moving, hanging, angle)
    parts = fixed_g + [(v * PLA_EFF, c) for v, c in (volume_center(o) for o in moving)]
    mass = sum(m for m, _ in parts)
    cm = sum((m * c for m, c in parts), Vector()) / mass
    h = cm.z + AXIS_H
    side = min(cm.x - x0, x1 - cm.x)
    balance.append({'degrees': round(angle), 'cm_mm': [round(v, 1) for v in (cm.x, cm.y, h)],
                    'margin_mm': {'left': round(cm.x - x0, 1), 'right': round(x1 - cm.x, 1), 'front': round(cm.y - y0, 1), 'back': round(y1 - cm.y, 1)},
                    'tip_degrees': {'side': round(math.degrees(math.atan(side / h)), 1),
                                    'front': round(math.degrees(math.atan((cm.y - y0) / h)), 1),
                                    'back': round(math.degrees(math.atan((y1 - cm.y) / h)), 1)}})
    hits += [(round(angle), *h_) for h_ in collisions(moving + [stand], allowed) if 'stand' in h_]
worst = {k: min(b['margin_mm'][k] for b in balance) for k in balance[0]['margin_mm']}
tilt = {k: min(b['tip_degrees'][k] for b in balance) for k in balance[0]['tip_degrees']}
# USB-C plugs inserted: the ESP one comes out the back, the charger one out the right rim.
esp_x, esp_z = ESP['x1'] - 1.2 - 1.6, ESP['z0'] + 9
tp_y = (TP['y0'] + TP['y1']) / 2
plugs = [box('plug_esp', (esp_x - 3.5, ESP['y1'], esp_z - 6.5), (esp_x + 3.5, ESP['y1'] + 45, esp_z + 6.5)),
         box('plug_tp', (TP['x1'] - 2, tp_y - 6.5, USB_Z - 3.5), (TP['x1'] + 45, tp_y + 6.5, USB_Z + 3.5))]
plug_hits = [h for h in collisions(plugs + [stand]) if 'stand' in h]
for o in plugs:
    bpy.data.objects.remove(o)
# Seated disc: it drops PLATE_GAP until the top of the channel rests on the tongue; just before that it touches nothing else.
stand.location.z += PLATE_GAP - 0.05
bpy.context.view_layer.update()
seated = [h for h in collisions([stand, body] + comps) if 'stand' in h]
stand.location.z -= PLATE_GAP - 0.05
bpy.context.view_layer.update()
report['stand'] = {
    'axis_height_mm': AXIS_H,
    'bird_reach_below_axis_mm': round(reach, 1),
    'bird_base_clearance_mm': round(AXIS_H - STAND_T - reach, 1),
    'base_mm': [STAND_W, STAND_BACK - STAND_FRONT, STAND_T],
    'post_mm': {'width': POST_W, 'thickness': POST_T, 'y': [BACK_Y + STAND_GAP, BACK_Y + STAND_GAP + POST_T]},
    'total_height_mm': round(AXIS_H + CH_TOP - PLATE_GAP, 1),
    'printed_density_g_cm3': round(PLA_EFF, 2),
    'mass_g': round(sum(m for m, _ in parts)),
    'stand_g': round(fixed_g[1][0]),
    'feet_support_mm': {'x': [x0, x1], 'y': [y0, y1]},
    'min_margin_mm': worst,
    'min_tip_degrees': tilt,
    'balance': balance,
    'static_collisions': [h for h in collisions([stand, body] + comps) if 'stand' in h],
    'turn_collisions': hits,
    'seated_collisions': seated,
    'drop_to_stop_mm': PLATE_GAP,
    'blocked_usb_plugs': plug_hits,
    'printing': overhangs(stand, Matrix()),
}
print('stand:', {k: report['stand'][k] for k in ('axis_height_mm', 'bird_base_clearance_mm', 'min_margin_mm', 'min_tip_degrees',
                                                 'static_collisions', 'turn_collisions', 'seated_collisions', 'blocked_usb_plugs', 'printing')})
json.dump(report, open(os.path.join(OUT, 'report_disc.json'), 'w'), indent=1)

# Printed parts, in print orientation and resting on the bed (z=0).
UP = Matrix.Rotation(math.radians(90), 4, 'X')       # the min y face ends up at the bottom
DOWN = Matrix.Rotation(math.radians(-90), 4, 'X')    # the max y face ends up at the bottom
PRINTS = {'disc': UP, 'wall_plate': DOWN, 'bird_body': UP, 'wing_front': UP, 'wing_back': UP,
          'wing_pin': UP, 'coupler': UP, 'button_cap': Matrix.Rotation(math.radians(-90), 4, 'Y'),
          'stand': Matrix()}   # standing as used: the base on the bed and the tongue on top, no supports


def export_stl(name, orient, folder):
    src = bpy.data.objects[name]
    parts = [src] + [o for o in bpy.data.objects if o.name == name + '_stem']
    bm = bmesh.new()
    for o in parts:
        tmp = bmesh.new()
        tmp.from_mesh(o.data)
        m = orient @ o.matrix_world
        tmp.transform(m)
        if m.determinant() < 0:
            bmesh.ops.reverse_faces(tmp, faces=tmp.faces)
        me = bpy.data.meshes.new('tmp')
        tmp.to_mesh(me)
        tmp.free()
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    lo = Vector([min(v.co[i] for v in bm.verts) for i in range(3)])
    hi = Vector([max(v.co[i] for v in bm.verts) for i in range(3)])
    bmesh.ops.translate(bm, vec=Vector((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z)), verts=bm.verts)
    open_edges = sum(1 for e in bm.edges if not e.is_manifold)
    me = bpy.data.meshes.new(name + '_stl')
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name + '_stl', me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.ops.wm.stl_export(filepath=os.path.join(folder, name + '.stl'), export_selected_objects=True, apply_modifiers=False)
    bpy.data.objects.remove(ob)
    return {'mm': [round(v, 1) for v in hi - lo], 'open_edges': open_edges}


if '--stl' in sys.argv:
    place(moving, hanging, 180)
    folder = os.path.join(OUT, 'stl')
    os.makedirs(folder, exist_ok=True)
    report['stl'] = {n: export_stl(n, m, folder) for n, m in PRINTS.items()}
    json.dump(report, open(os.path.join(OUT, 'report_disc.json'), 'w'), indent=1)
    print(json.dumps(report['stl'], indent=1))
print('component collisions:', report['component_collisions'])
print('turn with collisions:', [s for s in sweep if s['collisions']])

if '--no-render' not in sys.argv:
    R = os.path.join(OUT, 'render')
    static = comps + [body]

    # On the table with the stand: no wall or plate, with the lights lowered to the height of the disc.
    lights = [bpy.data.objects[n] for n in ('key', 'fill', 'rim')]
    for o in lights:
        o.location.z -= HEIGHT - AXIS_H
    for o in [bpy.data.objects['wall']] + mount:
        o.hide_render = True
    for o in static + [stand]:
        o.location.z += AXIS_H
    TABLE = (0, 0, AXIS_H - 20)
    place(moving, hanging, 180, AXIS_H)
    scene.shot(cam, os.path.join(R, 'alpiste_stand_up.png'), (420, -900, AXIS_H + 160), TABLE)
    place(moving, hanging, 0, AXIS_H)
    scene.shot(cam, os.path.join(R, 'alpiste_stand_down.png'), (420, -900, AXIS_H + 160), TABLE)
    # From the side, with the center of mass (bird up) and its plumb line to the table between the feet.
    place(moving, hanging, 180, AXIS_H)
    _, cm_y, cm_h = balance[SWEEP_STEPS]['cm_mm']
    red = bpy.data.materials.new('plumb')
    red.use_nodes = True
    red.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.8, 0.05, 0.05, 1)
    # The mark goes on the camera side, outside the disc that would hide it; in the side view only its y matters.
    mx = STAND_W / 2 + 15
    marks = [cyl('plumb_mark', Vector((mx, cm_y, cm_h / 2)), 0.7, cm_h, 'z'), cyl('cm_mark', Vector((mx, cm_y, cm_h)), 5, 1.5, 'x')]
    for o in marks:
        o.data.materials.append(red)
    scene.shot(cam, os.path.join(R, 'alpiste_stand_side.png'), (1200, 20, 170), (0, 20, 165))
    for o in marks:
        bpy.data.objects.remove(o)
    for o in static + [stand]:
        o.location.z -= AXIS_H
    stand.hide_render = True
    for o in [bpy.data.objects['wall']] + mount:
        o.hide_render = False
    for o in lights:
        o.location.z += HEIGHT - AXIS_H

    for o in static + mount:
        o.location.z += HEIGHT
    FRONT, TARGET = (380, -900, HEIGHT + 120), (0, 0, HEIGHT)
    place(moving, hanging, 180, HEIGHT)
    scene.shot(cam, os.path.join(R, 'alpiste_up.png'), FRONT, TARGET)
    place(moving, hanging, 0, HEIGHT)
    scene.shot(cam, os.path.join(R, 'alpiste_down.png'), FRONT, TARGET)
    place(moving, hanging, 90, HEIGHT)
    scene.shot(cam, os.path.join(R, 'alpiste_turn.png'), FRONT, TARGET)
    place(moving, hanging, 180, HEIGHT)
    scene.shot(cam, os.path.join(R, 'alpiste_rim.png'), (520, -160, HEIGHT + 60), (45, 20, HEIGHT - 5))

    scene.shot(cam, os.path.join(R, 'alpiste_side.png'), (700, -60, HEIGHT + 40), (0, 10, HEIGHT - 10))

    # How it hangs: the plate screwed on and the disc above it, before sliding it down.
    for o in static:
        o.location.z += MOUNT_LIFT
    place(moving, hanging, 180, HEIGHT + MOUNT_LIFT)
    scene.shot(cam, os.path.join(R, 'alpiste_mounting.png'), (330, -620, HEIGHT + 140), (0, 30, HEIGHT + 50))

    # Back without the wall: the channel halfway down over the plate.
    bpy.data.objects['wall'].hide_render = True
    for o in static:
        o.location.z -= MOUNT_LIFT - 25
    place(moving, hanging, 180, HEIGHT + 25)
    scene.shot(cam, os.path.join(R, 'alpiste_back.png'), (-200, 560, HEIGHT - 80), (0, 40, HEIGHT - 15))

    # Section through the center: the sensor bay with the hole on top, seen from the left.
    for o in static:
        o.location.z -= 25
    place(moving, hanging, 180, HEIGHT)

    # Stop seen from the wall, without the electronics: coupler tab 3° from the rib, with the bird up.
    for o in comps:
        o.hide_render = True
    scene.shot(cam, os.path.join(R, 'alpiste_stop.png'), (35, 190, HEIGHT + 25), (0, 10, HEIGHT))
    for o in comps:
        o.hide_render = False

    for o in [body] + [c for c in comps if c.name.startswith('motor')]:
        boolean(o, [box('cut_' + o.name, (-80, -80, HEIGHT - 80), (0, 80, HEIGHT + 80))])
    for o in moving:
        o.hide_render = True
    scene.shot(cam, os.path.join(R, 'alpiste_sensor.png'), (-260, 60, HEIGHT + 90), (0, 25, HEIGHT + 30))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'disc.blend'))
