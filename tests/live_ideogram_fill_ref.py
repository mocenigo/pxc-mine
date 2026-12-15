r"""Manual check (not part of run_all.py): Ideogram 4.6 Fill Selection with a reference image, round 1 "Add something new"
(docs/plan/ideogram-46.md, last section; user 13.12.: "wir proben ideogram mit referenzbildern bis es funktioniert").

The window's Add left the flat grey area standing (three runs 13.12. 11:04). Every way runs through the real bridge
(live_teststrecke.run_one, the window's factory request for Ideogram 4.6 Fill plus one reference image):

    r1  today: the flat area + FILL_FLAT_REF_PROMPT, Magic Prompt on
    r2  as r1, Magic Prompt off
    r3  the red outline and FILL_REF_PROMPT as Qwen and Flux 2 (Request.fill_flat off), Magic Prompt off
    r4  the area blurred out of its own surroundings instead of one flat colour, the sentence "in the blurred area",
        Magic Prompt off
    r5  two steps: the empty Fill first (Ideogram, neutral), then the crop without any mark and the sentence
        "Add the X from image 2 in the middle of the picture.", way C (Mask follows object), Magic Prompt off

Round 1b and 2 (user 13.12.): r4c = R4 with way C on K1-K4 and on his Add places between other objects; e1-e3 =
"Edit what's there" with a reference image on the objects he marks (faelle.json: sentence and reference Claude proposed).

Cases (pictures from the P3 folders, references from D:\testpics\flux 3 objects, own rectangle selections sized for
the object): k1 armchair in the empty room, k2 mug on the dining table, k3 table lamp on the kitchen counter, k4 chair
in the empty room (his sentence of 11:04). Two seeds each.

    python tests\live_ideogram_fill_ref.py prepare               (no GPU: pictures and selections -> data\ideogram-ref\<time>)
    python tests\live_ideogram_fill_ref.py take --into <folder>   (no GPU: his selections in PhotoCraft -> eingabe\t<index>)
    python tests\live_ideogram_fill_ref.py run --into <folder> [--ways r4c e1] [--cases k1 t2] [--dry]
                                   (default ways: r4c on the Add cases, e1-e3 on the Edit cases of faelle.json)
    python tests\live_ideogram_fill_ref.py freistellen --into <folder> [--cases t0]   (GPU, short: references cut out like the window)
    python tests\live_ideogram_fill_ref.py fokus <folder> --way r2 [--ref r1]   (rating page, bewertung.json)

The GPU run: remind the user first (ComfyUI not in use). Nothing in the plugin changes; the ways r3 to r5 patch the
bridge only inside this process.
"""
from __future__ import annotations

import argparse
import contextlib
import json
import os
import shutil
import sys
import tempfile
import time
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from PIL import Image, ImageFilter  # noqa: E402

OUT = ROOT / "data" / "ideogram-ref"
OBJECTS = Path(r"D:\testpics\flux 3 objects")
P3 = ROOT / "data" / "edit-auswahl" / "p3-20261212-135647" / "eingabe"
P3B = ROOT / "data" / "edit-auswahl" / "p3b-20261212" / "eingabe"
MK = "ideogram46"
SEEDS = 2
# case: (picture, rectangle in the -klein picture (x0, y0, x1, y1), reference, the typed sentence, the object for r5, what)
CASES = {
    "k1": (P3 / "d4-klein.png", (680, 1720, 1240, 2360), "13-armchair.png", "Add the armchair from image 2.",
           "armchair", "Sessel in den leeren Raum (Boden)"),
    "k2": (P3B / "d0-klein.png", (1820, 1140, 2060, 1340), "18-ceramic-mug.png", "Put the mug from image 2 on the table.",
           "mug", "Becher auf den Esstisch"),
    "k3": (P3 / "d0-klein.png", (380, 1080, 640, 1352), "20-table-lamp.png",
           "Put the table lamp from image 2 on the counter.", "table lamp", "Tischlampe auf die Küchenzeile"),
    "k4": (P3 / "d4-klein.png", (720, 1680, 1160, 2320), "05-wooden-chair.png", "add the chair from image 2 in image 1.",
           "chair", "Stuhl in den leeren Raum (dein Satz von 11:04)"),
}
WAYS = {
    "r1": {"enhance": True},
    "r2": {"enhance": False},
    "r3": {"enhance": False, "red": True},
    "r4": {"enhance": False, "blur": True},
    "r5": {"enhance": False, "two_step": True},
    # after round 1 (user 13.12.: "bis dahin ist R4 gut mit Weg C"): R4 with "Mask follows object"
    "r4c": {"enhance": False, "blur": True, "fill_object": True},
    # round 3 (user 13.12.: places that touch something else; "A1, A2 und R4C"): without a reference image, way C; A1 the
    # window's Add of today (the flat area, the window's Magic Prompt), A2 the blurred area of R4 with Magic Prompt off
    "a1": {"enhance": None, "noref": True, "fill_object": True},
    "a2": {"enhance": False, "noref": True, "blur": True, "fill_object": True},
    # round 2, "Edit what's there" with a reference image (user 13.12.: "runde 2 so umsetzen"): the crop without any mark,
    # his sentence unchanged, way C; E1 Magic Prompt on, E2 off, E3 as E1 with Context 0.1
    "e1": {"enhance": True, "edit": True},
    "e2": {"enhance": False, "edit": True},
    "e3": {"enhance": True, "edit": True, "context": 0.1},
    # round 3b (user 13.12.: "wir brauchen einen weg, der das objekt ergänzt, ohne das vorhandene zu zerstören", "passt"):
    # way N, "Add" that empties nothing: the crop goes out unchanged like E1, his Add sentence as it is, way C; the
    # references cut out like the window (`freistellen`). N1 Magic Prompt on, N2 off, N3 Context 0.1, N0 without reference
    "n1": {"enhance": True, "edit": True},
    "n2": {"enhance": False, "edit": True},
    "n3": {"enhance": True, "edit": True, "context": 0.1},
    "n0": {"enhance": True, "noref": True, "plain": True},
    # round 3c (user 13.12.: "n0 und n1 sind derzeit die favoriten, darauf bauen wir auf", "K und L"): L = N1 / N0 with the
    # sentence for light, shadows and size (LIGHT_SENTENCE); K = Edit of the whole picture with the selection as a box in
    # Ideogram's caption (way B of docs/plan/ideogram46-bbox.md: PxC's own caption, Magic Prompt off), back only around
    # the box (box + BOX_MARGIN, soft); K1 with the reference as image 2 (Multi image edit), K0 without
    "l1": {"enhance": True, "edit": True, "light": True},
    "l0": {"enhance": True, "noref": True, "plain": True, "light": True},
    "k1": {"enhance": False, "box": True},
    "k0": {"enhance": False, "box": True, "noref": True},
    # round 3d (user 13.12.: "die auflösung bei K müssen wir verbessern ... zuerst weg 1 und 2"): K1 with more pixels for
    # the box. S1 = the whole picture larger (mp: "Original size" cap in megapixels; K1 sends about 2 MP); S2 = only a crop
    # around the box (crop: its side as a multiple of the box's, kept inside the picture), the box in the caption on the crop
    "s1a": {"enhance": False, "box": True, "mp": 3.1},
    "s1b": {"enhance": False, "box": True, "mp": 4.9},
    "s2a": {"enhance": False, "box": True, "crop": 3.0},
    "s2b": {"enhance": False, "box": True, "crop": 2.0},
    "s2c": {"enhance": False, "box": True, "crop": 2.0, "mp": 3.1},
    # round 3d part 3 (user 13.12.: "welche qualitätserhöhenden tests wären somit möglich, etwa ausschnitt 2x mit mehr als
    # 3 MP? ... plane weitere läufe und lass laufen"): more megapixels on the 2x crop, a tighter crop, and the mask that
    # follows the new object (follow: scribble.change_mask, like way C) so nothing is cut at the box + 15 % edge;
    # s2cf is made from the s2c pictures without the GPU (repaste)
    "s2d": {"enhance": False, "box": True, "crop": 2.0, "mp": 4.0},
    "s2e": {"enhance": False, "box": True, "crop": 2.0, "mp": 6.0},
    "s2f": {"enhance": False, "box": True, "crop": 1.5, "mp": 3.1},
    "s2cf": {"enhance": False, "box": True, "crop": 2.0, "mp": 3.1, "follow": True, "from": "s2c"},
}
EDIT_WAYS = {"e1", "e2", "e3"}
WAY_INFO = {
    "r1": "wie heute: graue Fläche, Satz für Fläche mit Referenz, Magic Prompt an",
    "r2": "wie heute, aber Magic Prompt aus",
    "r3": "rote Linie und der Satz wie bei Qwen und Flux 2, Magic Prompt aus (achte auf rote Reste)",
    "r4": "statt Grau die verwischte Umgebung, Satz „in the blurred area“, Magic Prompt aus",
    "r5": "zwei Schritte: erst leerer Fill, dann ohne Markierung „Add the X from image 2 in the middle of the picture“, "
          "Weg C (Maske folgt dem Objekt), Magic Prompt aus",
    "r4c": "R4 mit Weg C: die Maske folgt dem neuen Objekt und darf über die Auswahl wachsen. Prüft: kein knapper Rand mehr, "
           "und sehen die Dinge rundherum danach noch gleich aus?",
    "e1": "Edit what's there mit Referenzbild: Ausschnitt ohne Markierung, dein Satz unverändert, Magic Prompt an, Weg C",
    "e2": "wie E1, Magic Prompt aus",
    "e3": "wie E1, wenig Umgebung (Context 0,1): die Auswahl füllt fast den ganzen Ausschnitt",
    "a1": "Add ohne Referenzbild wie heute (graue Fläche, Magic Prompt wie im Fenster) mit Weg C",
    "a2": "Add ohne Referenzbild, verwischte Fläche statt grau, Magic Prompt aus, Weg C",
    "n1": "Weg N: Add ohne Leeren, der Ausschnitt geht unverändert hin, Referenz freigestellt, Magic Prompt an, Weg C. "
          "Prüft: bleibt alles Vorhandene (Personen, Beine, Nachbarn) erhalten?",
    "n2": "wie N1, Magic Prompt aus",
    "n3": "wie N1, enger Ausschnitt (Context 0,1)",
    "n0": "Weg N ohne Referenzbild: Ausschnitt unverändert, Satz ohne Referenz, Magic Prompt an, Weg C",
    "l1": "wie N1, dazu ein Satz für Licht, Schatten und Größe",
    "l0": "wie N0, dazu ein Satz für Licht, Schatten und Größe",
    "k1": "Edit des ganzen Bildes, deine Auswahl als Kasten in Ideograms Beschreibung, Referenz als Bild 2, Magic Prompt aus; "
          "zurück nur um den Kasten (weicher Rand)",
    "k0": "wie K1, ohne Referenzbild",
    "s1a": "wie K1, das ganze Bild größer: etwa 3 MP (lange Seite um 2048) statt 2 MP. Achte auf Schärfe im Kasten",
    "s1b": "wie K1, das ganze Bild noch größer: etwa 5 MP (lange Seite um 2560). Achte auf Schärfe und ob es noch passt",
    "s2a": "wie K1, aber nur ein Ausschnitt: dreimal so groß wie der Kasten. Achte auf Schärfe, Licht und Größe",
    "s2b": "wie K1, Ausschnitt nur zweimal so groß wie der Kasten. Achte auf Schärfe, Licht und Größe",
    "s2c": "Ausschnitt zweimal so groß wie der Kasten, dazu größer gesendet (etwa 3 MP)",
    "s2d": "Ausschnitt zweimal so groß wie der Kasten, etwa 4 MP. Achte auf Schärfe und Verzerrung",
    "s2e": "Ausschnitt zweimal so groß wie der Kasten, etwa 6 MP. Achte auf Schärfe, Verzerrung, doppelte Dinge",
    "s2f": "enger Ausschnitt (1,5-mal der Kasten), etwa 3 MP. Achte auf Licht, Größe und Perspektive",
    "s2cf": "S2c, aber die Maske folgt dem neuen Objekt über den Kastenrand hinaus (wie Weg C). Prüft: nichts mehr am Rand "
            "abgeschnitten (Kreuz 2), und außerhalb nichts Falsches oder eine Kante (Kreuz 3)?",
}
# the sentence of way L (round 3c): found by research 13.12., shown to the user before the run
LIGHT_SENTENCE = ("Fit it into the scene: match the existing perspective, camera height and real-world scale relative to "
                  "nearby objects, the light direction, colour temperature and exposure, and add soft contact shadows on "
                  "the ground in the same direction as the existing shadows. Keep everything else exactly the same.")
BOX_MARGIN = 0.15        # K: what comes back is the box grown by 15 % of its size on each side, with a soft edge
BLUR_PROMPT = ("{text}. Place it in the blurred area, filling that area, and blend it into the scene (light, shadows, "
               "perspective); no blur may remain. Do not change anything outside that area.")
BLUR_REF_PROMPT = ("{text}. Place it in the blurred area, scaled to fill that area and blended into the scene (light, "
                   "shadows, perspective); no blur may remain. Do not change anything outside that area.")
R5_PROMPT = "Add the {obj} from image 2 in the middle of the picture."


def blurred_area(img: Image.Image, mask: Image.Image) -> Image.Image:
    """r4: the selection (grown a little, as imaging.empty_area) filled with the picture blurred so strongly that only
    the colours of the surroundings stay, a soft area with no flat colour of its own."""
    from pccomfy import imaging
    out = imaging.to_rgb(img).copy()
    b = imaging.mask_bbox(mask, 127)
    if b is None:
        return out
    side = max(b.w, b.h)
    near = imaging.grow_box(b, out.size, 0.6)
    part = out.crop(near.pil())
    blur = part.filter(ImageFilter.GaussianBlur(max(8, side // 4)))
    area = imaging.dilate(imaging.hard(mask.crop(near.pil())), max(1, side // 80))
    part.paste(blur, (0, 0), area.filter(ImageFilter.GaussianBlur(max(2, side // 40))))
    out.paste(part, (near.x, near.y))
    return out


@contextlib.contextmanager
def patched(way: str, obj: str):
    """The bridge changes of a way, only inside this process and only for this run."""
    from pccomfy import bridge, imaging
    saved = (imaging.empty_area, imaging.mark_outline, bridge.FILL_FLAT_REF_PROMPT, bridge.FILL_REF_PROMPT,
             bridge.FILL_FLAT_PROMPT)
    try:
        if way == "r4":
            imaging.empty_area = blurred_area
            bridge.FILL_FLAT_REF_PROMPT = BLUR_REF_PROMPT
        elif way == "r4c":
            imaging.empty_area = blurred_area
            bridge.FILL_FLAT_REF_PROMPT = BLUR_REF_PROMPT
        elif way == "a2":
            imaging.empty_area = blurred_area
            bridge.FILL_FLAT_PROMPT = BLUR_PROMPT
        elif way == "r5-2":                       # no mark of any kind, the fixed sentence instead of the frame
            imaging.mark_outline = lambda crop, *a, **k: crop
            bridge.FILL_REF_PROMPT = R5_PROMPT.format(obj=obj)
        elif way in EDIT_WAYS or WAYS[way].get("edit"):    # no mark of any kind, his sentence as it is (E, N)
            imaging.mark_outline = lambda crop, *a, **k: crop
            bridge.FILL_REF_PROMPT = "{text}."
        yield
    finally:
        (imaging.empty_area, imaging.mark_outline, bridge.FILL_FLAT_REF_PROMPT, bridge.FILL_REF_PROMPT,
         bridge.FILL_FLAT_PROMPT) = saved


NOREF: dict = {}           # the sentence of a faelle.json case for the ways without a reference image (a1, a2)


def ref_source(out: Path, name: str) -> Path:
    """A reference of faelle.json: an absolute path, a file in the folder's refs\\, else the objects folder."""
    p = Path(name)
    if p.is_absolute():
        return p
    return out / "refs" / name if (out / "refs" / name).exists() else OBJECTS / name


def load_cases(out: Path) -> dict:
    """K1-K4 and the cases of faelle.json in the folder (his selections from `take`, the change Claude proposed):
    {cid: (src, box, reference file, sentence, object, what, kind)}; kind "add" or "edit"."""
    cases = {cid: (*v, "add") for cid, v in CASES.items()}
    f = out / "faelle.json"
    if f.exists():
        for cid, c in json.loads(f.read_text(encoding="utf-8")).items():
            cases[cid] = (None, None, c["ref"], c["prompt"], c.get("object", ""), c["what"], c["kind"])
            NOREF[cid] = c.get("prompt_noref", "")
    return cases


def take(a) -> int:
    """Every open PhotoCraft document with a selection, as t<index>: the picture (with its colour profile) and the
    selection, plus the picture with the selection drawn. Then Claude writes faelle.json (sentence, reference, kind)."""
    import live_edit_selection as L
    from pccomfy.bridge import Bridge
    pc, ex = L.connect_pc()
    br = Bridge(pc, None, ex)
    out = Path(a.into)
    (out / "eingabe").mkdir(parents=True, exist_ok=True)
    for d in pc.session().get("documents", []):
        pc.activate(d["index"])
        if not pc.document().get("hasSelection"):
            continue
        pic, mask = br._export(d["index"], f"ideoref-{d['index']}", need_mask=True)
        k = f"t{d['index']}"
        rgb = pic.convert("RGB")
        icc = pic.info.get("icc_profile")
        rgb.save(out / "eingabe" / f"{k}.png", **({"icc_profile": icc} if icc else {}))
        sel = L.hard(mask.convert("L"))
        sel.save(out / "eingabe" / f"{k}-auswahl.png")
        L.outlined(rgb, sel).save(out / "eingabe" / f"{k}-zeigen.png")
        print(k, d.get("name"), pic.size, sel.getbbox())
    print(out)
    return 0


def prepare(a) -> int:
    """The four pictures (with their colour profile), the rectangle selections and a picture with the selection drawn."""
    import live_edit_selection as L
    out = Path(a.into) if a.into else OUT / time.strftime("%Y%m%d-%H%M%S")
    (out / "eingabe").mkdir(parents=True, exist_ok=True)
    for cid, (src, box, ref, *_rest) in CASES.items():
        pic = Image.open(src)
        shutil.copyfile(src, out / "eingabe" / f"{cid}.png")
        sel = Image.new("L", pic.size, 0)
        sel.paste(255, box)
        sel.save(out / "eingabe" / f"{cid}-auswahl.png")
        L.outlined(pic.convert("RGB"), sel).save(out / "eingabe" / f"{cid}-zeigen.png")
        shutil.copyfile(OBJECTS / ref, out / "eingabe" / f"{cid}-ref.png")
        print(cid, pic.size, box, ref)
    print(out)
    return 0


def freistellen(a) -> int:
    """The references of the folder's cases cut out as the window's reference slot does (BiRefNet through ComfyUI,
    bridge.remove_background: transparent, cropped to the subject) -> eingabe/<case>-ref.png (RGBA); the original stays
    as <case>-ref-original.png. User 13.12.: "referenzen freigestellt senden!"."""
    import live_teststrecke as TS
    from pccomfy.bridge import Bridge
    out = Path(a.into).resolve()
    if not TS.comfy_up():
        sys.exit("ComfyUI is not running.")
    br = Bridge(None, TS.ComfyUI(TS.URL), Path(tempfile.mkdtemp(prefix="pccomfy-ideoref-cut-")))
    for cid, c in load_cases(out).items():
        if a.cases and cid not in a.cases:
            continue
        dst = out / "eingabe" / f"{cid}-ref.png"
        orig = out / "eingabe" / f"{cid}-ref-original.png"
        if not orig.exists():
            src = dst if dst.exists() else ref_source(out, c[2])
            Image.open(src).convert("RGB").save(orig)
        cut = br.remove_background(Image.open(orig).convert("RGB"))
        cut.save(dst)
        print(cid, cut.mode, cut.size, flush=True)
    return 0


def profile(out: Path, cid: str) -> dict:
    icc = Image.open(out / "eingabe" / f"{cid}.png").info.get("icc_profile")
    return {"icc_profile": icc} if icc else {}


def request(TS, app, prompt: str, ref: Image.Image | None, seed: int, enhance: bool):
    """The window's Fill request for Ideogram 4.6 ("Add something new", no way P3), with the reference image as the window
    sends it."""
    from pccomfy import bridge as bridge_mod, models
    os.environ.pop(bridge_mod.FILL_PLAIN_ENV, None)
    if app.v_mode.get() != "inpaint":         # coming from K (Edit): the switch forgets the Fill way, so switch first
        TS.window_request(app, MK, "inpaint", prompt)
    if hasattr(app, "v_fill_way"):
        from pccomfy.gui_modes import FILL_WAY_ADD
        app.v_fill_way.set(FILL_WAY_ADD)
    req = TS.window_request(app, MK, "inpaint", prompt)
    req.variants = 1
    req.params = replace(req.params, seed=seed)
    if enhance is not None:              # None: the window's own value (A1)
        req.enhance = enhance
    if ref is not None:
        m = models.BY_KEY[MK]
        req.refs = [ref]
        req.ref_side = m.ref_side
        req.tag_style = m.tag_style or ""
    return req


def box_of(sel: Image.Image) -> list[int]:
    """The selection's rectangle as Ideogram's box: [ymin, xmin, ymax, xmax] on 0-1000 of the whole picture."""
    l, t, r, b = sel.point(lambda v: 255 if v >= 128 else 0).getbbox()
    w, h = sel.size
    return [round(1000 * t / h), round(1000 * l / w), round(1000 * b / h), round(1000 * r / w)]


def box_back(pic: Image.Image, whole: Image.Image, sel: Image.Image, follow: bool = False) -> Image.Image:
    """K: the original with the new picture only around the box (box + BOX_MARGIN, soft edge); follow: the mask also covers
    what changed clearly in an area that reaches into the box (scribble.change_mask, way C)."""
    from PIL import ImageDraw, ImageFilter
    l, t, r, b = sel.point(lambda v: 255 if v >= 128 else 0).getbbox()
    gx, gy = round((r - l) * BOX_MARGIN), round((b - t) * BOX_MARGIN)
    m = Image.new("L", pic.size, 0)
    ImageDraw.Draw(m).rectangle([l - gx, t - gy, r + gx, b + gy], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(max(2, min(gx, gy) // 2)))
    new = whole.convert("RGB").resize(pic.size, Image.LANCZOS)
    if follow:
        from pccomfy import imaging, scribble
        W, H = pic.size
        m = scribble.change_mask(pic.convert("RGB"), new, imaging.Box(l, t, r - l, b - t), imaging.Box(0, 0, W, H), (W, H), m)
    return Image.composite(new, pic.convert("RGB"), m)


def repaste(a) -> int:
    """A follow way (s2cf) from the pictures of its "from" way without the GPU: the saved -ganz.png put back again."""
    out = Path(a.into).resolve()
    rf = out / "records.json"
    recs = json.loads(rf.read_text(encoding="utf-8"))
    wv = WAYS[a.way]
    n = 0
    for jid, r in list(recs.items()):
        cid, rest = jid.split("-s", 1)
        if not jid.endswith("~" + wv["from"]) or "error" in r:
            continue
        whole_f = out / "bilder" / f"{jid}-ganz.png"
        if not whole_f.exists():
            continue
        pic = Image.open(out / "eingabe" / f"{cid}.png").convert("RGB")
        sel = Image.open(out / "eingabe" / f"{cid}-auswahl.png").convert("L")
        c = crop_around(pic, sel, wv["crop"]) if wv.get("crop") else (0, 0, *pic.size)
        part = box_back(pic.crop(c), Image.open(whole_f), sel.crop(c), wv.get("follow", False))
        res = pic.copy()
        res.paste(part, c[:2])
        nj = jid.rsplit("~", 1)[0] + "~" + a.way
        res.save(out / "bilder" / f"{nj}.png", **profile(out, cid))
        recs[nj] = dict(r, way=a.way, repaste_of=jid)
        n += 1
    rf.write_text(json.dumps(recs, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{n} Bilder {a.way} aus {wv['from']}")
    return 0


def crop_around(pic: Image.Image, sel: Image.Image, factor: float) -> tuple[int, int, int, int]:
    """S2: a rectangle `factor` times the box's size around its centre, shifted and clipped to stay inside the picture."""
    l, t, r, b = sel.point(lambda v: 255 if v >= 128 else 0).getbbox()
    W, H = pic.size
    cw, ch = min(W, round((r - l) * factor)), min(H, round((b - t) * factor))
    x = min(max(0, (l + r) // 2 - cw // 2), W - cw)
    y = min(max(0, (t + b) // 2 - ch // 2), H - ch)
    return x, y, x + cw, y + ch


def box_run(TS, app, comfy, text: str, ref, seed: int, pic: Image.Image, sel: Image.Image, mp: float = 0.0,
            crop: float = 0.0, follow: bool = False):
    """K: Edit (Multi image edit with a reference) of the whole picture, the caption PxC writes itself with the box.
    mp > 0: "Original size" up to that many megapixels (S1); crop > 0: only a crop around the box goes (S2), the result
    is pasted back into the whole picture."""
    if crop:
        c = crop_around(pic, sel, crop)
        part, info = box_run(TS, app, comfy, text, ref, seed, pic.crop(c), sel.crop(c), mp, 0.0, follow)
        out = pic.convert("RGB").copy()
        out.paste(part, c[:2])
        return out, dict(info, crop=list(c))
    import live_ideogram46_bbox as BB
    from pccomfy import models
    cap = BB.compact(BB.own_caption(text, box_of(sel)))
    req = TS.window_request(app, MK, "multi_edit" if ref is not None else "edit", cap)
    req.variants = 1
    req.params = replace(req.params, seed=seed)
    req.enhance = False                       # the caption goes as it is
    if mp:
        req.native, req.native_mp = True, mp
    if ref is not None:
        m = models.BY_KEY[MK]
        req.refs, req.ref_side, req.tag_style = [ref], m.ref_side, m.tag_style or ""
    whole, info = TS.run_one(comfy, req, pic, Image.new("L", pic.size, 0))     # no selection: the whole picture
    info = dict(info, prompt=cap, whole=whole, req=req)
    return box_back(pic, whole, sel, follow), info


def run(a) -> int:
    out = Path(a.into).resolve()
    if not (out / "eingabe").is_dir():
        sys.exit(f"Kein eingabe-Ordner in {out}: zuerst prepare.")
    os.environ.setdefault("PCCOMFY_HOME", tempfile.mkdtemp(prefix="pccomfy-ideoref-"))   # never the user's settings
    import live_teststrecke as TS          # noqa: E402
    import test_reference_mode as T        # noqa: E402
    from live_progress import Left
    if not TS.comfy_up():
        sys.exit("ComfyUI is not running; the run (also --dry) reads its model lists.")
    real = TS.ComfyUI(TS.URL)
    app = TS.base.make_app(TS.URL)
    app.inv = TS.make_inventory(real)
    (out / "bilder").mkdir(parents=True, exist_ok=True)
    rf = out / "records.json"
    recs = json.loads(rf.read_text(encoding="utf-8")) if rf.exists() else {}
    cases = load_cases(out)
    for cid, c in cases.items():          # the reference of a case from faelle.json comes from the objects folder
        if not (out / "eingabe" / f"{cid}-ref.png").exists():
            Image.open(ref_source(out, c[2])).convert("RGB").save(out / "eingabe" / f"{cid}-ref.png")
    kind = lambda w: "edit" if w in EDIT_WAYS else "add"      # noqa: E731  (K and L are Add ways)
    jobs = [(w, c, s) for w in (a.ways or ["r4c", "e1", "e2", "e3"]) for c in (a.cases or cases)
            if cases[c][6] == kind(w) for s in range(SEEDS)]
    failed, t0, left = 0, time.time(), Left(len(jobs))
    for i, (way, cid, s) in enumerate(jobs, 1):
        jid = f"{cid}-s{s + 1}~{way}"
        if jid in recs and "error" not in recs[jid] and not a.dry:
            continue
        _src, _box, _ref, prompt, obj, what, _kind = cases[cid]
        pic = Image.open(out / "eingabe" / f"{cid}.png").convert("RGB")
        sel = Image.open(out / "eingabe" / f"{cid}-auswahl.png").convert("L")
        ref = Image.open(out / "eingabe" / f"{cid}-ref.png")      # a cut-out stays RGBA: the bridge lays it on grey
        ref = ref.convert("RGBA") if "A" in ref.getbands() or ref.mode == "P" else ref.convert("RGB")
        comfy = T.FakeComfy() if a.dry else real
        wv = WAYS[way]
        seed = TS.SEED + s
        t1 = time.time()
        info: dict = {}
        try:
            if wv.get("light"):
                if not LIGHT_SENTENCE:
                    raise RuntimeError("LIGHT_SENTENCE is empty")
                prompt = f"{(NOREF.get(cid) or prompt) if wv.get('noref') else prompt} {LIGHT_SENTENCE}"
            if wv.get("box"):
                res, info = box_run(TS, app, comfy, NOREF.get(cid) or prompt if wv.get("noref") else prompt,
                                    None if wv.get("noref") else ref, seed, pic, sel, wv.get("mp", 0.0), wv.get("crop", 0.0),
                                    wv.get("follow", False))
                if not a.dry:
                    info["whole"].save(out / "bilder" / f"{jid}-ganz.png", **profile(out, cid))
                req = info["req"]
            elif wv.get("two_step"):
                r1 = request(TS, app, "", None, seed, False)            # step 1: the empty Fill, as the window sends it
                if r1.fill_empty != "flat":
                    raise RuntimeError(f"step 1 took fill_empty={r1.fill_empty!r}")
                empty, _ = TS.run_one(comfy, r1, pic, sel)
                if not a.dry:
                    empty.save(out / "bilder" / f"{jid}-schritt1.png", **profile(out, cid))
                req = request(TS, app, prompt, ref, seed, False)
                req.fill_flat = False                # no flat area: the crop of step 1 as it is ...
                req.fill_object = True               # ... and way C
                with patched("r5-2", obj):
                    res, info = TS.run_one(comfy, req, empty if not a.dry else pic, sel)
            else:
                if wv.get("noref"):
                    req = request(TS, app, prompt if wv.get("light") else (NOREF.get(cid) or prompt), None, seed, wv["enhance"])
                else:
                    req = request(TS, app, prompt, ref, seed, wv["enhance"])
                if wv.get("red") or wv.get("edit"):
                    req.fill_flat = False            # no flat area: the red outline (r3) or nothing at all (e1-e3)
                if wv.get("fill_object") or wv.get("edit"):
                    req.fill_object = True           # way C
                if wv.get("plain"):                   # N0: no reference, the window's way without any mark
                    req.fill_flat, req.fill_plain = False, True
                    req.fill_object = True
                if "context" in wv:
                    req.context = wv["context"]
                with patched(way, obj):
                    res, info = TS.run_one(comfy, req, pic, sel)
        except Exception as e:                   # noqa: BLE001  one failing run must not stop the round
            failed += 1
            recs[jid] = {"case": cid, "way": way, "error": f"{type(e).__name__}: {e}"}
            if not a.dry:
                rf.write_text(json.dumps(recs, indent=1, ensure_ascii=False), encoding="utf-8")
            print(f"{i}/{len(jobs)} {jid}: FAILED {recs[jid]['error']}", flush=True)
            continue
        sent = info.get("prompt", "")
        if a.dry:
            print(f"{i}/{len(jobs)} {jid}: dry · enhance {req.enhance} · fill_flat {req.fill_flat} · fill_object "
                  f"{req.fill_object} · {len(comfy.graphs)} graph(s) · {sent[:140]!r}", flush=True)
            continue
        res.save(out / "bilder" / f"{jid}.png", **profile(out, cid))
        recs[jid] = {"case": cid, "way": way, "seed": seed, "prompt": prompt, "sent": sent, "what": what,
                     "enhance": req.enhance, "fill_flat": req.fill_flat, "fill_object": req.fill_object,
                     "size": info.get("size"), "seconds": round(time.time() - t1, 1)}
        rf.write_text(json.dumps(recs, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"{i}/{len(jobs)} {jid}: {recs[jid]['seconds']} s" + left(i), flush=True)
    app.root.destroy()
    print(f"\n{'DRY: ' if a.dry else ''}{len(jobs)} Läufe in {(time.time() - t0) / 60:.1f} min, {failed} fehlgeschlagen",
          flush=True)
    return failed


def focus_data(out: Path, way: str, ref: str) -> dict:
    import live_edit_selection as L
    recs = json.loads((out / "records.json").read_text(encoding="utf-8"))
    rated = json.loads((out / "bewertung.json").read_text(encoding="utf-8")) if (out / "bewertung.json").exists() else {}
    items = []
    for cid, (_s, _b, _r, prompt, _o, what, _k) in load_cases(out).items():
        for s in range(SEEDS):
            jid = f"{cid}-s{s + 1}~{way}"
            r = recs.get(jid)
            if r is None or "error" in r or not (out / "bilder" / f"{jid}.png").exists():
                continue
            rj = f"{cid}-s{s + 1}~{ref}"
            refit = None
            if ref and (out / "bilder" / f"{rj}.png").exists():
                rr = rated.get(rj, {})
                refit = {"src": f"bilder/{rj}.png", "wahl": rr.get("wahl", ""), "fehler": rr.get("fehler", [])}
            sel = Image.open(out / "eingabe" / f"{cid}-auswahl.png").convert("L")
            items.append({"id": jid, "src": f"bilder/{jid}.png", "orig": f"eingabe/{cid}-zeigen.png",
                          "box": list(sel.point(lambda v: 255 if v >= 128 else 0).getbbox() or ()), "size": list(sel.size),
                          "refobj": "" if WAYS[way].get("noref") else f"eingabe/{cid}-ref.png",   # a1, a2 send none
                          "head": f"{cid} · „{(NOREF.get(cid) or prompt) if way in ('a1', 'a2') else prompt}“", "model": f"Seed {s + 1}", "what": what, "ref": refit,
                          "extra": "Schritt 1 (leerer Fill): bilder/" + f"{jid}-schritt1.png" if way == "r5" else ""})
    return {"items": items, "name": way.upper(), "refname": ref.upper(), "info": WAY_INFO.get(way, way), "faults": L.FAULTS}


REF_BOX = """<script>(function(){const s=document.querySelector('.stage');const b=document.createElement('div');b.id='refbox';
b.style.cssText='position:absolute;top:10px;right:10px;width:24%;max-height:45%;background:#fff;border:2px solid #378ef0;'
+'border-radius:6px;padding:4px;display:flex;flex-direction:column;align-items:center';
b.innerHTML='<div style="color:#222;font-weight:600;font-size:13px">Referenz (Bild 2)</div>'
+'<img id=refobj style="max-width:100%;max-height:100%;object-fit:contain;cursor:default">';s.appendChild(b);
const d0=draw;draw=function(){d0();const x=D.items[I];const r=document.getElementById('refobj');
b.style.display=x&&x.refobj?'flex':'none';if(x&&x.refobj&&r.getAttribute('src')!==x.refobj)r.src=x.refobj};})();</script>"""


def fokus(a) -> int:
    import live_edit_selection as L
    import live_fill_prompt_p3 as P3m
    out = Path(a.folder).resolve()
    P3m.focus_data = lambda _o, _v, _r: focus_data(out, a.way, a.ref)
    page = P3m.write_focus_page(out, a.way, a.ref)
    # the reference object beside the result (user 13.12.: "ich möchte bitte jeweils das referenzobjekt daneben sehen"):
    # a box at the top right of the picture, follows every step (draw is wrapped)
    page.write_text(page.read_text(encoding="utf-8").replace("</body>", REF_BOX + "</body>"), encoding="utf-8")
    L.write_rate_page = lambda _o: page
    a.only, a.cases = None, None
    return L.cmd_rate(a)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("--into")
    t = sub.add_parser("take", help="the open PhotoCraft documents with a selection -> eingabe/t<index>")
    t.add_argument("--into", required=True)
    r = sub.add_parser("run")
    r.add_argument("--into", required=True)
    r.add_argument("--dry", action="store_true", help="fake ComfyUI, nothing queued, nothing written")
    r.add_argument("--ways", nargs="*", choices=list(WAYS))
    r.add_argument("--cases", nargs="*", help="k1-k4 and the t-cases of faelle.json")
    c = sub.add_parser("freistellen", help="the references cut out with BiRefNet like the window (ComfyUI, GPU)")
    c.add_argument("--into", required=True)
    c.add_argument("--cases", nargs="*")
    rp = sub.add_parser("repaste", help="a follow way (s2cf) from the saved pictures of its from-way, no GPU")
    rp.add_argument("--into", required=True)
    rp.add_argument("--way", required=True, choices=[w for w in WAYS if WAYS[w].get("from")])
    f = sub.add_parser("fokus", help="one big picture: Space original/result, V the reference way, G/F/S rate and go on")
    f.add_argument("folder")
    f.add_argument("--way", required=True, choices=list(WAYS))
    f.add_argument("--ref", default="r1", help="the same job of this way, shown with V (empty = none)")
    f.add_argument("--port", type=int, default=8774)
    f.add_argument("--no-open", action="store_true")
    a = ap.parse_args(argv)
    return {"prepare": prepare, "take": take, "run": run, "fokus": fokus, "freistellen": freistellen, "repaste": repaste}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
