# The Collector (reference only)

This is the character the pipeline was first built for. Read it to see real specs and results. **The scripts in `tools/` don't run from this repo:** they need the game's original rig, portal scene and helper script, which aren't included.

To run something end to end, use the [sample bot](../sample-bot/README.md).

| File | What it shows |
|---|---|
| `collector_concept_sheet.webp` | The concept sheet the model came from |
| `parts.json` | A full part split: colour rules, regions and hand-traced chains |
| `collector_hunyuan_parts.fbx` | The finished 9-part model on its R15 skeleton |
| `collector_portal_clips_hunyuan.json` | The baked animation clips, in the game's own format |
| `tools/collector_hunyuan_skin.py` | The original skinning script. `fit_and_skin.py` is the general version |
| `tools/author_collector_portal_anims.py` | How the clips were written and baked |

The art, model, clips and `parts.json` are not covered by the MIT license. See [License](../../README.md#license).
