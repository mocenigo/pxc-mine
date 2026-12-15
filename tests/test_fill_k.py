# tags: fill, ideogram, window, mask, models
"""Fill Selection: the two buttons only for models probed with both (user 14.12.: "nur für modelle, mit denen es bereits
getestet wurde und funktioniert", all five), any other Fill model as before 12.12.; and way K for Ideogram 4.6 "Add
something new" (user 13.12.: "A für ideogram bauen wir es ein", "A: S2cf, Option 4 MP"; docs/plan/ideogram-46.md):
an Edit of a crop 2x around the selection, PxC's own caption with the box, Magic Prompt off, back the box + 15 % with the
mask following the object."""
import dataclasses
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from PIL import Image  # noqa: E402

from pccomfy import bridge, imaging, models, workflows  # noqa: E402
from pccomfy.bridge import Request  # noqa: E402
import test_reference_mode as T  # noqa: E402

WF_EDIT = ROOT / "workflows" / "ideogram46-edit.json"
TEXT = "add a floor lamp"


def classes(g):
    return {n["class_type"] for n in g.values()}


def helpers():
    # the crop: twice the box around its centre, kept inside the picture
    b = imaging.Box(200, 150, 100, 100)
    assert bridge.fill_k_region(b, (600, 400)) == imaging.Box(150, 100, 200, 200)
    # Context works here too (user 15.12.: A): 40 % = 1.8x, 100 % = 3x, 0 % leaves 32 px on every side
    assert bridge.fill_k_region(b, (600, 400), 0.4) == imaging.Box(160, 110, 180, 180)
    assert bridge.fill_k_region(b, (600, 400), 1.0) == imaging.Box(100, 50, 300, 300)
    assert bridge.fill_k_region(b, (600, 400), 0.0) == imaging.Box(168, 118, 164, 164)
    assert models.BY_KEY["ideogram46"].modes["inpaint"].settings["context"] == bridge.FILL_K_CONTEXT == 0.5
    assert bridge.fill_k_region(imaging.Box(0, 0, 100, 100), (600, 400)) == imaging.Box(0, 0, 200, 200)       # at the corner
    assert bridge.fill_k_region(imaging.Box(520, 330, 80, 70), (600, 400)) == imaging.Box(440, 260, 160, 140)  # other corner
    assert bridge.fill_k_region(imaging.Box(0, 0, 500, 300), (600, 400)) == imaging.Box(0, 0, 600, 400)       # whole picture at most
    # the caption: the typed text in Ideogram's instruction caption, the box on 0-1000 of the crop as [ymin, xmin, ymax, xmax]
    cap = json.loads(bridge.fill_k_caption(f" {TEXT} ", b, imaging.Box(150, 100, 200, 200)))["instruction_caption"]
    assert cap["high_level_instruction"] == TEXT
    assert cap["content_change_instructions"] == [{"type": "obj", "bbox": [250, 250, 750, 750], "desc": TEXT}]
    assert " " not in bridge.fill_k_caption("x", b, imaging.Box(150, 100, 200, 200)).replace("x", "")     # compact
    # the size cap: 3.1 MP, with "Send selection in original size" up to 4 MP
    assert bridge.fill_k_mp(Request(native=False, native_mp=6.0)) == 3.1
    assert bridge.fill_k_mp(Request(native=True, native_mp=6.0)) == 4.0
    assert bridge.fill_k_mp(Request(native=True, native_mp=2.0)) == 3.1
    # back: the box + 15 % with a soft edge, in the crop
    m = bridge.fill_k_mask(b, imaging.Box(150, 100, 200, 200))
    assert m.size == (200, 200) and m.getpixel((100, 100)) == 255 and m.getpixel((5, 5)) == 0
    assert m.getpixel((50 - 12, 100)) > 128 and m.getpixel((50 - 25, 100)) < 30      # 15 px margin, soft


def gate():
    # the buttons: the five models probed with both, nothing else (a new Fill model gets them only after its probe)
    on = sorted(k for k, m in models.BY_KEY.items() if "inpaint" in m.modes and m.modes["inpaint"].fill_ways)
    assert on == sorted(["qwen", "flux2", "flux3", "fibo", "ideogram46", "minimax"]), on
    assert models.Mode("x.json").fill_ways is False
    # way E1 ("Edit what's there" with a reference image, round 2 13.12.: 14 of 14 good): only Ideogram 4.6 so far
    # E1: Ideogram 4.6 (13.12.), Qwen, Flux 2, Flux 3 since probe F1 (14.12.), MiniMax (15.12.); Fibo has no reference image in Fill
    assert sorted(k for k, m in models.BY_KEY.items() if "inpaint" in m.modes and m.modes["inpaint"].fill_edit_ref) == \
        ["flux2", "flux3", "ideogram46", "minimax", "qwen"]
    assert bridge.fill_e1_prompt("  make the jacket the pattern of image 2!! ") == "make the jacket the pattern of image 2."
    # way K: only Ideogram 4.6
    assert [k for k, m in models.BY_KEY.items() if "inpaint" in m.modes and m.modes["inpaint"].fill_add_box] == ["ideogram46"]


def plan_and_graph():
    pc, _, b = T.make(tempfile.mkdtemp(), with_sel=False)
    b.comfy = T.FakeComfy()
    src = Image.new("RGB", (600, 400), (40, 90, 160))
    src.paste((220, 30, 30), (230, 180, 270, 220))          # something inside the selection that must reach the model
    mask = Image.new("L", (600, 400), 0)
    mask.paste(255, (200, 150, 300, 250))
    fill = models.BY_KEY["ideogram46"].modes["inpaint"].settings
    req = Request(mode="inpaint", workflow=str(WF_EDIT), enhance=True, layer_mask="soft", fill_flat=True, fill_k=True,
                  base_res=fill["base_res"], context=fill["context"], feather_pct=fill["feather_pct"])
    p = workflows.GenParams(prompt=TEXT, seed=5)
    out = b.process_image(req, p, src, mask=mask)
    job, r = out.job, out.req
    assert job.fill_k and job.fill and not job.fill_flat and not job.marked and not job.fill_box and job.layout is None
    assert job.region == imaging.Box(150, 100, 200, 200), job.region
    wide = b.process_image(dataclasses.replace(req, context=1.0), workflows.GenParams(prompt=TEXT, seed=5), src, mask=mask)
    assert wide.job.region == imaging.Box(100, 50, 300, 300), wide.job.region      # the slider reaches the run
    b.comfy = T.FakeComfy()
    out = b.process_image(req, p, src, mask=mask)
    job, r = out.job, out.req
    assert not r.enhance and r.fill_object and r.native and r.native_mp == 3.1 and r.base_res == 1024
    mult = workflows.size_multiple(workflows.load_template(str(WF_EDIT)))
    assert job.size == imaging.gen_size(200, 200, 1024, multiple=mult), job.size     # as Edit draws it (at most 2x up)
    g = b.comfy.graphs[0]
    assert "Ideogram46MagicPrompt" not in classes(g), "Magic Prompt off on Add (user 13.12.: 'bei add kann er aus bleiben')"
    enc = [n["inputs"]["text"] for n in g.values() if n["class_type"] == "CLIPTextEncode"]
    assert bridge.fill_k_caption(TEXT, imaging.Box(200, 150, 100, 100), job.region) in enc, enc
    up = next(im for name, im in b.comfy.uploads.items() if name.endswith("-image.png"))
    c = (up.size[0] // 2, up.size[1] // 2)
    assert up.size == job.size and up.getpixel(c)[:3] == (220, 30, 30), "the crop as it is, not flat"

    # with a reference image: the same way, the image goes along
    req2 = dataclasses.replace(req, refs=[Image.new("RGB", (64, 64), "white")], ref_side=1024)
    b.comfy = T.FakeComfy()
    out2 = b.process_image(req2, workflows.GenParams(prompt=TEXT, seed=5), src, mask=mask)
    assert out2.job.fill_k and any("-ref1" in n for n in b.comfy.uploads)

    # an empty field is the empty Fill, never K; "Edit what's there" (fill_plain) never K either
    b.comfy = T.FakeComfy()
    req3 = dataclasses.replace(req, fill_empty="flat")
    out3 = b.process_image(req3, workflows.GenParams(prompt="", seed=5), src, mask=mask)
    assert not out3.job.fill_k and out3.job.blend == "flat"
    b.comfy = T.FakeComfy()
    out4 = b.process_image(dataclasses.replace(req, fill_plain=True), workflows.GenParams(prompt=TEXT, seed=5), src, mask=mask)
    assert not out4.job.fill_k and out4.job.fill_plain
    # way E1: "Edit what's there" with a reference image: no mark, no flat area, the sentence as it is, the image goes along
    ref = Image.new("RGB", (64, 64), "white")
    e1 = dataclasses.replace(req, fill_k=False, fill_plain=True, fill_edit_ref=True, refs=[ref], ref_side=1024,
                             tag_style="image {n}", fill_object=True)
    b.comfy = T.FakeComfy()
    o = b.process_image(e1, workflows.GenParams(prompt="make it the colour of image 2", seed=5), src, mask=mask)
    assert o.job.fill_e1 and not o.job.fill_plain and not o.job.marked and not o.job.fill_flat and not o.job.fill_k
    assert o.job.layout is None and o.req.enhance, "Magic Prompt on, as in E1"
    assert "make it the colour of image 2." in json.dumps(b.comfy.graphs[0]), "his sentence as it is"
    up = next(im for name, im in b.comfy.uploads.items() if name.endswith("-image.png"))
    assert up.getpixel((up.size[0] // 2, up.size[1] // 2))[:3] == (220, 30, 30), "the original stays in the crop"
    assert any("-ref1" in n for n in b.comfy.uploads)
    # without the model's flag (every other model today): the old way with the mark, unchanged
    b.comfy = T.FakeComfy()
    o = b.process_image(dataclasses.replace(e1, fill_edit_ref=False), workflows.GenParams(prompt="make it red", seed=5), src,
                        mask=mask)
    assert not o.job.fill_e1 and o.job.fill_flat
    # the "original size" tick allows up to 4 MP: a large selection goes at its own size up to that cap
    big = Image.new("L", (3000, 2000), 0)
    big.paste(255, (900, 550, 2100, 1450))              # a 1200 x 900 box: the crop 2400 x 1800 = 4.3 MP
    for native, cap in ((True, 4.0), (False, 3.1)):
        b.comfy = T.FakeComfy()
        o = b.process_image(dataclasses.replace(req, native=native, native_mp=8.0), workflows.GenParams(prompt=TEXT, seed=5),
                            Image.new("RGB", (3000, 2000), "grey"), mask=big)
        gw, gh = o.job.size
        assert o.job.region == imaging.Box(300, 100, 2400, 1800), o.job.region
        assert (cap - 0.2) * 1e6 < gw * gh <= (cap + 0.1) * 1e6, (native, o.job.size)


def placed():
    # through PhotoCraft: the layer mask is the box + 15 % in the crop, and it follows the object (way C)
    tmp = tempfile.mkdtemp()
    pc, _, b = T.make(tmp)
    b.comfy = T.FakeComfy()
    req = Request(mode="inpaint", workflow=str(WF_EDIT), enhance=True, layer_mask="soft", fill_flat=True, fill_k=True,
                  base_res=1536, context=0.5, feather_pct=10.0)
    req.params = workflows.GenParams(prompt=TEXT, seed=5)
    calls = []
    orig = bridge.scribble.change_mask
    bridge.scribble.change_mask = lambda *a: calls.append(a) or a[-1]
    try:
        res = b.run(req)
    finally:
        bridge.scribble.change_mask = orig
    assert res["layers"], res
    x0, y0, x1, y1 = T.SEL                              # 80 x 60 selection in a 200 x 120 picture
    reg = res["region"]
    assert (reg["w"], reg["h"]) == (min(T.W, 160), min(T.H, 120)), reg
    assert len(calls) == 1, "the mask follows the object (fill_object)"
    lm = calls[0][-1]
    assert lm.size == (reg["w"], reg["h"])
    assert lm.getpixel((x0 - reg["x"] + 40, y0 - reg["y"] + 30)) == 255 and lm.getpixel((0, 0)) == 0


def window():
    try:
        import tkinter
        tkinter.Tk().destroy()
    except Exception as e:  # noqa: BLE001
        print(f"(window part skipped: no Tk window: {e})")
        return
    from pccomfy import config as cfgmod, gui
    gui.winlink.available = lambda: False
    cfg = cfgmod.load()
    cfg["comfyui"]["url"] = "http://127.0.0.1:1"
    cfg["photocraft"]["port"] = 1
    app = gui.App(cfg)
    app.root.withdraw()
    import shutil
    wfdir = Path(app.workflows_dir)                     # the graphs in the window's folder, as test_prompt_reroll does
    wfdir.mkdir(parents=True, exist_ok=True)
    names = sorted({w for m in models.MODELS for w in m.workflows()})
    for f in names:
        if (wfdir / f).resolve() != (ROOT / "workflows" / f).resolve():
            shutil.copy(ROOT / "workflows" / f, wfdir / f)
    app.cb_workflow["values"] = [gui.BUILTIN] + names
    try:
        app.v_model.set("qwen")
        app.v_mode.set("inpaint")
        app._update_fill_way_row()
        assert app.fill_ways_offered() and app.f_fill_way.winfo_manager() and app.v_fill_way.get() == "add"
        # a Fill model without the flag: no buttons, the field always shown, a text goes the old way (as before 12.12.)
        qwen = models.BY_KEY["qwen"]
        plain = dataclasses.replace(qwen, modes=dict(qwen.modes, inpaint=dataclasses.replace(qwen.modes["inpaint"], fill_ways=False)))
        app._model = lambda: plain
        app.v_fill_way.set("edit")                      # a choice left over is not used
        app._update_fill_way_row()
        assert not app.fill_ways_offered() and not app.f_fill_way.winfo_manager()
        assert not app.fill_way_edit() and not app._context_under_go() and not app.fill_way_k()
        app._sync_prompt_field("inpaint")
        app.t_prompt.delete("1.0", "end")
        app.t_prompt.insert("1.0", "a red vase")
        r = app._request()
        assert r.params.prompt == "a red vase" and not r.fill_plain and not r.fill_k, "Fill as before 12.12."
        # back to a probed model: the buttons come back, with Add (user 15.12.)
        del app._model
        app._update_fill_way_row()
        assert app.f_fill_way.winfo_manager() and app.v_fill_way.get() == "add"
        # Ideogram 4.6: Add = way K, Enhance unticked and grey (PxC writes the caption, Magic Prompt off)
        app.v_model.set("ideogram46")                  # a real switch: its Fill workflow with the Magic Prompt
        app.v_mode.set("inpaint")
        app._on_model()
        app._on_workflow()
        assert app.v_mode.get() == "inpaint" and "ideogram46" in app.v_workflow.get(), app.v_workflow.get()
        app.v_fill_way.set("add")
        app._on_fill_way()
        from pccomfy.gui_common import FILL_K_OFF_TIP
        assert app.fill_way_k() and app.f_enh.winfo_manager(), "the row stays (user 14.12.: B)"
        assert str(app.cb_enhance.cget("state")) == "disabled" and not app.v_enhance_off.get()
        assert app.tt_enhance.text == FILL_K_OFF_TIP and not app._reroll_wanted() and not app._writer_runs()
        r = app._request()
        assert r.fill_k and not r.fill_plain and r.params.prompt == "a red vase"
        app.t_prompt.delete("1.0", "end")
        assert not app._request().fill_k, "an empty field is the empty Fill"
        app.t_prompt.insert("1.0", "a red vase")
        app.v_fill_way.set("edit")
        app._on_fill_way()
        assert not app.fill_way_k() and not app._request().fill_k and app._request().fill_plain
        assert app._request().fill_edit_ref, "Ideogram: Edit with a reference image runs way E1"
        assert str(app.cb_enhance.cget("variable")) == str(app.v_enhance_fixed), "Edit: ticked and grey again"
        # Qwen's Add is not K
        app._model = lambda: qwen
        app.v_fill_way.set("add")
        assert not app.fill_way_k() and not app._request().fill_k
        del app._model
    finally:
        app.root.destroy()


def e1_shift():
    """Way E1 gets the shift and tone fix around the selection (user 14.12.: "die pixel verrutschen bei den bildern")."""
    keep_drift, keep_tone = imaging.outside_drift, imaging.tone_offset
    measured = []
    imaging.outside_drift = lambda *a, **k: (measured.append("drift"), keep_drift(*a, **k))[1]
    imaging.tone_offset = lambda *a, **k: (measured.append("tone"), keep_tone(*a, **k))[1]
    try:
        for fe1 in (True, False):
            pc, _, b = T.make(tempfile.mkdtemp(), with_sel=True)
            b.comfy = T.FakeComfy()
            req = Request(mode="inpaint", workflow=str(T.ROOT / "workflows" / "qwen-image-21-edit.json"), layer_mask="soft",
                          variants=1, context=0.4, fill_plain=True, fill_edit_ref=fe1, fill_object=True,
                          refs=[Image.new("RGB", (64, 64), "white")], ref_side=1024, tag_style="<image{n}>")
            req.params = workflows.GenParams(prompt="make it the colour of <image2>", seed=7)
            n = len(measured)
            b.run(req, lambda f, m="", **k: None)
            assert (len(measured) > n) == fe1, (fe1, measured)
    finally:
        imaging.outside_drift, imaging.tone_offset = keep_drift, keep_tone


def main():
    helpers()
    gate()
    plan_and_graph()
    placed()
    window()
    e1_shift()
    print("ALL OK (Fill buttons only for probed models, way K for Ideogram Add)")


if __name__ == "__main__":
    main()
