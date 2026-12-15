r"""Manual check (not part of run_all.py): G85, Ideogram 4.6 Fill Selection with an empty field on large selections
(docs/plan/kleinkram.md G85; user 14.12.: "manchen läufe erzeugen nur ein quadrat. ich vermute eher bei großen auswahlen").

Both ways of the window (no button chosen, and "Edit what's there" with an empty field) send the same run: the blend
"flat" (bridge.is_blend / blend_request). Every way below runs through the real bridge (live_teststrecke.run_one, the
window's factory request for Ideogram 4.6 Fill with no button chosen); a way patches the bridge only inside this process:

    a  as today: the selection in the mean colour of its ring, the red outline, BLEND_PROMPT
    b  as a, without the red outline; the sentence names the flat area instead of the red shape (B_PROMPT)
    d  as a, the selection strongly blurred out of its surroundings instead of one colour; the sentence says "blurred"

Sizes (user 14.12.: "werksgröße und 4 MP"): werk = the factory size (base 1536, about 2.4 MP), 4mp = "Send selection in
original size" up to 4 MP. Two seeds each.

    python tests\live_fill_blend_g85.py take --into <folder>       (no GPU: his PhotoCraft documents with a selection)
    python tests\live_fill_blend_g85.py run --into <folder> [--ways a b d k1 k1w k1w5 ar a100 sw st stb m1 m2 m3] [--models minimax] [--sizes werk 4mp] [--cases t0] [--dry]
    python tests\live_fill_blend_g85.py fokus <folder> [--port 8779]   (rating page, bewertung.json; V shows way a)

The GPU run: remind the user first (ComfyUI not in use).
"""
from __future__ import annotations

import argparse
import contextlib
import json
import os
import sys
import tempfile
import time
from dataclasses import replace
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

MK = "ideogram46"
MODEL = MK          # run --model sets it
WAYS = ("a", "b", "d")
# round 2 (user 14.12.: "bbox meine ich", "K1 möglicherweise ... mal mit und mal ohne weiche kante nach innen. nur mit
# werks-MP"; "10% testen, später 5%"): no red outline, the selection's box in Ideogram's own caption (as way K), the
# flat area as today (k1) or going softly into the original over SOFT_IN of the shorter selection side (k1w, k1w5)
K_WAYS = ("k1", "k1w")
# round 3 (user 14.12.: the failures of A lie at the picture edge, "1+2 zum testen vorbereiten"): way A with the
# Context an edge cuts off moved to the other side (ar), and way A with Context 100 % instead of 40 % (a100)
CTX_WAYS = {"ar": None, "a100": 1.0}
SOFT_IN = {"k1": 0.0, "k1w": 0.10, "k1w5": 0.05}
# round 4 (user 14.12., his own way in the window: "ich zeichne ein schwarzes rechteck, mache eine selektion um das
# schwarze rechteck, sodass außen noch etwa 10% vom bild in der selektion sichtbar sind", "dann replace the black
# prompten"): the selection painted black, the selection sent grown by SW_GROW of the shorter selection side, "Edit
# what's there" with his sentence and the window's Magic Prompt (way C, as the window runs it)
SW_WAYS = ("sw",)
SW_GROW = 0.10
SW_PROMPT = "replace the black"
# round 5 (user 14.12.: "man kopiert einfach einen streifen der eigentlich in der selektion liegt, dort dran, wo das
# bild nicht weitergeht", "nur ST. 10 % passen"): way A on a picture made wider / taller: at every picture edge the
# selection touches, the strip of ST_STRIP (of the shorter selection side) just inside that edge is copied once more
# outside it, unselected; the selection becomes a hole with picture on every side; the strips are cut off afterwards
ST_WAYS = ("st", "stb", "stf")
ST_STRIP = 0.10
# Weg B (user 14.12. abends: "weg B, ich markiere ein bild, dann die verlässlichsten 3 wege damit mit flux 2 und fibo
# testen"; "ST für andere modelle: ja das auch gleich testen. und auch für flux 2 und fibo"): --model picks the Fill model;
# Flux 2 and Fibo have no blend in the window yet, so this process gives them the flat blend (a, b, d, st, stb) or the
# denoise blend of Flux 3, way F, with their own Text to image graph (f, stf)
F_WAYS = ("f", "stf")
# Flux 2 again (user 14.12. late: "flux 2 nachtesten mit anderen möglichkeiten"; "Ja, alle starten"): way rm runs the
# empty Fill as "Remove Selection" does (no name): it takes away what is in the selection and fills with the surroundings
RM_WAYS = ("rm",)
MODEL_KEYS = {"ideogram46": "", "qwen": "q", "flux3": "f3", "flux2": "f2", "fibo": "fb", "minimax": "mm"}
# MiniMax H3 Image has no Fill in PxC (user 14.12.: "which of the ways ... we can directly copy for fill selection without
# prompt with minimax"): only in this probe a Fill on its edit graph, set up like the other edit Fills (soft layer mask,
# Context 40 %, Edge feather 10 %), the crop at 4 MP like its Edit (base_res 2048), no writer
MINIMAX_FILL = dict(base_res=2048, context=0.4, feather_pct=10.0, layer_mask="soft", mask_grow=8, mask_blur=8, enhance=False)
MODEL_NAMES = {"ideogram46": "Ideogram 4.6", "qwen": "Qwen Image 2.1", "flux3": "Flux 3", "flux2": "Flux 2", "fibo": "Fibo",
               "minimax": "MiniMax H3 Image"}
BLEND_T2I = {"flux2-klein-edit.json": "flux2-klein-t2i.json", "fibo2-edit.json": "fibo2-t2i.json"}
# MiniMax with a noise mask (15.12., docs/plan-minimax-h3-image.md "Inpaint-Weg mit Maske"): ComfyUI's tutorial encodes the
# picture and sets SetLatentNoiseMask, so only the selection is drawn anew. The start latent is always the untouched crop;
# what <Picture 1> shows in the selection: the original (m1), black (m2), the outpaint LoRA's grey (m3, with that LoRA)
MASK_WAYS = {"m1": None, "m2": (0, 0, 0), "m3": (128, 128, 128)}
M_END = ("shows the same material and texture as its surroundings, the background continues naturally through it and there "
         "are no new objects in it. Everything else is exactly as in <Picture 1>.")
M_PROMPTS = {"m1": "The finished photo of <Picture 1>: the {shape} area " + M_END,
             "m2": "The finished photo of <Picture 1> with nothing black left: the black area " + M_END,
             "m3": ""}                  # the LoRA's own sentence (bridge.MINIMAX_OUTPAINT_PROMPT) + M3_SCENE
M3_SCENE = "the same surroundings continue naturally, no new objects."
ALL_WAYS = WAYS + tuple(SOFT_IN) + tuple(CTX_WAYS) + SW_WAYS + ST_WAYS + ("f",) + RM_WAYS + tuple(MASK_WAYS)
K1_DESC = ("Fill the area in the box with the same material and texture as its surroundings, so that the background "
           "continues naturally; no new objects.")
SIZES = {"werk": 0.0, "4mp": 4.0}
SEEDS = 2
B_PROMPT = ("The {shape} area of one flat colour is empty. Fill it with the same material and texture as its "
            "surroundings, so that the background continues naturally; no new objects. Do not change anything outside "
            "that area.")
D_PROMPT = ("The area inside the red {shape} is blurred. Fill it with the same material and texture as its "
            "surroundings, so that the background continues naturally; no new objects. Do not change anything outside "
            "the red {shape}. Also remove the red {shape} itself.")
WAY_INFO = {
    "a": "wie heute: Fläche in Durchschnittsfarbe, roter Rahmen",
    "b": "wie a, ohne roten Rahmen (der Satz nennt die einfarbige Fläche)",
    "d": "stark weichgezeichnet statt Durchschnittsfarbe, roter Rahmen, Satz „blurred“",
    "k1": "Fläche wie heute, kein roter Rahmen, die Auswahl als Box in Ideograms Beschreibung (harte Kante)",
    "k1w": "wie K1, die Fläche geht nach innen weich ins Original über (10 % der kürzeren Auswahlseite)",
    "k1w5": "wie K1, weiche Kante nach innen 5 %",
    "ar": "wie A, was der Bildrand an Context wegschneidet, kommt auf die Gegenseite (bei t1 nach oben und unten)",
    "a100": "wie A, Context 100 % statt 40 %",
    "stb": "wie ST, der Streifen stark weichgezeichnet, an jeder Seite mit zu wenig Bild (weniger als 10 % bis zum Rand)",
    "f": "Weg F von Flux 3: neu gemalt aus dem Text-to-image-Graphen, Denoise 0,75, Context 0,5, weiche Kante außen",
    "stf": "wie F, mit den Streifen von ST am Bildrand",
    "st": "wie A, an jedem Bildrand, den die Auswahl berührt, ein Streifen (10 %) vom Bild am Rand außen angesetzt, danach abgeschnitten",
    "rm": "wie Remove Selection ohne Namen: nimmt weg, was in der Auswahl ist, und füllt mit der Umgebung",
    "m1": "Rauschmaske (offizieller Weg): nur die Auswahl wird neu gemalt, MiniMax sieht das Original",
    "m2": "Rauschmaske wie M1, die Auswahl ist im gezeigten Bild schwarz",
    "m3": "Rauschmaske wie M1, die Auswahl ist im gezeigten Bild grau, mit der Outpaint-LoRA und ihrem Satz",
    "sw": "dein Weg: Auswahl schwarz gemalt, Auswahl 10 % größer, Edit what's there „replace the black“, Magic Prompt an",
}


def soft_area(soft: float):
    """empty_area with the flat colour going softly into the original over `soft` of the shorter selection side,
    inward: at the selection's edge the original, deeper inside only the flat colour."""
    from PIL import ImageFilter
    from pccomfy import imaging
    flat_of = imaging.empty_area

    def area(img, mask):
        flat = flat_of(img, mask)
        b = imaging.mask_bbox(mask, 127)
        if b is None or not soft:
            return flat
        w = max(2, round(min(b.w, b.h) * soft))
        hard = imaging.hard(mask)
        ramp = imaging.erode(hard, w // 2).filter(ImageFilter.GaussianBlur(w / 4))
        ramp = Image.composite(ramp, Image.new("L", hard.size, 0), hard)      # never outside the selection
        return Image.composite(flat, imaging.to_rgb(img), ramp)
    return area


def covered_area(colour):
    """empty_area for the mask ways: the selection in `colour` (None: the original), not grown, so the cover always lies
    inside the noise mask and no rim of it can stay."""
    from pccomfy import imaging

    def area(img, mask):
        out = imaging.to_rgb(img).copy()
        if colour is not None:
            out.paste(colour, (0, 0), imaging.hard(mask))
        return out
    return area


@contextlib.contextmanager
def noise_mask(comfy, way: str):
    """Ways m1-m3: every graph starts from the untouched crop, encoded, with the selection (grown, soft outward) as its
    noise mask. The crop and its size come from the bridge's own plan of the run."""
    if way not in MASK_WAYS:
        yield
        return
    from pccomfy import bridge, imaging
    plan, queue, jobs = bridge.Bridge._plan, comfy.queue, []

    def keep_job(self, *a, **k):
        req, job = plan(self, *a, **k)
        jobs.append(job)
        return req, job

    def masked(graph, *k, **kw):
        job = jobs[-1]
        samplers = [n["inputs"] for n in graph.values() if n.get("class_type") == "KSampler"]
        vae = [n["inputs"]["vae"] for n in graph.values() if n.get("class_type") == "VAEDecode"]
        if len(samplers) != 1 or len(vae) != 1:
            raise RuntimeError(f"noise mask: {len(samplers)} samplers, {len(vae)} decoders")
        crop = imaging.to_rgb(job.src.crop(job.region.pil())).resize(job.size, Image.LANCZOS)
        mask = imaging.blend_noise_mask(job.mask.crop(job.region.pil()), job.size)
        start = comfy.upload_image(crop, f"g85-{way}-start.png")
        noise = comfy.upload_image(mask.convert("RGB"), f"g85-{way}-noise.png")
        graph.update({
            "nm_load": {"class_type": "LoadImage", "inputs": {"image": start}},
            "nm_enc": {"class_type": "VAEEncode", "inputs": {"pixels": ["nm_load", 0], "vae": vae[0]}},
            "nm_mload": {"class_type": "LoadImage", "inputs": {"image": noise}},
            "nm_mask": {"class_type": "ImageToMask", "inputs": {"image": ["nm_mload", 0], "channel": "red"}},
            "nm_lat": {"class_type": "SetLatentNoiseMask", "inputs": {"samples": ["nm_enc", 0], "mask": ["nm_mask", 0]}}})
        samplers[0]["latent_image"] = ["nm_lat", 0]
        return queue(graph, *k, **kw)

    bridge.Bridge._plan, comfy.queue = keep_job, masked
    try:
        yield
    finally:
        bridge.Bridge._plan, comfy.queue = plan, queue


def k_caption(mask_crop) -> str:
    """Ideogram's instruction caption with the selection's box ([ymin, xmin, ymax, xmax] on 0-1000 of the crop), the
    format of way K (bridge.fill_k_caption)."""
    from pccomfy import imaging
    b = imaging.mask_bbox(mask_crop, 127)
    W, H = mask_crop.size
    box = [round(1000 * b.y / H), round(1000 * b.x / W), round(1000 * (b.y + b.h) / H), round(1000 * (b.x + b.w) / W)]
    cap = {"instruction_caption": {
        "high_level_instruction": K1_DESC,
        "content_change_instructions": [{"type": "obj", "bbox": box, "desc": K1_DESC}],
        "content_that_stay_the_same": [], "style_change_instructions": [], "style_that_stay_the_same": []}}
    return json.dumps(cap, ensure_ascii=False, separators=(",", ":"))


def grow_shifted(context: float):
    """grow_box for the crop of the run (only the call with the Fill's Context): what a picture edge cuts off on one side
    is added on the opposite side, so the crop keeps the surroundings Context promises (way ar)."""
    from pccomfy import imaging
    plain = imaging.grow_box

    def grow(b, canvas, ctx, min_px: int = 32):
        if abs(ctx - context) > 1e-6:
            return plain(b, canvas, ctx, min_px)
        W, H = canvas
        pad = max(min_px, int(round(ctx * max(b.w, b.h))))
        lo_x, hi_x = b.x - pad, b.x + b.w + pad
        lo_y, hi_y = b.y - pad, b.y + b.h + pad
        cut_l, cut_r, cut_t, cut_b = max(0, -lo_x), max(0, hi_x - W), max(0, -lo_y), max(0, hi_y - H)
        lo_x, hi_x = lo_x - cut_r, hi_x + cut_l          # what one side cannot have goes to the other
        lo_y, hi_y = lo_y - cut_b, hi_y + cut_t
        x0, y0, x1, y1 = max(0, lo_x), max(0, lo_y), min(W, hi_x), min(H, hi_y)
        # still smaller than Context promises (both sides of an axis at the edge, t1): the rest goes to the other axis
        target = (b.w + 2 * pad) * (b.h + 2 * pad)
        if (x1 - x0) * (y1 - y0) < target:
            if x1 - x0 < b.w + 2 * pad:                   # width short: taller
                y0, y1 = _spread(y0, y1, min(H, -(-target // (x1 - x0))), H)
            else:                                         # height short: wider
                x0, x1 = _spread(x0, x1, min(W, -(-target // (y1 - y0))), W)
        return imaging.Box(x0, y0, x1 - x0, y1 - y0)
    return grow


def _spread(lo: int, hi: int, want: int, size: int) -> tuple[int, int]:
    """Grow [lo, hi) to `want` long, half on each side, what an edge cuts off on the other side, inside [0, size)."""
    add = max(0, want - (hi - lo))
    lo, hi = lo - add // 2, hi + add - add // 2
    if lo < 0:
        lo, hi = 0, min(size, hi - lo)
    if hi > size:
        lo, hi = max(0, lo - (hi - size)), size
    return lo, hi


@contextlib.contextmanager
def patched(way: str, context: float = 0.4):
    """The bridge changes of a way, only inside this process."""
    import live_ideogram_fill_ref as I
    from pccomfy import bridge, imaging
    saved = (imaging.empty_area, imaging.mark_outline, bridge.BLEND_PROMPT, bridge.blend_prompt, imaging.grow_box)
    try:
        if way == "ar":
            imaging.grow_box = grow_shifted(context)
        elif way in SOFT_IN:
            imaging.empty_area = soft_area(SOFT_IN[way])
            imaging.mark_outline = lambda crop, *a, **k: crop
            bridge.blend_prompt = lambda mask, k=0: k_caption(mask)
        elif way == "b":
            imaging.mark_outline = lambda crop, *a, **k: crop
            bridge.BLEND_PROMPT = B_PROMPT
        elif way == "d":
            imaging.empty_area = I.blurred_area
            bridge.BLEND_PROMPT = D_PROMPT
        elif way in MASK_WAYS:
            imaging.empty_area = covered_area(MASK_WAYS[way])
            imaging.mark_outline = lambda crop, *a, **k: crop
            bridge.BLEND_PROMPT = M_PROMPTS[way] or f"{bridge.MINIMAX_OUTPAINT_PROMPT} Scene: {M3_SCENE}"
        yield
    finally:
        imaging.empty_area, imaging.mark_outline, bridge.BLEND_PROMPT, bridge.blend_prompt, imaging.grow_box = saved


def cases(out: Path) -> list[str]:
    return sorted(p.stem for p in (out / "eingabe").glob("t*.png") if p.stem[1:].isdigit())


def black_case(pic, sel):
    """Way sw: the selection painted black and the selection grown by SW_GROW of its shorter side (inside the picture)."""
    from pccomfy import imaging
    hard = imaging.hard(sel)
    b = imaging.mask_bbox(hard, 127)
    out = pic.copy()
    out.paste((0, 0, 0), (0, 0), hard)
    return out, imaging.dilate(hard, max(1, round(min(b.w, b.h) * SW_GROW)))


@contextlib.contextmanager
def model_blend(key: str, way: str):
    """The blend of `key` for `way`, only inside this process (Flux 2 and Fibo: flat, or way F for f / stf)."""
    from pccomfy import bridge, models
    m = models.BY_KEY[key]
    if way in MASK_WAYS and key != "minimax":
        raise RuntimeError(f"way {way} is for MiniMax only, not for {key}")
    added = "inpaint" not in m.modes and key == "minimax"
    if added:
        wf = "minimax-h3-image-outpaint.json" if way == "m3" else "minimax-h3-image-edit.json"      # m3: with the LoRA
        m.modes["inpaint"] = models.Mode(wf, dict(MINIMAX_FILL), fill_empty="flat", fill_ways=True)
    old = m.modes["inpaint"]
    saved = dict(bridge.BLEND_WORKFLOWS)
    try:
        if way in F_WAYS:
            if old.fill_empty not in ("denoise",) and key not in ("flux2", "fibo"):
                raise RuntimeError(f"way {way} needs a Text to image graph for the blend: not for {key}")
            m.modes["inpaint"] = replace(old, fill_empty="denoise")
            bridge.BLEND_WORKFLOWS.update(BLEND_T2I)
        elif (old.fill_empty != "flat" or old.blend_blur) and key in ("flux2", "fibo"):
            m.modes["inpaint"] = replace(old, fill_empty="flat", blend_blur=False)      # way d blurs through patched()
        yield
    finally:
        m.modes["inpaint"] = old
        if added:
            del m.modes["inpaint"]
        bridge.BLEND_WORKFLOWS.clear()
        bridge.BLEND_WORKFLOWS.update(saved)


def way_id(model: str, way: str) -> str:
    """The way's name in the picture ids: as before for Ideogram 4.6, else with the model's short name (q-st, f2-f)."""
    return f"{MODEL_KEYS[model]}-{way}" if MODEL_KEYS[model] else way


def strip_case(pic, sel, blur: bool = False):
    """Way st / stb: the picture and selection with strips added wherever less than ST_STRIP (of the shorter selection
    side) of picture lies between the selection and the picture edge (user 14.12.: "eigentlich immer wenn zuwenig da
    ist"); a strip is the band of the picture just inside that edge, copied once more outside it (stb: strongly
    blurred, so it shows the colours but nothing to continue). Returns them and the box of the real picture in them."""
    from PIL import ImageFilter
    from pccomfy import imaging
    hard = imaging.hard(sel)
    b = imaging.mask_bbox(hard, 127)
    W, H = pic.size
    n = max(1, round(min(b.w, b.h) * ST_STRIP))
    l, t = max(0, n - b.x), max(0, n - b.y)
    r, bo = max(0, n - (W - b.x - b.w)), max(0, n - (H - b.y - b.h))

    def strip(part):
        return part.filter(ImageFilter.GaussianBlur(max(8, n // 3))) if blur else part
    big = Image.new("RGB", (W + l + r, H + t + bo))
    big.paste(pic, (l, t))
    if l:
        big.paste(strip(pic.crop((0, 0, l, H))), (0, t))
    if r:
        big.paste(strip(pic.crop((W - r, 0, W, H))), (l + W, t))
    if t:
        big.paste(strip(big.crop((0, t, big.width, 2 * t))), (0, 0))
    if bo:
        big.paste(strip(big.crop((0, t + H - bo, big.width, t + H))), (0, t + H))
    m = Image.new("L", big.size, 0)
    m.paste(hard, (l, t))
    return big, m, (l, t, l + W, t + H)


def edit_request(TS, app, seed: int, mp: float, prompt: str):
    """The window's Fill request for Ideogram 4.6 with "Edit what's there" chosen and a text."""
    from pccomfy.gui_modes import FILL_WAY_EDIT
    TS.window_request(app, MODEL, "inpaint", prompt)         # model and mode first: the switch resets the Fill way
    app.v_fill_way.set(FILL_WAY_EDIT)
    req = TS.window_request(app, MODEL, "inpaint", prompt)
    if not req.fill_plain:
        raise RuntimeError("the window did not take 'Edit what's there' (fill_plain off)")
    req.variants = 1
    req.params = replace(req.params, seed=seed)
    if mp:
        req.native, req.native_mp = True, mp
    return req


def remove_request(TS, app, seed: int, mp: float):
    """Way rm: the window's Remove Selection request with no name (as if Fill with an empty field ran as Remove)."""
    req = TS.window_request(app, MODEL, "remove", "")
    req.variants = 1
    req.params = replace(req.params, seed=seed)
    if mp:
        req.native, req.native_mp = True, mp
    return req


def request(TS, app, seed: int, mp: float):
    """The window's Fill request for Ideogram 4.6 with no button chosen (the field hidden, so empty)."""
    req = TS.window_request(app, MODEL, "inpaint", "")
    if not req.fill_empty or (req.params.prompt or "").strip():
        raise RuntimeError("the window did not send the empty Fill (fill_empty off or a text)")
    req.variants = 1
    req.params = replace(req.params, seed=seed)
    if mp:                               # "Send selection in original size, up to <mp> MP" ticked
        req.native, req.native_mp = True, mp
    return req


def run(a) -> int:
    out = Path(a.into).resolve()
    os.environ.setdefault("PCCOMFY_HOME", tempfile.mkdtemp(prefix="pccomfy-g85-"))   # never the user's settings
    import live_teststrecke as TS          # noqa: E402
    import test_reference_mode as T        # noqa: E402
    if not TS.comfy_up():
        sys.exit("ComfyUI is not running; the run (also --dry) reads its model lists.")
    real = TS.ComfyUI(TS.URL)
    app = TS.base.make_app(TS.URL)
    app.inv = TS.make_inventory(real)
    (out / "bilder").mkdir(parents=True, exist_ok=True)
    rf = out / "records.json"
    recs = json.loads(rf.read_text(encoding="utf-8")) if rf.exists() else {}
    global MODEL
    jobs = [(mk, cid, sz, s, w) for mk in (a.models or [MK]) for cid in cases(out) if not a.cases or cid in a.cases
            for sz in (a.sizes or SIZES) for s in range(a.seeds) for w in (a.ways or WAYS)]
    failed, t0 = 0, time.time()
    for i, (mk, cid, sz, s, way) in enumerate(jobs, 1):
        MODEL = mk
        jid = f"{cid}-{sz}-s{s + 1}~{way_id(mk, way)}"
        if jid in recs and "error" not in recs[jid] and not a.dry:
            continue
        pic = Image.open(out / "eingabe" / f"{cid}.png").convert("RGB")
        sel = Image.open(out / "eingabe" / f"{cid}-auswahl.png").convert("L")
        comfy = T.FakeComfy() if a.dry else real
        t1 = time.time()
        try:
            keep_box = None
            if way in ST_WAYS:
                pic, sel, keep_box = strip_case(pic, sel, blur=way == "stb")
            with model_blend(mk, way):
                if way in SW_WAYS:
                    pic, sel = black_case(pic, sel)
                    req = edit_request(TS, app, TS.SEED + s, SIZES[sz], SW_PROMPT)
                elif way in RM_WAYS:
                    req = remove_request(TS, app, TS.SEED + s, SIZES[sz])
                else:
                    req = request(TS, app, TS.SEED + s, SIZES[sz])
                if CTX_WAYS.get(way):
                    req.context = CTX_WAYS[way]
                with patched(way, req.context), noise_mask(comfy, way):
                    res, info = TS.run_one(comfy, req, pic, sel)
            if keep_box is not None and res is not None:
                res = res.crop(keep_box)
        except Exception as e:                   # noqa: BLE001  one failing run must not stop the round
            failed += 1
            recs[jid] = {"case": cid, "way": way, "model": mk, "size": sz, "error": f"{type(e).__name__}: {e}"}
            if not a.dry:
                rf.write_text(json.dumps(recs, indent=1, ensure_ascii=False), encoding="utf-8")
            print(f"{i}/{len(jobs)} {jid}: FAILED {recs[jid]['error']}", flush=True)
            continue
        sent = info.get("prompt", "")
        if a.dry:
            print(f"{i}/{len(jobs)} {jid}: dry · enhance {req.enhance} · native {req.native} {req.native_mp} · "
                  f"{len(comfy.graphs)} graph(s) · {sent[:120]!r}", flush=True)
            continue
        icc = Image.open(out / "eingabe" / f"{cid}.png").info.get("icc_profile")
        res.save(out / "bilder" / f"{jid}.png", **({"icc_profile": icc} if icc else {}))
        recs[jid] = {"case": cid, "way": way, "model": mk, "size": sz, "seed": TS.SEED + s, "sent": sent,
                     "gen": info.get("size"), "seconds": round(time.time() - t1, 1)}
        rf.write_text(json.dumps(recs, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"{i}/{len(jobs)} {jid}: {recs[jid]['seconds']} s", flush=True)
    app.root.destroy()
    print(f"\n{'DRY: ' if a.dry else ''}{len(jobs)} Läufe in {(time.time() - t0) / 60:.1f} min, {failed} fehlgeschlagen",
          flush=True)
    return failed


def focus_data(out: Path) -> dict:
    """Every picture once; V shows way a (stb: st, stf: f) of the same model, case, size and seed."""
    import live_edit_selection as L
    recs = json.loads((out / "records.json").read_text(encoding="utf-8"))
    rated = json.loads((out / "bewertung.json").read_text(encoding="utf-8")) if (out / "bewertung.json").exists() else {}
    items, shares = [], {}
    for jid, rec in recs.items():
        if "error" in rec or not (out / "bilder" / f"{jid}.png").exists():
            continue
        cid, sz, way, mk = rec["case"], rec["size"], rec["way"], rec.get("model", MK)
        if cid not in shares:
            sel = Image.open(out / "eingabe" / f"{cid}-auswahl.png").convert("L")
            shares[cid] = sum(sel.point(lambda v: 1 if v >= 128 else 0).getdata()) / (sel.width * sel.height) * 100
        base = {"stb": "st", "stf": "f", "m1": "m1", "m2": "m1", "m3": "m1"}.get(way, "a")
        rj, refit = jid.rsplit("~", 1)[0] + "~" + way_id(mk, base), None
        if way != base and (out / "bilder" / f"{rj}.png").exists():
            rr = rated.get(rj, {})
            refit = {"src": f"bilder/{rj}.png", "wahl": rr.get("wahl", ""), "fehler": rr.get("fehler", [])}
        gen = rec.get("gen") or ()
        seed = jid.split("-s", 1)[1].split("~", 1)[0] if "-s" in jid else "?"
        items.append({"id": jid, "src": f"bilder/{jid}.png", "orig": f"eingabe/{cid}-zeigen.png",
                      "head": f"{cid} · {MODEL_NAMES.get(mk, mk)} · Weg {way.upper()} · "
                              f"{'Werksgröße' if sz == 'werk' else 'bis 4 MP'}",
                      "model": f"{MODEL_NAMES.get(mk, mk)} · Seed {seed}", "what": WAY_INFO.get(way, way),
                      "ref": refit, "extra": f"Auswahl {shares[cid]:.0f} % des Bildes"
                      + (" · " + "×".join(map(str, gen)) + " px gesendet" if gen else "")})
    return {"items": items, "name": "G85", "refname": "A",
            "info": "Fill mit leerem Feld. Augenmerk: bleibt ein Quadrat / eine Fläche stehen (schlecht), Naht, rote "
                    "Reste. V zeigt den Grundweg (A, bei STB ST, bei STF F, bei M2 und M3 M1) desselben Modells mit demselben Seed.",
            "faults": L.FAULTS}


def fokus(a) -> int:
    import live_edit_selection as L
    import live_fill_prompt_p3 as P3m
    out = Path(a.folder).resolve()
    P3m.focus_data = lambda _o, _v, _r: focus_data(out)
    page = P3m.write_focus_page(out, "g85", "a")
    L.write_rate_page = lambda _o: page
    a.only, a.cases = None, None
    return L.cmd_rate(a)


def take(a) -> int:
    import live_ideogram_fill_ref as I
    return I.take(a)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("take", help="the open PhotoCraft documents with a selection -> eingabe/t<index>")
    t.add_argument("--into", required=True)
    r = sub.add_parser("run")
    r.add_argument("--into", required=True)
    r.add_argument("--dry", action="store_true", help="fake ComfyUI, nothing queued, nothing written")
    r.add_argument("--ways", nargs="*", choices=list(ALL_WAYS))
    r.add_argument("--sizes", nargs="*", choices=list(SIZES))
    r.add_argument("--seeds", type=int, default=SEEDS)
    r.add_argument("--cases", nargs="*")
    r.add_argument("--models", nargs="*", choices=list(MODEL_KEYS), help="the Fill models (default Ideogram 4.6)")
    f = sub.add_parser("fokus", help="rating page: every picture, V shows way a")
    f.add_argument("folder")
    f.add_argument("--port", type=int, default=8779)
    f.add_argument("--no-open", action="store_true")
    a = ap.parse_args(argv)
    return {"take": take, "run": run, "fokus": fokus}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
