"""Start PhotoCraft with the control channel and then the PxC window, like the starter .bat but without a console
window, from a desktop shortcut with PhotoCraft's icon (Windows; user 28.10., option B).

    python -m pccomfy shortcut --photocraft "C:\\path\\to\\photocraft.exe"

creates the shortcut "PxC" on the desktop; it runs `pxc.pyw --photocraft <path>` with pythonw.exe.
Without --photocraft the exe is searched in the usual places (find_photocraft), else asked once; setup-windows.bat does this
at its end (user 30.10.).

Linux (PLAN.md 18c, stage e): the same command writes a menu entry instead, ~/.local/share/applications/pxc.desktop,
which runs `python pxc.pyw` (the path is remembered, not in the entry: B2/B3 in docs/plan/linux.md); `pxc.sh`
starts it from a terminal. The binary is called `photocraft` there (PATH, /opt, ~/Applications, ...). The Windows code above and below is unchanged.

macOS (docs/plan/mac.md M1, 29.11., untested on a real Mac): PhotoCraft is an app bundle (`/Applications/PhotoCraft.app`);
the binary in `Contents/MacOS` is started with the same arguments. No shortcut command there: `setup-mac.sh` and
`PxC.command` (double-click in Finder) start it.
"""

from __future__ import annotations

import os
import re
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

from . import config as cfgmod
from .appname import APP_NAME
from .hostos import IS_MAC, IS_WINDOWS

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "pxc.pyw"


# ---------- helpers (from autostart.py, removed 16.11.: the start goes only through the shortcut, user's choice) ----------


def port_open(host: str, port: int, timeout: float = 0.5) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def bundled_python(root: Path = ROOT, windows: bool = IS_WINDOWS, windowed: bool = True) -> str:
    """The Python of the portable ZIP in <folder>/python (docs/plan/portable.md PT2), or "" when there is none (a normal
    install: setup-windows.bat or setup-linux.sh with .venv). Windows: pythonw.exe (no console window) or python.exe."""
    folder = Path(root) / "python"
    if windows:
        names = (["pythonw.exe"] if windowed else []) + ["python.exe"]
    else:
        names = ["bin/python3", "bin/python"]
    for name in names:
        if (folder / name).is_file():
            return str(folder / name)
    return ""


def pythonw() -> str:
    """The Python of the portable folder (bundled_python); else pythonw.exe next to the interpreter of data/python.txt
    (no console window), else next to this one."""
    own = bundled_python()
    if own:
        return own
    for py in (_python_txt(), sys.executable):
        if py:
            w = Path(py).with_name("pythonw.exe")
            if w.exists():
                return str(w)
    return sys.executable


def _python_txt() -> str:
    """UTF-8 since 8.11.; an older setup-windows.bat wrote it in the console code page (oem), read that too."""
    try:
        raw = (cfgmod.CONFIG_DIR / "python.txt").read_bytes()
    except OSError:
        return ""
    try:
        return raw.decode("utf-8-sig").strip()
    except UnicodeDecodeError:
        return raw.decode("oem" if sys.platform == "win32" else "latin-1", errors="replace").strip()


NAME = APP_NAME
LEGACY_SHORTCUT = "PhotoCraft AI.lnk"  # the shortcut of older versions, removed when the new one is made
LEGACY_DESKTOP = "photocraft-ai.desktop"  # the menu entry of older versions, same
DESKTOP_FILE = "pxc.desktop"
WAIT_S = 30.0  # as the .bat: 150 tries of 0.2 s


class LaunchError(Exception):
    pass


def exe_name() -> str:
    return "photocraft.exe" if IS_WINDOWS else "photocraft"


FLATPAK_ID = "ai.storyteller.photocraft"
FLATPAK_PREFIX = "flatpak:"  # "path" of a Flatpak install: `flatpak:ai.storyteller.photocraft` (Linux only)


def is_flatpak(exe: str) -> bool:
    return bool(exe) and exe.startswith(FLATPAK_PREFIX)


def photocraft_args(exe: str, cfg: dict) -> list[str]:
    """The command line the starter .bat uses: control port, token file, the exchange folder for reading and writing.
    A Flatpak install (`flatpak:<id>`) runs as `flatpak run --filesystem=... <id>`: the sandbox sees only Pictures and
    Documents, so the folders of the token file and the exchange are opened for this one run (PhotoCraft docs: it
    creates a missing token file itself, but only where it may write)."""
    pcc = cfg["photocraft"]
    xch = str(
        Path(pcc["exchange_dir"]).expanduser()
    )  # Linux: "~/.cache/..." (no shell here, PhotoCraft would take "~" literally)
    token = str(Path(pcc["token_file"]).expanduser())
    if is_flatpak(exe):
        head = [
            "flatpak",
            "run",
            f"--filesystem={Path(token).parent}",
            f"--filesystem={xch}",
            exe[len(FLATPAK_PREFIX) :],
        ]
    else:
        head = [exe]
    return head + [
        "--control",
        str(int(pcc["port"])),
        "--control-token-file",
        token,
        "--automation-read-root",
        xch,
        "--automation-write-root",
        xch,
    ]


def photocraft_cwd() -> Path:
    """The folder PhotoCraft starts in: the user's Pictures folder (home when it is missing). PhotoCraft saves a new,
    never saved picture into the folder it started in; it was the PxC folder before (user 26.11.: "Bilder-Ordner")."""
    from .hostos import pictures_dir

    p = pictures_dir()
    return p if p.is_dir() else Path.home()


WAIT_LONG_S = (
    90.0  # PhotoCraft still running after WAIT_S: a slow first start (virus scan of a new copy), wait this long in all
)
PORT_TRIES = 50  # free ports looked at after the configured one (free_control_port)


def can_bind(host: str, port: int) -> bool:
    """True when a program may listen on this port now. False when Windows reserves it (Hyper-V, WSL and Docker exclude port
    ranges: WinError 10013) or another program has it: PhotoCraft could not open its control channel there (user report 11.12.)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        if IS_WINDOWS:
            s.setsockopt(socket.SOL_SOCKET, getattr(socket, "SO_EXCLUSIVEADDRUSE", -5), 1)
        s.bind((host, port))
        return True
    except OSError:
        return False
    finally:
        s.close()


def free_control_port(host: str, port: int, bindable=can_bind, tries: int = PORT_TRIES) -> int | None:
    """The first port from `port` + 1 on that can be used (bindable), None when none of `tries` ports can."""
    for p in range(port + 1, min(port + 1 + tries, 65536)):
        if bindable(host, p):
            return p
    return None


def config_hint() -> str:
    return f"Settings file: {cfgmod.CONFIG_FILE}"


def ensure_control_port(cfg: dict, bindable=can_bind, remember=None) -> int:
    """Before PhotoCraft is started (its port is not open yet): the control port must be usable. A port from config.toml is
    the user's: a clear message when it cannot be used. Otherwise PxC takes the next free port, keeps it in settings.json
    (config.CONTROL_PORT_KEY, so the window and the next start use it too) and writes it into `cfg`. Raises LaunchError."""
    pcc = cfg["photocraft"]
    host, port = pcc["host"], int(pcc["port"])
    if bindable(host, port):
        return port
    if pcc.get("port_source") == "file":
        raise LaunchError(
            f"The control port {port} cannot be used: Windows reserves it or another program has it.\n"
            f"Choose another port in config.toml ([photocraft] port = ...).\n{config_hint()}"
        )
    new = free_control_port(host, port, bindable)
    if new is None:
        raise LaunchError(
            f"No free control port found from {port} on.\n"
            f"Choose one in config.toml ([photocraft] port = ...).\n{config_hint()}"
        )
    (remember or (lambda p: cfgmod.set_setting(cfgmod.CONTROL_PORT_KEY, p)))(new)
    pcc["port"], pcc["port_source"] = new, "remembered"
    return new


def start_photocraft(
    exe: str,
    cfg: dict,
    is_open=None,
    popen=subprocess.Popen,
    sleep=time.sleep,
    wait_s: float = WAIT_S,
    long_s: float = WAIT_LONG_S,
    bindable=None,
    remember=None,
):
    """Start PhotoCraft unless its control port is open already, then wait for the port. Raises LaunchError.
    The port is checked first (ensure_control_port; `bindable` and `remember` for the tests, the default checks only with the
    real port test). After `wait_s` a PhotoCraft that is still running gets up to `long_s` in all; one that closed itself
    (another copy open, it handed over and ended) is named as such."""
    pcc = cfg["photocraft"]
    host = pcc["host"]
    probe = is_open or (lambda: port_open(host, int(pcc["port"])))
    if probe():
        return False  # running with the control channel: only the window is missing
    if IS_MAC and exe:
        exe = app_binary(Path(exe)) or exe  # a .app bundle: the program inside it
    if not exe or not (is_flatpak(exe) or Path(exe).exists()):
        raise LaunchError(
            f"PhotoCraft not found:\n{exe or '(no path given)'}\n"
            f'Start PxC with --photocraft "<path>", or set the path in config.toml ([photocraft] exe = ...).\n'
            f"{config_hint()}"
        )
    if bindable is not None or is_open is None:
        ensure_control_port(cfg, bindable or can_bind, remember)
    port = int(pcc["port"])
    is_open = is_open or (lambda: port_open(host, port))
    Path(pcc["exchange_dir"]).expanduser().mkdir(parents=True, exist_ok=True)
    Path(pcc["token_file"]).expanduser().parent.mkdir(
        parents=True, exist_ok=True
    )  # Flatpak: the folder must exist to be opened
    kw = {} if IS_WINDOWS else {"start_new_session": True}  # Linux: PhotoCraft outlives the terminal
    proc = popen(photocraft_args(exe, cfg), cwd=str(photocraft_cwd()), close_fds=True, **kw)
    start = time.monotonic()
    end = start + wait_s
    while True:
        while time.monotonic() < end:
            if is_open():
                return True
            sleep(0.2)
        code = _exit_code(proc)
        if code is False and end < start + long_s:  # still running: a slow start, wait longer once
            end = start + long_s
            continue
        break
    if code is not False and code is not None:
        raise LaunchError(
            f"PhotoCraft closed right after the start (exit code {code}) and did not open the control port {port}.\n"
            "Is another PhotoCraft already running? Close every PhotoCraft (also in the Task Manager) and start "
            f"PxC again: PxC starts PhotoCraft itself.\nPhotoCraft: {exe}"
        )
    waited = int(long_s if code is False else wait_s)
    raise LaunchError(
        f"PhotoCraft did not open the control port {port} within {waited} s.\n"
        "If PhotoCraft is still loading, wait until it is open and start PxC again. If another PhotoCraft was "
        "already running, close every PhotoCraft and start PxC again.\n"
        f"PhotoCraft: {exe}\n{config_hint()}"
    )


def _exit_code(proc):
    """False while the started process runs, its exit code once it ended, None when unknown (no process object)."""
    poll = getattr(proc, "poll", None)
    if poll is None:
        return None
    try:
        code = poll()
    except OSError:
        return None
    return False if code is None else code


def launch(exe: str) -> int:
    cfg = cfgmod.load()
    linux = not IS_WINDOWS and not IS_MAC
    if linux:
        refresh_desktop_entry()  # B3: an entry of an older PxC still names the path; PhotoCraft's AppRun needs it gone
    moved = bool(linux and exe and not is_flatpak(exe) and not Path(exe).exists())
    if moved:  # A5 (user 11.12.): the AppImage was moved or updated under a new name since the menu entry was made
        exe = ""
    if (
        not exe
    ):  # Linux; and the portable "Start PxC.bat" on Windows (PhotoCraft next to the folder, docs/plan/portable.md)
        exe = configured_photocraft(cfg) or find_photocraft() or ""
        pcc = cfg["photocraft"]
        if not exe and linux and not port_open(pcc["host"], int(pcc["port"])):
            if NOT_EXECUTABLE and offer_executable(NOT_EXECUTABLE[0]):  # A1: set the execute bit on his word
                exe = str(NOT_EXECUTABLE[0])
            elif NOT_EXECUTABLE:
                _error(not_executable_hint())  # Linux: ask once and keep the answer (issue pxc #8)
                return 1
            else:
                exe = ask_photocraft() or ""
            remember_photocraft(exe)
        elif exe and linux and exe != os.environ.get("PHOTOCRAFT") and exe != cfgmod.get_setting(LINUX_PATH_KEY):
            remember_photocraft(exe)  # A5: found anew, quietly kept for the next start
    try:
        start_photocraft(exe, cfg)
    except LaunchError as e:
        _error(str(e))
        return 1
    from .gui import run_gui

    return run_gui(cfg)


def configured_photocraft(cfg: dict) -> str:
    """The path from config.toml ([photocraft] exe, user report 11.12.: "a config file where you could specify where
    PhotoCraft is"), "~" and quotes removed; "" when none is set. A missing file is not checked here: start_photocraft names it."""
    raw = str((cfg.get("photocraft") or {}).get("exe") or "").strip().strip(QUOTES)
    if not raw:
        return ""
    return raw if is_flatpak(raw) else str(Path(raw).expanduser())


def _error(text: str):
    """No console: the message in a small dialog."""
    try:
        import tkinter as tk
        from tkinter import messagebox

        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(NAME, text, parent=root)
        root.destroy()
    except Exception:  # noqa: BLE001  (no Tk: nothing more to show)
        pass


# ---------- the shortcut ----------


def shortcut_spec(exe: str, name: str = NAME) -> dict:
    """What the shortcut holds: pythonw.exe runs pxc.pyw with the PhotoCraft path; PhotoCraft's icon."""
    return {
        "name": name,
        "target": pythonw(),
        "args": f'"{SCRIPT}" --photocraft "{exe}"',
        "workdir": str(ROOT),
        "icon": f"{exe},0",
    }


def _ps_quote(s: str) -> str:
    return "'" + s.replace("'", "''") + "'"


def create_shortcut(exe: str, name: str = NAME, folder: str | None = None) -> Path:
    """The .lnk on the user's desktop (the real desktop folder, also when OneDrive moves it), via WScript.Shell.
    `folder`: somewhere else instead (the tests)."""
    spec = shortcut_spec(exe, name)
    where = _ps_quote(folder) if folder else "[Environment]::GetFolderPath('Desktop')"
    ps = (
        "[Console]::OutputEncoding = [Text.Encoding]::UTF8; "  # the path comes back as UTF-8 (umlauts in the user name)
        f"$d = {where}; "
        f"$p = Join-Path $d ({_ps_quote(spec['name'])} + '.lnk'); "
        f"$o = Join-Path $d {_ps_quote(LEGACY_SHORTCUT)}; if (Test-Path -LiteralPath $o) {{ Remove-Item -LiteralPath $o -Force }}; "
        "$s = (New-Object -ComObject WScript.Shell).CreateShortcut($p); "
        f"$s.TargetPath = {_ps_quote(spec['target'])}; $s.Arguments = {_ps_quote(spec['args'])}; "
        f"$s.WorkingDirectory = {_ps_quote(spec['workdir'])}; $s.IconLocation = {_ps_quote(spec['icon'])}; "
        "$s.Description = 'PhotoCraft with PxC'; $s.Save(); $p"
    )
    out = subprocess.run(
        ["powershell", "-NoProfile", "-Command", ps],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )
    if out.returncode != 0:
        raise LaunchError(out.stderr.strip() or "could not create the shortcut")
    lines = out.stdout.strip().splitlines()
    if not lines:  # PowerShell ended without error but named no file (issue pxc #7)
        raise LaunchError(out.stderr.strip() or "PowerShell did not name the shortcut it created")
    return Path(lines[-1])


def _version(folder: Path) -> tuple:
    """The numbers in a folder name ("photocraft-0.17.0-windows-x64-portable" -> (0, 17, 0, 64)), to take the newest."""
    return tuple(int(n) for n in re.findall(r"\d+", folder.name))


def find_photocraft(roots: list[Path] | None = None) -> str | None:
    """photocraft.exe in the usual places: next to this folder (portable copies), Program Files, the user's Programs
    folder, Downloads and Desktop. Several copies: the one with the highest version in its folder name."""
    if IS_MAC:
        return _find_photocraft_mac(roots)
    if not IS_WINDOWS:
        return _find_photocraft_linux(roots)
    if roots is None:
        home = Path.home()
        env = [os.environ.get(k) for k in ("ProgramFiles", "ProgramFiles(x86)")]
        local = Path(os.environ.get("LOCALAPPDATA", home)) / "Programs"
        # the MSI installs to %LOCALAPPDATA%\Programs\ArtCraft\PhotoCraft (per user; checked 5.11., 0.20.2) or the same under Program Files
        roots = (
            [ROOT.parent]
            + [Path(e) for e in env if e]
            + [Path(e) / "ArtCraft" for e in env if e]
            + [local, local / "ArtCraft", home / "Downloads", home / "Desktop"]
        )
    found = []
    for root in roots:
        try:
            for d in root.iterdir():
                if d.is_dir() and "photocraft" in d.name.lower() and (d / "photocraft.exe").is_file():
                    found.append(d)
        except OSError:
            continue
    return str(max(found, key=_version) / "photocraft.exe") if found else None


LINUX_PATH_KEY = "photocraft_path"  # the settings key of the path the user chose (Linux, issue pxc #8)
NOT_EXECUTABLE: list[Path] = []  # AppImages the last search found without the execute bit
QUOTES = "\"'"  # stripped from a path typed in the terminal


def linux_roots() -> list[Path]:
    """Where an AppImage or a PhotoCraft folder is looked for: next to this folder, /opt, the home folder itself,
    ~/Applications (AppImageLauncher), ~/AppImages (Gear Lever), ~/.local/opt, ~/.local/bin, ~/bin, Downloads, Desktop."""
    home = Path.home()
    return [
        ROOT.parent,
        Path("/opt"),
        home,
        home / "Applications",
        home / "AppImages",
        home / ".local" / "opt",
        home / ".local" / "bin",
        home / "bin",
        home / "Downloads",
        home / "Desktop",
        Path("/usr/local/bin"),
        Path("/usr/bin"),
    ]  # an AppImage put there by hand (user report 11.12.)


NESTED_MAX = 200  # subfolders of Downloads/Desktop looked into, at most


def nested_roots(parents: list[Path] | None = None) -> list[Path]:
    """B1 (laptop test 11.12.): an AppImage in a subfolder of Downloads or Desktop (`~/Downloads/x/`); the subfolders
    one level deep, hidden ones left out, at most NESTED_MAX per folder."""
    home = Path.home()
    found: list[Path] = []
    for parent in [home / "Downloads", home / "Desktop"] if parents is None else parents:
        try:
            subs = sorted(d for d in parent.iterdir() if d.is_dir() and not d.name.startswith("."))
        except OSError:
            continue
        found.extend(subs[:NESTED_MAX])
    return found


def desktop_dirs() -> list[Path]:
    """The folders of menu entries (XDG): the user's own first, then the system's."""
    user = Path(os.environ.get("XDG_DATA_HOME") or "~/.local/share").expanduser() / "applications"
    return [user, Path("/usr/local/share/applications"), Path("/usr/share/applications")]


def _exec_path(entry: Path) -> Path | None:
    """The program of a menu entry: the first word of Exec= in [Desktop Entry], only an absolute path (a bare name such
    as `photocraft` is found through PATH anyway); None when there is none or the file cannot be read."""
    import shlex

    try:
        text = entry.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    group = ""
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("["):
            group = line
        elif group == "[Desktop Entry]" and line.startswith("Exec="):
            try:
                words = shlex.split(line[5:])
            except ValueError:
                return None
            return Path(words[0]) if words and Path(words[0]).is_absolute() else None
    return None


def from_menu_entries(dirs: list[Path] | None = None) -> list[Path]:
    """PhotoCraft files named in menu entries (A2, user 11.12.: "appimage muss auf anhieb gehen!"). The PhotoCraft
    AppImage writes its own entry on its first start (`ai.storyteller.photocraft.desktop`, Exec="<path>" %F), and
    AppImageLauncher (`appimagekit_…-PhotoCraft.desktop`) and AM (`photocraft-AM.desktop`) do the same: one start of the
    AppImage, wherever it lies, is enough for PxC to find it. PxC's own entries are left out; only files that exist."""
    found: list[Path] = []
    for d in desktop_dirs() if dirs is None else dirs:
        try:
            entries = sorted(d.glob("*.desktop"))
        except OSError:
            continue
        for e in entries:
            if "photocraft" not in e.name.lower() or e.name in (DESKTOP_FILE, LEGACY_DESKTOP):
                continue
            p = _exec_path(e)
            if p and "photocraft" in p.name.lower() and p.is_file() and p not in found:
                found.append(p)
    return found


def chmod_hint(path) -> str:
    return f'Make it executable with:  chmod +x "{path}"'


def make_executable(path) -> str:
    """chmod +x on the user's own file (A1); "" when done, else what went wrong with the command to run instead."""
    try:
        os.chmod(path, os.stat(path).st_mode | 0o111)
        return ""
    except OSError as e:
        return f"Could not make {path} executable ({e.strerror or e}). {chmod_hint(path)} (with sudo in front for a system folder)"


def yes_in_terminal(question: str, read=input, tty=None) -> bool | None:
    """Yes/no in the terminal, Enter = yes; None when there is no terminal to ask in."""
    if not (sys.stdin.isatty() if tty is None else tty):
        return None
    try:
        answer = read(f"{question} [Y/n] ").strip().lower()
    except (EOFError, OSError):
        return None
    return answer in ("", "y", "yes", "j", "ja")


def ask_yes(question: str) -> bool:
    """The terminal when there is one (setup), else a small window (menu start); False when neither works."""
    answer = yes_in_terminal(question)
    if answer is not None:
        return answer
    try:
        import tkinter as tk
        from tkinter import messagebox

        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        answer = messagebox.askyesno(NAME, question, parent=root)
        root.destroy()
        return bool(answer)
    except Exception:  # noqa: BLE001  (no Tk, no terminal: do nothing)
        return False


def offer_executable(path, ask=ask_yes) -> bool:
    """A1: a downloaded AppImage has no execute bit: offer to set it; True when it can run now."""
    if not ask(
        f"PhotoCraft was found at {path}, but it is not executable yet (normal for a downloaded AppImage). "
        f"Make it executable now?"
    ):
        return False
    err = make_executable(path)
    if err:
        print(err)
        return False
    print(f"Made executable: {path}")
    return True


def _fuse_hint() -> str:
    return (
        "PhotoCraft's AppImage cannot start because FUSE is missing. Install it, then run the setup again:\n"
        "  Ubuntu 24.04 / Mint 22 and newer:  sudo apt install libfuse2t64\n"
        "  older Ubuntu, Mint, Debian:        sudo apt install libfuse2\n"
        "  Fedora:                            sudo dnf install fuse-libs\n"
        "  Arch, Manjaro:                     sudo pacman -S fuse2\n"
        "Or install PhotoCraft as .deb, .rpm or Flatpak instead of the AppImage."
    )


def _arch_hint(exe, machine: str) -> str:
    want = {"x86_64": "x86_64", "amd64": "x86_64", "aarch64": "aarch64", "arm64": "aarch64"}.get(
        machine.lower(), machine
    )
    return (
        f"{exe} is built for another processor. This computer is {machine}: download "
        f"photocraft-<version>-linux-{want}.AppImage instead."
    )


def check_appimage(exe: str, run=subprocess.run, machine=None) -> str:
    """A4: does the AppImage start at all? Runs its bundled command line tool once (`--cli --version`, no window; the
    AppImage has it since October 2026). "" when it runs, or for anything that is no AppImage, or when it does not answer
    in time (nothing is blocked on a guess); else a hint for the cause: FUSE missing, a drive that allows no programs
    (noexec), the wrong processor."""
    import errno
    import platform

    if not str(exe).lower().endswith(".appimage"):
        return ""
    machine = machine or platform.machine()
    try:
        r = run([str(exe), "--cli", "--version"], capture_output=True, text=True, timeout=60)
    except subprocess.TimeoutExpired:
        return ""
    except PermissionError:
        return (
            f'{exe} cannot run from this folder or drive (it allows no programs, "noexec"). Move the AppImage to '
            f"~/Applications and run the setup again."
        )
    except OSError as e:
        if e.errno == errno.ENOEXEC:
            return _arch_hint(exe, machine)
        return f"PhotoCraft could not start: {exe} ({e.strerror or e})."
    if r.returncode == 0:
        return ""
    out = f"{r.stdout or ''}\n{r.stderr or ''}"
    low = out.lower()
    if "fuse" in low:
        return _fuse_hint()
    if "exec format" in low:
        return _arch_hint(exe, machine)
    tail = " ".join(out.split())[-300:]
    return f"PhotoCraft's AppImage did not start (exit code {r.returncode}): {tail}"


def not_executable_hint() -> str:
    """The hint for an AppImage that was found but cannot run yet; empty when there is none."""
    if not NOT_EXECUTABLE:
        return ""
    return f"Found {NOT_EXECUTABLE[0]}, but it is not executable. {chmod_hint(NOT_EXECUTABLE[0])}"


def remember_photocraft(exe: str) -> None:
    """Linux: keep the path the user chose, so the next start finds it (issue pxc #8). Windows keeps the path in its
    shortcut as before."""
    if IS_WINDOWS or IS_MAC or not exe:
        return
    try:
        cfgmod.set_setting(LINUX_PATH_KEY, exe)
    except OSError:
        pass


def _find_photocraft_linux(roots: list[Path] | None = None) -> str | None:
    """The `photocraft` binary: $PHOTOCRAFT, then PATH (/usr/bin ...), then folders with "photocraft" in their name under the
    usual roots (next to this folder, /opt, ~/Applications, ~/.local/opt, ~/.local/bin, ~/bin, Downloads, Desktop), then a photocraft*.AppImage
    or a plain executable file `photocraft` there (~/.local/bin is not in PATH everywhere, e.g. Arch; found by the install matrix 8.11.).
    With `roots` only those are searched (the tests). Several copies: the highest version in the folder name (a plain file has none).
    The path the user chose once (LINUX_PATH_KEY, issue pxc #8: an AppImage elsewhere) comes right after $PHOTOCRAFT; an
    AppImage without the execute bit is not taken but kept in `NOT_EXECUTABLE` for the hint."""
    if roots is None:
        env = os.environ.get("PHOTOCRAFT")
        if env and (is_flatpak(env) or Path(env).is_file()):
            return env
        chosen = cfgmod.get_setting(LINUX_PATH_KEY)
        if isinstance(chosen, str) and chosen and (is_flatpak(chosen) or Path(chosen).is_file()):
            return chosen
        on_path = shutil.which("photocraft")
        if on_path:
            return on_path
        NOT_EXECUTABLE.clear()
        menu = from_menu_entries()
        runnable = [p for p in menu if os.access(p, os.X_OK)]
        if runnable:
            return str(max(runnable, key=_version))
        NOT_EXECUTABLE.extend(p for p in menu if p.name.lower().endswith(".appimage"))
        roots = linux_roots() + nested_roots()
    else:
        NOT_EXECUTABLE.clear()
    found = []
    for root in roots:
        try:
            for d in root.iterdir():
                name = d.name.lower()
                if "photocraft" not in name:
                    continue
                if d.is_dir() and (d / "photocraft").is_file() and os.access(d / "photocraft", os.X_OK):
                    found.append((_version(d), d / "photocraft"))
                elif d.is_file() and name.endswith(".appimage"):
                    if os.access(d, os.X_OK):
                        found.append((_version(d), d))
                    else:
                        if d not in NOT_EXECUTABLE:
                            NOT_EXECUTABLE.append(d)  # downloaded, never made executable (issue pxc #8)
                elif d.is_file() and name == "photocraft" and os.access(d, os.X_OK):
                    found.append(((), d))  # the binary itself, without a version in its name
        except OSError:
            continue
    if found:
        return str(max(found, key=lambda f: f[0])[1])
    return _find_flatpak() if roots is None else None


def app_binary(app: Path) -> str | None:
    """The program inside a macOS app bundle: CFBundleExecutable of Contents/Info.plist, else the one executable file in
    Contents/MacOS whose name has "photocraft" in it, else the only one there. None when `app` is no bundle."""
    if not (app.suffix.lower() == ".app" and app.is_dir()):
        return None
    macos = app / "Contents" / "MacOS"
    try:
        import plistlib

        with open(app / "Contents" / "Info.plist", "rb") as fh:
            name = plistlib.load(fh).get("CFBundleExecutable")
        if name and (macos / name).is_file():
            return str(macos / name)
    except Exception:  # noqa: BLE001  (no or a broken Info.plist: look into the folder)
        pass
    try:
        files = sorted(f for f in macos.iterdir() if f.is_file() and os.access(f, os.X_OK))
    except OSError:
        return None
    named = [f for f in files if "photocraft" in f.name.lower()]
    pick = named or (files if len(files) == 1 else [])
    return str(pick[0]) if pick else None


def _find_photocraft_mac(roots: list[Path] | None = None) -> str | None:
    """macOS: $PHOTOCRAFT (the binary or the .app), then a `*PhotoCraft*.app` in /Applications, ~/Applications, next to this
    folder, Downloads and Desktop; the binary inside it. Several copies: the highest version in the bundle name."""
    if roots is None:
        env = os.environ.get("PHOTOCRAFT")
        if env:
            got = app_binary(Path(env)) or (env if Path(env).is_file() else None)
            if got:
                return got
        home = Path.home()
        roots = [Path("/Applications"), home / "Applications", ROOT.parent, home / "Downloads", home / "Desktop"]
    found = []
    for root in roots:
        try:
            for d in root.iterdir():
                if "photocraft" in d.name.lower() and d.suffix.lower() == ".app":
                    exe = app_binary(d)
                    if exe:
                        found.append((_version(d), exe))
        except OSError:
            continue
    return max(found, key=lambda f: f[0])[1] if found else None


def _find_flatpak(run=subprocess.run, which=shutil.which) -> str | None:
    """`flatpak:<id>` when PhotoCraft is installed as a Flatpak (`flatpak info` succeeds), else None."""
    if IS_WINDOWS or not which("flatpak"):
        return None
    try:
        done = run(["flatpak", "info", FLATPAK_ID], capture_output=True, timeout=15)
    except (OSError, subprocess.SubprocessError):
        return None
    return FLATPAK_PREFIX + FLATPAK_ID if done.returncode == 0 else None


def _desktop_arg(s: str) -> str:
    """One argument of an Exec line: always in double quotes; the characters " ` $ and backslash get a
    backslash, then every backslash is doubled (string value escaping), % becomes %% (field codes)."""
    s = re.sub(r'(["`$\\])', r"\\\1", s).replace("\\", "\\\\").replace("%", "%%")
    return f'"{s}"'


def desktop_entry(exe: str, python: str | None = None, name: str = NAME) -> str:
    """The text of the menu entry: runs pxc.pyw; StartupWMClass is the window's WM_CLASS. The PhotoCraft path is NOT in
    Exec= (B2/B3, laptop test 11.12.): PhotoCraft's AppRun skips its own menu entry, and later deletes it, when any entry
    names the AppImage in Exec=; PxC takes the remembered path (LINUX_PATH_KEY) or searches. `exe` is kept for the callers."""
    exec_line = " ".join(_desktop_arg(a) for a in (python or bundled_python() or sys.executable, str(SCRIPT)))
    lines = [
        "[Desktop Entry]",
        "Type=Application",
        f"Name={name}",
        "Comment=PhotoCraft with PxC",
        f"Exec={exec_line}",
        f"Path={ROOT}",
        "Terminal=false",
        "Categories=Graphics;",
        "StartupWMClass=pccomfy",
    ]
    return "\n".join(lines) + "\n"


def _remove_legacy(path: Path):
    """Delete exactly this old file if it exists (nothing else)."""
    try:
        path.unlink()
    except FileNotFoundError:
        pass


def create_desktop_entry(exe: str, name: str = NAME, folder: str | None = None) -> Path:
    """photocraft-ai.desktop in the user's applications folder (XDG_DATA_HOME), or in `folder` (the tests)."""
    if folder:
        where = Path(folder)
    else:
        where = Path(os.environ.get("XDG_DATA_HOME", "~/.local/share")).expanduser() / "applications"
    where.mkdir(parents=True, exist_ok=True)
    _remove_legacy(where / LEGACY_DESKTOP)
    path = where / DESKTOP_FILE
    path.write_text(desktop_entry(exe, name=name), encoding="utf-8")
    path.chmod(0o755)
    return path


def dialog_start_dir() -> Path:
    """Where the Linux file dialog opens: Downloads (where an AppImage lands), else the home folder."""
    d = Path.home() / "Downloads"
    return d if d.is_dir() else Path.home()


def native_dialog_cmd(start: Path, which=shutil.which, desktop: str | None = None, env=None) -> list[str] | None:
    """A3 (user 11.12.): the desktop's own file dialog instead of Tk's, which has no side bar and answers a mistyped
    name with 'File "…" does not exist' (the user report). kdialog on KDE first, else zenity (GNOME, Cinnamon, Xfce …);
    None without a display or without either tool."""
    env = os.environ if env is None else env
    if not (env.get("DISPLAY") or env.get("WAYLAND_DISPLAY")):
        return None
    desktop = (env.get("XDG_CURRENT_DESKTOP", "") if desktop is None else desktop).lower()
    title = "Where is PhotoCraft? (the AppImage or the photocraft program)"
    tools = ["kdialog", "zenity"] if "kde" in desktop else ["zenity", "kdialog"]
    for tool in tools:
        if not which(tool):
            continue
        if tool == "zenity":
            return [
                "zenity",
                "--file-selection",
                f"--title={title}",
                f"--filename={start}/",
                "--file-filter=PhotoCraft | photocraft *.AppImage *.appimage",
                "--file-filter=All files | *",
            ]
        return [
            "kdialog",
            "--title",
            title,
            "--getopenfilename",
            str(start),
            "photocraft *.AppImage *.appimage|PhotoCraft\n*|All files",
        ]
    return None


def _ask_native(run=subprocess.run, cmd=None) -> tuple[bool, str | None]:
    """(asked, path): asked is False when no desktop dialog could be shown (then Tk asks); path None when cancelled."""
    cmd = native_dialog_cmd(dialog_start_dir()) if cmd is None else cmd
    if not cmd:
        return False, None
    try:
        r = run(cmd, capture_output=True, text=True)
    except (OSError, subprocess.SubprocessError):
        return False, None
    if r.returncode == 0:
        return True, (r.stdout or "").strip() or None
    return (r.returncode == 1), None  # 1 = cancelled; anything else: the tool failed, Tk asks


# The --photocraft argument of an older entry to its end: the path was always the last word (desktop_entry until 11.12.).
OLD_PATH_ARG = re.compile(r'[ \t]+"?--photocraft"?(?:[ \t].*)?$')


def refresh_desktop_entry(folder: str | None = None) -> bool:
    """B3: a menu entry of an older PxC names the PhotoCraft path in Exec= (`--photocraft "<path>"`), which makes
    PhotoCraft's AppRun delete its own entry; take exactly that argument out, the rest of the line stays. Only an entry
    that is there (never a new one); True when it was rewritten, False when there is none, nothing to do or no write."""
    where = (
        Path(folder)
        if folder
        else Path(os.environ.get("XDG_DATA_HOME") or "~/.local/share").expanduser() / "applications"
    )
    path = where / DESKTOP_FILE
    try:
        text = path.read_text(encoding="utf-8")
        lines = text.splitlines(keepends=True)
        new = "".join(OLD_PATH_ARG.sub("", l) if l.startswith("Exec=") else l for l in lines)
        if new == text:
            return False
        path.write_text(new, encoding="utf-8")
        return True
    except OSError:
        return False


def ask_photocraft() -> str | None:
    """No copy found: ask for photocraft.exe once (a file dialog); None when nothing is chosen or there is no Tk.
    Linux: the desktop's own dialog when there is one (A3), Tk's opens in Downloads."""
    linux = not IS_WINDOWS and not IS_MAC
    if linux:
        asked, path = _ask_native()
        if asked:
            return path
    try:
        import tkinter as tk
        from tkinter import filedialog

        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        extra = {"initialdir": str(dialog_start_dir())} if linux else {}
        path = filedialog.askopenfilename(title=f"Where is {exe_name()}?", filetypes=photocraft_filetypes(), **extra)
        root.destroy()
        return path or None
    except Exception:  # noqa: BLE001  (no Tk: ask in the terminal on Linux)
        return _ask_in_terminal()


def photocraft_filetypes() -> list[tuple[str, str]]:
    """The file dialog's filter: Windows photocraft.exe; Linux also a PhotoCraft AppImage, and any file (issue pxc #8:
    the filter allowed only a file named "photocraft")."""
    if IS_WINDOWS:
        return [("PhotoCraft", exe_name())]
    # No pattern of the form "*.ext": Tk's Linux dialog takes the first such one as a default extension and appends it to
    # a name without one, so the .deb's /usr/bin/photocraft became "/usr/bin/photocraft.AppImage" ... does not exist
    # (user report 11.12.). "[Aa]pp[Ii]mage" matches both spellings and is no "*.ext" for Tk.
    return [("PhotoCraft", "photocraft* *.[Aa]pp[Ii]mage"), ("All files", "*")]


def _ask_in_terminal(read=input, tty=None) -> str | None:
    """Linux without a window (SSH, no Tk): the path typed in the terminal; None when nothing or no terminal."""
    if IS_WINDOWS:
        return None
    if not (sys.stdin.isatty() if tty is None else tty):
        return None
    try:
        typed = read(f"Path to PhotoCraft (the {exe_name()} binary or the AppImage; Enter to skip): ")
    except (EOFError, OSError):
        return None
    typed = typed.strip().strip(QUOTES)
    return str(Path(typed).expanduser()) if typed else None


def main_shortcut(exe: str | None = None, name: str = NAME) -> int:
    if IS_MAC:
        print("Not needed on macOS: start PxC with PxC.command (double-click in Finder or ./PxC.command)")
        return 0
    if not IS_WINDOWS and not sys.platform.startswith("linux"):
        print("Only on Windows and Linux.")
        return 1
    if not exe:
        exe = configured_photocraft(cfgmod.load()) or find_photocraft()
        if not exe and not IS_WINDOWS and NOT_EXECUTABLE:
            if offer_executable(NOT_EXECUTABLE[0]):  # A1: a downloaded AppImage, made executable on his word
                exe = str(NOT_EXECUTABLE[0])
            else:
                print(not_executable_hint())
        if not exe:
            exe = ask_photocraft()
        if not exe:
            print(
                f"{exe_name()} not found. Create the shortcut later: python -m pccomfy shortcut --photocraft <{exe_name()}>"
            )
            return 1
        print(f"PhotoCraft: {exe}")
    if not (is_flatpak(exe) or Path(exe).exists()):
        print(f"PhotoCraft not found: {exe}")
        return 1
    if not IS_WINDOWS and not is_flatpak(exe) and not os.access(exe, os.X_OK) and not offer_executable(exe):
        print(f"PhotoCraft cannot run: {exe} is not executable. {chmod_hint(exe)}")
        return 1
    if not IS_WINDOWS:
        problem = check_appimage(exe)  # A4: does the AppImage start at all (FUSE, noexec, processor)?
        if problem:
            print(problem)
            print("No menu entry yet: fix this, then run ./setup-linux.sh again.")
            return 1
    remember_photocraft(exe)
    try:
        print(f"Created: {(create_shortcut if IS_WINDOWS else create_desktop_entry)(exe, name)}")
    except (LaunchError, OSError, subprocess.SubprocessError) as e:
        print(f"Error: {e}")
        return 1
    return 0
