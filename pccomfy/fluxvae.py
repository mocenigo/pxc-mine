"""The FLUX.1 VAE you already have as the VAE of Kandinsky ImageSR.

Kandinsky's VAE is the FLUX.1 VAE in the naming of diffusers, at half the precision. `convert` writes it from ComfyUI's
usual `ae.safetensors` (or from a copy in the naming of diffusers) byte for byte like the file PxC would download, so
the checksum of models.json decides whether the source was the right one. The source is only read.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import struct
from pathlib import Path
from typing import Callable

import numpy as np

from . import downloads, sthead

TENSORS = 244
DATA = 167639366  # bytes of the weights in BF16
_BLOCK = {
    "norm1": "norm1",
    "norm2": "norm2",
    "conv1": "conv1",
    "conv2": "conv2",
    "nin_shortcut": "conv_shortcut",
}
_ATTENTION = {"norm": "group_norm", "q": "to_q", "k": "to_k", "v": "to_v", "proj_out": "to_out.0"}
_LEVELS = 4  # the decoder counts its levels from the other end


def diffusers_name(name: str) -> str:
    """The name of a tensor of `ae.safetensors` in the naming of diffusers; a name that is one already stays."""
    side, _, rest = name.partition(".")
    if m := re.fullmatch(r"(down|up)\.(\d)\.block\.(\d)\.(\w+)\.(\w+)", rest):
        way, level, block, part, kind = m.groups()
        level = int(level) if way == "down" else _LEVELS - 1 - int(level)
        return f"{side}.{way}_blocks.{level}.resnets.{block}.{_BLOCK.get(part, part)}.{kind}"
    if m := re.fullmatch(r"(down|up)\.(\d)\.(down|up)sample\.conv\.(\w+)", rest):
        way, level, sample, kind = m.groups()
        level = int(level) if way == "down" else _LEVELS - 1 - int(level)
        return f"{side}.{way}_blocks.{level}.{sample}samplers.0.conv.{kind}"
    if m := re.fullmatch(r"mid\.block_(\d)\.(\w+)\.(\w+)", rest):
        return f"{side}.mid_block.resnets.{int(m[1]) - 1}.{_BLOCK.get(m[2], m[2])}.{m[3]}"
    if m := re.fullmatch(r"mid\.attn_1\.(\w+)\.(\w+)", rest):
        return f"{side}.mid_block.attentions.0.{_ATTENTION.get(m[1], m[1])}.{m[2]}"
    if m := re.fullmatch(r"norm_out\.(\w+)", rest):
        return f"{side}.conv_norm_out.{m[1]}"
    return name


def looks_right(path: str | Path) -> bool:
    """Is this file built like the FLUX.1 VAE? Reads only its size and header (FLUX.2: 32 channels, SD 1.5: 4)."""
    try:
        extra = os.path.getsize(path) - DATA
    except OSError:
        return False
    if not (0 < extra < 1 << 20 or DATA < extra < DATA + (1 << 20)):
        return False
    head = sthead.read_header(path)
    if head is None or len(head) != TENSORS or not sthead.dtypes(head) <= {"F32", "BF16"}:
        return False
    return (head.get("decoder.conv_in.weight") or {}).get("shape") == [512, 16, 3, 3]


def _half(raw: bytes, dtype: str) -> bytes:
    """F32 to BF16, rounded to the nearest, ties to even (as PyTorch does)."""
    if dtype == "BF16":
        return raw
    bits = np.frombuffer(raw, dtype="<u4").astype(np.uint64)
    return ((bits + 0x7FFF + ((bits >> 16) & 1)) >> 16).astype("<u2").tobytes()


def _layout(head: dict) -> tuple[list[dict], bytes, int]:
    """(the tensors of the source in their new order, the new header, the bytes of all weights)."""
    plan, table, end = [], {"__metadata__": {"format": "pt"}}, 0
    for new, old in sorted((diffusers_name(n), n) for n in head):
        shape = head[old]["shape"]
        if ".attentions." in new and len(shape) == 4:  # a 1x1 convolution there, a linear layer here
            shape = shape[:2]
        size = 2 * int(np.prod(shape))
        table[new] = {"dtype": "BF16", "shape": shape, "data_offsets": [end, end + size]}
        plan.append(head[old])
        end += size
    text = json.dumps(table, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 8)
    return plan, struct.pack("<Q", len(text)) + text, end


def _write(source, part: Path, head: dict, progress, cancel) -> str:
    """Writes the converted file to `part` and returns its SHA-256."""
    plan, top, end = _layout(head)
    if end + downloads.SPACE_MARGIN > downloads.free_space(part.parent):
        raise downloads.DownloadError(f"Not enough free space: {end / 1e6:.0f} MB needed on this drive.")
    digest = hashlib.sha256(top)
    with open(source, "rb") as src, open(part, "wb") as out:
        start = 8 + int.from_bytes(src.read(8), "little")
        out.write(top)
        for t in plan:
            if cancel is not None and cancel():
                raise downloads.Cancelled("Cancelled.")
            src.seek(start + t["data_offsets"][0])
            block = _half(src.read(t["data_offsets"][1] - t["data_offsets"][0]), t["dtype"])
            out.write(block)
            digest.update(block)
            if progress is not None:
                progress(out.tell() - len(top), end, "downloading")
    return digest.hexdigest()


def convert(
    source: str | Path,
    dest: str | Path,
    sha256: str,
    progress: Callable[[int, int, str], None] | None = None,
    cancel: Callable[[], bool] | None = None,
) -> bool:
    """Writes `dest` from `source`. False when the result is not the expected file (another VAE of the same build): then
    nothing is left behind. Raises downloads.DownloadError when the disk is full or a file cannot be read or written."""
    dest = Path(dest)
    head = sthead.read_header(source)
    if head is None:
        return False
    part = dest.with_name(dest.name + ".convert")
    try:
        dest.parent.mkdir(parents=True, exist_ok=True)
        if _write(source, part, head, progress, cancel) != sha256.lower():
            return False
        os.replace(part, dest)
        return True
    except OSError as e:
        raise downloads.DownloadError(f"The VAE could not be written: {e}") from e
    finally:
        part.unlink(missing_ok=True)
