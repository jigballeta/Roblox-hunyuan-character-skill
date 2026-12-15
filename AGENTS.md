# Roblox Hunyuan Character Skill

This repository is designed for any AI agent that can read files and run shell commands. No specific model, client, skill installation, or slash command is required.

- For character work, read [the pipeline guide](skills/roblox-hunyuan-character/SKILL.md). Use the scripts and assets from that directory, and follow the guide's output checks.
- Use a Google Colab GPU for Hunyuan shape and paint, and Blender 5.x for local processing. If your client has `colab-mcp`, you can use it; otherwise, provide the notebook steps for the user to run and continue with their exported files.
- To check the setup, run `examples/sample-bot/run_sample.py`. [THE COLLECTOR](examples/the-collector/README.md) is reference only; its scripts do not run from this repository. Verify the R15 skeleton from the front and side before skinning.
- Deliver the assembled, skinned FBX for Roblox Studio. Do not upload it or request credentials unless the user asks for an upload.
