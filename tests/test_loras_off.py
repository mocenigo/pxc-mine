# tags: window
"""Settings "Disable custom LoRAs in PxC" (user 12.12.: in the settings, it hides): the fold-out "Custom LoRAs" goes (line,
head and rows), no custom LoRA is sent, the rows stay saved; switched off again, the fold-out comes back with its rows in
the old order (line, head, rows) and the LoRA is sent again. The rows above it keep their anchor (f_lora stays packed).
Hidden Tk window.

    python tests/test_loras_off.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.environ["PCCOMFY_HOME"] = tempfile.mkdtemp(prefix="pccomfy-lorasoff-")
sys.path.insert(0, str(ROOT))

try:
    import tkinter
    tkinter.Tk().destroy()
except Exception as e:
    print(f"SKIPPED (no Tk window: {e})")
    sys.exit(0)

from pccomfy import config as cfgmod, gui, gui_common, gui_lora  # noqa: E402


def main():
    gui.winlink.available = lambda: False
    cfg = cfgmod.load()
    cfg["comfyui"]["url"] = "http://127.0.0.1:1"
    cfg["photocraft"]["port"] = 1
    app = gui.App(cfg)
    app.root.withdraw()
    for _ in range(20):
        app.root.update()
    app._set_loras([["Moss\\lora_dmd2.safetensors", 0.8]])
    app.v_lora_open.set(True)
    app._show_loras()
    assert app._loras() and app.f_lora_head.winfo_manager() == "pack" and app.f_xl.winfo_manager() == "pack"

    host = tkinter.Frame(app.root)
    app._loras_off_row(host)
    assert app.cb_loras_off.cget("text") == "Disable custom LoRAs in PxC" and not app.v_loras_off.get()
    src = (ROOT / "pccomfy" / "ui_other_settings.py").read_text(encoding="utf-8")
    assert src.index('"Custom LoRAs"') < src.index('"LoRA Manager"'), "its own section right above LoRA Manager"
    assert "Each model keeps its list" in gui_common.LORAS_OFF_TIP

    app.v_loras_off.set(True)
    app._loras_off_changed()
    assert cfgmod.get_setting(gui_lora.LORAS_OFF) is True
    assert not app.sep_loras.winfo_manager() and not app.f_lora_head.winfo_manager() and not app.f_xl.winfo_manager()
    assert app.f_lora.winfo_manager() == "pack", "f_lora stays packed: Image to image packs before it"
    assert app._loras() == [] and app._request().loras == [], "nothing sent"
    assert app._lora_saved() == [["Moss\\lora_dmd2.safetensors", app._lora_strength(app.lora_rows[-1])]], "the row is kept"
    app._show_loras()                       # a model switch or a new row calls it again: stays hidden
    assert not app.f_lora_head.winfo_manager()

    app.v_loras_off.set(False)
    app._loras_off_changed()
    assert cfgmod.get_setting(gui_lora.LORAS_OFF) is None
    assert [w for w in app.f_lora.pack_slaves()] == [app.sep_loras, app.f_lora_head, app.f_xl], app.f_lora.pack_slaves()
    assert app._request().loras == [("Moss\\lora_dmd2.safetensors", app._lora_strength(app.lora_rows[-1]))]
    app.root.destroy()
    print("ALL OK (Disable custom LoRAs in PxC)")


if __name__ == "__main__":
    main()
