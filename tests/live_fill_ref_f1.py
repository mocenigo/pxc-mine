r"""Manual check (not part of run_all.py): probe F1, Fill Selection "Edit what's there" with a reference image, way E1
against today for Qwen Image 2.1, Flux 2 and Flux 3 (user 14.12.: "machen wir F1 erstmal nur mit dem beispiel das ich
gerade getestet habe"; Ideogram 4.6 runs E1 since 14.12., docs/plan/ideogram-46.md, round 2).

    heute  the window's request as it is: the red outline and the reference sentence (FILL_REF_PROMPT, Flux 3 P2)
    e1     the same request with Request.fill_edit_ref on: the bridge's real way E1 (no mark, his sentence as it is,
           the soft Fill mask, way C), exactly what the window would run once the model gets Mode.fill_edit_ref

The case comes from `live_ideogram_fill_ref.py take` (his open PhotoCraft document with its selection, eingabe\t0*)
plus faelle.json in the folder: {"t0": {"prompt": "...", "ref": "<file in refs\>", "what": "..."}}. The sentence names
the images the Ideogram way ("image 2"); every model gets it in its own tags (refslots.to_style, as the window sends it).

    python tests\live_fill_ref_f1.py run --into <folder> [--models qwen flux2 flux3] [--ways heute e1] [--dry]
    python tests\live_fill_ref_f1.py fokus <folder> [--big e1] [--ref heute] [--models ...] [--seeds 2] [--port 8779]
    python tests\live_fill_ref_f1.py gather --into <new folder> <folder>=<case name> ...   (one rating folder)

MiniMax H3 Image (user 15.12.: "Ja, vorbereiten"; the window offers it since the rating, ways "beides" and "neu" for Add):
way "neu" is what the window would run once it does: "Edit what's there" = way E1, "Add something new" (cases with
"kind": "add") = the sentence of way V (bridge.FILL_PROMPT_MINIMAX) with the red outline. 12 cases, 1 seed:

    python tests\live_fill_ref_f1.py prepare --into <folder>       (no GPU: k1-k4, t0-t6 of data\ideogram-ref\runde2, the vase)
    python tests\live_fill_ref_f1.py run --into <folder> --models minimax --ways neu --seeds 1 [--dry]
    python tests\live_fill_ref_f1.py fokus <folder> --big neu --models minimax --seeds 1

The GPU run: remind the user first (ComfyUI not in use).
"""
from __future__ import annotations

import argparse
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

MODELS = ("qwen", "flux2", "flux3")
ALL_MODELS = MODELS + ("ideogram46", "minimax")      # Ideogram 4.6 runs E1 in the window already (README pictures, user 14.12.)
WAYS = ("heute", "e1", "neu", "satz", "beide", "beides")      # beides = BOTH and LEAD together (user 15.12.: "Ja, rechnen")
# way "satz" (user 15.12.: "Ja, nachrechnen"): with "neu" MiniMax gave back the reference picture itself in 4 of 7 edits (t2-t5);
# the same with a sentence around his text that says which picture is edited
LEAD = "Edit <Picture 1>: {text} Keep everything else in <Picture 1> unchanged."
# way "beide" (user 15.12.: "du musst immer beide bilder nennen bei image edit"): as "neu", his text names both pictures
BOTH = {"t0": "Change his jacket in image 1 to the plaid pattern of the scarf in image 2.",
        "t1": "Paint the car in image 1 in the blue of the mug in image 2.",
        "t2": "Replace the telephone in image 1 with the chrome kettle from image 2.",
        "t3": "Replace the sofa in image 1 with the armchair from image 2.",
        "t4": "Make the car in image 1 the green of the armchair in image 2.",
        "t5": "Make the coffee tables in image 1 the colour of the wooden chair in image 2.",
        "t6": "Replace the pendant lamp in image 1 with the lamp from image 2."}
DEFAULT_WAYS = ("heute", "e1")
SEEDS = 2


def cases(out: Path) -> dict:
    return json.loads((out / "faelle.json").read_text(encoding="utf-8"))


def request(TS, app, mk: str, text: str, ref: Image.Image, seed: int, way: str, mp: float = 0.0, kind: str = "edit"):
    """The window's Fill request for model mk with the button of the case chosen and one reference image."""
    from pccomfy import models, refslots
    from pccomfy.gui_modes import FILL_WAY_ADD, FILL_WAY_EDIT
    add = kind == "add"
    m = models.BY_KEY[mk]
    prompt = refslots.to_style(text, m.tag_style or "")
    TS.window_request(app, mk, "inpaint", prompt)          # the model and mode first: the switch resets the Fill way
    app.v_fill_way.set(FILL_WAY_ADD if add else FILL_WAY_EDIT)
    req = TS.window_request(app, mk, "inpaint", prompt)
    if req.fill_plain == add:
        raise RuntimeError(f"{mk}: the window did not take the button of the case ({kind}, fill_plain {req.fill_plain})")
    req.variants = 1
    req.params = replace(req.params, seed=seed)
    req.refs, req.ref_side, req.tag_style = [ref], m.ref_side, m.tag_style or ""
    req.fill_edit_ref = way in ("e1", "neu", "satz", "beide", "beides") and not add
    if mp:                               # "Send selection in original size, up to <mp> MP" ticked
        req.native, req.native_mp = True, mp
    return req


def run(a) -> int:
    out = Path(a.into).resolve()
    os.environ.setdefault("PCCOMFY_HOME", tempfile.mkdtemp(prefix="pccomfy-f1-"))   # never the user's settings
    import live_teststrecke as TS          # noqa: E402
    import test_reference_mode as T        # noqa: E402
    if not TS.comfy_up():
        sys.exit("ComfyUI is not running; the run (also --dry) reads its model lists.")
    real = TS.ComfyUI(TS.URL)
    app = TS.base.make_app(TS.URL)
    app.inv = TS.make_inventory(real)
    real.name_fixer = app.inv.apply_names    # as the window: our file name -> the one ComfyUI lists
    if "neu" in (a.ways or ()):              # MiniMax "Add something new": its own sentence (way V), not FILL_REF_PROMPT
        from pccomfy import bridge
        kept = bridge.fill_ref_prompt
        bridge.fill_ref_prompt = lambda text, mask, wf=None: (bridge.fill_prompt if "minimax" in str(wf) else kept)(text, mask, wf)
    from pccomfy import bridge as B
    B_e1 = B.fill_e1_prompt
    e1_text = lambda text, wf=None: B_e1(text)      # noqa: E731  the bare sentence; the window itself sends way "beides" since 15.12.
    (out / "bilder").mkdir(parents=True, exist_ok=True)
    rf = out / "records.json"
    recs = json.loads(rf.read_text(encoding="utf-8")) if rf.exists() else {}
    cs = cases(out)
    jobs = [(mk, w, cid, s) for mk in (a.models or MODELS) for cid in cs if not a.cases or cid in a.cases for s in range(a.seeds) for w in (a.ways or DEFAULT_WAYS)]
    failed, t0 = 0, time.time()
    for i, (mk, way, cid, s) in enumerate(jobs, 1):
        jid = f"{cid}-s{s + 1}~{mk}-{way}" + (f"-{a.mp:g}mp" if a.mp else "") + (f"-{a.suffix}" if a.suffix else "")
        if jid in recs and "error" not in recs[jid] and not a.dry:
            continue
        c = dict(cs[cid], prompt=BOTH[cid]) if way in ("beide", "beides") else cs[cid]
        pic = Image.open(out / "eingabe" / f"{cid}.png").convert("RGB")
        sel = Image.open(out / "eingabe" / f"{cid}-auswahl.png").convert("L")
        if not (out / "eingabe" / f"{cid}-ref.png").exists():
            Image.open(out / "refs" / c["ref"]).save(out / "eingabe" / f"{cid}-ref.png")   # the rating page serves eingabe\ only
        ref = Image.open(out / "refs" / c["ref"])
        ref = ref.convert("RGBA") if "A" in ref.getbands() else ref.convert("RGB")
        comfy = T.FakeComfy() if a.dry else real
        t1 = time.time()
        B.fill_e1_prompt = (lambda text, wf=None: LEAD.format(text=e1_text(text))) if way in ("satz", "beides") else e1_text
        try:
            req = request(TS, app, mk, c["prompt"], ref, TS.SEED + s, way, a.mp, c.get("kind", "edit"))
            res, info = TS.run_one(comfy, req, pic, sel)
        except Exception as e:                   # noqa: BLE001  one failing run must not stop the round
            failed += 1
            recs[jid] = {"case": cid, "model": mk, "way": way, "error": f"{type(e).__name__}: {e}"}
            if not a.dry:
                rf.write_text(json.dumps(recs, indent=1, ensure_ascii=False), encoding="utf-8")
            print(f"{i}/{len(jobs)} {jid}: FAILED {recs[jid]['error']}", flush=True)
            continue
        sent = info.get("prompt", "")
        if a.dry:
            print(f"{i}/{len(jobs)} {jid}: dry · fill_plain {req.fill_plain} · fill_edit_ref {req.fill_edit_ref} · "
                  f"fill_object {req.fill_object} · {len(comfy.graphs)} graph(s) · {sent[:150]!r}", flush=True)
            continue
        icc = Image.open(out / "eingabe" / f"{cid}.png").info.get("icc_profile")
        res.save(out / "bilder" / f"{jid}.png", **({"icc_profile": icc} if icc else {}))
        recs[jid] = {"case": cid, "model": mk, "way": way, "seed": TS.SEED + s, "prompt": c["prompt"], "sent": sent,
                     "fill_object": req.fill_object, "mp": a.mp, "size": info.get("size"), "seconds": round(time.time() - t1, 1)}
        rf.write_text(json.dumps(recs, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"{i}/{len(jobs)} {jid}: {recs[jid]['seconds']} s", flush=True)
    app.root.destroy()
    print(f"\n{'DRY: ' if a.dry else ''}{len(jobs)} Läufe in {(time.time() - t0) / 60:.1f} min, {failed} fehlgeschlagen",
          flush=True)
    return failed


def focus_data(out: Path, big: str = "e1", refs=("heute",), models=MODELS, seeds: int = SEEDS, info: str = "") -> dict:
    """Items for the rating page: way/suffix `big` shown large, V shows the first of `refs` that exists."""
    import live_edit_selection as L
    from pccomfy import models as M
    recs = json.loads((out / "records.json").read_text(encoding="utf-8"))
    rated = json.loads((out / "bewertung.json").read_text(encoding="utf-8")) if (out / "bewertung.json").exists() else {}
    items = []
    for cid, c in cases(out).items():
        sel = Image.open(out / "eingabe" / f"{cid}-auswahl.png").convert("L")
        for mk in models:
            for s in range(seeds):
                jid = f"{cid}-s{s + 1}~{mk}-{big}"
                if "error" in recs.get(jid, {"error": 1}) or not (out / "bilder" / f"{jid}.png").exists():
                    continue
                refit = None
                rj = next((f"{cid}-s{s + 1}~{mk}-{r}" for r in refs if (out / "bilder" / f"{cid}-s{s + 1}~{mk}-{r}.png").exists()), None)
                if rj:
                    rr = rated.get(rj, {})
                    refit = {"src": f"bilder/{rj}.png", "wahl": rr.get("wahl", ""), "fehler": rr.get("fehler", [])}
                size = recs[jid].get("size") or ()
                items.append({"id": jid, "src": f"bilder/{jid}.png", "orig": f"eingabe/{cid}-zeigen.png",
                              "box": list(sel.point(lambda v: 255 if v >= 128 else 0).getbbox() or ()),
                              "size": list(sel.size), "refobj": f"eingabe/{cid}-ref.png",
                              "head": f"{cid} · „{recs[jid].get('prompt') or c['prompt']}“", "model": f"{M.BY_KEY[mk].label} · Seed {s + 1}",
                              "what": c.get("what", ""), "ref": refit, "extra": "×".join(map(str, size)) + " px gesendet" if size else ""})
    return {"items": items, "name": big.upper(), "refname": "/".join(refs).upper(),
            "info": info or f"{big}: groß; V zeigt {' bzw. '.join(refs)} (dasselbe Modell, derselbe Seed). Augenmerk: Schärfe bei 100 % (Z), Naht, Versatz.",
            "faults": L.FAULTS}


def fokus(a) -> int:
    import live_edit_selection as L
    import live_fill_prompt_p3 as P3m
    import live_ideogram_fill_ref as I
    out = Path(a.folder).resolve()
    P3m.focus_data = lambda _o, _v, _r: focus_data(out, a.big, a.ref, a.models or MODELS, a.seeds, a.info)
    page = P3m.write_focus_page(out, a.big, a.ref[0])
    page.write_text(page.read_text(encoding="utf-8").replace("</body>", I.REF_BOX + "</body>"), encoding="utf-8")
    L.write_rate_page = lambda _o: page
    a.only, a.cases = None, None
    return L.cmd_rate(a)


def prepare(a) -> int:
    """The 12 cases for MiniMax: k1-k4 (add) and t0-t6 (edit) of the Ideogram round 2, his selections, and the vase on the
    table of tests/live_three_ways.py (add). Copies only, no GPU."""
    import shutil
    import live_edit_selection as L
    import live_ideogram_fill_ref as I
    import live_three_ways as W
    out, src, vase = Path(a.into).resolve(), ROOT / "data/ideogram-ref/runde2", ROOT / "data/drei-wege"
    for sub in ("eingabe", "refs"):
        (out / sub).mkdir(parents=True, exist_ok=True)
    fc = {k: {"prompt": v[3], "what": v[5], "kind": "add"} for k, v in I.CASES.items()}
    fc["vase"] = {"prompt": W.CASES["tisch"]["add"], "what": "Vase mit Mohn auf den Tisch", "kind": "add"}
    fc.update({k: {"prompt": c["prompt"], "what": c["what"], "kind": "edit"} for k, c in cases(src).items()})
    for cid, c in fc.items():
        c["ref"] = f"{cid}-ref.png"
        if cid == "vase":
            shutil.copy2(vase / "bild.png", out / "eingabe/vase.png")
            shutil.copy2(vase / "tisch-auswahl.png", out / "eingabe/vase-auswahl.png")
            shutil.copy2(vase / "referenz.png", out / "eingabe/vase-ref.png")
            L.outlined(Image.open(vase / "bild.png").convert("RGB"), Image.open(vase / "tisch-auswahl.png").convert("L")).save(
                out / "eingabe/vase-zeigen.png")
        else:
            for end in ("", "-auswahl", "-zeigen", "-ref"):
                shutil.copy2(src / "eingabe" / f"{cid}{end}.png", out / "eingabe" / f"{cid}{end}.png")
        shutil.copy2(out / "eingabe" / c["ref"], out / "refs" / c["ref"])
        print(f"{cid} · {c['kind']} · {c['prompt']}")
    (out / "faelle.json").write_text(json.dumps(fc, indent=1, ensure_ascii=False), encoding="utf-8")
    print(out)
    return 0


def gather(a) -> int:
    """Put cases of several folders into one rating folder: <folder>=<name> renames the folder's case t0 to <name>."""
    import shutil
    out = Path(a.into).resolve()
    for sub in ("eingabe", "refs", "bilder"):
        (out / sub).mkdir(parents=True, exist_ok=True)
    fc = cases(out) if (out / "faelle.json").exists() else {}
    rf = out / "records.json"
    recs = json.loads(rf.read_text(encoding="utf-8")) if rf.exists() else {}
    for spec in a.sources:
        src, name = spec.rsplit("=", 1)
        src = Path(src).resolve()
        for cid, c in cases(src).items():
            new = name if len(cases(src)) == 1 else f"{name}-{cid}"
            fc[new] = dict(c, ref=f"{new}-ref.png")
            shutil.copy2(src / "refs" / c["ref"], out / "refs" / f"{new}-ref.png")
            for f in (src / "eingabe").glob(f"{cid}*.png"):
                shutil.copy2(f, out / "eingabe" / (new + f.name[len(cid):]))
            for f in (src / "bilder").glob(f"{cid}-*.png"):
                shutil.copy2(f, out / "bilder" / (new + f.name[len(cid):]))
            for jid, r in json.loads((src / "records.json").read_text(encoding="utf-8")).items():
                if jid.startswith(f"{cid}-"):
                    recs[new + jid[len(cid):]] = dict(r, case=new)
        print(f"{src.name} → {name}")
    (out / "faelle.json").write_text(json.dumps(fc, indent=1, ensure_ascii=False), encoding="utf-8")
    rf.write_text(json.dumps(recs, indent=1, ensure_ascii=False), encoding="utf-8")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--into", required=True)
    r.add_argument("--dry", action="store_true", help="fake ComfyUI, nothing queued, nothing written")
    r.add_argument("--models", nargs="*", choices=list(ALL_MODELS))
    r.add_argument("--ways", nargs="*", choices=list(WAYS))
    r.add_argument("--seeds", type=int, default=SEEDS)
    r.add_argument("--mp", type=float, default=0.0, help="Send selection in original size up to this many MP (0 = off)")
    r.add_argument("--cases", nargs="*")
    r.add_argument("--suffix", default="", help="a name added to every picture, e.g. \"fix\" for a run after a code change")
    f = sub.add_parser("fokus", help="one way big, V another, G/F/S rate and go on")
    f.add_argument("folder")
    f.add_argument("--big", default="e1", help="way and suffix shown large, e.g. e1-4mp")
    f.add_argument("--ref", nargs="+", default=["heute"], help="what V shows: the first that exists, e.g. e1-fix e1")
    f.add_argument("--models", nargs="*", choices=list(ALL_MODELS))
    f.add_argument("--seeds", type=int, default=SEEDS)
    f.add_argument("--info", default="", help="the line \"Was ... prüft\" on the page, e.g. what G/F/S mean here")
    pr = sub.add_parser("prepare", help="the 12 cases for MiniMax (no GPU)")
    pr.add_argument("--into", required=True)
    g = sub.add_parser("gather", help="cases of several folders into one rating folder")
    g.add_argument("--into", required=True)
    g.add_argument("sources", nargs="+", help="<folder>=<case name>")
    f.add_argument("--port", type=int, default=8779)
    f.add_argument("--no-open", action="store_true")
    a = ap.parse_args(argv)
    return {"run": run, "fokus": fokus, "gather": gather, "prepare": prepare}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
