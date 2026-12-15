---
name: roblox-hunyuan-character
description: Turn a concept image or turnaround sheet into a rigged, textured, game-ready Roblox R15 character, made of parts. Hunyuan3D-2 shape and paint run on a Google Colab GPU (through colab-mcp); Blender 5.x runs headless for cleanup, render checks, measurement grids, the concept-coloured part split, topology, skeleton fit and audit, skinning and the parts FBX; then an optional Open Cloud upload. Use this whenever the user wants to build, rebuild, upgrade, re-rig, texture or split up a character, enemy, entity or creature model from art for Roblox. That includes "make a character from this sheet", "Hunyuan", "Colab GPU", "image to 3D", "skeleton misaligned", "split into parts", "texture the model" and "export to Studio", even when the user names only one step.
---

# Roblox Hunyuan character pipeline

This pipeline turns concept art into a Roblox R15 character. It works with any AI agent: read this file directly or load it as an Agent Skill, and run the bundled scripts from a shell. Don't assume a particular client, slash command or MCP setup.

- **The GPU is Google Colab.** Hunyuan3D-2 shape and paint run in a Colab notebook, through the optional `colab-mcp` bridge or run by hand. Nothing heavy runs locally.
- **Textures are made here too.** Hunyuan3D-Paint paints the cleaned mesh.
- **The character is split into parts.** Each part becomes its own skinned MeshPart, which makes it easy to texture, recolour or swap.
- **The skeleton is audited before skinning.** The fit script refuses to skin while a bone is off centre.

Conventions used throughout:

- 1 Blender unit = 1 stud.
- Front is -Y and Z is up, with the origin at the floor centre.
- The character's right side is -X, so R15 `Right*` bones sit at -X.
- Each MeshPart is capped at 20k triangles, with at most 4 bone influences per vertex.

## Running things

- **Blender 5.x:** `blender -b --factory-startup --python-exit-code 1 --python <script> -- --key value ...`. If `blender` isn't on PATH, use the full path to the executable. Keep `--python-exit-code 1`, or Blender reports success after a script error.
- **Script folder:** `scripts/`, next to this file. The scripts share `rbx_common.py`, so keep them together.
- **Output folder:** any folder in the user's project. The examples here use `work/`. Keep every intermediate file so any step can be re-run alone.
- **Run Blender jobs one at a time.** Parallel jobs fight over the GPU and the files.
- **Check the setup first** when the full repository is available: `examples/sample-bot/run_sample.py` runs every local step on a sample character and should end with `[sample] PASSED`.

## The pipeline

| # | Step | Script | Output |
|---|------|------|--------|
| 1 | **Pick a view.** Crop ONE view, front or 3/4, from the sheet. A whole turnaround makes Hunyuan fuse the views. | `colab_hunyuan_shape.py --crop x0,y0,x1,y1` | `*_input.png` |
| 2 | **Shape, on Colab.** Hunyuan3D-2mini, background and floaters removed. | `colab_hunyuan_shape.py` | `<name>_raw.glb`, then download it |
| 3 | **Clean up.** Join; front -Y; floor centre; scale to the height in studs; weld; decimate to about 18k tris. Prints width slices. | `blender_cleanup.py` | `<name>_clean.blend` + `.glb` |
| 4 | **Render check.** Clay renders from every side. Compare each with the sheet. If the model faces backwards, re-run step 3 with `--flip`. | `render_check.py` | `*.png` |
| 5 | **Measure.** Ortho views with a labelled stud grid. Add `--zoom z0,z1 --step 0.25` for detail. | `measure_grid.py` | `*_grid_<view>.png` |
| 6 | **Split into parts** from a `parts.json` you write. | `project_parts.py` | `<name>_parts.blend` |
| 7 | **Clean topology** (optional). Per part: `planar` (crates, rims, soles) or `quad` (QuadriFlow, for parts that bend). | `clean_topology.py` | `<name>_parts_topo.blend` |
| 8 | **Fit and audit the skeleton** from a `rig.json` you write. **Never skip this.** | `fit_and_skin.py --init`, then `--audit-only` | audit table + fit renders |
| 9 | **Skin.** | `fit_and_skin.py --out-blend` | `<name>_r15.blend` |
| 10 | **Check the animation** on the new rig. If the user has clips, re-bake or replay them and look at the extreme poses. | the user's own clips | stills |
| 11 | **Textures** (see below). Best done before steps 8–9, so the painted mesh is the one that gets skinned. | `colab_hunyuan_paint.py` | painted GLB |
| 12 | **Export.** One FBX, one skinned mesh per part, one skeleton. Fails if a part is over 20k tris or has unweighted verts. | `export_parts_fbx.py` | `<name>_parts.fbx` |
| 13 | **Upload** (optional, only if the user asks). | `upload_model.py` | asset id |
| 14 | **Roblox Studio.** File → Import 3D, then check the part colours and materials and playtest. Optional: studs with `roblox_studs.luau`. | the user, in Studio | |

### Example run

Set `S` to the script folder. Each command is one line.

```
blender -b --factory-startup --python-exit-code 1 --python $S/blender_cleanup.py -- --in work/hero_raw.glb --name Hero --height 5 --out-blend work/hero_clean.blend --out-glb work/hero_clean.glb
blender -b --factory-startup --python-exit-code 1 --python $S/render_check.py -- --in work/hero_clean.blend --out work/preview --name hero
blender -b --factory-startup --python-exit-code 1 --python $S/measure_grid.py -- --in work/hero_clean.blend --out work/preview --name hero --views front,right
blender -b --factory-startup --python-exit-code 1 --python $S/project_parts.py -- --in work/hero_clean.blend --spec work/parts.json --out-blend work/hero_parts.blend --preview work/preview --name hero
blender -b --factory-startup --python-exit-code 1 --python $S/fit_and_skin.py -- --in work/hero_clean.blend --init work/rig.json
blender -b --factory-startup --python-exit-code 1 --python $S/fit_and_skin.py -- --in work/hero_clean.blend --spec work/rig.json --audit-only --preview work/preview --name hero
blender -b --factory-startup --python-exit-code 1 --python $S/fit_and_skin.py -- --in work/hero_clean.blend --spec work/rig.json --out-blend work/hero_r15.blend --name hero
blender -b --factory-startup --python-exit-code 1 --python $S/export_parts_fbx.py -- --rig work/hero_r15.blend --parts work/hero_parts.blend --out work/hero_parts.fbx
```

Correct `rig.json` by hand between the `--init` and `--audit-only` lines. If it has a `shift`, pass the same value to the export as `--offset x,y,z`.

## Step 6: writing a parts spec

Two worked specs are in the full repository: `examples/sample-bot/parts.json` (position only) and `examples/the-collector/parts.json` (colours, positions and traced chains). Rules:

- **List parts in priority order.** The first rule that matches a face wins, and the last part is the catch-all.
- **Find each view's crop on the sheet.** Use px, top-left origin. The script finds the figure inside the crop. Check the printed `figure bbox` sizes: the four views should be about the same height. If a view is off, override it with `"bbox"`, given in crop px.
- **Regions are in studs on the cleaned model.** Read them off the step 5 grids. `ax` is |x|, which covers both sides with one rule.
- **Use colour only where it is distinctive,** such as red relics or a wood crate. Add `base_colors` (the dominant cloth greys) so near-neutral samples are rejected.
- **Place parts the sheet can't resolve by position:** use region only, plus `"facing": [dx,dy,dz,min_dot]` where it helps. Hands below the cuff, boots below the shin line and a recessed face are typical.
- **Thin details may not read from the sheet.** A chain 2 px wide can't be found by colour. Trace it on the zoomed grid with `path` and `raised`.
- **Name parts after what they are made of,** such as `RustedChains` or `CratePlanks`, so materials are easy to assign in Studio.

Then look at the `*_parts_{front,right,back,left}.png` previews. Fix a part by tightening its region rather than raising `tol`.

## Steps 8–9: skeleton fit, audit and skin

Read `references/fit-audit-skin.md` first. In short:

- **Measure the mesh, then correct every joint in `rig.json`.** The starter from `--init` is a guess from average proportions and usually fails the audit.
- **Audit and look.** Read the audit table and open both fit renders every time.
- **Only accept an exception you can explain from the shape,** for example a lopsided tabard. Write the reason under `exceptions`.

## Step 11: textures

1. **Hunyuan3D-Paint on Colab (best look).**
   - Upload the CLEANED GLB from step 3, not the raw one, and run `colab_hunyuan_paint.py --mesh <clean>.glb --image <sheet> --crop <front view>`.
   - The paint keeps the shape and scale, so the painted GLB lines up with the parts and the rig.
   - Skin it: `fit_and_skin.py --in <painted>.glb ...`. The painted material is kept.
   - Export with the same `--parts` file as before. Every part keeps the shared texture.
   - Run QuadriFlow (step 7, `quad`) BEFORE painting, never after: it rebuilds the surface and drops the UVs.
2. **Plain materials (no GPU).** Import the untextured parts and give each one a material and colour in Studio.

If the Colab GPU isn't available, say so and offer option 2. Don't invent textures.

## Colab notes

- **Starting the bridge.** The bridge is the official `googlecolab/colab-mcp` server, set up in the agent client's MCP settings. The user opens a notebook with a GPU runtime and signs in to Google themselves. Without MCP, have the user run the cells and give you the exported files.
- **Split long work into cells:** model download, setup and generation each in their own cell. The bridge can time out on long ones.
- **The Hunyuan3D version isn't pinned.** The scripts install the latest code. If an import fails, check https://github.com/Tencent-Hunyuan/Hunyuan3D-2 and fix the script.
- **Paint needs two compiled extensions,** `custom_rasterizer` and `differentiable_renderer`. The paint script builds them once per runtime, which takes several minutes.
- **Colab files vanish when the runtime resets.** Download each GLB as soon as it is made.

## Uploading

Upload only when the user asks. `upload_model.py` reads `ROBLOX_API_KEY` and either `ROBLOX_USER_ID` or `ROBLOX_GROUP_ID` from the environment or a `.env.local` file. The user fills those in themselves. Never ask for the key in chat, and never commit that file.

## Before you say it's done

- Render check, grids and part previews looked at.
- The audit passed, and any exception has a reason the shape explains.
- Both fit renders looked at.
- `export_parts_fbx.py` exited with code 0.
- Studio import and playtest left to the user, and you said so.
