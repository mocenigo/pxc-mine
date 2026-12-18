"""Start ComfyUI from PxC through a start file the user chose (no Tk here; docs/plan/comfy-autostart.md, user 11.12.: "A: Startdatei wählen").

PxC never guesses how ComfyUI is started: the user names the file he starts it with (the portable ZIP's ``run_nvidia_gpu.bat``, an
Easy Install ``.bat``, his own ``.sh``). PxC runs exactly that file in its own folder. Settings (settings.json):
``comfyui_start_file`` (the path) and ``comfyui_autostart`` (true: start it when PxC opens and nothing answers; off by default).

Only a ComfyUI on this computer is started (never with an address of another PC), and a second start is refused while the first
one is still running. Closing ComfyUI is not done here: only the user closes what PxC started.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from . import comfyaddr
from . import config as cfgmod
from .hostos import IS_WINDOWS

KEY_FILE = "comfyui_start_file"
KEY_AUTO = "comfyui_autostart"
WIN_SUFFIXES = (".bat", ".cmd", ".exe", ".lnk")
LOG_NAME = "comfyui-start.log"  # Linux and macOS: what the start file printed (Windows: its own console window)

_proc = None  # the process PxC started last (a Popen), so a second click does not start a second ComfyUI


def start_file() -> str:
    v = cfgmod.get_setting(KEY_FILE, "")
    return v if isinstance(v, str) else ""


def autostart_on() -> bool:
    return cfgmod.get_setting(KEY_AUTO, False) is True


def check_file(path: str, windows: bool = IS_WINDOWS) -> tuple[bool, str]:
    """(ok, message): the file exists and can be started on this system."""
    p = str(path or "").strip().strip('"')
    if not p:
        return False, "No start file chosen"
    f = Path(p)
    if not f.is_file():
        return False, "File not found"
    if windows and f.suffix.lower() not in WIN_SUFFIXES:
        return False, "Choose the .bat file you start ComfyUI with"
    if not windows and f.suffix.lower() != ".sh" and not os.access(f, os.X_OK):
        return False, "Not a .sh file and not executable"
    return True, "Start file found"


def command_for(path: str, windows: bool = IS_WINDOWS) -> list[str]:
    """The command that runs the start file. Windows: ``cmd /c`` for a .bat (it runs in a console window of its own, so the
    log stays visible like when started by hand); Linux and macOS: ``bash`` for a .sh, else the file itself."""
    p = str(path).strip().strip('"')
    if windows:
        return ["cmd.exe", "/c", p] if Path(p).suffix.lower() in (".bat", ".cmd") else [p]
    return ["bash", p] if Path(p).suffix.lower() == ".sh" else [p]


def is_running() -> bool:
    return _proc is not None and _proc.poll() is None


def start(
    path: str | None = None,
    url: str | None = None,
    popen=subprocess.Popen,
    windows: bool = IS_WINDOWS,
    log_dir: Path | None = None,
) -> tuple[bool, str]:
    """Starts the start file (the setting when ``path`` is None). (True, what happened) or (False, why not).
    Nothing is started for an address of another computer, for a missing file or while the last start still runs."""
    global _proc
    path = start_file() if path is None else path
    if url is not None and not comfyaddr.is_local(url):
        return False, "ComfyUI is set to another computer: PxC starts only a ComfyUI on this one"
    ok, msg = check_file(path, windows)
    if not ok:
        return False, msg
    if is_running():
        return False, "ComfyUI was already started by PxC and is still starting or running"
    p = str(path).strip().strip('"')
    kw: dict = {"cwd": str(Path(p).parent)}
    log = None
    if windows:
        kw["creationflags"] = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
    else:
        kw["start_new_session"] = True  # stays alive when PxC closes, like a ComfyUI started in a terminal
        try:
            d = Path(log_dir or cfgmod.EXCHANGE_DIR)
            d.mkdir(parents=True, exist_ok=True)
            log = open(d / LOG_NAME, "ab")
            kw.update(stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
        except OSError:
            kw.update(stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
    try:
        _proc = popen(command_for(p, windows), **kw)
    except (OSError, ValueError) as e:
        return False, f"Could not start it: {getattr(e, 'strerror', None) or e}"
    finally:
        if log is not None:
            log.close()
    return True, "ComfyUI is starting. PxC connects as soon as it answers."


def should_autostart(url: str, up: bool) -> bool:
    """True when PxC opens with nothing answering on a local address and the user switched the automatic start on."""
    return (not up) and autostart_on() and bool(start_file()) and comfyaddr.is_local(url) and not is_running()
