"""Kandinsky ImageSR 2.0 (user 15.12., docs/plan/kandinsky-sr.md): an upscaler of its own, no prompt, no seed.

Everything that depends on the node pack sits here: the node classes and their inputs, the files, the factors and how the
loader gets its paths. It runs through the official pack `kandinsky-imagesr` until ComfyUI's own nodes arrive (pull request
Comfy-Org/ComfyUI#18117); then this file, workflows/kandinsky-imagesr-upscale.json and the bundle files of models.json change.

The pack's loader takes no file from a list, only text: `model` is a folder (the bundle: pipeline settings and the FLUX.1 VAE)
or a Hugging Face ID, `transformer_weights` the path of the model file. Both must be absolute paths on the computer ComfyUI runs
on (its working folder is not always the ComfyUI folder). ComfyUI names its folders at /experiment/models. On this computer PxC
sends the graph only with both paths checked on the disk. On another computer (user 15.12.: "kandinsky auch fürs netzwerk
freigeben") it builds them from ComfyUI's answers (`far`): the model file is in ComfyUI's list with its folder, the bundle is in no
list and cannot be checked. A full path that is not there is no valid Hugging Face ID: the run stops with an error (explain), and
nothing is ever downloaded in the background.

Plain data and small helpers (no Tk, no import of manifest: that one reads this file).
"""

from __future__ import annotations

import re
from pathlib import Path

KEY = "kandinsky"
LABEL = "Kandinsky ImageSR"  # without "2.0": with it the name is wider than the model chip
# 0.2.2: 0.1.2 and older cannot load the W4A8 file; 0.2.2 also names the Python on an import error (issue pxc#14)
PACK = ("kandinsky-imagesr (version 0.2.2 or newer)", "https://github.com/kandinskylab/kandinsky-image-sr")

TROUBLESHOOTING = "https://github.com/kandinskylab/kandinsky-image-sr/tree/main/comfyui#troubleshooting"

LOADER, UPSCALER = "LoadKandinskyImageSR", "KandinskyImageSRUpscale"
IN_BUNDLE, IN_WEIGHTS = "model", "transformer_weights"  # the loader's inputs
IN_SCALE, IN_CREATIVITY = "scale", "creativity"  # the upscaler's inputs ("x1", "x2", "x4" / 0 to 8)

INT8 = "Kandinsky-ImageSR-2.0-INT8-ConvRot.safetensors"
W4A8 = "Kandinsky-ImageSR-2.0-W4A8-ConvRot.safetensors"
# The standard file is W4A8 (user 15.12., after K1, K2 and K2b): as good as INT8 (14 against 15 of 22 clean), about twice as fast on
# 8 GB (docs/tests/kandinsky-sr-ergebnis.md). To switch: this one line, then tools/update_readme_downloads.py.
STANDARD = W4A8
OTHER = W4A8 if STANDARD == INT8 else INT8  # counts as the standard file when that one is missing (variants.py)

BUNDLE = "kandinsky-sr-bundle"  # the folder in ComfyUI's models folder
BUNDLE_FILES = (
    "model_index.json",
    "transformer\\config.json",
    "vae\\config.json",
    "vae\\diffusion_pytorch_model.safetensors",
)

VAE = BUNDLE_FILES[-1]  # the FLUX.1 VAE: fluxvae.py makes it from an ae.safetensors that is there already
SETTINGS_FILES = tuple(
    n for n in BUNDLE_FILES if n.endswith(".json")
)  # one row with one button in the settings (user 15.12.)

# All four factors (user 15.12. late: "bitte alle aktivieren"). The node knows x1, x2 and x4; 1.5x is x2 and 3x is x4, scaled down
# afterwards (fit_result). Only 2x is rated. The 4x run of K1 that "hung" on 8 GB was most likely only slow: a 1 MP picture
# takes 28 tiles instead of 6, and the node looks for Stop only before the first tile. (Refine Image runs at x1, bridge.SCALE_MODES)
SCALES = (1.5, 2.0, 3.0, 4.0)
SCALE_START = 2.0
NATIVE = (1, 2, 4)
CREATIVITY_MIN, CREATIVITY_MAX, CREATIVITY_START = 0, 8, 8  # start 8: user 15.12., K2b 6 of 6 clean

FAR_NOTE = f"Also needs the folder models/{BUNDLE} on ComfyUI's computer. PxC cannot check it from here."  # settings


def scale_error() -> str:
    return f"{LABEL} enlarges by {' or '.join(f'{s:g}x' for s in SCALES)} only."


def native_scale(factor: float) -> int:
    """The factor the node runs at: the smallest of its own that is large enough."""
    return next((n for n in NATIVE if n >= float(factor) - 1e-9), NATIVE[-1])


def explain(error: str) -> str:
    """The pack's own error as a short PxC message; any other error as it is. The pack can be installed, and its nodes listed,
    although a run cannot work: it checks the Python packages it needs only when it loads the model, and its node description
    (/object_info) says nothing about them. No advice to update Python packages: that may clash with other packages of ComfyUI (15.12.).
    A pack too old for W4A8 is named with the way out: the version of the pack to choose.
    A compiled package that does not fit ComfyUI's Python (PyInit__C) gets the pack's troubleshooting page."""
    text = str(error or "")
    if m := re.search(r"Kandinsky ImageSR requires Diffusers (\S+) or newer \(found ([^)]+)\)", text):
        return f"{LABEL} needs diffusers {m[1]} or newer in ComfyUI's Python; installed is {m[2]}."
    if "INT8 ConvRot tensor names do not match" in text:  # only a pack without W4A8 words it like this
        return (
            f"{LABEL}: the node pack is too old for this model file. In ComfyUI Manager, switch kandinsky-imagesr "
            "to version 0.2.2 or newer, then restart ComfyUI."
        )
    if "PyInit__C" in text:
        return (
            f"{LABEL}: a compiled package in ComfyUI's Python does not fit that Python or PyTorch (PyInit__C). "
            f"Update kandinsky-imagesr to 0.2.2 or newer, restart ComfyUI, then see {TROUBLESHOOTING}"
        )
    if "ImageSR ConvRot requires comfy-kitchen" in text:
        return f"{LABEL} needs comfy-kitchen in ComfyUI's Python; it is not installed."
    if BUNDLE in text and re.search(r"valid repo id|Repo id must|no file named|not appear to have a file", text):
        return f"{LABEL}: the folder models/{BUNDLE} is missing or not complete on ComfyUI's computer."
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
        graph[new] = {
            "class_type": "ImageScaleBy",
            "_meta": {"title": "Down to the chosen factor"},
            "inputs": {"image": [nid, 0], "upscale_method": "lanczos", "scale_by": by},
        }


def _absolute(path) -> bool:
    """A full path on Windows or Linux, whichever of them PxC runs on (ComfyUI's computer can be the other one)."""
    return bool(re.match(r"/|\\\\|[A-Za-z]:[\\/]", str(path or "")))


def fill_paths(node: dict, weights: str | None, folders: list[str], far: dict | None = None) -> bool:
    """The loader's two paths, right before the graph goes out. `weights`: the model file as ComfyUI lists it, `folders`:
    ComfyUI's diffusion_models folders. Raises FileNotFoundError when one is not on the disk. A loader that has its paths
    already (a graph sent again) stays as it is. `far`: ComfyUI on another computer, the paths come from there (read).
    Returns whether it changed something."""
    inp = node["inputs"]
    if _absolute(inp.get(IN_BUNDLE)) and _absolute(inp.get(IN_WEIGHTS)):
        return False
    if far:
        there = far["files"].get((weights or "").replace("\\", "/"))
        if there is None:
            raise FileNotFoundError(f"{LABEL}: {weights or STANDARD} was not found in ComfyUI's models folder.")
        inp[IN_BUNDLE], inp[IN_WEIGHTS] = far["bundle"], there
        return True
    bundle = bundle_dir(folders)
    if bundle is None or len(bundle_files(bundle)) != len(BUNDLE_FILES):
        raise FileNotFoundError(
            f"{LABEL}: the folder models/{BUNDLE} is missing or not complete. Download it in the settings (gear)."
        )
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


def _join(folder: str, *names: str) -> str:
    """A path on ComfyUI's computer, with the slashes of that computer."""
    sep = "/" if folder.startswith("/") else "\\"
    return sep.join([folder.rstrip("\\/"), *(n.replace("\\", "/").replace("/", sep) for n in names)])


def _far(listing: list, folders: list[str], files) -> dict:
    """The paths on ComfyUI's computer: {"bundle": its folder, "files": {model file as ComfyUI lists it: full path}}. `files`:
    the answer of /experiment/models/diffusion_models (every file with the number of its folder). The bundle belongs into
    ComfyUI's own models folder: the one most kinds of models have their folder in (extra_model_paths.yaml names a few)."""
    parents: dict[str, int] = {}
    for entry in listing:
        for d in (entry.get("folders") or ()) if isinstance(entry, dict) else ():
            up = re.sub(r"[\\/]+[^\\/]+[\\/]*$", "", str(d))
            parents[up] = parents.get(up, 0) + 1
    full = {}
    for f in files if isinstance(files, list) else ():
        i = f.get("pathIndex") if isinstance(f, dict) else None
        if isinstance(i, int) and 0 <= i < len(folders) and f.get("name"):
            full.setdefault(str(f["name"]).replace("\\", "/"), _join(folders[i], str(f["name"])))
    return {"bundle": _join(max(parents, key=parents.get), BUNDLE), "files": full}


def read(listing, local: bool, list_files=lambda: None) -> dict:
    """What the inventory needs (comfy.inventory_raw): {"bundle": its files that are there, "model_folders": ComfyUI's
    diffusion_models folders, "far": the paths when ComfyUI runs on another computer, else {}}. `listing`: the answer of
    /experiment/models; `local`: ComfyUI's address is this computer; `list_files` asks for the diffusion models with their
    folders (only called for another computer). A local address whose folders are all unknown here (a tunnel, a container) is
    another computer too. There the bundle counts as complete: nobody can check it from here (FAR_NOTE in the settings)."""
    listing = listing if isinstance(listing, list) else []
    folders = []
    for entry in listing:
        if isinstance(entry, dict) and entry.get("name") == "diffusion_models":
            folders = [str(d) for d in entry.get("folders") or ()]
    here = [d for d in folders if Path(d).is_absolute() and Path(d).is_dir()] if local else []
    if folders and not here:
        return {"bundle": list(BUNDLE_FILES), "model_folders": [], "far": _far(listing, folders, list_files())}
    bundle = bundle_dir(here)
    return {"bundle": bundle_files(bundle) if bundle else [], "model_folders": here, "far": {}}
