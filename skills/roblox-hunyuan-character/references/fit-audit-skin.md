# Skeleton fit, audit and skin (steps 8–9)

`scripts/fit_and_skin.py` builds an R15 skeleton from a joint table (`rig.json`), audits it against the mesh, and skins the mesh. No rig file is needed. The script's header describes every field. `examples/sample-bot/rig.json` in the full repository is a small working spec.

## Why the audit is mandatory

On the Collector, the first character made with this pipeline, the bones were 0.4–0.7 studs off in the legs, spine, head and hands. Bone heat had happily weighted the mesh to bones in the wrong place, and the animation clips then bent the cloth at the wrong heights.

The rule since then: **measure before you fit, and audit front and side before you skin.** This holds even when the change looks small.

## 1. Measure

- **Width slices.** `blender_cleanup.py` prints them. The x/y extent at each height gives the shoulders, hip spread, knees and hands.
- **Grids.** Use `measure_grid.py --views front,right`, then `--zoom` on the hands, feet and head with `--step 0.25`.
- **Centre lines.** For each limb, take the middle of its cross-section at a few heights. Use the middle of the extent, not the vertex average: a cloth flap pulls the average sideways.

## 2. Write `rig.json`

Start with `--init`, then correct it.

- **`bones`:** `"Bone": [[head x, y, z], [tail x, y, z]]` in studs. `Left*` bones mirror `Right*` unless you list them too.
- **`shift`:** moves the whole mesh, not the bones, when it sits off the rig's leg line. All joints are measured AFTER the shift. Pass the same value to `export_parts_fbx.py --offset`.
- **`regions`:** which part of the mesh belongs to each limb, so the audit doesn't mix an arm with the body beside it. Keep backpacks and crates out of the torso with `y`. For A-pose and T-pose arms, start `ax` just outside the body.
- **Existing clips?** Keep the joint heights they were made for, and move only x and y.

## 3. Audit

```
blender -b --factory-startup --python-exit-code 1 --python fit_and_skin.py -- --in <clean.blend> --spec rig.json --audit-only --preview <dir>
```

The script cuts the mesh across each bone at five points and compares the bone with the middle of the cut.

- A bone is flagged when it is **over 30% of half the limb's thickness AND over 0.15 studs** off. On characters much smaller than 5 studs, rely more on the percentages and the renders.
- It is also flagged when fewer than three cuts find any mesh. That means the joints or the region are wrong.
- Feet are only checked sideways.
- **Look at both fit renders every time.** Bones are red sticks, joints are yellow balls. A bone can be centred and still bend at the wrong height; the numbers won't show that.
- **Explained exceptions only.** For example, `"RightUpperLeg": "the tabard is lopsided; the mirrored bone reads 6%"`. An exception you can't explain means the fit is wrong.

## 4. Skin

Run the same command with `--out-blend` in place of `--audit-only`. The script:

1. Uses bone heat, then gives any vertex it missed to the nearest bone.
2. Applies `arm_guard`, if set. Use it when a skirt, tabard or coat hangs beside the hands; otherwise the cloth follows a raised arm.
3. Locks each `rigid` region (crate, backpack, canister) to one bone.
4. Smooths, limits to 4 influences and normalizes.
5. Fails if any vertex is unweighted, has over 4 influences or isn't normalized.

Characters that need more than this, such as tails or extra limbs, need their own script. `examples/the-collector/tools/collector_hunyuan_skin.py` is an example to read.

## 5. Deform check

Pose the arms up, the knees bent and the torso twisted, or play existing clips, and look at the stills. Look for:

- cloth following the wrong limb
- rigid props bending
- limbs bending at the wrong height
- limbs shearing into long slivers: decimation left no vertices at the joint, so re-run the cleanup with a higher `--tris`

## Painted meshes

Pass the Colab-painted GLB as `--in`. It has the same shape and scale as the cleaned mesh, so the same `rig.json` fits, and its texture is kept.
