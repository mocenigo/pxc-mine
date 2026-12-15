"""Kandinsky ImageSR 2.0 (user 15.12., docs/plan/kandinsky-sr.md): an upscaler of its own, no prompt, no seed.

Everything that depends on the node pack sits here: the node classes and their inputs, the files, the factors and how the
loader gets its paths. It runs through the official pack `kandinsky-imagesr` until ComfyUI's own nodes arrive (pull request
Comfy-Org/ComfyUI#18117); then this file, workflows/kandinsky-imagesr-upscale.json and the bundle files of models.json change.

The pack's loader takes no file from a list, only text: `model` is a folder (the bundle: pipeline settings and the FLUX.1 VAE)
or a Hugging Face ID, `transformer_weights` the path of the model file. Both must be absolute paths on the computer ComfyUI runs
on (its working folder is not always the ComfyUI folder). A path that is not there counts as a Hugging Face ID, so PxC sends the
graph only with both paths checked on the disk: nothing is ever downloaded in the background. ComfyUI names its folders at
/experiment/models; on another computer PxC cannot look into them, and no ComfyUI list shows the bundle: the model is locked there.

Plain data and small helpers (no Tk, no import of manifest: that one reads this file).
"""
from __future__ import annotations

import re
from pathlib import Path

KEY = "kandinsky"
LABEL = "Kandinsky ImageSR"          # without "2.0": with it the name is wider than the model chip
PACK = ("kandinsky-imagesr", "https://github.com/kandinskylab/kandinsky-image-sr")

LOADER, UPSCALER = "LoadKandinskyImageSR", "KandinskyImageSRUpscale"
IN_BUNDLE, IN_WEIGHTS = "model", "transformer_weights"          # the loader's inputs
IN_SCALE, IN_CREATIVITY = "scale", "creativity"                 # the upscaler's inputs ("x1", "x2", "x4" / 0 to 8)

INT8 = "Kandinsky-ImageSR-2.0-INT8-ConvRot.safetensors"
W4A8 = "Kandinsky-ImageSR-2.0-W4A8-ConvRot.safetensors"
# The standard file is W4A8 (user 15.12., after K1, K2 and K2b): as good as INT8 (14 against 15 of 22 clean), about twice as fast on
# 8 GB (docs/tests/kandinsky-sr-ergebnis.md). To switch: this one line, then tools/update_readme_downloads.py.
STANDARD = W4A8
OTHER = W4A8 if STANDARD == INT8 else INT8                      # counts as the standard file when that one is missing (variants.py)

BUNDLE = "kandinsky-sr-bundle"                                  # the folder in ComfyUI's models folder
BUNDLE_FILES = ("model_index.json", "transformer\\config.json", "vae\\config.json", "vae\\diffusion_pytorch_model.safetensors")

SETTINGS_FILES = tuple(n for n in BUNDLE_FILES if n.endswith(".json"))      # one row with one button in the settings (user 15.12.)

# All four factors (user 15.12. late: "bitte alle aktivieren"). The node knows x1, x2 and x4; 1.5x is x2 and 3x is x4, scaled down
# afterwards (fit_result). Only 2x is rated. The 4x run of K1 that "hung" on 8 GB was most likely only slow: a 1 MP picture
# takes 28 tiles instead of 6, and the node looks for Stop only before the first tile. (Refine Image runs at x1, bridge.SCALE_MODES)
SCALES = (1.5, 2.0, 3.0, 4.0)
SCALE_START = 2.0
NATIVE = (1, 2, 4)
CREATIVITY_MIN, CREATIVITY_MAX, CREATIVITY_START = 0, 8, 8      # start 8: user 15.12., K2b 6 of 6 clean

ONLY_LOCAL = f"{LABEL} works only with ComfyUI on this computer"


def scale_error() -> str:
    return f"{LABEL} enlarges by {' or '.join(f'{s:g}x' for s in SCALES)} only."


def native_scale(factor: float) -> int:
    """The factor the node runs at: the smallest of its own that is large enough."""
    return next((n for n in NATIVE if n >= float(factor) - 1e-9), NATIVE[-1])


def explain(error: str) -> str:
    """The pack's own error as a short PxC message; any other error as it is. The pack can be installed, and its nodes listed,
    although a run cannot work: it checks the Python packages it needs only when it loads the model, and its node description
    (/object_info) says nothing about them. No advice to update: that may clash with other packages of ComfyUI (15.12.)."""
    text = str(error or "")
    if m := re.search(r"Kandinsky ImageSR requires Diffusers (\S+) or newer \(found ([^)]+)\)", text):
        return f"{LABEL} needs diffusers {m[1]} or newer in ComfyUI's Python; installed is {m[2]}."
    if "ImageSR ConvRot requires comfy-kitchen" in text:
        return f"{LABEL} needs comfy-kitchen in ComfyUI's Python; it is not installed."
    return text


def clamp_creativity(value) -> int:
    try:
        return min(CREATIVITY_MAX, max(CREATIVITY_MIN, round(float(value))))
    except (TypeError, ValueError):
        return CREATIVITY_START


# ---------- the graph ----------

def in_graph(graph: dict) -> bool:
    return any(isinstance(n, dict) and n.get("class_type") == UPSCALER for n in (graph or {}).values())


def loader_files(node: dict) -> list[tuple[str, str]]:
    """(manifest kind, file name) of everything the loader node reads ([] for any other node). The model file named in the
    workflow stands for the standard file, whichever that is."""
    return [("unet", STANDARD)] + [("bundle", n) for n in BUNDLE_FILES] if node.get("class_type") == LOADER else []


def set_run(node: dict, extra: dict) -> None:
    """The factor and the creativity of this run into the upscale node (workflows.apply_template, pc:upscale)."""
    if node.get("class_type") != UPSCALER:
        return
    if "scale" in extra:
        node["inputs"][IN_SCALE] = f"x{native_scale(extra['scale'])}"
    if "creativity" in extra:
        node["inputs"][IN_CREATIVITY] = clamp_creativity(extra["creativity"])


def fit_result(graph: dict, extra: dict) -> None:
    """1.5x and 3x: the node's larger result is scaled down to the factor, in a node of ComfyUI put behind it. At 1x, 2x and
    4x the graph stays as it is."""
    factor = float(extra.get("scale", 1.0))
    by = factor / native_scale(factor)
    if abs(by - 1.0) < 1e-9:
        return
    for nid in [k for k, n in graph.items() if n.get("class_type") == UPSCALER]:
        new = str(max((int(k) for k in graph if str(k).isdigit()), default=0) + 1)
        for n in graph.values():
            for key, v in n.get("inputs", {}).items():
                if v == [nid, 0]:
                    n["inputs"][key] = [new, 0]
        graph[new] = {"class_type": "ImageScaleBy", "_meta": {"title": "Down to the chosen factor"},
                      "inputs": {"image": [nid, 0], "upscale_method": "lanczos", "scale_by": by}}


def fill_paths(node: dict, weights: str | None, folders: list[str]) -> bool:
    """The loader's two paths, right before the graph goes out. `weights`: the model file as ComfyUI lists it, `folders`:
    ComfyUI's diffusion_models folders. Raises FileNotFoundError when one is not on the disk. A loader that has its paths
    already (a graph sent again) stays as it is. Returns whether it changed something."""
    inp = node["inputs"]
    if Path(str(inp.get(IN_BUNDLE, ""))).is_absolute() and Path(str(inp.get(IN_WEIGHTS, ""))).is_absolute():
        return False
    bundle = bundle_dir(folders)
    if bundle is None or len(bundle_files(bundle)) != len(BUNDLE_FILES):
        raise FileNotFoundError(f"{LABEL}: the folder models/{BUNDLE} is missing or not complete. Download it in the settings (gear).")
    file = next((p for d in folders if weights and (p := Path(d) / weights.replace("\\", "/")).is_file()), None)
    if file is None:
        raise FileNotFoundError(f"{LABEL}: {weights or STANDARD} was not found in ComfyUI's models folder.")
    inp[IN_BUNDLE], inp[IN_WEIGHTS] = str(bundle), str(file)
    return True


# ---------- the folders ----------

def bundle_files(folder: Path) -> list[str]:
    """The files of the bundle that are in `folder`, by their manifest names."""
    return [n for n in BUNDLE_FILES if (folder / n.replace("\\", "/")).is_file()]


def bundle_dir(folders: list[str]) -> Path | None:
    """The bundle beside one of ComfyUI's diffusion_models folders (models/kandinsky-sr-bundle): the most complete one."""
    found = [Path(d).parent / BUNDLE for d in folders if Path(d).is_absolute()]
    found = [p for p in dict.fromkeys(found) if p.is_dir()]
    return max(found, key=lambda p: len(bundle_files(p)), default=None)


def read(listing, local: bool) -> dict:
    """What the inventory needs (comfy.inventory_raw): {"bundle": its files that are there, "model_folders": ComfyUI's
    diffusion_models folders, "elsewhere": ComfyUI does not run on this computer}. `listing`: the answer of
    /experiment/models; `local`: ComfyUI's address is this computer. A local address whose folders are all unknown here
    (a tunnel, a container) is another computer too."""
    folders = []
    for entry in listing if isinstance(listing, list) else ():
        if isinstance(entry, dict) and entry.get("name") == "diffusion_models":
            folders = [str(d) for d in entry.get("folders") or ()]
    here = [d for d in folders if Path(d).is_absolute() and Path(d).is_dir()] if local else []
    bundle = bundle_dir(here)
    return {"bundle": bundle_files(bundle) if bundle else [], "model_folders": here,
            "elsewhere": not local or bool(folders and not here)}
