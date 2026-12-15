# tags: t2i, window
"""LB5 (user 13.12.): Load canvas as background in the Layout window, in a real Tk window (invisible). The row sits right
under the canvas; the button loads PhotoCraft's visible picture (bridge.canvas_image, stubbed) behind the boxes; Opacity
darkens it over the black canvas and is kept in the settings; Remove takes it away; without a document a clear notice;
during a run nothing loads. Skipped when Tk cannot open a window.

    python tests/test_layout_canvas_bg.py
"""
import os
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.environ["PCCOMFY_HOME"] = tempfile.mkdtemp(prefix="pccomfy-layout-bg-")
os.environ["PCCOMFY_NO_TIPS"] = "1"
sys.path.insert(0, str(ROOT))

try:
    import tkinter
    _r = tkinter.Tk()
    _r.destroy()
except Exception as e:                      # no display / no Tk
    print(f"SKIPPED (no Tk window: {e})")
    sys.exit(0)

from PIL import Image  # noqa: E402

from pccomfy import config as cfgmod  # noqa: E402
from pccomfy import gui, gui_layout as gl  # noqa: E402
from pccomfy.bridge import BridgeError  # noqa: E402


def pump(app, n=20):
    for _ in range(n):
        app.root.update()


def wait_loaded(app, cond, tries=200):
    for _ in range(tries):
        pump(app, 2)
        if cond():
            return True
    return False


def wait_sized(app, cond):
    """As wait_loaded, but long enough for the window's next question for the size (LAYOUT_RECHECK_MS)."""
    end = time.monotonic() + 8
    while time.monotonic() < end:
        pump(app, 2)
        if cond():
            return True
        time.sleep(0.02)
    return False


def pixel(app, x, y):
    """The colour of the background picture at canvas px (x, y), as Tk holds it."""
    photo = app._ly_bg_photo
    return tuple(int(v) for v in app.cv_ly.tk.call(str(photo), "get", x, y))


def main():
    gui.winlink.available = lambda: False
    cfg = cfgmod.load()
    cfg["comfyui"]["url"] = "http://127.0.0.1:1"
    cfg["photocraft"]["port"] = 1
    app = gui.App(cfg)
    try:
        app.root.attributes("-alpha", 0.0)
        app.inv = None
        app.bridge.canvas_size = lambda: (1600, 900)
        app.cb_workflow["values"] = [gui.BUILTIN, "moss-image-t2i.json"]
        app.v_model.set("moss")
        app._on_model()
        app._pick_mode("layout")
        pump(app)
        app.open_layout()
        app._layout_win.attributes("-alpha", 0.0)
        wait_loaded(app, lambda: app._ly_aspect != 1.0)
        W, H = app._ly_dims()

        # the row right over the canvas (G100, user 15.12.), in the canvas's own column, not in the bar on top
        assert app.f_ly_bg.master is app.f_ly_left and app.cv_ly.master is app.f_ly_left
        order = app.f_ly_left.pack_slaves()
        assert order.index(app.f_ly_bg) < order.index(app.cv_ly), order
        assert app.b_ly_bg.cget("text") == gl.LAYOUT_BG_LOAD == "Load canvas as background"
        assert not app.b_ly_bg_remove.winfo_manager(), "Remove only while a picture is loaded"
        assert str(app.w_ly_bg_op.cget("state")) == "disabled", "the slider greyed out without a picture"
        assert app.v_ly_bg_op.get() == gl.LAYOUT_BG_OPACITY and app.lbl_ly_bg_val.cget("text") == "50 %"
        assert not app.cv_ly.find_withtag("bg") and not app.lbl_ly_bg_msg.winfo_manager()

        # no document open in PhotoCraft: the clear notice under the row, nothing loaded
        def no_doc():
            raise BridgeError("Open a document in PhotoCraft first.")
        app.bridge.canvas_image = no_doc
        app._ly_bg_load()
        assert wait_loaded(app, lambda: app.lbl_ly_bg_msg.cget("text") == gl.LAYOUT_BG_NO_DOC), app.lbl_ly_bg_msg.cget("text")
        assert app.lbl_ly_bg_msg.winfo_manager() and str(app.lbl_ly_bg_msg.cget("style")) == "Error.TLabel"
        assert app.__dict__.get("_ly_bg_src") is None and not app.cv_ly.find_withtag("bg")

        # another failure keeps PhotoCraft's own words
        from pccomfy.photocraft import PhotoCraftError

        def no_pc():
            raise PhotoCraftError("Can't connect to PhotoCraft at 127.0.0.1:1")
        app.bridge.canvas_image = no_pc
        app._ly_bg_load()
        assert wait_loaded(app, lambda: "Can't connect" in app.lbl_ly_bg_msg.cget("text"))

        # a run is on: nothing loads, a notice says why
        hold = threading.Event()
        app.worker = threading.Thread(target=hold.wait, daemon=True)
        app.worker.start()
        calls = []
        app.bridge.canvas_image = lambda: calls.append(1)
        app._ly_bg_load()
        assert app.lbl_ly_bg_msg.cget("text") == gl.LAYOUT_BG_BUSY and not calls
        hold.set()
        app.worker.join(2)

        # a picture: pure white with a see-through corner, loaded behind the boxes at 50 %
        pic = Image.new("RGBA", (1600, 900), (255, 255, 255, 255))
        pic.paste((255, 255, 255, 0), (0, 0, 100, 100))
        app.bridge.canvas_image = lambda: pic
        app._ly_bg_load()
        assert wait_loaded(app, lambda: app.__dict__.get("_ly_bg_src") is not None)
        pump(app, 3)
        assert not app.lbl_ly_bg_msg.winfo_manager(), "the notice goes once the picture is there"
        assert app.b_ly_bg_remove.winfo_manager() and str(app.w_ly_bg_op.cget("state")) == "normal"
        bg = app.cv_ly.find_withtag("bg")
        assert len(bg) == 1 and app.cv_ly.find_all()[0] == bg[0], "the picture lies under everything"
        assert app._ly_bg_src.mode == "RGB" and app._ly_bg_src.size == (1600, 900)
        assert app._ly_bg_key == (W, H, 50)
        r, g, b = pixel(app, W // 2, H // 2)
        assert 120 <= r <= 135 and r == g == b, (r, g, b)            # white at 50 % over black
        assert pixel(app, 1, 1) == (0, 0, 0), "see-through parts are black like the canvas"

        # boxes still draw and pick as before: a drag on the picture draws a box
        cv = app.cv_ly
        cv.event_generate("<ButtonPress-1>", x=20, y=20)
        cv.event_generate("<B1-Motion>", x=80, y=80, state=0x100)
        cv.event_generate("<B1-Motion>", x=160, y=120, state=0x100)
        cv.event_generate("<ButtonRelease-1>", x=160, y=120, state=0x100)
        pump(app, 3)
        assert len(app._layout_get()["boxes"]) == 1 and len(cv.find_withtag("box")) == 1
        assert cv.find_all()[0] == cv.find_withtag("bg")[0]

        # Opacity: the slider darkens the picture and is kept in the settings
        app.v_ly_bg_op.set(100)
        app._ly_bg_op_changed("100")
        pump(app, 2)
        assert pixel(app, W // 2, H // 2) == (255, 255, 255) and app.lbl_ly_bg_val.cget("text") == "100 %"
        assert cfgmod.get_setting(gl.LAYOUT_BG_SETTING) == 100
        app.v_ly_bg_op.set(0)
        app._ly_bg_op_changed("0")
        pump(app, 2)
        assert not cv.find_withtag("bg"), "0 %: hidden"
        app.v_ly_bg_op.set(30)
        app._ly_bg_op_changed("30")
        assert cfgmod.get_setting(gl.LAYOUT_BG_SETTING) == 30

        # G93 (user 14.12.): the row never makes the canvas column wider than the canvas; on a wide canvas all on one
        # line with Opacity on the right, on a narrow one it flows onto more lines like text
        def lines_of(w):
            return app.f_ly_bg_lines.index(w.pack_info()["in"])

        pump(app, 2)
        assert lines_of(app.b_ly_bg) == lines_of(app.b_ly_bg_remove) == lines_of(app.f_ly_bg_op) == 0
        assert app.f_ly_bg_op.pack_info()["side"] == "right"
        saved = app._ly_aspect, app._ly_side
        for aspect, side in ((900 / 1600, gl.LAYOUT_SIDE), (900 / 1600, gl.LAYOUT_SIDE_MIN), (0.3, gl.LAYOUT_SIDE_MIN)):
            app._ly_aspect, app._ly_side = aspect, side
            app._ly_fit()
            # the window asks PhotoCraft for the shape every LAYOUT_RECHECK_MS and went back to 16:9 in the middle of this
            # check (red under load, 14.12. and 15.12.): the shape is set again on every try
            def flowed():
                app._ly_aspect, app._ly_side = aspect, side
                app._ly_fit()
                pump(app, 1)
                return app._ly_aspect == aspect and lines_of(app.f_ly_bg_op) > lines_of(app.b_ly_bg) and app.f_ly_bg_op.pack_info()["side"] == "left"
            settled = wait_loaded(app, flowed, tries=50)
            cw = int(app.cv_ly.cget("width")) + 2
            assert settled, (app._ly_aspect, aspect, side, lines_of(app.f_ly_bg_op), lines_of(app.b_ly_bg), app.f_ly_bg_op.pack_info()["side"])
            widest = max(app.b_ly_bg.winfo_reqwidth(), app.f_ly_bg_op.winfo_reqwidth())
            assert app.f_ly_left.winfo_reqwidth() <= max(cw, widest), (aspect, side, app.f_ly_left.winfo_reqwidth(), cw)
            if cw >= widest:
                assert app.f_ly_left.winfo_reqwidth() <= cw + 2, "no grey strip beside the canvas"
            assert int(app.lbl_ly_bg_msg.cget("wraplength")) <= max(cw, app._px(60))
        app._ly_aspect, app._ly_side = saved
        app._ly_fit()
        pump(app, 2)
        assert lines_of(app.f_ly_bg_op) == 0, "wide again: back on one line"

        # G91 (user 14.12.): the picture in PhotoCraft is cropped (another size): loaded again by itself, not squashed
        assert app._ly_bg_size == (1600, 900)
        cropped = Image.new("RGB", (900, 900), (0, 255, 0))
        app.bridge.canvas_image = lambda: cropped
        app.bridge.canvas_size = lambda: (900, 900)
        assert wait_sized(app, lambda: app._ly_bg_src.size == (900, 900)), app._ly_bg_src.size
        pump(app, 3)
        W, H = app._ly_dims()
        assert W == H and app._ly_bg_key == (W, H, 30) and not app.lbl_ly_bg_msg.winfo_manager()
        assert pixel(app, W // 2, H // 2)[1] > 0 and pixel(app, W // 2, H // 2)[0] == 0
        # during a run nothing loads; afterwards the next question for the size does it
        hold = threading.Event()
        app.worker = threading.Thread(target=hold.wait, daemon=True)
        app.worker.start()
        app.bridge.canvas_image = lambda: pic
        app._ly_bg_follow((1600, 900))
        assert app._ly_bg_src.size == (900, 900) and app._ly_bg_size == (900, 900)
        hold.set()
        app.worker.join(2)
        app.bridge.canvas_size = lambda: (1600, 900)
        assert wait_sized(app, lambda: app._ly_bg_src.size == (1600, 900))
        pump(app, 3)

        # closed and opened again: the picture and the opacity stay
        app._ly_close()
        pump(app, 2)
        app.open_layout()
        app._layout_win.attributes("-alpha", 0.0)
        pump(app, 5)
        assert app.v_ly_bg_op.get() == 30 and app.lbl_ly_bg_val.cget("text") == "30 %"
        assert app.b_ly_bg_remove.winfo_manager() and app.cv_ly.find_withtag("bg")

        # Remove: gone, the slider greyed out again
        app._ly_bg_remove()
        pump(app, 2)
        assert not app.cv_ly.find_withtag("bg") and not app.b_ly_bg_remove.winfo_manager()
        assert str(app.w_ly_bg_op.cget("state")) == "disabled"

        # a broken kept value falls back to the start value
        cfgmod.set_setting(gl.LAYOUT_BG_SETTING, "x")
        assert app._ly_bg_opacity() == gl.LAYOUT_BG_OPACITY
        cfgmod.set_setting(gl.LAYOUT_BG_SETTING, 250)
        assert app._ly_bg_opacity() == 100
        app._ly_close()
        pump(app, 2)
    finally:
        app.root.destroy()
    print("test_layout_canvas_bg: ok")


if __name__ == "__main__":
    main()
