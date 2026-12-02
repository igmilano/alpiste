"""Modeling primitives and collision checks. Units in mm."""
import bpy, bmesh, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
import scene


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


def apply(ob, mod):
    with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob]):
        bpy.ops.object.modifier_apply(modifier=mod.name)


def bevel(ob, width, segments=4):
    mod = ob.modifiers.new('bevel', 'BEVEL')
    mod.width, mod.segments, mod.limit_method = width, segments, 'ANGLE'
    apply(ob, mod)
    return ob


def boolean(ob, cutters, op='DIFFERENCE'):
    for c in cutters:
        mod = ob.modifiers.new('bool', 'BOOLEAN')
        mod.operation, mod.solver, mod.object = op, 'EXACT', c
        apply(ob, mod)
        bpy.data.objects.remove(c)
    return ob


def bvh(ob):
    bm = bmesh.new()
    bm.from_object(ob, bpy.context.evaluated_depsgraph_get())
    bm.transform(ob.matrix_world)
    tree = BVHTree.FromBMesh(bm)
    bm.free()
    return tree


def collisions(objs, allowed=()):
    """Pairs of objects that touch, except parts of the same component (same prefix) and allowed pairs."""
    trees = {o.name: bvh(o) for o in objs}
    names = sorted(trees)
    hits = []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if a.split('_')[0] == b.split('_')[0] or {a, b} in allowed:
                continue
            if trees[a].overlap(trees[b]):
                hits.append((a, b))
    return hits
