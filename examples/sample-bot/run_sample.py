"""Runs the local pipeline (steps 3-9 and 12) on the sample bot. Also the toolkit's smoke test: it exits 1 if a step fails.

  blender -b --factory-startup --python examples/sample-bot/run_sample.py [-- --out <dir>]

Output goes to examples/sample-bot/out (ignored by git). Needs only Blender: no Colab, GPU or Roblox account.
"""

import os
import subprocess
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "..", "skills", "roblox-hunyuan-character", "scripts")
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[argv.index("--out") + 1]) if "--out" in argv else os.path.join(HERE, "out")
BONES = {"HumanoidRootNode", "LowerTorso", "UpperTorso", "Head"} | {
    s + b for s in ("Right", "Left") for b in ("UpperArm", "LowerArm", "Hand", "UpperLeg", "LowerLeg", "Foot")}
PARTS = {"BotBackpackCrate", "BotHead", "BotHands", "BotBoots", "BotBody"}


def o(name):
    return os.path.join(OUT, name)


def fail(why):
    print("[sample] FAILED:", why)
    sys.exit(1)


def step(script, makes, *args):
    for m in makes:  # so a file left by an earlier run cannot pass for this one's
        if os.path.exists(o(m)):
            os.remove(o(m))
    print(f"\n=== {os.path.basename(script)}", flush=True)
    code = subprocess.call([bpy.app.binary_path, "-b", "--factory-startup", "--python-exit-code", "1",
                            "--python", script, "--", *args])
    gone = [m for m in makes if not os.path.exists(o(m))]
    if code or gone:
        fail(f"{os.path.basename(script)} exited {code}, missing output {gone}")


def s(name):
    return os.path.join(SCRIPTS, name)


os.makedirs(OUT, exist_ok=True)
rig, parts = os.path.join(HERE, "rig.json"), os.path.join(HERE, "parts.json")
step(os.path.join(HERE, "make_sample.py"), ["raw.glb"], "--out", o("raw.glb"))
step(s("blender_cleanup.py"), ["clean.blend"], "--in", o("raw.glb"), "--name", "SampleBot", "--height", "5",
     "--tris", "18000", "--out-blend", o("clean.blend"))
step(s("render_check.py"), ["bot_front.png"], "--in", o("clean.blend"), "--out", OUT, "--name", "bot")
step(s("measure_grid.py"), ["bot_grid_front.png"], "--in", o("clean.blend"), "--out", OUT, "--name", "bot")
step(s("project_parts.py"), ["parts.blend", "bot_parts_front.png"], "--in", o("clean.blend"), "--spec", parts,
     "--out-blend", o("parts.blend"), "--preview", OUT, "--name", "bot")
step(s("clean_topology.py"), ["topo.blend"], "--in", o("parts.blend"), "--out-blend", o("topo.blend"))
step(s("fit_and_skin.py"), ["rigged.blend", "bot_fit_front.png"], "--in", o("clean.blend"), "--spec", rig,
     "--out-blend", o("rigged.blend"), "--preview", OUT, "--name", "bot")
step(s("export_parts_fbx.py"), ["sample_bot.fbx"], "--rig", o("rigged.blend"), "--parts", o("parts.blend"),
     "--offset", "0,0.19,0", "--out", o("sample_bot.fbx"))

# read the FBX back: it must hold the full R15 skeleton and every part, at the right size
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=o("sample_bot.fbx"))
rigs = [x for x in bpy.data.objects if x.type == "ARMATURE"]
meshes = [x for x in bpy.data.objects if x.type == "MESH"]
if len(rigs) != 1 or {b.name for b in rigs[0].data.bones} != BONES:
    fail("the FBX does not hold one full R15 skeleton")
if {m.name for m in meshes} != PARTS or any(m.find_armature() != rigs[0] for m in meshes):
    fail(f"unexpected parts {[m.name for m in meshes]}")
bpy.context.view_layer.update()
zs = [(m.matrix_world @ v.co).z for m in meshes for v in m.data.vertices]
if abs(min(zs)) > 0.05 or abs(max(zs) - 5) > 0.05:
    fail(f"height {min(zs):.2f}..{max(zs):.2f}, expected 0..5 studs")
# knees and elbows need vertices near the joint, or the limb shears instead of bending
co = [m.matrix_world @ v.co for m in meshes for v in m.data.vertices]
for bone in ("RightLowerLeg", "LeftLowerLeg", "RightLowerArm", "LeftLowerArm"):
    joint = rigs[0].matrix_world @ rigs[0].data.bones[bone].head_local
    near = sum((c - joint).length < 0.4 for c in co)
    if near < 24:
        fail(f"only {near} vertices around the {bone} joint: it cannot bend cleanly")
print(f"\n[sample] PASSED: {len(meshes)} parts on {len(BONES)} bones -> {o('sample_bot.fbx')}")
