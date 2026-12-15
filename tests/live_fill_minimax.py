r"""Manual check (not part of run_all.py): MiniMax H3 Image in Fill Selection with a text, for the two buttons "Edit what's
there" and "Add something new" (docs/plan-minimax-h3-image.md, last section; user 15.12.: "im endeffekt brauchen wir auch
hier edit whats there und add something new", "Ja, bauen").

MiniMax has no Fill in PxC: the one of live_fill_blend_g85 (model_blend) is added only inside this process. Every way runs
through the real bridge with the window's request, on cases of probe P3 (12.12.) the user rated for the other models:

    Edit what's there (e0b, e1a, e4a, e6a)
        e   as the other models: the sentence unchanged, no mark, the mask follows the object
        em  as e, with the noise mask (SetLatentNoiseMask: only the selection is drawn anew)
    Add something new (d0a, d0b, d4a, d4c)
        a   as Add of the other models: red outline and the Fill sentence, the mask follows the object
        am  as a, with the noise mask
        a3  the way that won without a text (m3): noise mask, the selection grey in <Picture 1>, the outpaint LoRA and its
            sentence, the user's text as "Scene:"
        aq  as a, with Qwen's sentence (bridge.FILL_PROMPT_LARGE, user 15.12.: Fibo's sentence failed, 2 of 4)
        aq8 as aq with Context 80 % instead of 40 %, only d0a (his note: the lamp's light reached beyond the context)
        ap, ap8  as aq, aq8 with his keep sentence "Preserve the rest of the picture." and the shift fix (fill_fix)
        ak, ak8  as aq, aq8 with Claude's "Keep every object and person that is already there." and the shift fix
            (user 15.12.: "ja erhalten ist wichtig ... teste auch deinen satz"; in AQ a person, a fan and a stool vanished)
    As built in PxC since 15.12. (nothing patched, the window's own request with its Context of 50 %)
        neu   "Add something new", the Add cases (the pictures of 15.12. still with the sentence of ak; way v is built since)
        leer  no button, no text, only d4a
    As neu with another sentence, against the red outline that stayed on d4a (user 15.12.: "weiter vorne ein satz im prompt
    steht, desto wichtiger ist er"); one try each, a result with the outline left is kept ("red" in records.json)
        v     "Then remove the red rectangle completely, no red line may remain" right after the place
        h     the same sentences, that one at the very end
        c     no red outline, "in the center of the image, about half as high as the image"

The other ways were run before the build; they set their own Fill sentence or graph inside this process.

    python tests\live_fill_minimax.py prepare --into <folder>     (no GPU: copies the pictures and selections of P3)
    python tests\live_fill_minimax.py run --into <folder> [--ways e em a am a3 aq aq8] [--cases d0a] [--seeds 1] [--dry]
    python tests\live_fill_minimax.py open <folder> [--cases d0a]     (the Add cases as PhotoCraft documents mm-<case>.png)
    python tests\live_fill_minimax.py grab <folder>                  (his selections -> eingabe/<case>-auswahl.png, old kept)
    python tests\live_fill_minimax.py fokus <folder> [--port 8780] (rating page, bewertung.json; V shows e or a)

The GPU run: remind the user first (ComfyUI not in use).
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

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

import live_fill_blend_g85 as G  # noqa: E402
import live_fill_prompt_p3 as P3  # noqa: E402

MK = "minimax"
SOURCES = {"d": ROOT / "data/edit-auswahl/p3-20261212-135647/eingabe", "e": ROOT / "data/edit-auswahl/p3b-20261212/eingabe"}
REPO_INPUT = ROOT / "docs/tests/runs/g85-blend/20261215-minimax-edit-add/eingabe"      # d0 and d4, lossless
CASES = {"edit": ("e0b", "e1a", "e4a", "e6a"), "add": ("d0a", "d0b", "d4a", "d4c")}
WAYS = {"e": "edit", "em": "edit", "a": "add", "am": "add", "a3": "add", "aq": "add", "aq8": "add",
        "ap": "add", "ap8": "add", "ak": "add", "ak8": "add", "neu": "add", "leer": "add", "v": "add", "h": "add", "c": "add"}
_GONE = " Then remove the red {shape} completely, no red line may remain in the result."
_PLACE = "{text} inside the red {shape}, filling it from edge to edge."
_REST = (" Keep every object and person that is already there. Blend it into the scene (light, shadows, perspective)."
         " Do not change anything outside the red {shape}.")
TRY = {"v": _PLACE + _GONE + _REST, "h": _PLACE + _REST + _GONE,
       "c": "{text} in the center of the image, about half as high as the image. Keep every object and person that is already "
            "there. Blend it into the scene (light, shadows, perspective). Do not change anything else."}
BUILT = ("neu", "leer") + tuple(TRY)                  # the window's own request, unchanged; neu and leer without any patch
RED: list[bool] = []                                  # TRY ways: was the outline left in the last result
WAY_CASES = {"aq8": ("d0a",), "ap8": ("d0a",), "leer": ("d4a",)}      # a way only for some cases (ak8 on all: user 15.12. "MiniMax 80 % proben")
QWEN = ("aq", "aq8", "ap", "ap8", "ak", "ak8")       # Qwen's Fill sentence (FILL_PROMPT_LARGE)
CONTEXT = {"aq8": 0.8, "ap8": 0.8, "ak8": 0.8}       # another Context than the window's 40 %
KEEP = {"ap": "Preserve the rest of the picture.", "ap8": "Preserve the rest of the picture.",
        "ak": "Keep every object and person that is already there.",
        "ak8": "Keep every object and person that is already there."}   # added after Qwen's sentence
FIX = ("ap", "ap8", "ak", "ak8")                      # the shift and tone fix of Remove (Request.fill_fix)
MASKED = {"em": "m1", "am": "m1", "a3": "m3"}        # the mask way of live_fill_blend_g85 behind it
BASE = {"em": "e", "am": "a", "a3": "a", "aq8": "aq", "ap": "aq", "ak": "aq", "ap8": "aq8", "ak8": "ak", "v": "neu"}  # what V shows
WAY_INFO = {
    "e": "Edit what's there wie bei den anderen Modellen: dein Satz unverändert, keine Markierung",
    "em": "wie E, mit Rauschmaske: nur die Auswahl wird neu gemalt",
    "a": "Add something new wie bei den anderen Modellen: roter Rahmen und Fill-Satz",
    "am": "wie A, mit Rauschmaske: nur die Auswahl wird neu gemalt",
    "a3": "wie M3: Rauschmaske, Auswahl grau, Outpaint-LoRA, dein Satz hinter „Scene:“",
    "aq": "wie A, mit Qwens Satz: so groß wie der rote Rahmen, von Rand zu Rand",
    "aq8": "wie AQ, mit Context 80 % statt 40 %",
    "ap": "wie AQ, dazu „Preserve the rest of the picture.“ und Versatz-Ausgleich",
    "ap8": "wie AP, mit Context 80 %",
    "ak": "wie AQ, dazu „Keep every object and person that is already there.“ und Versatz-Ausgleich",
    "ak8": "wie AK, mit Context 80 %",
    "neu": "Add something new, wie in PxC eingebaut, Context 50 %",
    "v": "wie NEU, „Then remove the red rectangle completely, no red line may remain“ weit vorne",
    "h": "wie V, dieser Satz ganz am Ende",
    "c": "ohne roten Rahmen: „in the center of the image, about half as high as the image“",
    "leer": "ohne Knopf und ohne Text, wie in PxC eingebaut, Context 50 %",
}


def jobs_of(ways=None, cases=None, seeds: int = 1) -> list[tuple[str, int, str]]:
    """(case, seed index, way), case by case so that the ways of one case stand together."""
    return [(c, s, w) for kind in CASES for c in CASES[kind] if not cases or c in cases
            for s in range(seeds) for w in WAYS if WAYS[w] == kind and (not ways or w in ways)
            and c in WAY_CASES.get(w, (c,))]


def prepare(a) -> int:
    """The small picture, its selection and the outlined one of every case -> eingabe/<case>*.png (bytes kept)."""
    out = Path(a.into).resolve() / "eingabe"
    out.mkdir(parents=True, exist_ok=True)
    for cid in (c for cs in CASES.values() for c in cs):
        key, src = P3.case(cid)[0], SOURCES[cid[0]]
        if not (src / f"{key}-klein.png").exists():      # the other PC: the Add pictures travel in the repo (user 15.12.)
            if cid[0] != "d":
                print(cid, "fehlt auf diesem PC")
                continue
            pic, sel = Image.open(REPO_INPUT / f"{key}.webp"), Image.open(REPO_INPUT / f"{key}-auswahl.png").convert("L")
            icc, pic = pic.info.get("icc_profile"), pic.convert("RGB")
            pic.save(out / f"{cid}.png", **({"icc_profile": icc} if icc else {}))
            sel.save(out / f"{cid}-auswahl.png")
            P3.L.outlined(pic, sel).save(out / f"{cid}-zeigen.png")
            print(cid, P3.case(cid)[1], "(aus dem Repo)")
            continue
        for old, new in ((f"{key}-klein.png", f"{cid}.png"), (f"{key}-klein-auswahl.png", f"{cid}-auswahl.png"),
                         (f"{key}-zeigen.png", f"{cid}-zeigen.png")):
            shutil.copy2(src / old, out / new)
        print(cid, P3.case(cid)[1])
    print(out)
    return 0


DOC_PREFIX = "mm-"


def cmd_open(a) -> int:
    """Every Add case as its own PhotoCraft document (mm-d0a.png ...), so that the user draws a narrower selection per case
    (user 15.12.: "Ich zeichne sie"; his note to d4a: "womöglich war die auswahl hier zu groß")."""
    import live_remove_name as lrn
    out = Path(a.folder).resolve() / "eingabe"
    pc, exchange = lrn.photocraft()
    exchange.mkdir(parents=True, exist_ok=True)
    have = [str(d.get("name", "")) for d in pc.session().get("documents", [])]
    for cid in a.cases or CASES["add"]:
        name = f"{DOC_PREFIX}{cid}.png"
        if any(h.startswith(name[:-4]) for h in have):
            print(f"{name}: schon offen", flush=True)
            continue
        shutil.copy2(out / f"{cid}.png", exchange / name)
        pc.open(name)
        print(f"{name}: {P3.case(cid)[1]}", flush=True)
    return 0


def cmd_grab(a) -> int:
    """The selection of every open mm-<case> document -> eingabe/<case>-auswahl.png and -zeigen.png; the old selection
    stays as <case>-auswahl-alt.png (the first one only)."""
    import numpy as np
    import live_remove_name as lrn
    from pccomfy.bridge import Bridge
    out = Path(a.folder).resolve() / "eingabe"
    pc, exchange = lrn.photocraft()
    br, found = Bridge(pc, None, exchange), 0
    for d in pc.session().get("documents", []):
        name = str(d.get("name", ""))
        cid = name[len(DOC_PREFIX):].split(".")[0]
        if not name.startswith(DOC_PREFIX) or cid not in CASES["add"]:
            continue
        idx = d.get("index")
        pc.activate(idx)
        try:
            _src, mask = br._export(idx, f"grab-{cid}", need_mask=True)
        except Exception as e:      # noqa: BLE001  "no selection": report it, go on with the others
            print(f"{cid}: keine Auswahl ({str(e)[-60:]})", flush=True)
            continue
        finally:
            br._cleanup()
        pic = Image.open(out / f"{cid}.png").convert("RGB")
        mask = mask.convert("L").point(lambda v: 255 if v > 127 else 0)
        share = float((np.asarray(mask) > 127).mean())
        if mask.size != pic.size or not 0 < share < 0.95:
            print(f"{cid}: Auswahl nicht brauchbar ({100 * share:.1f} %, {mask.size} statt {pic.size})", flush=True)
            continue
        old = out / f"{cid}-auswahl.png"
        alt = out / f"{cid}-auswahl-alt.png"
        if not alt.exists():
            shutil.copy2(old, alt)
        before = float((np.asarray(Image.open(alt).convert("L")) > 127).mean())
        mask.save(old)
        P3.L.outlined(pic, mask).save(out / f"{cid}-zeigen.png")
        found += 1
        print(f"{cid}: {100 * share:.1f} % des Bildes (vorher {100 * before:.1f} %)", flush=True)
    print(f"{found} Auswahlen übernommen", flush=True)
    return 0 if found else 1


def fill_request(TS, app, way: str, prompt: str, seed: int):
    """The window's Fill request with the button of the way chosen and a text."""
    from pccomfy.gui_modes import FILL_WAY_ADD, FILL_WAY_EDIT
    if way in BUILT:
        text = "" if way == "leer" else prompt
        TS.window_request(app, MK, "inpaint", text)
        app.v_fill_way.set(FILL_WAY_ADD)
        req = TS.window_request(app, MK, "inpaint", text)
        if not (req.blend_grey and req.fill_fix) or req.context != 0.5 or (req.params.prompt or "").strip() != text:
            raise RuntimeError(f"not the built Fill: context {req.context}, text {req.params.prompt!r}")
        req.variants = 1
        req.params = replace(req.params, seed=seed)
        return req
    edit = WAYS[way] == "edit"
    TS.window_request(app, MK, "inpaint", prompt)        # model and mode first: the switch resets the Fill way
    app.v_fill_way.set(FILL_WAY_EDIT if edit else FILL_WAY_ADD)
    req = TS.window_request(app, MK, "inpaint", prompt)
    if req.fill_plain != edit or (req.params.prompt or "").strip() != prompt:
        raise RuntimeError(f"the window did not take the Fill way (fill_plain {req.fill_plain}, text {req.params.prompt!r})")
    req.variants = 1
    req.fill_object = True                               # "Mask follows object", as Edit of every model and Add of Qwen
    req.fill_flat = way == "a3"                          # the selection goes out covered (patched: grey), no red outline
    req.params = replace(req.params, seed=seed)
    if way in CONTEXT:
        req.context = CONTEXT[way]
    req.fill_fix = way in FIX
    return req


@contextlib.contextmanager
def way_patches(way: str, comfy, context: float):
    """The changes of a way, only inside this process: the noise mask, and for a3 the grey area and the LoRA's sentence."""
    from pccomfy import bridge, imaging
    if way in TRY:
        kept = (bridge.fill_prompt, imaging.outline_left, imaging.mark_outline)
        RED.clear()

        def left(*a, **k):
            RED.append(bool(kept[1](*a, **k)))
            return False                  # no second try, no message: the user sees every result
        bridge.fill_prompt = lambda text, mask, workflow=None: TRY[way].format(text=text.strip().rstrip(".!"),
                                                                               shape=bridge._shape(mask))
        imaging.outline_left = left
        if way == "c":
            imaging.mark_outline = lambda crop, *a, **k: crop
        try:
            yield
        finally:
            bridge.fill_prompt, imaging.outline_left, imaging.mark_outline = kept
        return
    if way in QWEN:
        saved_fp = bridge.fill_prompt
        keep = KEEP.get(way, "")
        bridge.fill_prompt = lambda text, mask, workflow=None: " ".join(x for x in (bridge.FILL_PROMPT_LARGE.format(
            text=text.strip().rstrip(".!"), shape=bridge._shape(mask)), keep) if x)
        try:
            yield
        finally:
            bridge.fill_prompt = saved_fp
        return
    if way not in MASKED:
        yield
        return
    saved = bridge.fill_flat_prompt
    try:
        if way == "a3":
            bridge.fill_flat_prompt = lambda text, ref=False: f"{bridge.MINIMAX_OUTPAINT_PROMPT} Scene: {text.strip()}"
            with G.patched("m3", context), G.noise_mask(comfy, "m3"):
                yield
        else:
            with G.noise_mask(comfy, "m1"):
                yield
    finally:
        bridge.fill_flat_prompt = saved


def graph_facts(graph: dict) -> dict:
    """What a dry run checks in the graph that would be queued."""
    nodes = [n for n in graph.values() if isinstance(n, dict) and "class_type" in n]
    samplers = [n["inputs"] for n in nodes if n["class_type"] == "KSampler"]
    masked = [s for s in samplers if isinstance(s.get("latent_image"), list)
              and graph[s["latent_image"][0]]["class_type"] == "SetLatentNoiseMask"]
    return {"samplers": len(samplers), "masked": len(masked),
            "lora": [n["inputs"].get("lora_name") for n in nodes if n["class_type"].startswith("LoraLoader")]}


@contextlib.contextmanager
def raw_kept(folder: Path, jid: str):
    """Keeps what "Mask follows object" (scribble.change_mask) gets: the photo crop, the model's crop (after the shift fix),
    the base layer mask and where the crop lies -> roh/<jid>-*.png and .json; the user's ways A and B (15.12.: "Rohbilder
    sichern, A+B+D") are then tried on them without the GPU."""
    from pccomfy import scribble
    saved = scribble.change_mask

    def keep(photo, result, sel, reg, canvas, base):
        folder.mkdir(parents=True, exist_ok=True)
        photo.convert("RGB").save(folder / f"{jid}-foto.png")
        result.convert("RGB").save(folder / f"{jid}-modell.png")
        base.convert("L").save(folder / f"{jid}-basis.png")
        (folder / f"{jid}.json").write_text(json.dumps({"sel": [sel.x, sel.y, sel.w, sel.h], "reg": [reg.x, reg.y, reg.w, reg.h],
                                                        "canvas": list(canvas)}), encoding="utf-8")
        return saved(photo, result, sel, reg, canvas, base)
    scribble.change_mask = keep
    try:
        yield
    finally:
        scribble.change_mask = saved


def run(a) -> int:
    out = Path(a.into).resolve()
    if not (out / "eingabe").is_dir():
        sys.exit(f"Keine Eingaben in {out}: zuerst prepare.")
    os.environ.setdefault("PCCOMFY_HOME", tempfile.mkdtemp(prefix="pccomfy-minimax-fill-"))   # never the user's settings
    import live_teststrecke as TS          # noqa: E402
    import test_reference_mode as T        # noqa: E402
    if not TS.comfy_up():
        sys.exit("ComfyUI is not running; the run (also --dry) reads its model lists.")
    real = TS.ComfyUI(TS.URL)
    app = TS.base.make_app(TS.URL)
    app.inv = TS.make_inventory(real)
    real.name_fixer = app.inv.apply_names    # as the window: our file name -> the one ComfyUI lists (PC B: MiniMax w4a8)
    rf = out / "records.json"
    recs = json.loads(rf.read_text(encoding="utf-8")) if rf.exists() else {}
    jobs, failed, t0 = jobs_of(a.ways, a.cases, a.seeds), 0, time.time()
    if not a.dry:
        (out / "bilder").mkdir(exist_ok=True)
    for i, (cid, s, way) in enumerate(jobs, 1):
        jid = f"{cid}-s{s + 1}~{way}"
        if jid in recs and "error" not in recs[jid] and not a.dry:
            continue
        prompt = "" if way == "leer" else P3.case(cid)[1]
        pic = Image.open(out / "eingabe" / f"{cid}.png")
        icc, pic = pic.info.get("icc_profile"), pic.convert("RGB")
        sel = Image.open(out / "eingabe" / f"{cid}-auswahl.png").convert("L")
        comfy, t1 = (T.FakeComfy() if a.dry else real), time.time()
        try:
            with G.model_blend(MK, MASKED.get(way, "m1")):       # the graph: with the outpaint LoRA for m3, else Edit
                req = fill_request(TS, app, way, prompt, TS.SEED + s)
                with way_patches(way, comfy, req.context), raw_kept(out / "roh", jid):
                    res, info = TS.run_one(comfy, req, pic, sel)
        except Exception as e:                   # noqa: BLE001  one failing run must not stop the round
            failed += 1
            print(f"{i}/{len(jobs)} {jid}: FAILED {type(e).__name__}: {e}", flush=True)
            if not a.dry:
                recs[jid] = {"case": cid, "way": way, "error": f"{type(e).__name__}: {e}"}
                rf.write_text(json.dumps(recs, indent=1, ensure_ascii=False), encoding="utf-8")
            continue
        sent = info.get("prompt", "")
        if a.dry:
            print(f"{i}/{len(jobs)} {jid}: dry · {info.get('size')} · {[graph_facts(g) for g in comfy.graphs]} · {sent!r}", flush=True)
            continue
        res.save(out / "bilder" / f"{jid}.png", **({"icc_profile": icc} if icc else {}))
        recs[jid] = {"case": cid, "way": way, "model": MK, "seed": TS.SEED + s, "prompt": prompt, "sent": sent,
                     "gen": info.get("size"), "seconds": round(time.time() - t1, 1), **({"red": any(RED)} if way in TRY else {})}
        rf.write_text(json.dumps(recs, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"{i}/{len(jobs)} {jid}: {recs[jid]['seconds']} s{' · ROT' if recs[jid].get('red') else ''}", flush=True)
    app.root.destroy()
    print(f"\n{'DRY: ' if a.dry else ''}{len(jobs)} Läufe in {(time.time() - t0) / 60:.1f} min, {failed} fehlgeschlagen", flush=True)
    return failed


def focus_data(out: Path) -> dict:
    """Every picture once, the ways of a case together; V shows the same case and seed without the noise mask."""
    recs = json.loads((out / "records.json").read_text(encoding="utf-8"))
    rated = json.loads((out / "bewertung.json").read_text(encoding="utf-8")) if (out / "bewertung.json").exists() else {}
    items = []
    for jid, r in recs.items():
        if "error" in r or not (out / "bilder" / f"{jid}.png").exists():
            continue
        cid, way = r["case"], r["way"]
        if way == "a3":          # out (user 15.12.: Add and Edit must keep the picture, the selection must not be covered)
            continue
        key, prompt, kind = P3.case(cid)
        rj, refit = f"{jid.rsplit('~', 1)[0]}~{BASE.get(way, '')}", None
        if way in BASE and (out / "bilder" / f"{rj}.png").exists():
            rr = rated.get(rj, {})
            refit = {"src": f"bilder/{rj}.png", "wahl": rr.get("wahl", ""), "fehler": rr.get("fehler", [])}
        items.append({"id": jid, "src": f"bilder/{jid}.png", "orig": f"eingabe/{cid}-zeigen.png",
                      "head": f"{cid} · {kind}: „{prompt}“", "model": f"MiniMax H3 Image · Weg {way.upper()}",
                      "what": WAY_INFO[way], "ref": refit,
                      "extra": f"Auswahl: {(P3.PICTURES_B if cid in P3.CASES_B else P3.PICTURES).get(key, key)}"})
    return {"items": items, "name": "MiniMax Fill", "refname": "ohne Maske",
            "info": "Edit what's there und Add something new mit MiniMax. Augenmerk: Auftrag erfüllt, abgeschnitten, Naht, "
                    "graue oder rote Reste. V zeigt denselben Fall ohne Rauschmaske (E oder A).",
            "faults": P3.L.FAULTS}


REACH = 0.25        # way A: the object may reach this share of the selection's size past it on each side
FADE = 0.03         # ways A and B: the fade after the object, a share of the crop's shorter side (not to the crop's sides)
STRONG = 60         # way B: a change this strong (0..255, smoothed) is the object, opaque; weaker ones (light, shadow) show
WEAK = 15           # ... in proportion between WEAK and STRONG


def mask_ways(foto, modell, basis, info) -> dict:
    """The layer masks of one result (crop size): H as today (scribble.change_mask: the object opaque, fading to the crop's
    sides), A the object only up to REACH past the selection and a short fade, B only strong changes opaque, light and
    shadow in proportion, a short fade (user 15.12.: "es wird sehr viel vom bild abgedeckt", "Rohbilder sichern, A+B+D")."""
    import numpy as np
    from PIL import ImageFilter
    from pccomfy import imaging, scribble
    sel, reg = imaging.Box(*info["sel"]), imaging.Box(*info["reg"])
    out = {"H": scribble.change_mask(foto, modell, sel, reg, tuple(info["canvas"]), basis).convert("L")}
    a = np.asarray(foto.convert("RGB").resize((reg.w, reg.h))).astype(np.int16)
    b = np.asarray(modell.convert("RGB").resize((reg.w, reg.h))).astype(np.int16)
    side = min(reg.w, reg.h)
    diff = np.asarray(Image.fromarray(np.abs(a - b).max(axis=2).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(max(1.0, side * scribble.CHANGE_BLUR)))).astype(np.float32)
    bx, by = sel.x - reg.x, sel.y - reg.y
    box = (bx, by, bx + sel.w, by + sel.h)
    grow = min(max(3, round(side * scribble.CHANGE_GROW)) | 1, 31)
    fade = max(2, round(side * FADE))
    # today's base mask fades to the crop's sides too (fillmask.crop_fade): A and B keep only its opaque core, the selection
    # with its feather, and give it the same short fade
    core = np.asarray(basis.convert("L").resize((reg.w, reg.h))) >= 250
    if core.mean() > 0.9:      # the crop is the whole picture: the base is opaque everywhere, the selection's box is the core
        core = np.zeros_like(core)
        core[max(0, by):by + sel.h, max(0, bx):bx + sel.w] = True

    def soft(hard: np.ndarray) -> np.ndarray:
        h = Image.fromarray((hard * 255).astype("uint8")).filter(ImageFilter.MaxFilter(grow))
        return np.maximum(np.asarray(h, np.float32), np.asarray(h.filter(ImageFilter.GaussianBlur(fade)), np.float32) * 2.0)

    # A: today's object, cut at REACH past the selection
    obj = scribble._areas_touching(diff > scribble.CHANGE_LEVEL, box)
    rx, ry = round(sel.w * REACH), round(sel.h * REACH)
    lim = np.zeros_like(obj)
    lim[max(0, by - ry):by + sel.h + ry, max(0, bx - rx):bx + sel.w + rx] = True
    out["A"] = Image.fromarray(np.clip(soft(core | (obj & lim)), 0, 255).astype(np.uint8))
    # B: strong changes opaque, weaker ones in proportion (only where they hang on the object), short fade
    strong = scribble._areas_touching(diff > STRONG, box)
    near = scribble._areas_touching(diff > WEAK, box)
    part = np.clip((diff - WEAK) / (STRONG - WEAK), 0, 1) * near * 255
    out["B"] = Image.fromarray(np.clip(np.maximum(soft(core | strong), part), 0, 255).astype(np.uint8))
    return out


def masken(a) -> int:
    """Ways H, A and B on the kept raw crops: roh/vergleich/<jid>-<way>.png (the crop as it would go into the picture) and a
    page vergleich.html to switch between them; prints how much of the crop outside the selection each way changes."""
    import numpy as np
    out = Path(a.folder).resolve()
    raw, cmp_dir = out / "roh", out / "roh" / "vergleich"
    cmp_dir.mkdir(parents=True, exist_ok=True)
    cases = []
    for jf in sorted(raw.glob("*.json")):
        jid = jf.stem
        info = json.loads(jf.read_text(encoding="utf-8"))
        foto, modell = Image.open(raw / f"{jid}-foto.png").convert("RGB"), Image.open(raw / f"{jid}-modell.png").convert("RGB")
        basis = Image.open(raw / f"{jid}-basis.png")
        reg = info["reg"]
        foto = foto.resize((reg[2], reg[3]))
        modell = modell.resize((reg[2], reg[3]), Image.LANCZOS)
        sel = np.zeros((reg[3], reg[2]), bool)
        sx, sy = info["sel"][0] - reg[0], info["sel"][1] - reg[1]
        sel[max(0, sy):sy + info["sel"][3], max(0, sx):sx + info["sel"][2]] = True
        foto.save(cmp_dir / f"{jid}-O.png")
        row = [jid]
        for way, m in mask_ways(foto, modell, basis, info).items():
            Image.composite(modell, foto, m.resize(foto.size)).save(cmp_dir / f"{jid}-{way}.png")
            share = (np.asarray(m.resize(foto.size), np.float32) / 255)[~sel].mean()
            row.append(f"{way} {100 * share:.1f} %")
        print("  ".join(row), flush=True)
        cases.append(jid)
    page = ["<!doctype html><meta charset=utf-8><title>MiniMax Add: Maske H, A, B</title><style>body{background:#222;color:#ddd;"
            "font:14px sans-serif}button{margin:2px;padding:4px 10px}img{max-width:95vw;max-height:85vh}.full img{max-width:none;"
            "max-height:none}</style><p>Tasten 1 Original, 2 H (heute), 3 A (Reichweite), 4 B (nur das Objekt deckend); F = 100 %.</p>"]
    for jid in cases:
        page.append(f"<h3>{jid}</h3><div class=c data-id='{jid}'>" + "".join(
            f"<button onclick=\"show(this,'{w}')\">{w}</button>" for w in "OHAB") + f"<br><img src='vergleich/{jid}-H.png'></div>")
    page.append("<script>let cur=null;function show(b,w){const d=b.parentNode;cur=d;d.querySelector('img').src='vergleich/'+"
                "d.dataset.id+'-'+w+'.png'}document.querySelectorAll('.c').forEach(d=>d.onmouseenter=()=>cur=d);"
                "document.onkeydown=e=>{if(!cur)return;const k={'1':'O','2':'H','3':'A','4':'B'}[e.key];if(k)cur.querySelector('img')"
                ".src='vergleich/'+cur.dataset.id+'-'+k+'.png';if(e.key=='f')cur.classList.toggle('full')}</script>")
    (raw / "vergleich.html").write_text("".join(page), encoding="utf-8")
    print((raw / "vergleich.html").as_uri())
    return 0


def fokus(a) -> int:
    out = Path(a.folder).resolve()
    P3.focus_data = lambda _o, _v, _r: focus_data(out)
    page = P3.write_focus_page(out, "minimax-fill", "")
    P3.L.write_rate_page = lambda _o: page
    a.only, a.cases = None, None
    return P3.L.cmd_rate(a)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare", help="copy the pictures and selections of probe P3")
    p.add_argument("--into", required=True)
    r = sub.add_parser("run")
    r.add_argument("--into", required=True)
    r.add_argument("--dry", action="store_true", help="fake ComfyUI, nothing queued, nothing written")
    r.add_argument("--ways", nargs="*", choices=list(WAYS))
    r.add_argument("--cases", nargs="*", choices=[c for cs in CASES.values() for c in cs])
    r.add_argument("--seeds", type=int, default=1)
    f = sub.add_parser("fokus", help="rating page: every picture, V shows the way without the noise mask")
    f.add_argument("folder")
    f.add_argument("--port", type=int, default=8780)
    f.add_argument("--no-open", action="store_true")
    o = sub.add_parser("open", help="the Add cases as PhotoCraft documents, to draw narrower selections")
    o.add_argument("folder")
    o.add_argument("--cases", nargs="*", choices=CASES["add"])
    g = sub.add_parser("grab", help="read the selections of the open mm-<case> documents")
    g.add_argument("folder")
    mk = sub.add_parser("masken", help="ways H, A, B of the layer mask on the kept raw crops (no GPU)")
    mk.add_argument("folder")
    a = ap.parse_args(argv)
    return {"prepare": prepare, "run": run, "fokus": fokus, "open": cmd_open, "grab": cmd_grab, "masken": masken}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
