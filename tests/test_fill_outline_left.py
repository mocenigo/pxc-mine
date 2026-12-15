# tags: fill, fibo
"""Fill with the red outline: a result that still shows the outline never goes into the picture (user 15.12., MiniMax Add
d4a: "eines hat noch den roten rand. das darf nicht auftreten"). One more try with a new seed and the same sentence, then
the message bridge.FILL_OUTLINE_LEFT.

    python tests/test_fill_outline_left.py
"""
import sys
import tempfile
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_reference_mode as t  # noqa: E402

from pccomfy import bridge, imaging, workflows  # noqa: E402
from pccomfy.bridge import BridgeError, Request  # noqa: E402

ROOT = t.ROOT
WF = str(ROOT / "workflows" / "fibo2-edit.json")


def prompt_of(graph: dict) -> str:
    return next(n["inputs"]["prompt"] for n in graph.values() if n["class_type"] == "TextEncodeFibo2")


class Outlined(t.FakeComfy):
    """Gives back the picture as sent (with its red outline) until graph number `ok_on`, then a clean one."""
    def __init__(self, ok_on):
        super().__init__()
        self.ok_on = ok_on

    def output_images(self, hist, node_id=None):
        if len(self.graphs) >= self.ok_on:
            return [Image.new("RGB", (64, 64), (10, 200, 10))]
        return [next(v for k, v in self.uploads.items() if k.endswith("-image.png")).copy()]


def run(ok_on):
    tmp = tempfile.mkdtemp()
    pc, _, b = t.make(tmp, layers=2)
    b.comfy = Outlined(ok_on)
    req = Request(mode="inpaint", workflow=WF, enhance=False)
    req.params = workflows.GenParams(prompt="a red flower", seed=7)
    err = None
    try:
        b.run(req)
    except BridgeError as e:
        err = str(e)
    seeds = [next(n["inputs"]["seed"] for n in g.values() if n["class_type"] == "KSampler") for g in b.comfy.graphs]
    return b, seeds, err


def main():
    # the picture sent carries the outline, and the check sees it there
    sent = Image.new("RGB", (200, 200), (40, 90, 40))
    mk = Image.new("L", (200, 200), 0)
    mk.paste(255, (50, 50, 150, 150))
    assert imaging.outline_left(imaging.mark_outline(sent, mk, 4), mk, 4)
    assert not imaging.outline_left(sent, mk, 4)
    # a red thing at the edge of the selection in the photo itself is no outline
    red_photo = Image.new("RGB", (200, 200), (230, 20, 20))
    assert imaging.outline_left(red_photo, mk, 4) and not imaging.outline_left(red_photo, mk, 4, red_photo)

    # clean at once: one run
    b, seeds, err = run(1)
    assert err is None and len(b.comfy.graphs) == 1, (err, seeds)

    # outline on the first try: a second one with a new seed and the same sentence
    b, seeds, err = run(2)
    assert err is None and len(b.comfy.graphs) == 2 and len(set(seeds)) == 2, (err, seeds)
    assert prompt_of(b.comfy.graphs[0]) == prompt_of(b.comfy.graphs[1])

    # outline both times: no layer with it, the message instead
    b, seeds, err = run(9)
    assert len(b.comfy.graphs) == bridge.FILL_OUTLINE_TRIES and err == bridge.FILL_OUTLINE_LEFT, (err, seeds)
    print("ok")


if __name__ == "__main__":
    main()
