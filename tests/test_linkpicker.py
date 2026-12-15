# tags: settings
"""The search window of the chain symbol (user 7.11.): filter by every typed word, alphabetical, copies of the expected file first with
a line below them. The window itself needs a real Tk; this pins the ordering and that the settings code uses the window.

    python tests/test_linkpicker.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from pccomfy import linkpicker  # noqa: E402

FILES = ["moss_image_sft_int8_convrot.safetensors", "Zeta.safetensors", "alpha.safetensors", "Moss\\x.safetensors",
         "beta\\Alpha_two.safetensors", "my_moss_copy.safetensors"]


def real_tk_checks():
    """The window in real Tk (skipped when there is no display): the list is as wide as its longest name, the file in use is green, a click
    outside closes it, a click inside does not, and the plugin's own binding on "all" survives."""
    import time
    import tkinter as tk
    try:
        root = tk.Tk()
    except tk.TclError:
        print("  (no display: window checks skipped)")
        return
    linkpicker.CLOSE_ON_FOCUS_LOSS = False      # other test windows running at the same time take the focus
    try:
        root.withdraw()
        btn = tk.Button(root, text="x")
        hits = []
        root.bind_all("<ButtonPress>", lambda e: hits.append(1), add="+")
        long = "flux/" + "x" * 90 + "_model_int8_convrot.safetensors"
        p = linkpicker.LinkPicker(root, (50, 50), [long, "a.safetensors", "moss.safetensors"], ["moss.safetensors"],
                                  {"moss.safetensors": "in use"}, None, strong=["moss.safetensors"])
        t0 = time.time()
        while time.time() - t0 < 0.4:
            root.update()
        lines = p.lb.get(0, "end")
        # then an empty row with a solid line over it and the grey heading "Other models" (user 21.11.), neither can be chosen
        assert lines[0].startswith("● moss.safetensors") and "(in use)" in lines[0] and lines[1] == "" and lines[2] == linkpicker.OTHER, lines
        assert p.shown[1] is None and p.shown[2] is None and p._line_row == 1
        assert p.line.winfo_manager() == "place" and p.line.cget("bg") == linkpicker.LINE                # drawn, not dashes
        assert p.lb.itemcget(0, "foreground") != p.lb.itemcget(3, "foreground")                      # the file in use stands out
        assert p.lb.curselection() == ()                    # no blue bar on the first row when the window opens (user 21.11.)
        assert isinstance(p.sb, linkpicker.ThinScrollbar)   # the thin bar without arrows (user 21.11.)
        assert "Scrollbar" not in (ROOT / "pccomfy" / "linkpicker.py").read_text(encoding="utf-8").replace("ThinScrollbar", "")
        hov = type("E", (), {})()
        hov.y = p.lb.bbox(2)[1] + 1
        p._hover(hov)
        assert p.lb.curselection() == ()                    # the heading takes no blue bar
        hov.y = p.lb.bbox(0)[1] + 1
        p._hover(hov)
        assert p.lb.curselection() == (0,)                  # a file under the mouse does
        p.v.set("moss")
        p.refill()
        assert p.lb.curselection() == (0,) and p._line_row is None    # while typing the best hit is ready for Return
        p.v.set("")
        p.refill()
        assert p.legend == [(linkpicker.DONE_GREEN, linkpicker.LEGEND_IN_USE)], p.legend              # only the marks it shows
        # a blue dot for a file with the same size and header as an expected one, a grey legend under the list (user 21.11., 10A)
        q = linkpicker.LinkPicker(root, (50, 50), ["copy.safetensors", "moss.safetensors", "z.safetensors"],
                                  ["moss.safetensors", "copy.safetensors"], {}, None, strong=["moss.safetensors"],
                                  same=["copy.safetensors", "moss.safetensors"])
        root.update()
        ql = q.lb.get(0, "end")
        assert ql[0] == "● moss.safetensors" and ql[1] == "● copy.safetensors" and ql[4:] == ("● copy.safetensors", "● moss.safetensors", "z.safetensors"), ql     # top ones again below (12.12.)
        assert q.lb.itemcget(0, "foreground") == linkpicker.DONE_GREEN and q.lb.itemcget(1, "foreground") == linkpicker.ACCENT
        assert q.legend == [(linkpicker.DONE_GREEN, "in use"), (linkpicker.ACCENT, linkpicker.LEGEND_SAME)]
        q.close()
        r = linkpicker.LinkPicker(root, (50, 50), ["a.safetensors"], [], {}, None)
        root.update()
        assert r.legend == []                                                                         # no marks: no legend
        r.close()
        import tkinter.font as tkfont
        need = tkfont.Font(root=root, font=linkpicker.font(9)).measure(lines[-1])
        assert p.lb.winfo_reqwidth() >= need, (p.lb.winfo_reqwidth(), need)                           # no name is cut off
        assert p._outside_id
        e = type("E", (), {})()
        e.widget = p.lb
        p._outside(e)
        assert not p.closed                                                                           # a click inside stays
        e.widget = btn
        p._outside(e)
        assert p.closed                                                                               # a click outside closes
        # the history list under the clock has the look of the menus: 5 px margin above and below, none left and right, row padding, blue hover with white text
        from pccomfy import listpopup, popmenu
        from pccomfy.gui_common import ACCENT, DISABLED, ON_ACCENT
        lp = listpopup.ListPopup(root, btn, [("Erase history", None, "action"), ("one", None, "item"), ("note", None, "disabled")])
        root.update()
        row = lp.rows[1]
        assert int(row.cget("padx")) == popmenu.PAD_X and int(row.cget("pady")) == popmenu.PAD_Y
        assert lp.rows[2].cget("fg") == DISABLED and lp.rows[0].cget("fg") != DISABLED
        body = lp.top.winfo_children()[0]
        assert int(body.pack_info()["padx"]) == popmenu.MARGIN_X == 0 and int(body.pack_info()["pady"]) == popmenu.MARGIN
        row.event_generate("<Enter>")
        root.update()
        assert row.cget("bg") == ACCENT and row.cget("fg") == ON_ACCENT
        lp.close()
        script = str(root.tk.call("bind", "all", "<ButtonPress>"))
        assert "lambda" in script and "_outside" not in script, script         # our line is gone, the plugin's own one stays
    finally:
        root.destroy()


def main():
    top, rest = linkpicker.order(FILES, (), "")
    assert top == [] and rest == sorted(FILES, key=lambda n: n.replace("\\", "/").lower()), rest      # alphabetical, case ignored
    assert rest[0] == "alpha.safetensors" and rest[-1] == "Zeta.safetensors"
    # typing: every word, any case, sub-folder counts
    _, hit = linkpicker.order(FILES, (), "MOSS safe")
    assert hit == ["Moss\\x.safetensors", "moss_image_sft_int8_convrot.safetensors", "my_moss_copy.safetensors"], hit
    assert linkpicker.order(FILES, (), "moss nothing") == ([], [])
    assert linkpicker.order(FILES, (), "  ") == linkpicker.order(FILES, (), "")
    # copies of the expected file first, then a line, then the rest
    pinned = ["my_moss_copy.safetensors", "Zeta.safetensors"]
    got = linkpicker.rows(FILES, pinned, "")
    assert got[:2] == ["my_moss_copy.safetensors", "Zeta.safetensors"] and got[2] is None and got[3] == "alpha.safetensors", got
    # the top files stand in the alphabetical list too (user 12.12.: "so name them twice, actually")
    assert got.count(None) == 1 and len(got) == len(FILES) + 3 and got[3:] == sorted(FILES, key=lambda n: n.replace("\\", "/").lower()), got
    # the top group keeps the order it was given (best first), not alphabetical
    assert linkpicker.order(FILES, ["Zeta.safetensors", "alpha.safetensors", "Zeta.safetensors"], "") [0] == ["Zeta.safetensors", "alpha.safetensors"]
    assert linkpicker.order(FILES, ["Zeta.safetensors", "alpha.safetensors"], "zeta")[0] == ["Zeta.safetensors"]
    # no line when one group is empty; while typing each file once
    assert None not in linkpicker.rows(FILES, [], "")
    assert linkpicker.rows(FILES, FILES, "").count(None) == 1          # all on top: all again below
    assert None not in linkpicker.rows(FILES, pinned, "zeta")
    assert linkpicker.rows(FILES, pinned, "zeta") == ["Zeta.safetensors"]
    assert linkpicker.rows([], pinned, "") == []
    # the settings window opens this window and no tk.Menu any more
    src = (ROOT / "pccomfy" / "ui_settings.py").read_text(encoding="utf-8")
    body = src.split("def _choose_for", 1)[1].split("def _link_models", 1)[0]
    assert "linkpicker.LinkPicker" in body and "tk.Menu" not in body
    real_tk_checks()
    print("test_linkpicker: ok")


if __name__ == "__main__":
    main()
