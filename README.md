# Roblox Hunyuan Character Skill

An agent-neutral toolkit that turns a concept sheet into a **rigged, textured, game-ready Roblox R15 character made of parts**.
Hunyuan3D-2 runs on a **Google Colab GPU**. The AI agent runs the rest of the pipeline in headless Blender: cleanup, checks,
measuring, the part split, the skeleton fit and audit, skinning, animation clips, textures and the FBX export. The
result goes into Roblox Studio.

![The Collector with a glowing red hood and metal chains in the Cursed Descent showcase](docs/img/collector/09_ironbound_showcase.jpg)
<sub>The Collector in the Cursed Descent showcase.</sub>

| Skill | What it makes |
|---|---|
| [`roblox-hunyuan-character`](skills/roblox-hunyuan-character/SKILL.md) | A concept sheet becomes an R15-rigged Roblox character split into skinned MeshParts (cloth, mantle, hood, chains, boots, crate, hands, glow…). Each part is under 20k triangles, and every part shares one skeleton and one origin. Output: one FBX, ready for Studio. |

## Contents

- [Pipeline at a glance](#pipeline-at-a-glance)
- [What you need](#what-you-need)
- [Install](#install)
- [Try it without Colab](#try-it-without-colab)
- [Quick start](#quick-start)
- [How it works](#how-it-works)
- [The steps in detail](#the-steps-in-detail)
- [Rules for a clean model](#rules-for-a-clean-model)
- [Worked example: THE COLLECTOR](#worked-example-the-collector)
- [FAQ](#faq)
- [Credits](#credits)
- [License](#license)

## Pipeline at a glance

- **Shape and paint:** Hunyuan3D-2 and Hunyuan3D-Paint run on a Colab GPU, through an optional MCP bridge or manually run notebook cells.
- **Model and rig:** Headless Blender scripts clean and inspect the mesh, project part labels, fit and audit the R15 skeleton, skin the parts, and export one FBX.
- **Import:** Bring the FBX into Roblox Studio and check your animations on the new rig. Open Cloud upload is optional.

## What you need

- **An AI agent that can read repository files and run shell commands.** Native Agent Skills and MCP support are optional.
- **Blender 5.x.** The scripts run it headless (`blender -b --factory-startup --python …`). Everything here was made on Blender 5.3.
- **A Google account for Colab** with a GPU runtime (T4 or better). Optional: the official [`colab-mcp`](https://github.com/googlecolab/colab-mcp) server, so the agent can run the notebook cells itself.
- **Roblox Studio.** Optional: the Roblox Studio MCP (`StudioMCP.exe`) so the agent can colour the imported parts.
- **No Pillow, no local GPU.** The grids and renders are all drawn inside Blender.

## Install

1. Clone or download this repository from GitHub and open it in your agent's workspace.
2. **Any agent:** Ask it to read [AGENTS.md](AGENTS.md) and the [pipeline guide](skills/roblox-hunyuan-character/SKILL.md), then follow the guide using the bundled scripts. No skill installation or slash command is required.
3. **Agent Skills clients (optional):** Add the complete `skills/roblox-hunyuan-character/` directory via your client's skill-installation method. Keep the scripts, references, and assets with `SKILL.md`.

For automated Colab runs, configure [colab-mcp](https://github.com/googlecolab/colab-mcp) using your client's MCP settings. If your client has no MCP support, run the Colab cells manually and give the agent the exported mesh files. Roblox Studio MCP is optional too; you can import the FBX directly.

## Try it without Colab

The [sample bot](examples/sample-bot/README.md) runs every local step in Blender, with no GPU or Roblox account:

```
blender -b --factory-startup --python examples/sample-bot/run_sample.py
```

It should end with `[sample] PASSED` and leave a rigged `sample_bot.fbx` in `examples/sample-bot/out/`.

## Quick start

1. Make a concept sheet: front, side, back and 3/4 views, ideally with a parts breakdown.
2. Open a Colab notebook with a GPU runtime and sign in to Google.
3. Give your agent the concept sheet and say:

   ```
   Follow skills/roblox-hunyuan-character/SKILL.md to turn this concept sheet into an R15 Roblox
   character. Use Colab for Hunyuan. Audit the skeleton and show check renders before exporting.
   ```

4. The agent generates the shape on Colab, then cleans, measures and splits it, fits and audits the skeleton, skins it and
   exports `<name>_parts.fbx`.
5. In Roblox Studio, use **File → Import 3D**. The parts are already named for their materials.

## How it works

```
concept sheet --> Hunyuan3D-2 shape (Colab GPU) --> raw mesh
                                                       |
Blender (headless): cleanup -> render check -> measure grid -> parts -> topology
                    -> skeleton fit + AUDIT -> skin
                    -> textures (Hunyuan3D-Paint on Colab) -> parts FBX --> Open Cloud --> Roblox Studio
```

**Who makes what:** Hunyuan3D makes the base shape and the painted texture. The agent coordinates the rest: orientation, scale, parts, the rig and its checks, skinning, animation and export.

## The steps in detail

The steps cover the full path from concept sheet to Studio.

1. **Pick one view** (`colab_hunyuan_shape.py --crop`). Front or 3/4 only. A whole sheet makes the AI fuse the views.
2. **Shape on Colab** (`colab_hunyuan_shape.py`): Hunyuan3D-2mini with the background removed and floaters cleaned up.
3. **Clean up** (`blender_cleanup.py`): one object, front -Y, on the floor, scaled in studs, welded and decimated (about 18k tris). It prints the body widths at each height.
4. **Check** (`render_check.py`): front, back, both sides, 3/4, head and feet.

   ![Render check](docs/img/collector/02_render_check.png)

5. **Measure** (`measure_grid.py`): orthographic views with a labelled stud grid. `--zoom` gives detail, and `--xray` shows the bones.

   ![Measure grid with bones](docs/img/collector/03_measure_grid_bones.png)

6. **Parts** (`project_parts.py`):
   - Colours from the sheet only count inside each part's box.
   - Small parts are placed by position.
   - ★ `facing`, `path` and `raised` rules place details the sheet is too coarse for, such as a recessed face or chains wrapped round the body.
   - Each part is named for the Roblox material it should get.

   ![Parts, back](docs/img/collector/07_parts_back.png)

7. **Clean topology** (`clean_topology.py`): planar or QuadriFlow quads, one part at a time.

8. **Skeleton fit and audit** (`fit_and_skin.py`). The script builds the R15 skeleton from a joint table you correct from the measurements. It compares each bone with the middle of its limb and draws X-ray fit renders. **This step is never skipped**, and the script won't skin while an unexplained bone is off centre. See [`fit-audit-skin.md`](skills/roblox-hunyuan-character/references/fit-audit-skin.md).

   ![Skeleton fit, side](docs/img/collector/05_skeleton_fit_side.png)

9. **Skin** (`fit_and_skin.py`): bone heat, rigid props, an optional guard that keeps skirts off the arms, smoothing, at most 4 influences per vertex, and no vertex left unweighted.
10. **Check your animations** on the new rig, especially the extreme poses. The Collector's own clips, for example:

    ![Claim clip on the new rig](docs/img/collector/08_claim_clip.png)

11. **Textures:** paint the cleaned mesh with Hunyuan3D-Paint on Colab (`colab_hunyuan_paint.py`), then copy the part labels onto the painted copy. Without a GPU, the material-keyword names alone still give each part a look.
12. **Export** (`export_parts_fbx.py`): one FBX, one skinned mesh per part, one skeleton, same origin, 1 unit = 1 stud. It fails if a part is over 20k triangles or has unweighted vertices.
13. **Upload** (optional, `upload_model.py`) with your own Open Cloud key and user or group ID.
14. **Roblox Studio:** import and colour the parts. Optional: studs with `roblox_studs.luau`.

## Rules for a clean model

- **One clean view in, the whole sheet for checking.**
- **Bad shape? Change the seed, not the sculpt.**
- **Colour areas always get a box.** AI concept art has rim light and glow that look like colours.
- **Thin details by position.** Chains about 2 px wide on a sheet can't be read by colour, so trace them on the grid.
- **Always audit the skeleton** front and side before skinning. A misfit rig bends cloth at the wrong height.
- **Under 20k triangles per part, at most 4 bone influences per vertex.**
- **Paint the cleaned mesh, not the raw one.** It then lines up with the parts and the rig.
- **Hunyuan makes one fused shell.** Part borders can only follow its triangles, so painted textures give softer edges than a face split. For new characters, consider generating each part on its own from the sheet's parts panel.

## Worked example: THE COLLECTOR

An entity from the Roblox horror co-op game *CURSED DESCENT*. It is included **for reference only**: its scripts need files from the game that aren't in this repo. The files are in [`examples/the-collector`](examples/the-collector/README.md):

- the concept sheet
- `parts.json`, including the traced chain routes
- the 9-part skinned FBX
- the baked clips
- the character's original skin and clip scripts

### Before and after

| Before: early part-color pass | After: Ironbound showcase |
|---|---|
| ![Before: the early Collector mesh with rough colored sections](docs/img/collector/06_parts_front.png) | ![After: the Collector with finished armor, chains and a glowing red hood](docs/img/collector/09_ironbound_showcase.jpg) |

[Concept sheet](examples/the-collector/collector_concept_sheet.webp) · [Raw Hunyuan mesh](docs/img/collector/01_raw_hunyuan.png) · [Measurement grid](docs/img/collector/04_measure_zoom.png)

Known-good numbers:

- Cleaned: 17,999 tris at 6.90 × 5.12 × 10.20 studs.
- Parts:

  | Part | Triangles |
  |---|---|
  | Cloth | 6,073 |
  | Mantle | 3,031 |
  | RustedChains | 1,945 |
  | Hood | 1,876 |
  | CratePlanks | 1,776 |
  | SkinHands | 1,630 |
  | Boots | 1,518 |
  | CrimsonFace | 103 |
  | CrimsonRelics | 47 |

- Export: every face matched within 0.25 studs, and all parts are on one 16-bone rig.

## FAQ

**Do I need an NVIDIA GPU?** No. Hunyuan runs on Colab, and Blender works on any PC.

**Is the shape made by AI?** Yes. Hunyuan3D-2 makes the base shape and the painted texture. The rig, parts and checks are handled by the agent using Blender scripts.

**Why is a part's edge jagged?** Hunyuan's mesh is one fused shell, so a part border can only follow its triangles. Paint the texture (step 11) or generate that part separately.

**The Colab script fails on import?** The Hunyuan3D API moves between releases. Check the [Hunyuan3D-2 README](https://github.com/Tencent/Hunyuan3D-2) and fix the import in the script.

## Credits

- **Third-party components and attribution:** see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
- **Image-to-3D and texture painting:** [Hunyuan3D-2](https://github.com/Tencent/Hunyuan3D-2) by Tencent (Tencent Hunyuan Community License; check it before commercial use).
- **[Blender](https://www.blender.org)** and its built-in QuadriFlow remesher.
- **[Google Colab](https://colab.research.google.com)** and [colab-mcp](https://github.com/googlecolab/colab-mcp).

## License

- **Toolkit code and docs: [MIT](LICENSE).** This covers the scripts, including those in `examples/the-collector/tools/`, the written documentation and everything in `examples/sample-bot/`. You can use, change and share them, commercially too, as long as you keep the copyright and license notice.
- **The Collector and *CURSED DESCENT*: not included in the MIT license.** The images in `docs/img/` and the Collector's concept sheet, model, animation clips and `parts.json` in `examples/the-collector/` are © 2026 jigballeta, all rights reserved. They are here for reference only; please don't reuse them in your own projects.
- **Third-party files:** these keep their own licenses, listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
- **Hunyuan3D-2:** not bundled here. Tencent's own license applies when you run it.

## Author

Made by **jigballeta**.
