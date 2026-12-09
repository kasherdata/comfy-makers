"""Wrap a base mesh onto a 3D scan/sculpt in Blender, then bake the scan's colours onto the base mesh's UVs.

  blender -b --factory-startup -P blender_wrap.py -- BASE_MESH SCAN OUT.glb [HEIGHT_M] [TEXTURE_SIZE]

BASE_MESH: your clean, game-ready body (.glb/.gltf/.fbx/.obj), ideally already rigged, standing in the SAME pose as the
scan (the Character Maker asks for a relaxed A-pose) and facing the same way.
SCAN: the .glb from the Character Maker. OUT: where to save the wrapped base mesh.

What it does:
 1. Scales both to HEIGHT_M (default 1.75 m), feet on the floor, centred.
 2. Pulls the base mesh onto the scan's surface in rounds: strong smoothing first (so the shape follows the big forms without
    tearing), less each round, almost none in the last (so it ends up on the surface). Point order and UVs stay the same,
    so rigging and UVs keep working.
 3. Bakes the scan's colours onto the base mesh's UVs (Cycles, CPU) and saves the texture next to OUT.
It is a starting point, not magic: check the result and fix what's off by hand (see docs/WRAPPING.md).
"""
import os
import sys

import bpy

args = sys.argv[sys.argv.index("--") + 1:]
BASE, SCAN, OUT = args[0], args[1], args[2]
HEIGHT = float(args[3]) if len(args) > 3 else 1.75
TEX = int(args[4]) if len(args) > 4 else 2048


def load(path):
    before = set(bpy.data.objects)
    ext = os.path.splitext(path)[1].lower()
    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=path)
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=path)
    elif ext == ".obj":
        bpy.ops.wm.obj_import(filepath=path)
    else:
        raise SystemExit("Unsupported file: " + path)
    return [o for o in bpy.data.objects if o not in before]


def one_mesh(objs, name):
    meshes = [o for o in objs if o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    m = bpy.context.view_layer.objects.active
    m.name = name
    return m


def bounds(objs):
    import mathutils
    pts = [o.matrix_world @ mathutils.Vector(c) for o in objs if o.type == "MESH" for c in o.bound_box]
    lo = mathutils.Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = mathutils.Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


def normalise(objs):
    """Scale/move the top-level objects so the meshes stand HEIGHT tall, feet at z=0, centred on x/y."""
    roots = [o for o in objs if o.parent is None]
    lo, hi = bounds(objs)
    s = HEIGHT / max(hi.z - lo.z, 1e-6)
    for o in roots:
        o.scale *= s
    bpy.context.view_layer.update()
    lo, hi = bounds(objs)
    shift = ((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z)
    for o in roots:
        o.location.x -= shift[0]
        o.location.y -= shift[1]
        o.location.z -= shift[2]
    bpy.context.view_layer.update()


bpy.ops.wm.read_factory_settings(use_empty=True)
base_objs = load(BASE)
normalise(base_objs)
scan_objs = load(SCAN)
normalise(scan_objs)
scan = one_mesh(scan_objs, "scan")
base_meshes = [o for o in base_objs if o.type == "MESH"]
print("base meshes:", [o.name for o in base_meshes], "scan faces:", len(scan.data.polygons))

# Pull the base onto the scan in rounds, strong smoothing first.
ROUNDS = [(1.0, 30), (0.6, 15), (0.3, 6), (0.1, 2), (0.0, 0)]
for body in base_meshes:
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = body
    body.select_set(True)
    if body.data.shape_keys:
        print("note:", body.name, "has shape keys; only the base shape is wrapped")
    for factor, iters in ROUNDS:
        sw = body.modifiers.new("wrap", "SHRINKWRAP")
        sw.target = scan
        sw.wrap_method = "NEAREST_SURFACEPOINT"
        bpy.ops.object.modifier_move_to_index(modifier=sw.name, index=0)
        names = [sw.name]
        if iters:
            cs = body.modifiers.new("relax", "CORRECTIVE_SMOOTH")
            cs.factor, cs.iterations, cs.smooth_type = factor, iters, "LENGTH_WEIGHTED"
            cs.rest_source = "ORCO"
            bpy.ops.object.modifier_move_to_index(modifier=cs.name, index=1)
            names.append(cs.name)
        for n in names:
            bpy.ops.object.modifier_apply(modifier=n)
    print("wrapped", body.name)

# Bake the scan's colours onto each base mesh's UVs.
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 4
scene.render.bake.use_selected_to_active = True
scene.render.bake.cage_extrusion = 0.02 * HEIGHT / 1.75
scene.render.bake.max_ray_distance = 0.06 * HEIGHT / 1.75
out_dir = os.path.dirname(os.path.abspath(OUT))
for body in base_meshes:
    if not body.data.uv_layers:
        bpy.ops.object.select_all(action="DESELECT")
        bpy.context.view_layer.objects.active = body
        body.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project()
        bpy.ops.object.mode_set(mode="OBJECT")
    img = bpy.data.images.new(body.name + "_color", TEX, TEX)
    mat = bpy.data.materials.new(body.name + "_wrapped")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = img
    mat.node_tree.links.new(tex.outputs["Color"], nodes["Principled BSDF"].inputs["Base Color"])
    nodes.active = tex
    body.data.materials.clear()
    body.data.materials.append(mat)
    bpy.ops.object.select_all(action="DESELECT")
    scan.select_set(True)
    body.select_set(True)
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR"})
    img.filepath_raw = os.path.join(out_dir, body.name + "_color.png")
    img.file_format = "PNG"
    img.save()
    print("baked", img.filepath_raw)

bpy.data.objects.remove(scan, do_unlink=True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB")
print("saved", OUT)
