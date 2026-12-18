"""The Grow field of the Cut out window (G142): the blue area wider or narrower by some pixels (pccomfy/maskgrow.py)."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from .gui_common import Tooltip
from .maskgrow import GROW_MAX, grow_cached

CUT_GROW_TIP = (
    "Makes the blue area wider (plus) or narrower (minus) by this many pixels of the picture. Refresh (or Enter) shows "
    "it; Use as selection and Create layer with mask take the changed area. Grey while nothing is selected."
)


class PickGrowMixin:  # pylint: disable=too-few-public-methods  # a mixin: its methods are the window's own
    """The methods of the Grow field, mixed into PickWinMixin (gui_pick.py)."""

    def _pick_grow_build(self, row):
        """The field with arrows and Refresh at the bottom right of the button row; grey while nothing is selected."""
        grow_f = ttk.Frame(row)
        grow_f.pack(side="right")
        self.v_pk_grow = tk.StringVar(value="0")
        self.l_pk_grow = ttk.Label(grow_f, text="Grow", style="SetText.TLabel")
        self.l_pk_grow.pack(side="left", padx=(0, 4))
        self.sp_pk_grow = ttk.Spinbox(
            grow_f, textvariable=self.v_pk_grow, from_=-GROW_MAX, to=GROW_MAX, increment=1, width=5, state="disabled"
        )
        self.sp_pk_grow.pack(side="left")
        self.b_pk_grow = ttk.Button(
            grow_f, text="Refresh", style="SetSmall.TButton", command=self._pick_grow_apply, state="disabled"
        )
        self.b_pk_grow.pack(side="left", padx=(4, 0))
        self.sp_pk_grow.bind("<Return>", lambda e: (self._pick_grow_apply(), "break")[1])
        self.sp_pk_grow.bind("<KP_Enter>", lambda e: (self._pick_grow_apply(), "break")[1])
        for w in (self.l_pk_grow, self.sp_pk_grow, self.b_pk_grow):
            Tooltip(w, CUT_GROW_TIP)

    def _pk_mask(self, key: str, view: bool = False):
        """The tab's mask with the applied grow: SAM 3's clicks, or the background remover's soft mask (`view`: at the
        size of the window's picture). None while there is none."""
        if key == "sam3":
            base = self._pk_state.combined() if self._pk_state is not None else None
        else:
            base = (self._pk_soft_view if view else self._pk_soft).get(key)
        if base is None or not self._pk_grow_px:
            return base
        px = self._pk_grow_px
        if self._pk_image is not None and self._pk_image.width:
            px = round(px * base.width / self._pk_image.width)  # px of the window's picture, at the mask's own size
        return grow_cached(self._pk_grow_cache["view" if view else "full"], base, px)

    def _pick_grow_state(self):
        """The grow field is grey while nothing is selected, or while the window works."""
        try:
            mask = self._pk_mask(self._pk_tab) if self._pk_tab else None
            ready = mask is not None and mask.getbbox() is not None and not (self._pk_busy or self._pk_using)
            st = "normal" if ready else "disabled"
            self.sp_pk_grow.configure(state=st)
            self.b_pk_grow.configure(state=st)
        except (tk.TclError, AttributeError):
            pass

    def _pick_grow_apply(self):
        """Refresh: the typed number becomes the grow of the blue area (a wrong text counts as 0)."""
        if self._pk_state is None or self._pk_busy or self._pk_using:
            return
        try:
            px = int(float(str(self.v_pk_grow.get()).replace(",", ".")))
        except ValueError:
            px = 0
        px = max(-GROW_MAX, min(GROW_MAX, px))
        self.v_pk_grow.set(str(px))
        self._pk_grow_px = px
        self._pick_draw()
