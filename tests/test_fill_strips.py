# tags: fill, ideogram, mask, models
"""Way ST (G85, user 14.12.: "passt das bauen wir so ein"): Ideogram 4.6, Fill with an empty field and a selection near
the picture edge. Wherever less than 10 % of the selection's shorter side lies between it and the edge, a sharp strip of
the picture is set outside, not selected; the result is cut back before it goes in, exactly where the picture was. A
selection with enough picture around it runs as before; the whole picture selected keeps its message."""
import dataclasses
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from PIL import Image  # noqa: E402

from pccomfy import bridge, imaging, models, workflows  # noqa: E402
from pccomfy.bridge import BridgeError, Request  # noqa: E402
import test_reference_mode as T  # noqa: E402

WF_EDIT = ROOT / "workflows" / "ideogram46-edit.json"
RED, BLUE = (220, 30, 30), (40, 90, 160)


class EchoComfy(T.FakeComfy):
    """The model gives back the picture it got: where every pixel of the result came from can be checked."""
    def output_images(self, hist, node_id=None):
        return [next(im for n, im in reversed(self.uploads.items()) if n.endswith("-image.png")).convert("RGB")]


def unit():
    pic = Image.new("RGB", (100, 80), BLUE)
    pic.paste(RED, (0, 0, 3, 80))                       # a red band along the left edge
    sel = Image.new("L", (100, 80), 0)
    sel.paste(255, (0, 10, 50, 70))                     # 50 x 60, touches the left edge: 5 px missing there
    big, m, keep = imaging.edge_strips(pic, sel, 0.10)
    assert keep == imaging.Box(5, 0, 100, 80) and big.size == (105, 80), (keep, big.size)
    assert big.getpixel((0, 40)) == RED and big.getpixel((4, 40)) == BLUE      # the picture's own edge band, sharp
    assert m.getpixel((2, 40)) == 0 and m.getpixel((5, 40)) == 255             # the strip is not selected
    assert big.crop(keep.pil()).tobytes() == pic.tobytes()
    # a corner: the top strip comes from the widened picture (corner included)
    sel2 = Image.new("L", (100, 80), 0)
    sel2.paste(255, (60, 0, 100, 40))                   # top right corner, 40 x 40: 4 px missing at the top and right
    big2, _m2, keep2 = imaging.edge_strips(pic, sel2, 0.10)
    assert keep2 == imaging.Box(0, 4, 100, 80) and big2.size == (104, 84), (keep2, big2.size)
    assert big2.getpixel((103, 0)) == big2.getpixel((103, 4))
    # enough picture on every side: nothing to add
    sel3 = Image.new("L", (100, 80), 0)
    sel3.paste(255, (30, 20, 70, 60))
    assert imaging.edge_strips(pic, sel3, 0.10) is None


def gate():
    on = [k for k, m in models.BY_KEY.items() if "inpaint" in m.modes and m.modes["inpaint"].fill_edge_strips]
    assert on == ["ideogram46"], on          # Qwen only after its own probe (user 14.12.)
    assert models.Mode("x.json").fill_edge_strips is False
    assert bridge.FILL_STRIP == 0.10


def request(**kw):
    fill = models.BY_KEY["ideogram46"].modes["inpaint"].settings
    return Request(**{**dict(mode="inpaint", workflow=str(WF_EDIT), layer_mask="soft", fill_flat=True, fill_empty="flat",
                             fill_strips=True, base_res=fill["base_res"], context=fill["context"],
                             feather_pct=fill["feather_pct"]), **kw})


def process():
    _pc, _, b = T.make(tempfile.mkdtemp(), with_sel=False)
    src = Image.new("RGB", (600, 400), BLUE)
    src.paste(RED, (0, 0, 6, 400))                      # the picture's left edge
    mask = Image.new("L", (600, 400), 0)
    mask.paste(255, (0, 100, 200, 300))                 # touches the left edge: 20 px strip there
    b.comfy = EchoComfy()
    out = b.process_image(bridge.blend_request(request()), workflows.GenParams(prompt="", seed=5), src, mask=mask)
    job = out.job
    assert job.strips is None and job.canvas == (600, 400) and job.src.size == (600, 400) and job.mask.size == (600, 400)
    assert job.bbox == imaging.Box(0, 100, 200, 200), job.bbox
    r = job.region
    assert r.x == 0 and r.x + r.w <= 600 and r.y >= 0 and r.y + r.h <= 400, r
    sent = b.comfy.uploads[next(n for n in b.comfy.uploads if n.endswith("-image.png"))]
    assert sent.size[0] > job.size[0], (sent.size, job.size)        # the model saw the strip
    assert sent.getpixel((1, sent.height // 2))[0] > 180, "the strip is the picture's own edge, sharp"
    res = out.results[0][1][0]
    assert res.size == job.size and out.crop_plain.size == job.size
    back = res.resize((r.w, r.h))
    assert back.getpixel((1, r.h // 2))[0] < 150, "the strip is cut off: the flat selection starts at the document's edge"
    far = back.getpixel((r.w - 2, r.h // 2))
    assert abs(far[2] - BLUE[2]) < 12, far               # outside the selection the picture stays where it was

    # enough picture around the selection: no strip, the run as before
    mask2 = Image.new("L", (600, 400), 0)
    mask2.paste(255, (200, 100, 400, 300))
    outs = []
    for on in (True, False):
        b.comfy = EchoComfy()
        outs.append(b.process_image(bridge.blend_request(request(fill_strips=on)), workflows.GenParams(prompt="", seed=5),
                                    src, mask=mask2))
    assert outs[0].job.region == outs[1].job.region and outs[0].job.size == outs[1].job.size

    # the strips only with the empty field: a text runs as before
    b.comfy = EchoComfy()
    o = b.process_image(request(), workflows.GenParams(prompt="a lamp", seed=5), src, mask=mask)
    b.comfy = EchoComfy()
    o2 = b.process_image(request(fill_strips=False), workflows.GenParams(prompt="a lamp", seed=5), src, mask=mask)
    assert (o.job.region, o.job.size) == (o2.job.region, o2.job.size), "no strip with a text"

    # the whole picture selected keeps its message
    b.comfy = EchoComfy()
    try:
        b.process_image(bridge.blend_request(request()), workflows.GenParams(prompt="", seed=5), src,
                        mask=Image.new("L", (600, 400), 255))
        raise AssertionError("the whole picture ran")
    except BridgeError as e:
        assert str(e) == bridge.BLEND_WHOLE


def placed():
    # through PhotoCraft: the layer lies inside the document, at the selection's edge
    pc, _, b = T.make(tempfile.mkdtemp())
    sel = Image.new("L", (T.W, T.H), 0)
    sel.paste(255, (0, 30, 60, 90))                     # 60 x 60 at the left edge
    pc.docs[0].sel = sel
    b.comfy = EchoComfy()
    req = bridge.blend_request(request())
    req.params = workflows.GenParams(prompt="", seed=5)
    res = b.run(req)
    assert res["layers"], res
    reg = res["region"]
    assert reg["x"] == 0 and reg["x"] + reg["w"] <= T.W and reg["y"] >= 0 and reg["y"] + reg["h"] <= T.H, reg


def main():
    unit()
    gate()
    # the echo sends the red outline back; the outline check (test_fill_outline_left.py) is not what this test is about
    # (nor is the outline drawn: at Context 50 % its line reached the pixel that shows whether the strip was cut off, 15.12.)
    left, imaging.outline_left = imaging.outline_left, lambda *a, **k: False
    mark, imaging.mark_outline = imaging.mark_outline, lambda im, *a, **k: im
    try:
        process()
        placed()
    finally:
        imaging.outline_left, imaging.mark_outline = left, mark
    print("test_fill_strips: ok")


if __name__ == "__main__":
    main()
