"""Builds the sample bot: a plain one-shell character standing in for a Hunyuan mesh. No AI or downloads involved.

  blender -b --factory-startup --python make_sample.py -- --out <sample_raw.glb>
"""

import os
import sys

import bpy
from mathutils import Vector

out = os.path.abspath(sys.argv[sys.argv.index("--out") + 1])
bpy.ops.wm.read_factory_settings(use_empty=True)


def box(loc, size):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    bpy.context.object.scale = size
    bpy.ops.object.transform_apply(scale=True)
    mod = bpy.context.object.modifiers.new("Bevel", "BEVEL")
    mod.width, mod.segments = min(size) * 0.25, 3
    bpy.ops.object.modifier_apply(modifier=mod.name)


def tube(a, b, radius):
    a, b = Vector(a), Vector(b)
    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=(b - a).length, location=(a + b) / 2, vertices=24)
    bpy.context.object.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()


box((0, 0, 4.45), (1.0, 0.95, 1.0))  # head
tube((0, 0, 3.6), (0, 0, 4.1), 0.25)  # neck
box((0, 0, 2.95), (1.4, 0.8, 1.5))  # chest
box((0, 0, 2.1), (1.2, 0.7, 0.6))  # hips
box((0, 0.65, 3.0), (0.9, 0.6, 1.0))  # backpack
for s in (-1, 1):
    tube((s * 0.6, 0, 3.4), (s * 1.35, 0, 2.0), 0.22)  # arm
    box((s * 1.45, 0, 1.8), (0.4, 0.4, 0.5))  # hand
    tube((s * 0.36, 0, 2.1), (s * 0.36, 0, 0.3), 0.26)  # leg
    box((s * 0.36, -0.15, 0.17), (0.5, 0.85, 0.34))  # foot
bpy.ops.object.select_all(action="SELECT")
bpy.context.view_layer.objects.active = bpy.context.selected_objects[0]
bpy.ops.object.join()
ob = bpy.context.object
ob.name = "SampleBot"
ob.data.remesh_voxel_size = 0.065  # one shell, as Hunyuan makes; coarse enough to skip decimation
bpy.ops.object.voxel_remesh()
os.makedirs(os.path.dirname(out), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=out, use_selection=True, export_format="GLB")
print("[sample] wrote", out)
