# tags: fill, minimax, mask
"""MiniMax H3 Image Fill Selection (user 15.12., docs/plan-minimax-h3-image.md): an empty field runs way M3 (the selection
mid grey, the outpaint LoRA's graph and sentence, a noise mask), "Edit what's there" sends the sentence as it is (way E),
"Add something new" its own sentence (way V) and the shift fix; Context 50 %; without the outpaint
LoRA only Fill and Expand are locked.

    python tests/test_fill_minimax.py
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_fill_empty as F  # noqa: E402
import test_reference_mode as T  # noqa: E402

from pccomfy import bridge, manifest, models  # noqa: E402

F.WF["minimax"] = "minimax-h3-image-edit.json"
SPEC = models.MINIMAX.modes["inpaint"]


def red(im) -> bool:
    a = np.asarray(im).astype(int)
    return bool(((a[..., 0] > 200) & (a[..., 1] < 60) & (a[..., 2] < 60)).any())


def uploaded(b, end):
    return next(v for k, v in b.comfy.uploads.items() if k.endswith(end)).convert("RGB")


def test_mode():
    assert SPEC.workflow == "minimax-h3-image-edit.json" and SPEC.fill_ways
    assert SPEC.fill_empty == "flat" and SPEC.blend_grey and SPEC.fill_fix and SPEC.fill_object_mask
    assert SPEC.settings["context"] == 0.5 and SPEC.settings["enhance"] is False         # user 15.12.: 50 %
    assert [k for k, m in models.BY_KEY.items() if "inpaint" in m.modes and m.modes["inpaint"].blend_grey] == ["minimax"]
    assert "minimax" in models.FILL_REF_KEYS and SPEC.fill_edit_ref      # with a reference image (user 15.12.: "Ja, freischalten")


def test_empty_m3():
    """Way M3: the outpaint graph with its LoRA, the LoRA's sentence and the scene, the selection grey (no red outline), and
    the untouched crop as the start with a noise mask, no Differential Diffusion."""
    b, res, said = F.run("minimax", variants=1, blend_grey=True)
    g = b.comfy.graphs[-1]
    kinds = F.kinds(g)
    assert "LoraLoaderModelOnly" in kinds and "SetLatentNoiseMask" in kinds and "DifferentialDiffusion" not in kinds, kinds
    assert bridge.MINIMAX_BLEND_PROMPT in F.texts(g), F.texts(g)
    assert any("minimax-h3-image-outpaint" in t for t in F.texts(g)) or any(
        n["class_type"] == "LoraLoaderModelOnly" and "outpaint" in n["inputs"]["lora_name"] for n in g.values())
    sampler = next(n for n in g.values() if n["class_type"] == "KSampler")
    lat = g[sampler["inputs"]["latent_image"][0]]
    assert lat["class_type"] == "SetLatentNoiseMask" and sampler["inputs"]["denoise"] == 1
    im = uploaded(b, "-image.png")
    mid = np.asarray(im.crop((im.width * 45 // 100, im.height * 45 // 100, im.width * 55 // 100, im.height * 55 // 100))).astype(int)
    assert np.abs(mid - 128).max() <= 2, "the selection goes out mid grey"
    assert not red(im), "no red outline"
    start = uploaded(b, "-start.png")
    assert T.has_yellow(start.crop((start.width * 45 // 100, start.height * 45 // 100, start.width * 55 // 100,
                                    start.height * 55 // 100))), "the start latent is the untouched crop"
    assert any(k.endswith("-noise.png") for k in b.comfy.uploads)
    assert len(res["layers"]) == 1


def test_add_v():
    """Way V: the outline goes right after the place (user 15.12.), the red outline, the mask follows the object, the shift fix on."""
    b, res, said = F.run("minimax", prompt="a red fox", fill_fix=True)
    g = b.comfy.graphs[-1]
    want = ("a red fox inside the red rectangle, filling it from edge to edge. Then remove the red rectangle completely, no red line may "
            "remain in the result. Keep every object and person that is already there. Blend it into the scene (light, shadows, "
            "perspective). Do not change anything outside the red rectangle.")
    assert any(t.endswith(want) for t in F.texts(g)), F.texts(g)
    kinds = F.kinds(g)
    assert "LoraLoaderModelOnly" not in kinds and "SetLatentNoiseMask" not in kinds, kinds
    assert red(uploaded(b, "-image.png")), "the red outline marks the place"


def test_edit_e():
    """Way E: the typed sentence as it is, no mark."""
    b, res, said = F.run("minimax", prompt="Make the table round.", fill_plain=True)
    g = b.comfy.graphs[-1]
    assert any(t.endswith("Make the table round.") for t in F.texts(g)), F.texts(g)
    assert not any("red rectangle" in t for t in F.texts(g))


def test_add_ref():
    """Add with a reference image: the sentence of way V with the red outline, the image goes along."""
    b, res, said = F.run("minimax", prompt="Put the mug from <Picture 2> on the table.", fill_fix=True, fill_edit_ref=True,
                         refs=[Image.new("RGB", (64, 64), (0, 0, 255))], ref_side=2048, tag_style="<Picture {n}>")
    g = b.comfy.graphs[-1]
    assert any("Put the mug from <Picture 2> on the table inside the red rectangle, filling it" in t for t in F.texts(g)), F.texts(g)
    assert not any("Edit <Picture 1>:" in t for t in F.texts(g))
    assert red(uploaded(b, "-image.png")), "the red outline marks the place"
    assert sum(n["class_type"] == "LoadImage" for n in g.values()) >= 2, "the reference image goes along"


def test_edit_ref():
    """Edit with a reference image: his sentence inside the one that says which picture is edited, no mark."""
    b, res, said = F.run("minimax", prompt="Replace the sofa in <Picture 1> with the armchair from <Picture 2>!", fill_plain=True,
                         fill_fix=True, fill_edit_ref=True, refs=[Image.new("RGB", (64, 64), (0, 0, 255))], ref_side=2048,
                         tag_style="<Picture {n}>")
    g = b.comfy.graphs[-1]
    want = ("Edit <Picture 1>: Replace the sofa in <Picture 1> with the armchair from <Picture 2>. "
            "Keep everything else in <Picture 1> unchanged.")
    assert any(t.endswith(want) for t in F.texts(g)), F.texts(g)
    assert not red(uploaded(b, "-image.png")), "no red outline"
    assert sum(n["class_type"] == "LoadImage" for n in g.values()) >= 2, "the reference image goes along"
    assert bridge.fill_e1_prompt("a", "qwen-image-21-edit.json") == "a."       # the other models: the sentence as it is


def test_other_prompts_unchanged():
    m = Image.new("L", (64, 64), 0)
    for wf, tpl in (("qwen-image-21-edit.json", bridge.FILL_PROMPT_LARGE), ("fibo2-edit.json", bridge.FILL_PROMPT),
                    ("flux2-klein-edit.json", bridge.FILL_PROMPT_NATURAL)):
        assert bridge.fill_prompt("a fox", m, wf) == tpl.format(text="a fox", shape=bridge._shape(m)), wf


def test_lora_locks_fill():
    lora = "MiniMax\\minimax-h3-image-outpaint.safetensors"
    spec = manifest.TABS["minimax"].modes
    assert spec["inpaint"].requires == (lora,) and spec["inpaint"].alone
    assert spec["outpaint"].requires == (lora,) and spec["outpaint"].alone


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok", name)
    print("all ok")
