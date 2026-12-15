# tags: save, window
"""Save output images and loading settings from a picture (user 4.12., docs/plan/ausgabe-speichern.md):

- the settings of a run go into the saved file (PNG text chunk, JPG/WebP EXIF) and come back out (imagemeta.py);
- the file name knows {model}, an automatic save ends in "-pxc";
- "Save every image from these modes automatically": one tick per function (user 13.12.; 4.12. one switch for Text to
  image and Layout to image, still read from old settings): Text to Image, Layout to Image, Edit (every tab), Expand Image,
  Refine Image, Upscale; the new ones start off. The window sends Request.autosave only for a ticked function, the bridge
  writes every result with its own seed; a result that goes back into a crop (Edit, Expand, Refine) is saved as the whole
  picture with it in place, a batch saves its own files only;
- "Set to ComfyUI output folder" points the save folder at ComfyUI's "output";
- a dropped or picked picture: "Load only the prompt" or "Load all settings" (model, function, its seed; Layout to image
  also its boxes); a picture without PxC data only gets a note.
Hidden real Tk window for the window part; PhotoCraft and ComfyUI are faked.

    python tests/test_save_output.py
"""
import contextlib
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.environ["PCCOMFY_HOME"] = tempfile.mkdtemp(prefix="pccomfy-saveout-")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from PIL import Image  # noqa: E402

from pccomfy import config as cfgmod, imagemeta, savefile, workflows  # noqa: E402


def meta_checks(tmp: Path):
    data = imagemeta.make(model="flux3", model_label="Flux 3", function="txt2img",
                          settings={"prompt": "a red barn", "steps": 4, "mode": "txt2img"}, llm="", seed=77)
    assert data["pxc"] == 1 and data["settings"]["seed"] == 77 and "layout" not in data
    img = Image.new("RGB", (40, 30), (10, 120, 200))
    for fmt in ("png", "jpg", "webp"):
        st = savefile.SaveSettings(tmp / fmt, fmt, "{model}-{function}-{seed}")
        path = savefile.save_image(img, settings=st, function="text2img", seed=77, model="Flux 3", meta=data,
                                   suffix=savefile.AUTO_SUFFIX)
        assert path.name == f"Flux3-text2img-77-pxc.{fmt}", path.name
        back = imagemeta.read(path)
        assert back == data, (fmt, back)
        assert imagemeta.prompt_of(back) == "a red barn"
        with Image.open(path) as im:
            assert im.size == (40, 30)
    # a picture without PxC data, a broken file, not a picture
    plain = tmp / "plain.png"
    img.save(plain)
    assert imagemeta.read(plain) is None
    (tmp / "junk.png").write_bytes(b"not a picture")
    assert imagemeta.read(tmp / "junk.png") is None and imagemeta.read(tmp / "missing.png") is None
    # the writer's text wins over the typed one
    assert imagemeta.prompt_of({"llm": "written", "settings": {"prompt": "typed"}}) == "written"
    # {model} in the patterns, the default carries model and function (user 4.12.)
    assert "model" in savefile.PLACEHOLDERS and "{model}" in savefile.DEFAULT_PATTERN and "{function}" in savefile.DEFAULT_PATTERN
    assert savefile.model_label("Qwen Image 2.1") == "QwenImage2.1"
    assert savefile.AUTO_SUFFIX == "-pxc"
    auto_checks()


def auto_checks():
    """The ticks per function (user 13.12.): groups, start values, the old switch, the round trip."""
    from pccomfy import gui_common
    keys = [k for k, _l, _m in savefile.AUTO_GROUPS]
    assert keys == ["txt2img", "layout", "edit", "inpaint", "remove", "outpaint", "refine", "upscale"], keys
    assert dict((k, m) for k, _l, m in savefile.AUTO_GROUPS)["edit"] == gui_common.EDIT_MODES, "Edit covers every tab"
    assert [lab for _k, lab, _m in savefile.AUTO_GROUPS] == ["Text to Image", "Layout to Image", "Edit (every tab)", "Fill Selection",
                                                             "Remove Selection", "Expand Image", "Refine Image", "Upscale"]
    assert savefile.auto_group_of("inpaint") == "inpaint" and savefile.auto_group_of("remove") == "remove"   # user 13.12.
    assert savefile.auto_group_of("img2img") == "" and not savefile.auto_for("img2img")
    # nothing saved: all off
    assert savefile.auto_groups() == set() and not savefile.auto_on()
    # settings of before 13.12.: the old switch on = Text to image and Layout to image, the new ones off
    cfgmod.set_setting(savefile.SAVE_AUTO_KEY, True)
    assert savefile.auto_groups() == {"txt2img", "layout"}
    assert savefile.auto_for("txt2img") and savefile.auto_for("layout")
    assert not any(savefile.auto_for(m) for m in ("edit", "multi_edit", "sketch", "scribble", "inpaint", "remove", "outpaint", "refine", "upscale"))
    # a tick writes the whole list and drops the old key
    savefile.set_auto_group("upscale", True)
    assert cfgmod.get_setting(savefile.SAVE_AUTO_KEY) is None
    assert cfgmod.get_setting(savefile.SAVE_AUTO_MODES_KEY) == ["txt2img", "layout", "upscale"]
    savefile.set_auto_group("edit", True)
    assert all(savefile.auto_for(m) for m in ("edit", "multi_edit", "sketch", "scribble", "upscale"))
    for k in ("txt2img", "layout", "edit", "upscale"):
        savefile.set_auto_group(k, False)
    # an empty list stays: all off, the old switch does not come back
    assert cfgmod.get_setting(savefile.SAVE_AUTO_MODES_KEY) == [] and not savefile.auto_on()
    cfgmod.set_setting(savefile.SAVE_AUTO_KEY, True)
    assert not savefile.auto_on()
    cfgmod.set_setting(savefile.SAVE_AUTO_MODES_KEY, ["outpaint", "nonsense", "refine"])     # an unknown key is left out
    assert savefile.auto_groups() == {"outpaint", "refine"}
    cfgmod.set_setting(savefile.SAVE_AUTO_MODES_KEY, None)
    cfgmod.set_setting(savefile.SAVE_AUTO_KEY, None)
    assert not savefile.auto_on()


def bridge_checks(tmp: Path):
    import test_reference_mode as T
    from pccomfy.bridge import Request
    cfgmod.set_setting(savefile.SAVE_FOLDER_KEY, str(tmp / "auto"))
    cfgmod.set_setting(savefile.SAVE_PATTERN_KEY, "{model}-{function}-{seed}")
    try:
        wf = ROOT / "workflows" / "flux3-klein-t2i.json"
        meta = imagemeta.make(model="flux3", model_label="Flux 3", function="txt2img", settings={"prompt": "a cat"})
        for auto, n in ((None, 0), (meta, 1)):
            pc, _, b = T.make(tempfile.mkdtemp(), with_sel=False, layers=1)
            b.comfy = T.FakeComfy()
            req = Request(mode="txt2img", workflow=str(wf), preset="X", run_no=1, autosave=auto)
            req.params = workflows.GenParams(prompt="a cat", seed=5)
            b.run(req)
            saved = [Path(x) for x in getattr(b, "autosaved", [])]
            assert len(saved) == n, saved
        # ×n of Text to image is one latent batch: every picture keeps the run's seed and "variants", so "All settings"
        # brings the whole batch back
        assert [imagemeta.read(p)["settings"]["seed"] for p in saved] == [5]
        assert all(p.name.endswith("-pxc.png") and p.name.startswith("Flux3-text2img-") for p in saved), saved
        assert all(imagemeta.read(p)["settings"]["prompt"] == "a cat" for p in saved)
        crop_checks(tmp)
    finally:
        cfgmod.set_setting(savefile.SAVE_FOLDER_KEY, None)
        cfgmod.set_setting(savefile.SAVE_PATTERN_KEY, None)


def crop_checks(tmp: Path):
    """What an automatic save of a function that goes back into the picture writes (user 13.12., way B): the original with
    the kept layer in place through its layer mask; saved only when the layer is kept (Apply, Keep all), never after
    Discard all; Text to image and Upscale save the model's picture when the run ends."""
    from pccomfy import bridge, imaging
    from pccomfy.bridge import Request, placed_picture, saves_at_run
    src = Image.new("RGB", (100, 80), (0, 0, 255))              # blue picture
    layer = Image.new("RGB", (40, 30), (255, 0, 0))             # the red layer PxC puts in, at the crop's size
    place = imaging.Box(20, 10, 40, 30)
    # no layer mask: the whole crop red, the rest blue, the size of the document
    out = placed_picture(src, layer, place, None)
    assert out.size == (100, 80) and out.getpixel((21, 11)) == (255, 0, 0) and out.getpixel((61, 41)) == (0, 0, 255)
    assert out.getpixel((5, 5)) == (0, 0, 255) and src.getpixel((30, 20)) == (0, 0, 255), "the original stays untouched"
    # a layer mask: red only where it is white, the original where it is black (exactly the document's look)
    lm = Image.new("L", (40, 30), 0)
    lm.paste(255, (10, 5, 30, 25))
    out = placed_picture(src, layer, place, lm)
    assert out.getpixel((40, 25)) == (255, 0, 0) and out.getpixel((22, 12)) == (0, 0, 255)
    # Edit keeps real transparency: a clear pixel of the layer shows the original
    clear = Image.new("RGBA", (40, 30), (255, 0, 0, 255))
    clear.paste((0, 0, 0, 0), (0, 0, 10, 30))
    out = placed_picture(src, clear, place, None)
    assert out.getpixel((25, 20)) == (0, 0, 255) and out.getpixel((40, 20)) == (255, 0, 0)
    # which functions save when the run ends
    assert saves_at_run(Request(mode="txt2img")) and saves_at_run(Request(mode="upscale")) and saves_at_run(Request(mode="layout"))
    assert saves_at_run(Request(mode="edit", gen_mp=4.0, new_document=True))
    assert not any(saves_at_run(Request(mode=m)) for m in ("edit", "inpaint", "outpaint", "refine", "scribble"))
    # the bridge: a kept layer is saved in the background with the run's settings inside
    b = bridge.Bridge.__new__(bridge.Bridge)
    meta = imagemeta.make(model="qwen", model_label="Qwen Image 2.1", function="edit", settings={"prompt": "red"})
    b._autosave_kept(meta, src, [(layer, place, lm, 9)])
    b.autosave_wait()
    path = Path(b.autosaved[-1])
    with Image.open(path) as im:
        assert im.size == (100, 80) and im.convert("RGB").getpixel((40, 25)) == (255, 0, 0)
        assert im.convert("RGB").getpixel((22, 12)) == (0, 0, 255)
    assert path.name.startswith("QwenImage2.1-edit-9") and path.name.endswith("-pxc.png"), path.name
    assert imagemeta.read(path)["settings"]["seed"] == 9
    n = len(b.autosaved)
    b._autosave_kept(None, src, [(layer, place, lm, 9)])          # unticked: no file
    b.autosave_wait()
    assert len(b.autosaved) == n
    # the picker window: Apply saves the shown one, Keep all every one, Discard all none
    fmeta = imagemeta.make(model="qwen", model_label="Qwen Image 2.1", function="inpaint", settings={"prompt": "x"})
    def choice():
        items = [{"i": k, "name": f"v{k}", "im": Image.new("RGB", (40, 30), (0, 255 - k, 0)), "lm": None, "seed": 20 + k}
                 for k in range(3)]
        return {"doc": "d", "orig": 0, "place": place, "mode": "soft", "items": items, "shown": (1, 77), "placed": {},
                "autosave": fmeta, "src": src}
    b._choice = choice()
    assert b.variant_apply() == 77
    b.autosave_wait()
    assert len(b.autosaved) == n + 1 and imagemeta.read(Path(b.autosaved[-1]))["settings"]["seed"] == 21
    with Image.open(b.autosaved[-1]) as im:
        assert im.convert("RGB").getpixel((30, 20)) == (0, 254, 0) and im.convert("RGB").getpixel((5, 5)) == (0, 0, 255)
    b._choice = choice()
    b._pc_lock = lambda: contextlib.nullcontext()
    b.variant_tidy = lambda: None
    b.variant_discard()
    b.autosave_wait()
    assert len(b.autosaved) == n + 1, "Discard all saves nothing"
    b._choice = None
    b._autosave_choice(choice(), range(3))       # what Keep all saves
    b.autosave_wait()
    assert sorted(imagemeta.read(Path(x))["settings"]["seed"] for x in b.autosaved[n + 1:]) == [20, 21, 22]


def window_checks(tmp: Path):
    try:
        import tkinter
        from tkinter import ttk
        tkinter.Tk().destroy()
    except Exception as e:
        print(f"window part SKIPPED (no Tk window: {e})")
        return
    from pccomfy import gui, popmenu
    popmenu.CLOSE_ON_FOCUS_LOSS = False
    gui.winlink.available = lambda: False
    gui.App.refresh = lambda self: None
    cfg = cfgmod.load()
    cfg["comfyui"]["url"] = "http://127.0.0.1:1"
    cfg["photocraft"]["port"] = 1
    cfgmod.save_state({**cfgmod.load_state(), "mode": "txt2img"})     # a start on Text to Image: no reference box is built
    app = gui.App(cfg)
    app.root.withdraw()
    try:                # user 10.12.: the window took no drop when PxC started on Text to Image (set up only with the slots)
        import tkinterdnd2  # noqa: F401
        assert app.v_mode.get() != "txt2img" or getattr(app, "f_refs", None) is None, "the box was built after all"
        assert app._meta_dnd is True, "a start on Text to Image is a drop target too"
    except ImportError:
        pass
    import shutil
    from pccomfy import models
    wfdir = Path(app.workflows_dir)                 # the models need their graphs in the workflows folder
    wfdir.mkdir(parents=True, exist_ok=True)
    names = sorted({w for m in models.MODELS for w in m.workflows()})
    for f in names:
        if (ROOT / "workflows" / f).resolve() != (wfdir / f).resolve():
            shutil.copy(ROOT / "workflows" / f, wfdir / f)
    app.cb_workflow["values"] = [gui.BUILTIN] + names
    app.root.update_idletasks()
    try:
        # ---- the settings section: the switch and the ComfyUI button ----
        frame = ttk.Frame(app.root)
        app._save_image_row(frame)
        assert app.lbl_save_auto.cget("text") == gui.SAVE_AUTO_LABEL
        assert [app.cb_save_auto[k].cget("text") for k, _l, _m in savefile.AUTO_GROUPS] == [lab for _k, lab, _m in savefile.AUTO_GROUPS]
        assert not any(v.get() for v in app.v_save_auto.values()), "every tick starts off"
        assert app.b_save_comfy.cget("text") == "Set to ComfyUI output folder"
        app.cb_save_auto["txt2img"].invoke()
        assert savefile.auto_groups() == {"txt2img"}
        app.cb_save_auto["layout"].invoke()
        # old settings (the switch of 4.12.) show Text to Image and Layout to Image ticked, the new ones off
        cfgmod.set_setting(savefile.SAVE_AUTO_MODES_KEY, None)
        cfgmod.set_setting(savefile.SAVE_AUTO_KEY, True)
        app._save_image_row(ttk.Frame(app.root))
        assert {k for k, v in app.v_save_auto.items() if v.get()} == {"txt2img", "layout"}
        assert savefile.auto_groups() == {"txt2img", "layout"}
        comfy_models = tmp / "ComfyUI" / "models"
        app._models_dir_now = lambda ask: comfy_models
        app.b_save_comfy.invoke()
        assert savefile.load_settings().folder == tmp / "ComfyUI" / "output"
        assert app.lbl_save_folder.cget("text") == str(tmp / "ComfyUI" / "output")
        app._models_dir_now = lambda ask: None
        app.b_save_comfy.invoke()
        assert "not known" in app.status.cget("text") if hasattr(app, "status") else True

        # ---- Request.autosave only for a ticked function (old settings: Text to image and Layout to image) ----
        app.v_model.set("flux3")
        app._on_model()
        for mode, wanted in (("txt2img", True), ("edit", False), ("upscale", False), ("layout", True)):
            app.v_mode.set(mode)
            app._on_mode()
            meta = app._autosave_meta()
            assert bool(meta) == wanted, (mode, meta)
            if meta:
                assert meta["model"] == "flux3" and meta["model_label"] == "Flux 3" and meta["function"] == mode
                assert ("layout" in meta) == (mode == "layout"), meta
        # the new ticks (user 13.12.): each mode carries autosave when its tick is on, and not when it is off
        new_modes = (("edit", "edit"), ("multi_edit", "edit"), ("sketch", "edit"), ("scribble", "edit"), ("inpaint", "inpaint"),
                     ("remove", "remove"), ("outpaint", "outpaint"), ("refine", "refine"), ("upscale", "upscale"))
        tested = set()
        for model in ("qwen", "flux3", "flux2"):
            app.v_model.set(model)
            app._on_model()
            for mode, key in new_modes:
                app.v_mode.set(mode)
                app._on_mode()
                if app.v_mode.get() != mode:        # the model does not offer it
                    continue
                tested.add(mode)
                for on in (False, True):
                    if app.v_save_auto[key].get() != on:
                        app.cb_save_auto[key].invoke()
                    meta = app._autosave_meta()
                    assert bool(meta) == on, (model, mode, on, meta)
                    if meta:
                        assert meta["function"] == mode and meta["model"] == model, meta
                    assert bool(app._request().autosave) == on, (model, mode, on)
                app.cb_save_auto[key].invoke()      # off again
                assert not savefile.auto_for(mode)
        assert {"edit", "multi_edit", "sketch", "scribble", "inpaint", "remove", "outpaint", "refine", "upscale"} <= tested, tested
        # a batch saves its own files: no automatic save on top (user 13.12.)
        app.v_model.set("flux3")
        app._on_model()
        app.v_mode.set("upscale")
        app._on_mode()
        app.cb_save_auto["upscale"].invoke()
        assert app._request().autosave and app._batch_request()[0].autosave is None
        app.cb_save_auto["upscale"].invoke()
        for k in ("txt2img", "layout"):
            app.cb_save_auto[k].invoke()
        assert not savefile.auto_on()
        app.v_mode.set("txt2img")
        app._on_mode()
        assert app._autosave_meta() is None

        # ---- the ⋯ menu row ----
        shown = []
        real_popup = popmenu.PopMenu.tk_popup
        popmenu.PopMenu.tk_popup = lambda self, *a, **k: shown.append(self)
        try:
            app._footer_menu()
            assert "Load from image…" in [e["label"] for e in shown[-1].entries], shown[-1].entries

            # ---- a drop on the window reaches PxC (G37, window test 7.12.: a plain tk.Tk root has no tkinterdnd2
            # methods, the registration failed silently and no drop arrived) ----
            try:
                import tkinterdnd2  # noqa: F401
                dnd = True
            except ImportError:
                dnd = False
            if dnd:
                assert app._meta_dnd is True, "the window is a drop target"
                dropped = []
                real_load = app.load_from_image
                app.load_from_image = lambda path, at=None: dropped.append(Path(path))
                try:
                    ev = type("E", (), {"data": "{C:/a b/pic one.png} C:/x.png", "x_root": 5, "y_root": 6, "action": "copy"})()
                    assert app._meta_on_drop(ev) == "copy"
                    app.root.update()
                    assert dropped == [Path("C:/a b/pic one.png")], dropped
                    # G37 (9.12.): data/exchange/dnd.log says the window is a drop target and logs what reaches it
                    log = (cfgmod.EXCHANGE_DIR / "dnd.log").read_text(encoding="utf-8")
                    assert "window drop target: on" in log and "drop over" in log and "pic one.png" in log, log
                finally:
                    app.load_from_image = real_load

            # ---- a picture without PxC data: a note, no window ----
            plain = tmp / "plain.png"
            Image.new("RGB", (8, 8)).save(plain)
            app.load_from_image(plain, at=(10, 10))
            assert getattr(app, "_load_win", None) is None

            # ---- a PxC picture: the two choices ----
            layout = {"boxes": [{"x": 0.1, "y": 0.1, "w": 0.3, "h": 0.3, "text": "a dog"}]}
            data = imagemeta.make(model="flux3", model_label="Flux 3", function="layout",
                                  settings=dict(app._collect(), mode="layout", prompt="a park", steps=7), seed=4242,
                                  layout=layout)
            st = savefile.SaveSettings(tmp / "drop", "png", "{seed}")
            pic = savefile.save_image(Image.new("RGB", (8, 8)), settings=st, seed=4242, meta=data)
            app.v_model.set("qwen")
            app._on_model()
            app.v_mode.set("txt2img")
            app._on_mode()
            app.t_prompt.delete("1.0", "end")
            app.t_prompt.insert("1.0", "old text")
            # the small window "Load settings" (G37): a PxC window docked at the top beside PxC, not a menu at the mouse
            n = len(shown)
            app.load_from_image(pic, at=(10, 10))
            win = app._load_win
            assert len(shown) == n and app._alive(win) and win in app._small_windows()
            assert gui.LOAD_IMAGE_TITLE == "Load settings" and win._pcc_head.cget("text") == "Load settings"
            assert [app.b_load_prompt.cget("text"), app.b_load_all.cget("text")] == [gui.LOAD_IMAGE_PROMPT, gui.LOAD_IMAGE_ALL]
            assert str(app.b_load_all.cget("state")) == "normal"
            app.load_from_image(pic)                   # a second drop: still one window
            assert not app._alive(win) and app._alive(app._load_win)
            win = app._load_win
            win._pcc_close.invoke()                    # ✕ (and Escape, bound by _small_window) closes it, nothing is loaded
            assert not app._alive(win) and app._load_win is None
            assert app.t_prompt.get("1.0", "end").strip() == "old text"
            # only the prompt: the rest stays
            app.load_from_image(pic)
            app.b_load_prompt.invoke()
            assert app._load_win is None
            assert app.t_prompt.get("1.0", "end").strip() == "a park"
            assert app.v_model.get() == "qwen" and app.v_mode.get() == "txt2img"
            # all settings: model, function, its seed, the boxes
            app.load_from_image(pic)
            app.b_load_all.invoke()
            assert app.v_model.get() == "flux3" and app.v_mode.get() == "layout", (app.v_model.get(), app.v_mode.get())
            assert int(app.v_seed.get()) == 4242 and int(app.v_steps.get()) == 7
            assert app._layout_get()["boxes"] and app._layout_get()["boxes"][0]["text"] == "a dog", app._layout_get()
            assert app._alive(app._layout_win), "the Layout window opens with the boxes (user 9.12.)"
            app.load_from_image(pic)                   # again while it is open: it stays one window
            win = app._layout_win
            app.b_load_all.invoke()
            assert app._layout_win is win and app._alive(win)
            app._ly_close()
        finally:
            popmenu.PopMenu.tk_popup = real_popup
    finally:
        app.root.destroy()


def main():
    tmp = Path(tempfile.mkdtemp(prefix="saveout-"))
    meta_checks(tmp)
    bridge_checks(tmp)
    window_checks(tmp)
    print("ALL OK (save output images)")


if __name__ == "__main__":
    main()
