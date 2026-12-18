"""Which process listens on a local TCP port: the PhotoCraft that holds the plugin's control channel (`--control <port>`).

A PhotoCraft opened by a double click on a PSD is a second program without that channel. The plugin window must sit on the
PhotoCraft it talks to, and say so when another one is open (user 16.11., bug: Ctrl+S saved the picture of the other
PhotoCraft). Standard library only: Windows asks iphlpapi (GetExtendedTcpTable), Linux reads /proc, macOS runs `lsof`
(docs/plan/mac.md M1, untested on a real Mac). None = cannot tell.
"""

from __future__ import annotations

import os
import socket
import subprocess
import sys

LISTEN_HEX = "0A"  # /proc/net/tcp: state TCP_LISTEN
TCP_TABLE_OWNER_PID_LISTENER = 3


def listen_inodes(text: str, port: int) -> set[str]:
    """Pure: the socket inodes of /proc/net/tcp (or tcp6) lines that listen on `port`."""
    out = set()
    for line in text.splitlines()[1:]:
        parts = line.split()
        if len(parts) < 10 or parts[3] != LISTEN_HEX:
            continue
        try:
            if int(parts[1].rsplit(":", 1)[1], 16) == int(port):
                out.add(parts[9])
        except (ValueError, IndexError):
            continue
    return out


def pick_listener(rows, port: int) -> int | None:
    """Pure: rows of (local port in host order, pid) of listening sockets; the pid that listens on `port`."""
    for p, pid in rows:
        if int(p) == int(port) and pid:
            return int(pid)
    return None


def _linux_pid(port: int, proc: str = "/proc") -> int | None:
    inodes: set[str] = set()
    for name in ("tcp", "tcp6"):
        try:
            with open(os.path.join(proc, "net", name), encoding="ascii", errors="replace") as f:
                inodes |= listen_inodes(f.read(), port)
        except OSError:
            continue
    inodes.discard("0")
    if not inodes:
        return None
    wanted = {f"socket:[{i}]" for i in inodes}
    try:
        pids = [d for d in os.listdir(proc) if d.isdigit()]
    except OSError:
        return None
    for pid in pids:
        fd_dir = os.path.join(proc, pid, "fd")
        try:
            fds = os.listdir(fd_dir)
        except OSError:
            continue  # another user's process, or gone
        for fd in fds:
            try:
                if os.readlink(os.path.join(fd_dir, fd)) in wanted:
                    return int(pid)
            except OSError:
                continue
    return None


# MIB_TCPROW_OWNER_PID (IPv4): state, local addr, local port, remote addr, remote port, pid = 6 DWORDs.
# MIB_TCP6ROW_OWNER_PID (IPv6): local addr (16 bytes), scope, local port, remote addr (16), scope, remote port, state, pid = 14.
_ROW_LAYOUT = {socket.AF_INET: (6, 2, 5), socket.AF_INET6: (14, 5, 13)}  # family: (DWORDs per row, port cell, pid cell)


def _windows_table(family: int = socket.AF_INET) -> list[tuple[int, int]] | None:
    """(local port, pid) of every listening socket of one address family, None when Windows could not give the table."""
    import ctypes
    from ctypes import wintypes

    fn = ctypes.windll.iphlpapi.GetExtendedTcpTable
    fn.argtypes = [
        ctypes.c_void_p,
        ctypes.POINTER(wintypes.DWORD),
        wintypes.BOOL,
        wintypes.ULONG,
        ctypes.c_int,
        wintypes.ULONG,
    ]
    fn.restype = wintypes.DWORD
    size = wintypes.DWORD(0)
    fn(None, ctypes.byref(size), False, family, TCP_TABLE_OWNER_PID_LISTENER, 0)
    for _ in range(3):  # the table can grow between the two calls
        buf = ctypes.create_string_buffer(size.value + 1024)
        size = wintypes.DWORD(len(buf))
        if fn(buf, ctypes.byref(size), False, family, TCP_TABLE_OWNER_PID_LISTENER, 0) == 0:
            break
    else:
        return None
    stride, port_cell, pid_cell = _ROW_LAYOUT[family]
    n = ctypes.cast(buf, ctypes.POINTER(wintypes.DWORD))[0]
    cells = ctypes.cast(ctypes.addressof(buf) + 4, ctypes.POINTER(wintypes.DWORD))
    rows = []
    for i in range(n):
        row = cells[i * stride : (i + 1) * stride]
        rows.append((socket.ntohs(row[port_cell] & 0xFFFF), row[pid_cell]))
    return rows


def _windows_rows() -> list[tuple[int, int]]:
    return _windows_table(socket.AF_INET) or []


def _linux_listen_inodes(port: int, proc: str = "/proc") -> set[str] | None:
    """The socket inodes that listen on `port` (IPv4 and IPv6), None when neither table could be read."""
    inodes, read = set(), False
    for name in ("tcp", "tcp6"):
        try:
            with open(os.path.join(proc, "net", name), encoding="ascii", errors="replace") as f:
                inodes |= listen_inodes(f.read(), port)
            read = True
        except OSError:
            continue
    if not read:
        return None
    inodes.discard("0")
    return inodes


def listen_key(port: int, windows_table=None, proc: str = "/proc") -> frozenset | None:
    """Who listens on the local TCP `port`, read from the system's own table, so no connection is made and no port is used
    (the ComfyUI dot, user 12.12.: a connection every second looked like a port scan). A set of "pid:<n>" (Windows, IPv4
    and IPv6) or "inode:<n>" (Linux); empty when nothing listens; None when it cannot tell (macOS: only `lsof`, too heavy
    every second; a table that could not be read). The same set again = the same program still listens."""
    try:
        if sys.platform == "win32" or windows_table is not None:
            table = windows_table or _windows_table
            v4, v6 = table(socket.AF_INET), table(socket.AF_INET6)
            if v4 is None and v6 is None:
                return None
            return frozenset(f"pid:{pid}" for p, pid in (v4 or []) + (v6 or []) if int(p) == int(port))
        if os.path.isdir(os.path.join(proc, "net")):
            inodes = _linux_listen_inodes(port, proc)
            return None if inodes is None else frozenset(f"inode:{i}" for i in inodes)
    except Exception:
        return None
    return None


def lsof_pids(text: str) -> list[int]:
    """Pure: the pids of `lsof -t` output (one per line)."""
    out = []
    for line in (text or "").split():
        if line.isdigit():
            out.append(int(line))
    return out


def _mac_pid(port: int, run=subprocess.run) -> int | None:
    """macOS: the pid that listens on `port` (`lsof -nP -iTCP:<port> -sTCP:LISTEN -t`), None when there is none."""
    try:
        done = run(
            ["lsof", "-nP", f"-iTCP:{int(port)}", "-sTCP:LISTEN", "-t"], capture_output=True, text=True, timeout=5
        )
    except (OSError, subprocess.SubprocessError):
        return None
    pids = lsof_pids(done.stdout)
    return pids[0] if pids else None


def listener_pid(port: int) -> int | None:
    """The pid of the process that listens on 127.0.0.1:`port` (any local address), None if none or it cannot tell."""
    try:
        if sys.platform == "win32":
            return pick_listener(_windows_rows(), port)
        if os.path.isdir("/proc/net"):
            return _linux_pid(port)
        if sys.platform == "darwin":
            return _mac_pid(port)
    except Exception:
        return None
    return None
