r"""Manual check (not part of run_all.py): "One picture, three ways" for the README and Reddit (user 15.12.: "machen wir"): the same
selection with Fill Selection "Add something new" (a vase from a reference image), "Edit what's there" and an empty prompt.
The photos are his (table, vase); every run is the window's own request with factory settings through the real bridge.

    python tests\live_three_ways.py run --into <folder> --picture <photo> --ref <photo> [--models ...] [--seeds 2] [--dry]
    python tests\live_three_ways.py page <folder>        (numbered pictures to choose from: wahl.html)

The GPU run: remind the user first (ComfyUI not in use).
"""
import argparse
import html
import json
import os
import sys
import tempfile
import time
from dataclasses import replace
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
MODELS = ("ideogram46", "qwen")
# selection as parts of the picture (left, top, right, bottom) and the text of each way
CASES = {
    "hocker": {"box": (0.42, 0.40, 0.62, 0.97), "add": "Place the vase with the red poppies from image 2 on the stool in image 1.",
               "edit": "Replace the stool with a red velvet armchair.", "leer": ""},
    "tisch": {"box": (0.11, 0.28, 0.88, 0.97), "add": "Place the vase with the red poppies from image 2 on the table in image 1.",
              "edit": "Make the tabletop white marble.", "leer": ""},
}
WAYS = ("add", "edit", "leer")


def request(TS, app, mk, way, text, ref, seed):
    """The window's request; the reference goes into the window's own slot, only for Add."""
    from pccomfy import models, refslots
    from pccomfy.gui_modes import FILL_WAY_ADD, FILL_WAY_EDIT
    prompt = refslots.to_style(text, models.BY_KEY[mk].tag_style or "")
    app._refs_ensure()
    app.refslots.items.clear()
    TS.window_request(app, mk, "inpaint", prompt)          # model and mode first: the switch resets the Fill way
    app.v_fill_way.set(FILL_WAY_EDIT if way == "edit" else FILL_WAY_ADD)
    if way == "add":
        app.refslots.add(ref, "vase")
    req = TS.window_request(app, mk, "inpaint", prompt)
    if req.fill_plain != (way == "edit") or (req.params.prompt or "").strip() != prompt or len(req.refs or []) != (way == "add"):
        raise RuntimeError(f"not the request of {way}: fill_plain {req.fill_plain}, refs {len(req.refs or [])}, text {req.params.prompt!r}")
    req.variants = 1
    req.params = replace(req.params, seed=seed)
    return req


def run(a) -> int:
    out = Path(a.into).resolve()
    os.environ.setdefault("PCCOMFY_HOME", tempfile.mkdtemp(prefix="pccomfy-three-"))   # never the user's settings
    import live_teststrecke as TS
    import test_reference_mode as T
    if not TS.comfy_up():
        sys.exit("ComfyUI is not running")
    real = TS.ComfyUI(TS.URL)
    app = TS.base.make_app(TS.URL)
    app.inv = TS.make_inventory(real)
    real.name_fixer = app.inv.apply_names
    pic, ref = TS.load(Path(a.picture)), TS.load(Path(a.ref))
    ref.thumbnail((2048, 2048))
    (out / "bilder").mkdir(parents=True, exist_ok=True)
    pic.save(out / "bild.png")
    ref.save(out / "referenz.png")
    rf = out / "records.json"
    recs = json.loads(rf.read_text(encoding="utf-8")) if rf.exists() else {}
    jobs = [(m, c, w, s) for m in a.models for c in a.cases for w in WAYS for s in range(a.seeds)]
    failed, t0 = 0, time.time()
    for i, (mk, cid, way, s) in enumerate(jobs, 1):
        jid = f"{cid}-{way}-{mk}-s{s + 1}"
        if jid in recs and "error" not in recs[jid] and not a.dry:
            continue
        x0, y0, x1, y1 = CASES[cid]["box"]
        sel = Image.new("L", pic.size, 0)
        ImageDraw.Draw(sel).rectangle((x0 * pic.width, y0 * pic.height, x1 * pic.width, y1 * pic.height), fill=255)
        sel.save(out / f"{cid}-auswahl.png")
        t1 = time.time()
        try:
            req = request(TS, app, mk, way, CASES[cid][way], ref, TS.SEED + s)
            res, info = TS.run_one(T.FakeComfy() if a.dry else real, req, pic, sel)
        except Exception as e:                   # noqa: BLE001  one failing run must not stop the round
            failed += 1
            print(f"{i}/{len(jobs)} {jid}: FAILED {type(e).__name__}: {e}", flush=True)
            if not a.dry:
                recs[jid] = {"error": f"{type(e).__name__}: {e}"}
            continue
        if a.dry:
            print(f"{i}/{len(jobs)} {jid}: dry, context {req.context}, size {info.get('size')}, sent {info.get('prompt', '')[:160]!r}", flush=True)
            continue
        res.save(out / "bilder" / f"{jid}.png")
        recs[jid] = {"case": cid, "way": way, "model": mk, "seed": TS.SEED + s, "prompt": CASES[cid][way],
                     "sent": info.get("prompt", ""), "context": req.context, "seconds": round(time.time() - t1, 1)}
        rf.write_text(json.dumps(recs, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"{i}/{len(jobs)} {jid}: {recs[jid]['seconds']} s", flush=True)
    app.root.destroy()
    print(f"\nDONE {len(jobs)} runs in {(time.time() - t0) / 60:.1f} min, {failed} failed", flush=True)
    return failed


def page(a) -> int:
    """wahl.html: one row per selection, model and way; every picture has a number he can name."""
    out = Path(a.folder)
    recs = json.loads((out / "records.json").read_text(encoding="utf-8"))
    (out / "klein").mkdir(exist_ok=True)

    def small(src: Path, name: str) -> str:
        im = Image.open(src).convert("RGB")
        im.thumbnail((1400, 1400))
        im.save(out / "klein" / name, quality=90)
        return f"klein/{name}"
    body, n = [], 0
    for cid in CASES:
        if not any(r.get("case") == cid for r in recs.values()):
            continue
        im, sel = Image.open(out / "bild.png").convert("RGB"), Image.open(out / f"{cid}-auswahl.png")
        ImageDraw.Draw(im).rectangle(sel.getbbox(), outline=(255, 40, 40), width=max(3, im.width // 200))
        im.save(out / f"{cid}-rahmen.png")
        body.append(f'<h2>Auswahl: {cid}</h2><div class="r"><figure><img src="{small(out / f"{cid}-rahmen.png", cid + ".jpg")}"><figcaption>Auswahl</figcaption></figure>'
                    f'<figure><img src="{small(out / "referenz.png", "ref.jpg")}"><figcaption>Referenz (nur Add)</figcaption></figure></div>')
        for mk in MODELS:
            row = []
            for jid, r in recs.items():
                if r.get("case") == cid and r["model"] == mk:
                    n += 1
                    src = small(out / "bilder" / f"{jid}.png", jid + ".jpg")
                    row.append(f'<figure><a href="bilder/{jid}.png" target="_blank"><img src="{src}"></a><figcaption><b>{n}</b> · {r["way"]} · Seed {r["seed"]}<br>{html.escape(r["prompt"] or "leeres Feld")}</figcaption></figure>')
            if row:
                body.append(f'<h3>{mk}</h3><div class="r">{"".join(row)}</div>')
    (out / "wahl.html").write_text('<!doctype html><meta charset="utf-8"><title>Ein Bild, drei Wege</title><style>body{background:#1e1e1e;color:#eee;font:15px Segoe UI,sans-serif;margin:20px}'
                                   '.r{display:grid;grid-template-columns:repeat(auto-fill,minmax(380px,1fr));gap:12px}figure{margin:0}img{width:100%;max-height:640px;object-fit:contain}b{font-size:20px;color:#378ef0}</style>'
                                   '<h1>Ein Bild, drei Wege</h1>' + "".join(body), encoding="utf-8")
    print(out / "wahl.html")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--into", required=True)
    r.add_argument("--picture", required=True)
    r.add_argument("--ref", required=True)
    r.add_argument("--models", nargs="*", default=list(MODELS), choices=MODELS)
    r.add_argument("--cases", nargs="*", default=list(CASES), choices=list(CASES))
    r.add_argument("--seeds", type=int, default=2)
    r.add_argument("--dry", action="store_true", help="fake ComfyUI, nothing queued")
    p = sub.add_parser("page")
    p.add_argument("folder")
    a = ap.parse_args()
    return {"run": run, "page": page}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
