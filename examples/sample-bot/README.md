# Sample bot

A small character you can run through the local pipeline without Colab, a GPU or a Roblox account. A script builds it from simple shapes, so it stands in for the mesh Hunyuan would give you. Everything in this folder is MIT-licensed.

From the repository root:

```
blender -b --factory-startup --python examples/sample-bot/run_sample.py
```

It runs cleanup, the check renders, the measure grid, the part split, the topology pass, the skeleton fit and audit, skinning and the FBX export. Then it reads the FBX back and checks it. The last line should start with `[sample] PASSED`.

Results go to `examples/sample-bot/out/`. Import `sample_bot.fbx` into Roblox Studio with **File → Import 3D**.

| File | What it is |
|---|---|
| `make_sample.py` | Builds the mesh |
| `parts.json` | The part split, placed by position only |
| `rig.json` | The joint table for `fit_and_skin.py`. Copy it as a starting point for your own character |
| `run_sample.py` | Runs every step and checks the result |
