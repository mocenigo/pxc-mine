# tags: comfy, settings, start
"""ComfyUI from a start file (docs/plan/comfy-autostart.md, user 11.12. "A: Startdatei wählen"): the file is checked, started in its
own folder through a fake Popen (never a real ComfyUI), refused for another computer and while the last start still runs; the
automatic start at PxC's opening is off by default.

    python tests/test_comfystart.py
"""
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from pccomfy import comfystart as cs  # noqa: E402
from pccomfy import config as cfgmod  # noqa: E402


class FakeProc:
    def __init__(self, alive=True):
        self.alive = alive

    def poll(self):
        return None if self.alive else 0


calls = []


def fake_popen(cmd, **kw):
    calls.append((cmd, kw))
    return FakeProc()


tmp = Path(tempfile.mkdtemp())
bat = tmp / "run nvidia.bat"
bat.write_text("@echo off\n", encoding="utf-8")
sh = tmp / "start.sh"
sh.write_text("#!/bin/sh\n", encoding="utf-8")
txt = tmp / "notes.txt"
txt.write_text("x", encoding="utf-8")

# check_file
assert cs.check_file("", True)[0] is False
assert cs.check_file(str(tmp / "nope.bat"), True) == (False, "File not found")
assert cs.check_file(str(bat), True)[0] is True
assert cs.check_file(f'"{bat}"', True)[0] is True                  # quotes pasted from the Explorer are removed
assert cs.check_file(str(txt), True)[0] is False                   # Windows: a .bat/.cmd/.exe only
assert cs.check_file(str(sh), False)[0] is True
if sys.platform != "win32":                                         # Windows reports every file as executable
    assert cs.check_file(str(txt), False)[0] is False

# command_for
assert cs.command_for(str(bat), True) == ["cmd.exe", "/c", str(bat)]
assert cs.command_for(str(tmp / "ComfyUI.exe"), True) == [str(tmp / "ComfyUI.exe")]
assert cs.command_for(str(sh), False) == ["bash", str(sh)]

# start: Windows, own folder, own console window, the path with a space stays one argument
cs._proc = None
ok, msg = cs.start(str(bat), url="http://127.0.0.1:8188", popen=fake_popen, windows=True)
assert ok, msg
cmd, kw = calls[-1]
assert cmd == ["cmd.exe", "/c", str(bat)] and kw["cwd"] == str(tmp) and "creationflags" in kw, (cmd, kw)
# a second click while it runs: refused, nothing started
n = len(calls)
ok, msg = cs.start(str(bat), popen=fake_popen, windows=True)
assert not ok and "already" in msg and len(calls) == n
# the process ended: it may be started again
cs._proc = FakeProc(alive=False)
assert cs.start(str(bat), popen=fake_popen, windows=True)[0] and len(calls) == n + 1

# another computer: never started
cs._proc = None
ok, msg = cs.start(str(bat), url="http://192.168.0.10:8188", popen=fake_popen, windows=True)
assert not ok and "another computer" in msg and len(calls) == n + 1
# missing file: nothing started, reason given
ok, msg = cs.start(str(tmp / "gone.bat"), popen=fake_popen, windows=True)
assert (ok, msg) == (False, "File not found") and len(calls) == n + 1

# Linux: own session, the output goes to a log file in the exchange folder
logdir = tmp / "ex"
cs._proc = None
ok, msg = cs.start(str(sh), popen=fake_popen, windows=False, log_dir=logdir)
assert ok, msg
cmd, kw = calls[-1]
assert cmd == ["bash", str(sh)] and kw["start_new_session"] is True and kw["cwd"] == str(tmp)
assert (logdir / cs.LOG_NAME).exists()

# Popen fails: a sentence instead of a crash
def broken(cmd, **kw):
    raise OSError(2, "No such file")


cs._proc = None
ok, msg = cs.start(str(bat), popen=broken, windows=True)
assert not ok and msg.startswith("Could not start it") and cs._proc is None

# should_autostart: off by default; needs the tick, a file, a local address and nothing answering
store = {}
old_get, old_set = cfgmod.get_setting, cfgmod.set_setting
cfgmod.get_setting = lambda k, d=None: store.get(k, d)
cfgmod.set_setting = lambda k, v: store.pop(k, None) if v is None else store.__setitem__(k, v)
try:
    cs._proc = None
    url = "http://127.0.0.1:8188"
    assert cs.autostart_on() is False and cs.start_file() == ""
    assert cs.should_autostart(url, False) is False                 # off by default
    store[cs.KEY_AUTO] = True
    assert cs.should_autostart(url, False) is False                 # no file yet
    store[cs.KEY_FILE] = str(bat)
    assert cs.should_autostart(url, False) is True
    assert cs.should_autostart(url, True) is False                  # ComfyUI already answers
    assert cs.should_autostart("http://192.168.0.10:8188", False) is False
    cs._proc = FakeProc()
    assert cs.should_autostart(url, False) is False                 # already started by PxC
finally:
    cfgmod.get_setting, cfgmod.set_setting = old_get, old_set
    cs._proc = None

# the window start asks it after the first probe, and only there; no start in a test run (PCCOMFY_NO_WATCH returns first)
src = (ROOT / "pccomfy" / "gui_state.py").read_text(encoding="utf-8")
assert src.index("comfystart.should_autostart") > src.index("show_comfy(self, ok, None)")
assert src.index('os.environ.get("PCCOMFY_NO_WATCH")') < src.index("comfystart.should_autostart")
# G88 (user 14.12.): the note ("Start file found" …) stands right under the path row, over the tick; G72: packed only with text
import tkinter as tk  # noqa: E402
from pccomfy import ui_other_settings as uo  # noqa: E402


class _Row(uo.OtherSettingsMixin):
    def _px(self, v):
        return v


root = tk.Tk()
root.withdraw()
try:
    w = _Row()
    w._comfy_start_row(root)
    box = w.cb_comfy_auto.master
    assert w.lbl_comfy_start not in box.pack_slaves()               # no text: no empty line (G72)
    w._comfy_start_show("✓ Start file found")
    order = box.pack_slaves()
    assert order.index(w.lbl_comfy_start) == order.index(w.cb_comfy_auto) - 1, order
finally:
    root.destroy()
print("ALL OK (comfystart)")
