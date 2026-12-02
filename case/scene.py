"""Shared render scene: table, lights, PLA materials and camera. Units in mm."""
import bpy, math, os
from mathutils import Vector, Matrix

PLA = {
    'white': (0.80, 0.79, 0.76),
    'gray': (0.30, 0.30, 0.31),
    'yellow': (0.95, 0.70, 0.08),
    'orange': (0.90, 0.35, 0.06),
    'black': (0.03, 0.03, 0.03),
}
PARTS = {
    'pcb_green': (0.05, 0.25, 0.10, 0.4),
    'pcb_blue': (0.03, 0.10, 0.35, 0.4),
    'pcb_black': (0.02, 0.02, 0.02, 0.4),
    'metal': (0.75, 0.75, 0.75, 0.25),
    'motor_blue': (0.10, 0.25, 0.70, 0.5),
    'battery': (0.55, 0.55, 0.57, 0.35),
    'white_plastic': (0.85, 0.85, 0.82, 0.5),
    'chip': (0.02, 0.02, 0.02, 0.5),
    'copper': (0.70, 0.45, 0.20, 0.3),
}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system, sc.unit_settings.scale_length, sc.unit_settings.length_unit = 'METRIC', 0.001, 'MILLIMETERS'
    return sc


def material(name):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes['Principled BSDF']
    if name in PLA:
        rgb, rough, metal = PLA[name], 0.55, 0.0
    else:
        *rgb, rough = PARTS[name]
        metal = 1.0 if name in ('metal', 'copper') else 0.0
    bsdf.inputs['Base Color'].default_value = (*rgb, 1)
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    m.diffuse_color = (*rgb, 1)
    return m


def paint(ob, name):
    ob.data.materials.clear()
    ob.data.materials.append(material(name))
    return ob


def ghost(name='ghost'):
    """Semi-transparent material to see inside the case."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = (0.85, 0.88, 0.92, 1)
    bsdf.inputs['Alpha'].default_value = 0.18
    bsdf.inputs['Roughness'].default_value = 0.3
    m.surface_render_method = 'BLENDED' if hasattr(m, 'surface_render_method') else m.surface_render_method
    return m


def look_at(cam, loc, target):
    loc, target = Vector(loc), Vector(target)
    d = (target - loc).normalized()
    cam.matrix_world = Matrix.Translation(loc) @ d.to_track_quat('-Z', 'Y').to_matrix().to_4x4()


def stage(size=(1200, 900), samples=96, wall_y=None, center=(0, 0, 40)):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = 'METAL'
        prefs.get_devices()
        for d in prefs.devices:
            d.use = True
        sc.cycles.device = 'GPU'
    except Exception:
        pass
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.film_transparent = False
    sc.view_settings.view_transform = 'AgX'

    world = bpy.data.worlds.new('world')
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.75, 0.76, 0.78, 1)
    world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.35
    sc.world = world

    bpy.ops.mesh.primitive_plane_add(size=3000, location=(0, 0, 0))
    table = bpy.context.object
    table.name = 'table'
    m = bpy.data.materials.new('wood')
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.42, 0.30, 0.20, 1)
    b.inputs['Roughness'].default_value = 0.6
    table.data.materials.append(m)

    if wall_y is not None:
        bpy.ops.mesh.primitive_plane_add(size=3000, location=(0, wall_y, 1500), rotation=(math.radians(90), 0, 0))
        wall = bpy.context.object
        wall.name = 'wall'
        w = bpy.data.materials.new('paint')
        w.use_nodes = True
        wb = w.node_tree.nodes['Principled BSDF']
        wb.inputs['Base Color'].default_value = (0.78, 0.77, 0.74, 1)
        wb.inputs['Roughness'].default_value = 0.9
        wall.data.materials.append(w)

    for name, loc, energy, size_ in (('key', (-250, -300, 420), 9e5, 250), ('fill', (350, -150, 200), 3e5, 300),
                                     ('rim', (0, 400, 350), 4e5, 200)):
        light = bpy.data.lights.new(name, 'AREA')
        light.energy, light.size = energy, size_
        ob = bpy.data.objects.new(name, light)
        sc.collection.objects.link(ob)
        look_at(ob, Vector(loc) + Vector(center) - Vector((0, 0, 40)), center)

    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    cam.data.lens = 70
    cam.data.clip_start, cam.data.clip_end = 1, 10000
    sc.collection.objects.link(cam)
    sc.camera = cam
    return cam


def shot(cam, path, loc, target):
    look_at(cam, loc, target)
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print('render:', path)


def coin(loc=(0, 0, 0)):
    """1 euro coin (23.25 x 2.33 mm) for scale."""
    bpy.ops.mesh.primitive_cylinder_add(radius=23.25 / 2, depth=2.33, location=(loc[0], loc[1], 2.33 / 2), vertices=64)
    ob = bpy.context.object
    ob.name = 'coin_1eur'
    m = bpy.data.materials.new('euro')
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.80, 0.68, 0.35, 1)
    b.inputs['Metallic'].default_value = 1.0
    b.inputs['Roughness'].default_value = 0.35
    ob.data.materials.append(m)
    return ob
