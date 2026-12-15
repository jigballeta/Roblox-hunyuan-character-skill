"""Steps 8-9 - build an R15 skeleton from a joint table, audit it against the mesh, then skin the mesh to it.

  blender -b --factory-startup --python fit_and_skin.py -- --in <clean.blend|painted.glb> --init <rig.json>
  blender -b --factory-startup --python fit_and_skin.py -- --in <clean.blend|painted.glb> --spec <rig.json>
      --out-blend <rigged.blend> [--preview <dir>] [--name <prefix>] [--object <mesh name>] [--audit-only]

1. --init writes a starter rig.json scaled to the mesh's size. It is a guess from average proportions: correct
   the joints from the measure_grid renders.
2. --audit-only checks the joints and renders the bones over the mesh (<prefix>_fit_{front,side}.png).
3. Without --audit-only it also skins. It stops (exit 1, nothing saved) while any bone is flagged, unless the
   spec's "exceptions" gives a reason for that bone.

Spec (JSON, studs, front = -Y, floor z = 0, the character's right = -X):
  {"shift": [0, 0, 0],                             # moves the mesh onto the rig's leg line; pass the same value
                                                   # to export_parts_fbx.py --offset
   "bones": {"LowerTorso": [[hx, hy, hz], [tx, ty, tz]], ..., "RightHand": [...], ...},
                                                   # Left* is mirrored from Right* unless it is listed too
   "regions": {"UpperTorso": {"ax": [0, 0.8], "y": [-9, 0.5]}, "Hand": {"ax": [1.0, 9]}, ...},
                                                   # which faces belong to each limb in the audit; x / ax / y / z,
                                                   # ax = |x|. Limb keys have no Right / Left prefix.
   "rigid": [{"bone": "UpperTorso", "region": {"y": [0.5, 9], "z": [2.5, 9]}}],     # crates, backpacks
   "arm_guard": {"below_z": 4.6, "min_ax": 1.98, "min_z": 2.95, "radius": 0.75},    # optional, for skirts / tabards
   "exceptions": {"RightUpperLeg": "the tabard is lopsided; the mirrored bone reads 6%"}}
arm_guard: below below_z a vertex may only follow the arms if it is the hand itself: |x| > min_ax, z > min_z and
within radius of the hand bone. Everything else there goes to the nearest non-arm bone.
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

import rbx_common as rc  # noqa: E402

ROOT = "HumanoidRootNode"
PARENT = {"LowerTorso": ROOT, "UpperTorso": "LowerTorso", "Head": "UpperTorso"}
for _s in ("Right", "Left"):
    PARENT.update({f"{_s}UpperArm": "UpperTorso", f"{_s}LowerArm": f"{_s}UpperArm", f"{_s}Hand": f"{_s}LowerArm",
                   f"{_s}UpperLeg": "LowerTorso", f"{_s}LowerLeg": f"{_s}UpperLeg", f"{_s}Foot": f"{_s}LowerLeg"})
LIMBS = ("LowerTorso", "UpperTorso", "Head", "UpperArm", "LowerArm", "Hand", "UpperLeg", "LowerLeg", "Foot")
ARMS = ("UpperArm", "LowerArm", "Hand")
TOL, MIN_STUDS = 0.30, 0.15  # flag a bone only when it is over both


def limb(bone):
    return bone.replace("Right", "").replace("Left", "")


def starter(lo, hi):
    """Joint guess from average proportions. x is a fraction of half the width, z of the height."""
    w, h, y = max(-lo.x, hi.x), hi.z, (lo.y + hi.y) / 2

    def j(x, z, dy=0.0):
        return [round(x * w, 2), round(y + dy * h, 2), round(z * h, 2)]

    bones = {
        "LowerTorso": [j(0, 0.40), j(0, 0.48)], "UpperTorso": [j(0, 0.48), j(0, 0.80)],
        "Head": [j(0, 0.80), j(0, 0.97)],
        "RightUpperArm": [j(-0.70, 0.75), j(-0.78, 0.60)], "RightLowerArm": [j(-0.78, 0.60), j(-0.82, 0.46)],
        "RightHand": [j(-0.82, 0.46), j(-0.84, 0.36)],
        "RightUpperLeg": [j(-0.28, 0.40), j(-0.28, 0.22)], "RightLowerLeg": [j(-0.28, 0.22), j(-0.28, 0.07)],
        "RightFoot": [j(-0.28, 0.07), j(-0.28, 0.02, -0.07)],
    }
    arm, body = [round(0.60 * w, 2), 999], [0, round(0.60 * w, 2)]
    regions = {k: {"ax": arm if k in ARMS else body} for k in LIMBS}
    return {"shift": [0, 0, 0], "bones": bones, "regions": regions, "rigid": [], "exceptions": {}}


def read_spec(path):
    with open(path, encoding="utf-8") as fh:
        spec = json.load(fh)
    bones = dict(spec["bones"])
    for name, (h, t) in list(bones.items()):
        left = name.replace("Right", "Left")
        if name.startswith("Right") and left not in bones:
            bones[left] = [[-h[0], h[1], h[2]], [-t[0], t[1], t[2]]]
    missing, unknown = sorted(set(PARENT) - set(bones)), sorted(set(bones) - set(PARENT))
    if missing or unknown:
        raise SystemExit(f"[rig] spec bones: missing {missing}, unknown {unknown}")
    short = [k for k, (h, t) in bones.items() if (Vector(t) - Vector(h)).length < 0.01]
    if short:
        raise SystemExit(f"[rig] zero-length bones: {short}")
    no_region = [k for k in LIMBS if k not in spec.get("regions", {})]
    if no_region:
        raise SystemExit(f"[rig] spec regions: missing {no_region}")
    wrong = [k for k in spec.get("exceptions", {}) if k not in PARENT]
    if wrong:
        raise SystemExit(f"[rig] exceptions for unknown bones: {wrong}")
    spec["bones"] = {k: (Vector(h), Vector(t)) for k, (h, t) in bones.items()}
    return spec


def mask(co, region):
    ok = np.ones(len(co), dtype=bool)
    for axis, (lo, hi) in (region or {}).items():
        v = np.abs(co[:, 0]) if axis == "ax" else co[:, "xyz".index(axis)]
        ok &= (v >= lo) & (v <= hi)
    return ok


def coords(ob):
    co = np.empty(len(ob.data.vertices) * 3)
    ob.data.vertices.foreach_get("co", co)
    return co.reshape(-1, 3)  # the mesh's transforms are applied, so local = world


def load_mesh(path, name):
    meshes = rc.load(path, name)
    if not meshes:
        raise SystemExit(f"[rig] no mesh in {path}")
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        mw = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = mw
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    if ob.data.users > 1:
        ob.data = ob.data.copy()
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for o in [o for o in bpy.data.objects if o is not ob]:
        bpy.data.objects.remove(o)
    ob.modifiers.clear()
    ob.vertex_groups.clear()
    return ob


def build_rig(bones, name):
    data = bpy.data.armatures.new(name)
    rig = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(rig)
    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    eb = data.edit_bones
    root = eb.new(ROOT)
    root.head, root.tail = (0, 0, 0), (0, 0, bones["LowerTorso"][0].z)
    for b in PARENT:
        e = eb.new(b)
        e.head, e.tail = bones[b]
    for b, p in PARENT.items():
        eb[b].parent = eb[p]
    for e in eb:  # R15 joints turn about the character's side axis: keep every bone's local X along world X
        z = Vector((1, 0, 0)).cross(e.tail - e.head)
        e.align_roll(z if z.length > 1e-4 else Vector((0, 0, 1)))
    bpy.ops.object.mode_set(mode="OBJECT")
    data.bones[ROOT].use_deform = False  # no skin on the root; switched back on for the export
    return rig


def audit(ob, bones, regions):
    """Cut the mesh across each bone and compare the bone with the middle of the cut. Returns flagged bones."""
    co = coords(ob)
    edges = np.array([e.vertices[:] for e in ob.data.edges])
    pa, pb = co[edges[:, 0]], co[edges[:, 1]]
    flagged = []
    print("[audit] bone              side off         depth off        samples inside the cut")
    for name in PARENT:
        h, t = bones[name]
        key = limb(name)
        d = (t - h).normalized()
        u = Vector((1, 0, 0)) if abs(d.x) < 0.8 else Vector((0, 0, 1))
        u = (u - d * u.dot(d)).normalized()
        v = d.cross(u)
        worst, inside, cuts = [0.0, 0.0, 0.0, 0.0], 0, 0
        for i in range(1, 6):
            p = h.lerp(t, i / 6)
            da, db = (pa - np.array(p)) @ np.array(d), (pb - np.array(p)) @ np.array(d)
            cross = (da > 0) != (db > 0)
            f = (da[cross] / (da[cross] - db[cross]))[:, None]
            q = pa[cross] + (pb[cross] - pa[cross]) * f
            keep = mask(q, regions[key])
            if name != key:
                keep &= (q[:, 0] < 0) if name.startswith("Right") else (q[:, 0] > 0)
            q = q[keep] - np.array(p)
            if len(q) < 3:
                continue
            cuts += 1
            fits = True
            for k, axis in enumerate((u, v)):
                if key == "Foot" and k == 1:
                    continue  # the sole is flat and the ankle sits high: only the sideways fit means anything
                s = q @ np.array(axis)
                off, half = abs(s.min() + s.max()) / 2, max((s.max() - s.min()) / 2, 1e-6)
                worst[k] = max(worst[k], off)
                worst[k + 2] = max(worst[k + 2], off / half)
                fits &= s.min() < 0 < s.max()
            inside += fits
        bad = cuts < 3 or any(worst[k] > MIN_STUDS and worst[k + 2] > TOL for k in (0, 1))
        note = "   <-- cut found no mesh: check the joints and the region" if cuts < 3 else "   <-- off centre" if bad else ""
        print(f"[audit] {name:15s}  {worst[0]:5.2f} ({worst[2]:4.0%})    {worst[1]:5.2f} ({worst[3]:4.0%})"
              f"    {inside}/{cuts}{note}")
        if bad:
            flagged.append(name)
    return flagged


def overlay(ob, bones, out, prefix):
    lo, hi = rc.bounds([ob])
    size, mid = max(hi - lo), (lo + hi) / 2
    marks = []
    for h, t in bones.values():
        bpy.ops.mesh.primitive_cylinder_add(radius=size * 0.007, depth=(t - h).length, location=(h + t) / 2)
        stick = bpy.context.object
        stick.rotation_euler = (t - h).to_track_quat("Z", "Y").to_euler()
        stick.color = (1, 0.05, 0.05, 1)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=size * 0.012, location=h)
        bpy.context.object.color = (1, 0.8, 0.1, 1)
        marks += [stick, bpy.context.object]
    ob.color = (0.75, 0.75, 0.78, 1)
    rc.clay_scene(workbench=True, xray=0.45)
    cam = rc.camera(ortho_scale=size * 1.15)
    for label, d in (("front", rc.VIEWS["front"]), ("side", rc.VIEWS["left"])):
        cam.location = mid + d * size * 4
        rc.look_at(cam, mid)
        rc.render(os.path.join(out, f"{prefix}_fit_{label}.png"))
    for m in marks + [cam]:
        bpy.data.objects.remove(m)


def weighted(v):
    return any(g.weight > 1e-4 for g in v.groups)


def to_nearest_bone(ob, bones, indices, skip=()):
    co = coords(ob)[indices] if len(indices) else np.empty((0, 3))
    names = [n for n in bones if n not in skip]
    dist = []
    for n in names:
        h, t = (np.array(p) for p in bones[n])
        f = np.clip((co - h) @ (t - h) / ((t - h) @ (t - h)), 0, 1)[:, None]
        dist.append(np.linalg.norm(co - (h + f * (t - h)), axis=1))
    for i, k in zip(indices, np.argmin(dist, axis=0) if len(indices) else []):
        ob.vertex_groups[names[k]].add([int(i)], 1.0, "REPLACE")


def skin(ob, rig, spec):
    bones = spec["bones"]
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    for b in PARENT:
        if b not in ob.vertex_groups:
            ob.vertex_groups.new(name=b)
    empty = [v.index for v in ob.data.vertices if not weighted(v)]
    print(f"[skin] bone heat left {len(empty)} of {len(ob.data.vertices)} verts unweighted -> nearest bone")
    to_nearest_bone(ob, bones, empty)
    co = coords(ob)

    guard = spec.get("arm_guard")
    if guard:
        arms = [b for b in PARENT if limb(b) in ARMS]
        hand = np.zeros(len(co), dtype=bool)
        for side, s in (("Right", -1), ("Left", 1)):
            h, t = (np.array(p) for p in bones[f"{side}Hand"])
            f = np.clip((co - h) @ (t - h) / ((t - h) @ (t - h)), 0, 1)[:, None]
            hand |= (co[:, 0] * s > guard["min_ax"]) & (np.linalg.norm(co - (h + f * (t - h)), axis=1) < guard["radius"])
        hand &= co[:, 2] > guard["min_z"]
        freed = [int(i) for i in np.where((co[:, 2] < guard["below_z"]) & ~hand)[0]]
        for b in arms:
            ob.vertex_groups[b].remove(freed)
        empty = [v.index for v in ob.data.vertices if not weighted(v)]
        to_nearest_bone(ob, bones, empty, skip=arms)
        print(f"[skin] arm guard: {len(freed)} verts kept off the arms, {len(empty)} moved to another bone")

    rigid = []
    for r in spec.get("rigid", []):
        if r["bone"] not in PARENT:
            raise SystemExit(f"[rig] rigid region on unknown bone {r['bone']}")
        idx = [int(i) for i in np.where(mask(co, r["region"]))[0]]
        print(f"[skin] rigid: {len(idx)} verts on {r['bone']}")
        rigid.append((r["bone"], idx))

    def lock_rigid():
        for bone, idx in rigid:
            for g in ob.vertex_groups:
                g.remove(idx)
            ob.vertex_groups[bone].add(idx, 1.0, "REPLACE")

    lock_rigid()
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="WEIGHT_PAINT")
    bpy.ops.object.vertex_group_smooth(group_select_mode="ALL", factor=0.5, repeat=2)
    bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL", limit=4)
    bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    lock_rigid()
    to_nearest_bone(ob, bones, [v.index for v in ob.data.vertices if not weighted(v)])

    bare = sum(not weighted(v) for v in ob.data.vertices)
    over = sum(sum(g.weight > 1e-4 for g in v.groups) > 4 for v in ob.data.vertices)
    loose = sum(abs(sum(g.weight for g in v.groups) - 1) > 0.01 for v in ob.data.vertices)
    count = {g.index: 0 for g in ob.vertex_groups}
    for v in ob.data.vertices:
        for g in v.groups:
            count[g.group] += g.weight > 0.05
    print("[skin] verts per bone (weight > 0.05):", {g.name: count[g.index] for g in ob.vertex_groups})
    print(f"[skin] {len(ob.data.vertices)} verts: {bare} unweighted, {over} over 4 influences, {loose} not normalized")
    unused = [g.name for g in ob.vertex_groups if not count[g.index]]
    if unused:
        print(f"[skin] WARNING: no vertices follow {unused}")
    return not (bare or over or loose)


def main():
    a = rc.args()
    src = os.path.abspath(a["in"])
    ob = load_mesh(src, a.get("object"))
    if a.get("init"):
        path = os.path.abspath(a["init"])
        if os.path.exists(path):
            raise SystemExit(f"[rig] {path} already exists; delete it first to start over")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(starter(*rc.bounds([ob])), fh, indent=1)
        print(f"[rig] starter spec -> {path}. Correct the joints from the measure_grid renders, then audit.")
        return
    spec = read_spec(os.path.abspath(a["spec"]))
    if not a.get("audit-only") and not a.get("out-blend"):
        raise SystemExit("[rig] pass --out-blend <rigged.blend>, or --audit-only")
    ob.location = spec.get("shift", (0, 0, 0))
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.transform_apply(location=True)

    prefix = a.get("name", os.path.splitext(os.path.basename(src))[0])
    flagged = audit(ob, spec["bones"], spec["regions"])
    if a.get("preview"):
        overlay(ob, spec["bones"], os.path.abspath(a["preview"]), prefix)
    reasons = spec.get("exceptions", {})
    for b in flagged:
        if reasons.get(b):
            print(f"[audit] accepted {b}: {reasons[b]}")
    open_flags = [b for b in flagged if not reasons.get(b)]
    if open_flags:
        print(f"[audit] FAILED: {open_flags}. Move these joints, or explain each one under \"exceptions\".")
        sys.exit(1)
    print("[audit] passed")
    if a.get("audit-only"):
        return

    rig = build_rig(spec["bones"], f"{prefix}Rig")
    if not skin(ob, rig, spec):
        print("[skin] FAILED checks")
        sys.exit(1)
    rig.data.bones[ROOT].use_deform = True  # export_parts_fbx writes deform bones only, and R15 needs the root
    out = os.path.abspath(a["out-blend"])
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=out)
    print("[skin] saved", out)
    if any(spec.get("shift", ())):
        print("[skin] the mesh moved: pass --offset " + ",".join(f"{v:g}" for v in spec["shift"]) + " to export_parts_fbx.py")


try:
    main()
except SystemExit:
    raise
except BaseException:  # Blender exits 0 after a script error unless told otherwise
    import traceback
    traceback.print_exc()
    sys.exit(1)
