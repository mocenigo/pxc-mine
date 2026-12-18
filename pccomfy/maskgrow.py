"""Grow or shrink a mask by some pixels (the Cut out window, G142): the blue area gets wider (plus) or narrower (minus).

The shape is an octagon, close to a circle: the mask is widened one pixel per step, alternating a 3x3 square and a
cross, only inside the box round the mask. A soft mask (grey edge) keeps its gradient: the grey value spreads like
the white one."""

from __future__ import annotations

import zlib

import numpy as np
from PIL import Image

GROW_MAX = 200  # px at most, either way


def _step(a: np.ndarray, square: bool) -> np.ndarray:
    """One pixel wider: the maximum of the neighbours (3x3 square, or the cross of four)."""
    p = np.pad(a, 1, mode="edge")
    h, w = a.shape
    out = np.maximum(a, p[0:h, 1 : w + 1])
    out = np.maximum(out, p[2 : h + 2, 1 : w + 1])
    out = np.maximum(out, p[1 : h + 1, 0:w])
    out = np.maximum(out, p[1 : h + 1, 2 : w + 2])
    if square:
        for y, x in ((0, 0), (0, 2), (2, 0), (2, 2)):
            out = np.maximum(out, p[y : y + h, x : x + w])
    return out


def _work_box(box: tuple, n: int, size: tuple) -> tuple:
    """The box round the mask, n + 1 px wider, inside the picture: only this part is worked on."""
    w, h = size
    return max(0, box[0] - n - 1), max(0, box[1] - n - 1), min(w, box[2] + n + 1), min(h, box[3] + n + 1)


def grow_mask(mask: Image.Image, px: int) -> Image.Image:
    """`mask` (mode L) `px` pixels wider (px > 0) or narrower (px < 0); an empty mask or 0 stays as it is. Shrinking
    does not eat into the picture's own edge: outside the picture counts as the edge pixel."""
    px = max(-GROW_MAX, min(GROW_MAX, int(px)))
    box = mask.getbbox()
    if px == 0 or box is None:
        return mask
    full = np.asarray(mask.convert("L"))
    x0, y0, x1, y1 = _work_box(box, abs(px), mask.size)
    a = full[y0:y1, x0:x1]
    if px < 0:
        a = 255 - a  # shrinking = growing the background
    for i in range(abs(px)):
        a = _step(a, i % 2 == 0)
    out = full.copy()
    out[y0:y1, x0:x1] = a if px > 0 else 255 - a
    return Image.fromarray(out, "L")


def grow_cached(cache: dict, mask: Image.Image, px: int) -> Image.Image:
    """grow_mask, kept in `cache` (a dict of the caller) for the last mask and number, so a redraw is quick."""
    if not px:
        return mask
    key = (mask.size, zlib.crc32(mask.tobytes()), px)
    if cache.get("key") != key:
        cache["key"], cache["mask"] = key, grow_mask(mask, px)
    return cache["mask"]
