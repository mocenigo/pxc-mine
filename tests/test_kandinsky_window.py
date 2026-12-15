# tags: upscale, window
"""Kandinsky ImageSR in the window (user 15.12.): real Tk, no ComfyUI. Upscale shows the factor (starts at 2x) and Creativity; the
prompt, seed, variants, steps, LoRAs and Mix are off and come back with the next model. A missing pack or a ComfyUI on another
computer is named in the status line.

    python tests/test_kandinsky_window.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.environ["PCCOMFY_HOME"] = tempfile.mkdtemp(prefix="pccomfy-kandinsky-")
os.environ["PCCOMFY_NO_TIPS"] = "1"
sys.path.insert(0, str(ROOT))
try:
    import tkinter
    tkinter.Tk().destroy()
except Exception as e:                      # no display / no Tk
    print(f"SKIPPED (no Tk window: {e})")
    sys.exit(0)

from pccomfy import config as cfgmod, gui, inventory, kandinsky as K, manifest, models  # noqa: E402

WF = ROOT / "workflows" / "kandinsky-imagesr-upscale.json"
NODES = {K.LOADER, K.UPSCALER}
ALL_NODES = {n for tab in manifest.TABS.values() for s in tab.modes.values() for n in s.nodes}


def full_lists() -> dict:
    lists = {k: [] for k in manifest.KINDS}
    for f in manifest.FILES.values():
        lists[f.kind].append(f.name)
    return lists


def main():
    gui.winlink.available = lambda: False
    cfg = cfgmod.load()
    cfg["comfyui"]["url"] = "http://127.0.0.1:1"
    cfg["comfyui"]["workflows_dir"] = str(ROOT / "workflows")
    cfg["photocraft"]["port"] = 1
    app = gui.App(cfg)
    app._comfy_root = Path("")        # never look up a ComfyUI running on this PC
    app.cb_workflow["values"] = [gui.BUILTIN] + sorted({w for m in models.MODELS for w in m.workflows()})
    app.root.withdraw()
    app.root.update()
    app._apply_refresh({"_detect": True, "_inv": inventory.Inventory(full_lists(), ALL_NODES)})
    pick = lambda key, mode="upscale": (app.v_model.set(key), app.v_mode.set(mode), app._on_model())      # noqa: E731
    text = lambda: app.t_prompt.get("1.0", "end").strip()      # noqa: E731
    on = lambda w: str(w.cget("state")) != "disabled"      # noqa: E731
    assert list(models.KANDINSKY.modes) == ["upscale", "refine"]
    pick("flux3", "edit")
    app.t_prompt.insert("1.0", "my own words")
    app.lora_rows or app._set_loras([["some.safetensors", 1.0]])
    app.v_variants.set(3)
    pick(K.KEY)
    assert app.v_mode.get() == "upscale" and app.v_workflow.get() == WF.name
    # on: every factor (2x chosen) and Creativity
    assert [k for k, rb in app.rb_scale.items() if on(rb)] == ["x 1.5", "x 2", "x 3", "x 4"] and app.v_scale.get() == "x 2" and app.v_fac.get() == "x 2"
    assert app.f_creativity.winfo_manager() and app.v_creativity.get() == K.CREATIVITY_START
    # off: prompt, seed, variants, steps, CFG, sampler, LoRAs, Mix
    assert not on(app.t_prompt) and text() == "" and app._hint_text == models.KANDINSKY_TIP
    # no prompt box at all: field, icons (Styles, Save, bin) and the strip that resizes it are gone, the tip stays (user 15.12. night)
    box = lambda: [bool(w.winfo_manager()) for w in (app.f_prompt, app.grip)]      # noqa: E731
    app.root.update()
    assert box() == [False, False] and app.f_hint.winfo_manager()
    assert not any(w.winfo_ismapped() for w in (app.t_prompt, app.b_save, app.b_styles, app.b_clear, app.b_llm))
    # and looks off: no word "Prompt", the colour of the window (user 15.12. late)
    assert not app._ph.winfo_manager() and str(app.t_prompt.cget("bg")) == gui.BG
    for w in (app.w_seed, app.b_last_seed, app.w_variants, app.w_steps, app.w_cfg, app.cb_sampler, app.cb_sched):
        assert not on(w), w
    assert not app.f_lora_head.winfo_manager() and not app.f_detail.winfo_manager() and "×1" in app.w_variants.cget("text")
    app.root.update()
    assert app.f_lora.winfo_reqheight() <= 2, app.f_lora.winfo_reqheight()      # no empty line under Creativity (user 15.12.)
    app._set_last_seed(5)
    assert not on(app.b_last_seed)
    app.v_detail.set(0.5)
    app.v_creativity.set(7)
    app._on_creativity()
    req = app._request()
    assert (req.mode, req.scale, req.creativity, req.variants, req.detail, req.loras, req.params.prompt) == ("upscale", 2.0, 7, 1, 1.0, [], ""), req
    assert req.doc_tag == "Kandinsky ImageSR x2 creativity7", req.doc_tag
    assert app._collect()["creativity"] == 7 and app.v_variants.get() == 3
    app._apply_settings({"creativity": 99})
    assert app.v_creativity.get() == 8
    app.reset_settings()
    assert app.v_creativity.get() == K.CREATIVITY_START and app.v_scale.get() == "x 2" and not on(app.t_prompt)
    app.v_variants.set(3)
    # Refine Image: the Creativity row alone, no factor, no prompt; a refine of another model has no such row
    pick(K.KEY, "refine")
    assert app.v_mode.get() == "refine" and app.v_workflow.get() == WF.name
    assert app.f_scale.winfo_manager() and app.f_creativity.winfo_manager()
    assert not any(w.winfo_manager() for w in (app.lbl_fac, app.f_fac, app.lbl_refine, app.f_refine, app.f_detail, app.f_lora_head))
    assert not on(app.t_prompt) and text() == "" and not on(app.w_seed) and not on(app.w_variants) and box() == [False, False]
    req = app._request()
    assert (req.mode, req.creativity, req.variants, req.params.prompt) == ("refine", K.CREATIVITY_START, 1, ""), req
    pick("flux3", "refine")
    assert not app.f_scale.winfo_manager() and on(app.t_prompt) and on(app.w_seed) and app.f_detail.winfo_manager()
    order = app.f_prompt.master.pack_slaves()          # the box is back in its place: row above, field, strip, tip
    at = order.index(app.f_ptop)
    assert box() == [True, True] and order[at:at + 4] == [app.f_ptop, app.f_prompt, app.grip, app.f_hint], order
    pick(K.KEY)
    assert app.lbl_fac.winfo_manager() and app.f_fac.winfo_manager() and app.f_creativity.winfo_manager() and not app.lbl_refine.winfo_manager()
    # another Upscale model: its text, factors and controls are back, no Creativity
    pick("fibo")
    assert str(app.t_prompt.cget("bg")) == gui.PANEL and box() == [True, True]
    assert on(app.t_prompt) and text() == models.BY_KEY["fibo"].modes["upscale"].prompt_hint, text()
    assert not app.f_creativity.winfo_manager() and on(app.rb_scale["x 1.5"]) and app.f_detail.winfo_manager()
    assert on(app.w_seed) and on(app.b_last_seed) and on(app.w_variants) and app.f_lora_head.winfo_manager()
    assert app._request().variants == 3 and "×3" in app.w_variants.cget("text") and "creativity" not in app._doc_tag()
    # your own text waited aside and comes back with a function that takes one
    pick("flux3", "edit")
    assert text() == "my own words", text()
    # a click on Upscale opens with Kandinsky, whatever was used there last; another model stays while you are in Upscale, and
    # leaving Upscale brings back the model from before, also in Refine Image, which Kandinsky can do too (user 15.12.)
    app._pick_mode("upscale")
    assert (app.v_model.get(), app.v_mode.get()) == (K.KEY, "upscale")
    app._pick_mode("refine")
    assert (app.v_model.get(), app.v_mode.get()) == ("flux3", "refine") and app.f_lora.winfo_reqheight() > 10
    app._pick_mode("upscale")
    pick("fibo")
    app._pick_mode("upscale")
    assert app.v_model.get() == "fibo"
    app._pick_mode("edit")
    assert app.v_model.get() == "fibo"
    app._pick_mode("upscale")
    assert app.v_model.get() == K.KEY
    app._pick_mode("edit")
    assert app.v_model.get() == "fibo"
    pick(K.KEY, "refine")                    # chosen by hand in Refine: it stays there
    app._pick_mode("upscale")
    app._pick_mode("refine")
    assert app.v_model.get() == K.KEY
    pick("flux3", "edit")
    # without the pack: the model does not open, the status line names the pack; on another computer it says so
    app._apply_refresh({"_detect": True, "_inv": inventory.Inventory(full_lists(), ALL_NODES - NODES)})
    pick(K.KEY)
    assert app.v_model.get() == "flux3" and "install kandinsky-imagesr in ComfyUI" in app.v_status.get(), app.v_status.get()
    app._pick_mode("upscale")                # not there: Upscale opens as before
    assert app.v_model.get() == "flux3" and app.v_mode.get() == "upscale"
    rows = [r for r in app._settings_rows() if r[0] == "node"]
    assert {r[1] for r in rows} == NODES and all(r[2:] == K.PACK for r in rows), rows
    app._apply_refresh({"_detect": True, "_inv": inventory.Inventory(full_lists(), ALL_NODES, elsewhere=True)})
    pick(K.KEY)
    assert app.v_model.get() == "flux3" and K.ONLY_LOCAL in app.v_status.get(), app.v_status.get()
    assert [r for r in app._settings_rows() if r[0] == "node"] == [("node", "", K.ONLY_LOCAL, "")]
    assert "Kandinsky" in models.SHORT[K.KEY] and gui.CREATIVITY_TIP
    app.root.destroy()
    print("ALL OK (Kandinsky window)")


if __name__ == "__main__":
    main()
