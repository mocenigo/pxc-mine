# tags: photocraft, mask
"""G90: a step of the export fails, or another document becomes active in the middle of it. The user's document stays as
it was (no layer "mask", the selection and the active layer back, no channel left), only the throw-away copy is closed,
and the error is a BridgeError. PhotoCraft sends every command to the active document.

    python tests/test_export_cleanup.py
"""
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from pccomfy import testguard  # noqa: E402

testguard.isolate_home()
from pccomfy.bridge import BridgeError  # noqa: E402
from pccomfy.photocraft import MODAL_OPEN, PhotoCraftError  # noqa: E402
import test_reference_mode as T  # noqa: E402


def make(v024: bool):
    """The simulator with the user's document (with a selection) and a second open document."""
    pc, _, b = T.make(tempfile.mkdtemp(), with_sel=True)
    pc.v024 = v024
    pc.docs.append(T.Doc("other", [{"id": 900, "img": T.rect((0, 0, 0, 255), T.SEL), "visible": True}]))
    pc.docs[0].active = pc.docs[0].layers[0]["id"]
    return pc, b


def state(pc):
    d = pc.docs[0]
    return ([l["id"] for l in d.layers], d.active, np.asarray(d.sel).tobytes(), d.channels)


def inject(pc, hook):
    real = pc.execute

    def execute(cmd, params=None):
        hook(cmd, params or {})
        return real(cmd, params)
    pc.execute = execute


def fails(b, message="Press Generate again"):
    try:
        b._export(0, "t", need_mask=True)
    except BridgeError as e:
        assert message in str(e), e
        return
    raise AssertionError("the export should have failed")


def untouched(pc, before, what):
    assert [d.name for d in pc.docs][1:] == ["other"] and len(pc.docs) == 2, (what, [d.name for d in pc.docs])
    assert [l["id"] for l in pc.docs[1].layers] == [900], what
    assert pc.active == 0, (what, pc.active)
    assert state(pc) == before, what


def main():
    for v024 in (False, True):
        # any one step fails
        for bad in ("image.duplicate", "layer.new.layer", "edit.fill", "select.deselect", "layer.select", "layer.flattenImage"):
            pc, b = make(v024)
            before = state(pc)

            def hook(cmd, params, bad=bad):
                if cmd == bad:
                    raise PhotoCraftError(f"{cmd}: no such layer 126")
            inject(pc, hook)
            fails(b)
            untouched(pc, before, (v024, bad))

        # a tab is clicked before a step: the copy is activated again and the export works
        for at, to in (("edit.fill", 0), ("select.deselect", 1), ("layer.select", 1)):
            pc, b = make(v024)
            before = state(pc)
            real_session, clicked = pc.session, []
            seen = []
            inject(pc, lambda cmd, params: seen.append(cmd))

            def session(at=at, to=to):
                before_at = {"edit.fill": "layer.new.layer", "select.deselect": "edit.fill", "layer.select": "select.deselect"}[at]
                if not clicked and seen and seen[-1] == before_at:
                    clicked.append(1)
                    pc.active = to
                return real_session()
            pc.session = session
            src, mask = b._export(0, "t", need_mask=True)
            assert clicked and mask is not None and np.asarray(mask).max() == 255 and np.asarray(mask).min() == 0, (v024, at)
            untouched(pc, before, (v024, at, "switched"))

        # the tab changes between the check and the command (G90 as found): the step lands in the user's document, which
        # gets a layer "mask" and loses its selection; both are taken back
        pc, b = make(v024)
        before = state(pc)

        def hook(cmd, params, pc=pc):
            if cmd in ("layer.new.layer", "edit.fill", "select.deselect"):
                pc.active = 0
            if cmd == "layer.select" and params["layer"] not in [l["id"] for l in pc.doc.layers]:
                raise PhotoCraftError("layer.select: no such layer")
        inject(pc, hook)
        fails(b)
        untouched(pc, before, (v024, "landed in the user's document"))

    # PhotoCraft's own message for an open dialog stays as it is
    pc, b = make(False)

    def modal(cmd, params):
        if cmd == "layer.new.layer":
            raise PhotoCraftError(MODAL_OPEN)
    inject(pc, modal)
    fails(b, MODAL_OPEN)
    print("test_export_cleanup: ok")


if __name__ == "__main__":
    main()
