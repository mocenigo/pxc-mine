# Help

[← Back to the README](../README.md)

| You see | What to do |
|---|---|
| The dot next to **ComfyUI** (bottom left) is red, or "ComfyUI not connected" | Start ComfyUI (or let PxC do it: gear ▸ **Other settings** ▸ **ComfyUI start file**, choose the file you start ComfyUI with, e.g. `run_nvidia_gpu.bat`). If it runs on another address or port: gear ▸ **Other settings** ▸ **ComfyUI address**, then Refresh. |
| "PhotoCraft not found" when you start | Windows: run `.venv\Scripts\python.exe -m pccomfy shortcut --photocraft "C:\path\to\photocraft.exe"` in the PxC folder (type `powershell` into Explorer's address bar). Linux: run `.venv/bin/python -m pccomfy shortcut` and choose the `photocraft` binary or the AppImage, or start once with `PHOTOCRAFT=/path/to/photocraft ./pxc.sh`. |
| "PhotoCraft did not open the control port" | Another PhotoCraft is already running: close all of them (also in the Task Manager) and start through the shortcut or menu entry; PxC starts PhotoCraft itself. If PhotoCraft is still loading, wait and start PxC again. When Windows reserves port 7878 (Hyper-V, WSL, Docker) PxC takes a free port by itself; a port you set in `config.toml` stays as it is. |
| "No control-channel token" or "rejected the token" | PhotoCraft was started without PxC's start options. Close it and start through the shortcut or menu entry. Flatpak: see [Manual install and known limitations](manual-install.md). |
| "You need to download …" | Open the gear window and download the missing file, then restart ComfyUI (it reads its model folders only at start). |
| Your models are in other folders (`extra_model_paths.yaml`) | PxC reads the yaml next to ComfyUI's `models` folder and the one given with `--extra-model-paths-config`. Is yours somewhere else (for example the ComfyUI desktop app)? Choose it in gear ▸ **Other settings** ▸ **Extra model folders (yaml)**. Downloads still go into `ComfyUI/models`. |
| A Flux 3 or Ideogram 4.6 download is refused | Log in to Hugging Face and accept the licence on the model page first. |
| On Linux nothing appears | Run `./pxc.sh` in a terminal; the message tells you what is missing. |
| **Enhance my Prompt with LLM** is slow | Start ComfyUI with `--use-ck-attention` (at the end of the `main.py` line in your start file). The prompt writers then run 2 to 5 times faster, with the same quality, and Qwen Image pictures about 25 % faster. Nothing to install, ComfyUI brings it along; if ComfyUI then does not start, update ComfyUI or remove the flag again. |

**Report a problem.** Open an issue on this repository's **Issues** page and tell us:
- what you did, what you expected and what happened (the status line at the bottom of the window is useful);
- the **report** of PxC: gear window ▸ **Other settings** ▸ **Copy report**, then paste it into the issue. It lists the PxC version, Python, your settings and what ComfyUI and PhotoCraft answered; it contains no prompts and no access tokens.

If we ask for more: the last lines of `data\exchange\runs.jsonl` (Linux: `~/.cache/pccomfy/exchange/runs.jsonl`) have one line per run, and `last-graph.json` in the same folder is the exact request sent to ComfyUI. Both can contain your prompts, so look through them before you post.
