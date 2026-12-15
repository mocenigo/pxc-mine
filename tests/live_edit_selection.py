r"""Manual check (not part of run_all.py): probe P1 of docs/plan/edit-auswahl.md (Edit image with a selection, way E;
user 11.12.: "du kannst die probe so machen wie vorgeschlagen").

Every Edit model gets the same cases R1-R8, each in two forms, through the plugin's real bridge (Bridge.run, the
window's request with the model's factory settings, seed 1234) against the PhotoCraft simulator:

    A  crop around the selection (Context 0.4, imaging.grow_box), scaled up to base_res² when smaller (full resolution
       for a small thing), the result scaled back and laid in with the soft edge of Fill (fillmask.crop_fade)
    G  the whole picture as today, then only the selection kept (imaging.outer_feather, 2 % of its shorter side)

Each also "ausgeglichen": the model's shift and tone around the selection taken back first (imaging.outside_drift /
tone_offset, as Remove C8), next to "roh". The model's whole output is kept as well (did it change the other goat?).

    python tests\live_edit_selection.py open          (the photos into PhotoCraft as editsel-rNN; he draws the selections)
    python tests\live_edit_selection.py take          (the open editsel pictures with their selections -> a run folder)
    python tests\live_edit_selection.py run --into <folder> [--models qwen flux3] [--cases r1 r4] [--dry]
    python tests\live_edit_selection.py run --boxes --dry    (fixed boxes of the script, fake ComfyUI: checks the code)
    python tests\live_edit_selection.py view <folder>
    python tests\live_edit_selection.py rate <folder>       (rating page with A/B, http://127.0.0.1:8772/, bewertung.json)
    python tests\live_edit_selection.py recompose <folder> [--cases r1 r2a]   (no GPU: A laid back in the shape of the
       selection, <model>-<case>-A-sel.png; P1 showed that crop_fade lets the model's changes through up to the crop's side)
    python tests\live_edit_selection.py snapback <folder> [--cases ...]   (no GPU: A and G laid back like ComfyUI's
       Ideogram46Snapback, <model>-<case>-A-snap.png / -G-snap.png; rate them with --only snap)
    python tests\live_edit_selection.py rate <folder> --only sel --cases r1 r2a   (rate just those cards)

Output: data\edit-auswahl\<time>\ (eingabe\, bilder\, records.json, vergleich.html). The GPU run: remind the user first.
Nothing in the plugin changes.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import sys
import time
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from PIL import Image, ImageDraw, ImageFilter  # noqa: E402

OUT = ROOT / "data" / "edit-auswahl"
PHOTOS = Path(r"C:\programs\testpics magnific\2MP")
DOC = "editsel-"                 # the opened copies: editsel-r1.png, editsel-r2a.png ...
CONTEXT = 0.4
FEATHER_PCT = 2.0
MODELS = ("qwen", "flux2", "flux3", "fibo", "minimax", "ideogram46")

# case: (photo, text, what he selects, risk, fallback box as fractions x0, y0, x1, y1 for --boxes)
CASES = {
    "r1": ("05_full-shot-kid.png", "Turn the goat into a sheep.", "die weiße Ziege (die unauffällige der zwei)",
           "R1 falsches Ziel", (0.45, 0.45, 0.70, 0.95)),
    "r2a": ("05_full-shot-kid.png", "Turn the goat into a horse.", "eng um die braune Ziege rechts",
            "R2 wächst", (0.715, 0.41, 1.0, 0.92)),
    "r2b": ("08_psychological-therapy-support.png", "Give the man a tall top hat.",
            "eng um den Kopf des Mannes hinten in der Mitte", "R2 wächst", (0.36, 0.39, 0.44, 0.50)),
    "r3": ("11_view-modern-construction.png", "Make the truck blue.", "quer durch den vorderen Lkw (nur seine Hälfte)",
           "R3 halbes Objekt", (0.0, 0.40, 0.35, 1.0)),
    "r4": ("09_students-working-study.png", "Turn the paper cup into a red apple.",
           "der linke Becher neben dem Handy (winzig)", "R4 winzig", (0.225, 0.355, 0.275, 0.42)),
    "r5": ("10_trees-growing-forest.png", "Turn the trees into birch trees with white bark.",
           "quer über mehrere Stämme", "R5 Muster am Rand", (0.30, 0.0, 0.70, 0.80)),
    "r6": ("06_happy-family-park.png", "Make it night.", "ein Teil des Bildes (etwa die linke Hälfte)",
           "R6 global", (0.0, 0.0, 0.5, 1.0)),
    "r7": ("06_happy-family-park.png", "Give the child a red baseball cap.", "das kleine Kind links",
           "R7 normal", (0.28, 0.33, 0.52, 0.78)),
}
FORMS = {"A": f"Ausschnitt (Context {CONTEXT}, auf base_res)", "G": "ganzes Bild",
         "F": "Fill Selection mit Prompt, wie heute (Vergleich, Nutzer 11.12.: „A direkt anhängen“)"}


# ---------- the selection from PhotoCraft ----------

def connect_pc():
    from pccomfy import config as cfgmod
    from pccomfy.photocraft import PhotoCraft
    pcc = cfgmod.load()["photocraft"]
    pc = PhotoCraft(pcc["host"], int(pcc["port"]), token_file=pcc["token_file"], headless=False)
    pc.connect()
    ex = Path(pcc["exchange_dir"]).expanduser()
    ex.mkdir(parents=True, exist_ok=True)
    return pc, ex


def cmd_open(a) -> int:
    """Copies of the photos (their own size) into PxC's exchange folder, each opened in PhotoCraft."""
    pc, ex = connect_pc()
    for cid, (name, prompt, what, risk, _b) in CASES.items():
        f = f"{DOC}{cid}.png"
        Image.open(Path(a.images) / name).convert("RGB").save(ex / f)
        pc.open(f)
        print(f"{cid} geöffnet: {f}  ·  {risk}  ·  „{prompt}“  ·  Auswahl: {what}")
    return 0


def cmd_take(a) -> int:
    """The open editsel pictures that hold a selection: picture and selection into a new run folder."""
    from pccomfy.bridge import Bridge
    pc, ex = connect_pc()
    br = Bridge(pc, None, ex)
    out = Path(a.into) if a.into else OUT / time.strftime("%Y%m%d-%H%M%S")
    (out / "eingabe").mkdir(parents=True, exist_ok=True)
    got = 0
    for d in pc.session().get("documents", []):
        m = re.search(re.escape(DOC) + r"(r\d+[ab]?)\b", str(d.get("name", "")))
        if not m or m.group(1) not in CASES:
            continue
        cid = m.group(1)
        pc.activate(d["index"])
        if not pc.document().get("hasSelection"):
            print(f"{cid}: keine Auswahl, übersprungen")
            continue
        pic, mask = br._export(d["index"], f"editsel-{cid}", need_mask=True)
        if mask is None or not mask.convert("L").point(lambda v: 255 if v >= 128 else 0).getbbox():
            print(f"{cid}: leere Auswahl, übersprungen")
            continue
        pic.convert("RGB").save(out / "eingabe" / f"{cid}.png")
        mask.convert("L").save(out / "eingabe" / f"{cid}-auswahl.png")
        got += 1
        print(f"{cid}: {pic.size[0]}x{pic.size[1]}, Auswahl {mask.convert('L').getbbox()}")
    print(f"{got} Fälle in {out}")
    return 0 if got else 1


def boxes_into(out: Path) -> None:
    """--boxes: the fixed boxes of the script as selections (code check without PhotoCraft)."""
    (out / "eingabe").mkdir(parents=True, exist_ok=True)
    for cid, (name, *_r, box) in CASES.items():
        pic = Image.open(PHOTOS / name).convert("RGB")
        w, h = pic.size
        m = Image.new("L", pic.size, 0)
        ImageDraw.Draw(m).ellipse([box[0] * w, box[1] * h, box[2] * w, box[3] * h], fill=255)
        pic.save(out / "eingabe" / f"{cid}.png")
        m.save(out / "eingabe" / f"{cid}-auswahl.png")


# ---------- one case ----------

def hard(mask: Image.Image) -> Image.Image:
    return mask.convert("L").point(lambda v: 255 if v >= 128 else 0)


def take_back(res: Image.Image, ref: Image.Image, sel: Image.Image) -> tuple[Image.Image, dict]:
    """The result with the model's shift and tone around the selection taken back (all three the same size)."""
    from pccomfy import imaging
    fit = imaging.drift_fit(res, ref, sel)
    info = {"drift": fit["state"], "px": round(float(fit.get("px", 0.0)), 2)}
    out = res
    if fit["state"] == "moved":
        out = imaging.undo_drift(out, (fit["cx"], fit["cy"]), res.size)
    tone = imaging.tone_offset(res, ref, sel)
    if tone is not None:
        out = imaging.add_tone(out, tone)
        info["tone"] = [round(float(t), 1) for t in tone]
    return out, info


def form_a(run, req, pic: Image.Image, sel: Image.Image):
    """Form A: (model output, raw result, adjusted result, info)."""
    from pccomfy import fillmask, imaging
    W, H = pic.size
    bbox = imaging.mask_bbox(sel)
    region = imaging.grow_box(bbox, (W, H), CONTEXT)
    crop = pic.crop(region.pil())
    area, base = region.w * region.h, req.base_res
    up = crop
    if area < base * base:                      # a small thing gets the model's full resolution
        k = (base * base / area) ** 0.5
        up = crop.resize((round(region.w * k), round(region.h * k)), Image.LANCZOS)
    req = replace(req, native=False, full_size=False)
    model_out, run_info = run(req, up)
    res = model_out.resize((region.w, region.h), Image.LANCZOS)
    sel_c = sel.crop(region.pil())
    inner = (region.x > 0, region.y > 0, region.x + region.w < W, region.y + region.h < H)
    lm = fillmask.crop_fade(sel_c, imaging.feather_radius(bbox.w, bbox.h, FEATHER_PCT), inner)
    fixed, info = take_back(res, crop, sel_c)
    outs = []
    for r in (res, fixed):
        o = pic.copy()
        o.paste(r, (region.x, region.y), lm)
        outs.append(o)
    full = pic.copy()
    full.paste(res, (region.x, region.y))
    info.update(region=list(region.pil()), sent=list(up.size), size=run_info.get("size"))
    return full, outs[0], outs[1], info


def form_g(run, req, pic: Image.Image, sel: Image.Image):
    """Form G: the whole picture, then only the selection kept."""
    from pccomfy import imaging
    bbox = imaging.mask_bbox(sel)
    model_out, run_info = run(req, pic)
    res = model_out.resize(pic.size, Image.LANCZOS)
    lm = imaging.outer_feather(sel, imaging.feather_radius(bbox.w, bbox.h, FEATHER_PCT))
    fixed, info = take_back(res, pic, sel)
    outs = [Image.composite(r, pic, lm) for r in (res, fixed)]
    info.update(size=run_info.get("size"))
    return res, outs[0], outs[1], info


def form_f(run, req, pic: Image.Image, sel: Image.Image):
    """Form F: today's Fill Selection with the same text (the bridge crops, marks and lays back itself)."""
    res, run_info = run(req, pic, sel)
    return None, res, None, {"drift": "-", "px": 0.0, "size": run_info.get("size")}


# ---------- run ----------

def cmd_run(a) -> int:
    import os
    import tempfile
    if a.boxes:
        out = Path(a.into) if a.into else OUT / (("dry-" if a.dry else "kasten-") + time.strftime("%Y%m%d-%H%M%S"))
        boxes_into(out)
    elif a.into:
        out = Path(a.into)
    else:
        sys.exit("--into <Ordner von take> oder --boxes angeben.")
    out = out.resolve()
    cases = [c for c in (a.cases or CASES) if (out / "eingabe" / f"{c}.png").exists()]
    if not cases:
        sys.exit(f"Keine Fälle in {out / 'eingabe'}.")
    os.environ.setdefault("PCCOMFY_HOME", tempfile.mkdtemp(prefix="pccomfy-editsel-"))   # never the user's settings
    import live_teststrecke as TS          # noqa: E402  (window_request, run_one, free_memory; real ComfyUI allowed)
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
    save = lambda: rf.write_text(json.dumps(recs, indent=1, ensure_ascii=False), encoding="utf-8")  # noqa: E731
    forms = a.forms or ["A", "G"]
    jobs = [(mk, c, f) for mk in (a.models or MODELS) for c in cases for f in forms
            if f != "F" or "inpaint" in TS.models.BY_KEY[mk].modes]
    failed, t0, left, last = 0, time.time(), Left(len(jobs)), None
    for i, (mk, cid, form) in enumerate(jobs, 1):
        jid = f"{mk}-{cid}-{form}"
        if jid in recs and "error" not in recs[jid] and not a.dry:
            continue
        name, prompt, what, risk, _b = CASES[cid]
        pic = Image.open(out / "eingabe" / f"{cid}.png").convert("RGB")
        sel = hard(Image.open(out / "eingabe" / f"{cid}-auswahl.png"))
        comfy = T.FakeComfy() if a.dry else real
        if not a.dry and last is not None and mk != last:
            TS.free_memory(real)
        last = mk
        try:
            req = TS.window_request(app, mk, "inpaint" if form == "F" else "edit", prompt)
            req.variants = 1

            def run(r, im, s=None, comfy=comfy):
                return TS.run_one(comfy, r, im, s)

            t1 = time.time()
            full, raw, fixed, info = {"A": form_a, "G": form_g, "F": form_f}[form](run, req, pic, sel)
        except Exception as e:                   # noqa: BLE001  one failing run must not stop the round
            failed += 1
            recs[jid] = {"model": mk, "case": cid, "form": form, "error": f"{type(e).__name__}: {e}"}
            save()
            print(f"{i}/{len(jobs)} {jid}: FAILED {recs[jid]['error']}", flush=True)
            continue
        for suffix, im in (("modell", full), ("roh", raw), ("ausgl", fixed)):
            if im is not None:
                im.save(out / "bilder" / f"{jid}-{suffix}.png")
        recs[jid] = {"model": mk, "label": TS.models.BY_KEY[mk].label, "case": cid, "form": form, "prompt": prompt,
                     "base_res": req.base_res, "seconds": round(time.time() - t1, 1), **info}
        save()
        print(f"{i}/{len(jobs)} {jid}: {recs[jid]['seconds']} s, Versatz {info['drift']} {info['px']} px"
              + left(i), flush=True)
    app.root.destroy()
    if a.dry:
        print(f"\nDRY: {len(jobs)} Läufe, {failed} fehlgeschlagen")
        if a.boxes and not a.into:
            shutil.rmtree(out, ignore_errors=True)
        return failed
    page = write_view(out)
    print(f"\nDONE in {(time.time() - t0) / 60:.1f} min, {failed} failed\nView: {page.as_uri()}", flush=True)
    return failed


# ---------- view ----------

def outlined(pic: Image.Image, sel: Image.Image) -> Image.Image:
    edge = hard(sel).filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(5))
    return Image.composite(Image.new("RGB", pic.size, (255, 40, 40)), pic, edge)


CSS = """body{background:#1e1e1e;color:#ddd;font:14px Segoe UI,sans-serif;margin:16px}
h2{font-size:17px;margin:28px 0 4px}h3{font-size:14px;margin:12px 0 4px;color:#9cf}.row{display:flex;flex-wrap:wrap;gap:8px}
.cell{width:300px}.cell img{width:300px;cursor:pointer;display:block}.meta{font-size:12px;color:#aaa;margin-top:3px}
.hint{color:#9a9a9a}.err{color:#f77}"""
JS = """document.querySelectorAll('img[data-orig]').forEach(im=>{const r=im.src;
im.addEventListener('click',()=>{im.src=im.src.endsWith(im.dataset.orig)?r:im.dataset.orig;
im.nextElementSibling.querySelector('.st').textContent=im.src.endsWith(im.dataset.orig)?'ORIGINAL':''});});"""


def write_view(out: Path) -> Path:
    """Per case: the original with the selection, then per model A and G, each raw / adjusted / the model's whole output."""
    recs = json.loads((out / "records.json").read_text(encoding="utf-8"))
    parts = []
    for cid, (_n, prompt, what, risk, _b) in CASES.items():
        if not (out / "eingabe" / f"{cid}.png").exists():
            continue
        shown = out / "eingabe" / f"{cid}-zeigen.png"
        if not shown.exists():
            outlined(Image.open(out / "eingabe" / f"{cid}.png").convert("RGB"),
                     Image.open(out / "eingabe" / f"{cid}-auswahl.png")).save(shown)
        rows = [f'<div class="row"><div class="cell"><a href="eingabe/{shown.name}"><img src="eingabe/{shown.name}"></a>'
                f'<div class="meta">Original mit Auswahl</div></div></div>']
        for mk in MODELS:
            cells = []
            for form in FORMS:
                r = recs.get(f"{mk}-{cid}-{form}")
                if r is None:
                    continue
                if "error" in r:
                    cells.append(f'<div class="cell err">{form}: {html.escape(r["error"])}</div>')
                    continue
                tone = f", Ton {r['tone']}" if r.get("tone") else ""
                for suffix, lab in (("roh", "roh"), ("ausgl", f"ausgeglichen ({r['drift']} {r['px']} px{tone})"),
                                    ("modell", "Modell ungeschnitten")):
                    f = f"bilder/{mk}-{cid}-{form}-{suffix}.png"
                    if not (out / f).exists():
                        continue
                    if form == "F":
                        lab = "wie heute"
                    cells.append(f'<div class="cell"><img src="{f}" data-orig="eingabe/{cid}.png" loading=lazy>'
                                 f'<div class="meta"><b>{form}</b> {html.escape(lab)} <b class="st"></b> · '
                                 f'<a href="{f}">100 %</a> · {r["seconds"]} s</div></div>')
            if cells:
                label = next((r["label"] for k, r in recs.items() if k.startswith(mk + "-") and "label" in r), mk)
                rows.append(f"<h3>{html.escape(label)}</h3><div class=\"row\">{''.join(cells)}</div>")
        parts.append(f"<h2>{cid} · {html.escape(risk)}: „{html.escape(prompt)}“ · Auswahl: {html.escape(what)}</h2>"
                     + "".join(rows))
    page = out / "vergleich.html"
    page.write_text(f"<!doctype html><meta charset=utf-8><title>Edit mit Auswahl, Probe P1</title><style>{CSS}</style>"
                    f"<h1>Edit mit Auswahl, Probe P1</h1><p class=hint>A = {FORMS['A']}, G = {FORMS['G']}, F = Fill Selection mit Prompt wie heute (zum Vergleich). "
                    f"Klick aufs Bild: Original / Ergebnis umschalten; „100 %“ öffnet die volle Größe. Fragen je Bild: "
                    f"trifft es, ist der Rand sauber, ist es scharf?</p>{''.join(parts)}<script>{JS}</script>",
                    encoding="utf-8")
    return page


# ---------- rating page (served; every mark saved at once into bewertung.json; user 12.12.) ----------
CARDS = (("A", "ausgl", "A Ausschnitt, ausgeglichen"), ("A", "roh", "A Ausschnitt, roh"),
         ("G", "ausgl", "G ganzes Bild, ausgeglichen"), ("G", "roh", "G ganzes Bild, roh"), ("F", "roh", "F Fill wie heute"),
         ("A", "sel", "A Ausschnitt, nur die Auswahl zurückgesetzt"),
         ("A", "snap", "A Ausschnitt, Snapback"), ("G", "snap", "G ganzes Bild, Snapback"))
SNAP = {"change_threshold": 15.0, "blur": 8.0, "feather": 60.0}   # the defaults of ComfyUI's Ideogram46Snapback
ONLY: set[str] = set()          # rate --only: card suffixes to show (empty = all)
CASES_ONLY: set[str] = set()    # rate --cases
FAULTS = (("1", "Auftrag nicht erfüllt / falsches Ziel"), ("2", "am Auswahlrand abgeschnitten"),
          ("3", "Rand / Naht sichtbar"), ("4", "Versatz / Doppelkontur"), ("5", "unscharf / matschig"),
          ("6", "Farbe / Helligkeit passt nicht"), ("7", "rote Reste / leere Fläche"))
CRITERIA = """<b>Worum es geht:</b> Der Text soll nur innerhalb deiner Auswahl wirken, der Rest bleibt Pixel für Pixel das
Original. Jedes Modell hat je Fall fünf Bilder, die auf drei Arten entstanden sind:
<ul><li><b>A, Ausschnitt</b>: Nur ein Ausschnitt um die Auswahl (mit etwas Rand) geht ans Modell, hochskaliert auf seine
volle Arbeitsgröße; das Ergebnis kommt verkleinert zurück und wird mit weicher Kante nur in der Auswahl eingesetzt.
Frage: wird ein kleines Ding schärfer, sieht das Modell genug Umgebung?</li>
<li><b>G, ganzes Bild</b>: Das ganze Bild geht ans Modell wie bei Edit image heute, danach bleibt nur die Auswahl
(weiche Kante) übrig. Frage: passt es besser zum Bild, weil das Modell alles sieht?</li>
<li><b>F, Fill wie heute</b>: das heutige Fill Selection mit demselben Text (mit seinem Satz „setze etwas ein“ und rotem
Umriss bzw. Kasten bei Flux 3, leerer Fläche bei Ideogram). Der Vergleich: kann Fill das schon?</li></ul>
A und G gibt es je zweimal: <b>roh</b> (wie vom Modell) und <b>ausgeglichen</b> (Verschiebung und Helligkeit des Modells
rund um die Auswahl herausgerechnet). Steht beim Ausgeglichenen „still“ oder „few“, ist es gleich dem rohen.<br>
<b>Der A/B-Schalter</b> auf jeder Karte hat mit Form A nichts zu tun: <b>A: Original</b> zeigt das Foto mit deiner Auswahl
(rot umrandet), <b>B: Ergebnis</b> das Bild. Klick aufs Bild oder die Leertaste über dem Bild schaltet um; so siehst du,
was sich geändert hat. „ungeschnitten“ zeigt, was das Modell im ganzen Ausschnitt bzw. Bild gemacht hat (vor der Maske).
<p style="margin:8px 0 2px"><b>So bewertest du jedes Bild</b> (bei Zweifel mit „100 %“):</p>
<ul><li><b>gut</b>: Auftrag erfüllt, an der richtigen Stelle, kein Fehler sichtbar.</li>
<li><b>gut mit Fehler</b>: brauchbar, aber ein kleiner Fehler; das Fehlerkreuz dazu setzen.</li>
<li><b>schlecht</b>: unbrauchbar (Auftrag verfehlt oder grober Fehler).</li>
<li><b>bestes</b>: je Modell das beste der fünf Bilder (darf leer bleiben, wenn keines taugt).</li></ul>
<b>Je Fall, worauf du achtest</b> (jeder Fall provoziert ein Risiko; dort zählt vor allem das passende Fehlerkreuz):
<ul><li><b>r1, falsches Ziel</b>: Ist die weiße Ziege (deine Auswahl) zum Schaf geworden? Hat das Modell stattdessen die
braune verwandelt, ist in der Auswahl nichts passiert → Kreuz 1. Unter „ungeschnitten“ siehst du, welche es nahm.</li>
<li><b>r2a / r2b, wächst</b>: Pferd bzw. Zylinder sind größer als die enge Auswahl. Wird es am Auswahlrand abgeschnitten
(halber Pferdekopf, Hut ohne Spitze) → Kreuz 2.</li>
<li><b>r3, halbes Objekt</b>: Die Auswahl geht mitten durch den Lkw. Ist er nur halb blau, mit sichtbarer Kante mitten
im Lkw → Kreuz 3. Halb blau mit weichem Übergang ist das erwartete Verhalten; zählt, ob es sauber aussieht.</li>
<li><b>r4, winzig</b>: Ist der Apfel scharf und klar ein Apfel, oder matschig → Kreuz 5. Hier A gegen G vergleichen.</li>
<li><b>r5, Muster am Rand</b>: Birkenstämme in der Auswahl. Am Auswahlrand: laufen die Stämme durch, oder doppelt /
verrutscht → Kreuz 4. Hier vor allem roh gegen ausgeglichen.</li>
<li><b>r6, global</b>: „Nacht“ nur in der linken Hälfte. Wirkt der Übergang zur Tageshälfte als harte oder komische
Kante → Kreuz 3 oder 6. Ob dir das Ergebnis als Idee gefällt, gern in die Notiz.</li>
<li><b>r7, normal</b>: rote Kappe auf dem kleinen Kind; die Grundqualität ohne besondere Falle.</li></ul>
<b>Fehlerkreuze</b>: 1 Auftrag nicht erfüllt / falsches Ding geändert · 2 am Auswahlrand abgeschnitten · 3 Rand oder Naht
sichtbar · 4 Versatz, Kanten doppelt oder verrutscht · 5 unscharf, matschig · 6 Farbe oder Helligkeit passt nicht zur
Umgebung · 7 rote Linie oder einfarbige Fläche übrig (nur F)."""
RATE_CSS = """:root{color-scheme:dark}body{background:#1e1e1e;color:#e8e8e8;font:14px/1.4 Segoe UI,system-ui,sans-serif;margin:0;padding:10px 16px}
.crit{background:#2a2a2a;border:1px solid #444;border-radius:8px;padding:8px 12px;font-size:13px}.crit ul{margin:4px 0 6px 18px;padding:0}
.tabs{position:sticky;top:0;background:#1e1e1e;padding:8px 0;border-bottom:1px solid #444;z-index:3}
.tab{font:inherit;padding:5px 12px;margin:0 6px 4px 0;border-radius:6px;border:1px solid #444;background:#2a2a2a;color:#e8e8e8;cursor:pointer}
.tab.on{background:#378ef0;border-color:#378ef0;color:#fff}h2{font-size:17px;margin:14px 0 2px}.what{color:#aaa;margin-bottom:6px}
h3{font-size:14px;color:#9cf;margin:14px 0 4px}.row{display:flex;flex-wrap:wrap;gap:10px}
.card{width:360px;background:#2a2a2a;border:2px solid #444;border-radius:8px;padding:6px}.card.best{border-color:#3c3}
.card img{width:100%;display:block;border-radius:4px;cursor:pointer}.ab{display:flex;gap:4px;margin:4px 0}
.ab button,.w,.b{font:inherit;padding:3px 10px;border-radius:6px;border:1px solid #555;background:#1e1e1e;color:#e8e8e8;cursor:pointer}
.ab button.on,.w.sel{background:#378ef0;border-color:#378ef0;color:#fff}.b.sel{background:#3c3;color:#000}
.title{font-weight:600}.meta{font-size:12px;color:#aaa}.f label{display:inline-block;margin:3px 8px 0 0;font-size:12px}
.note{width:100%;box-sizing:border-box;margin-top:5px;font:inherit;padding:3px;background:#1e1e1e;color:#e8e8e8;border:1px solid #555;border-radius:4px}"""
RATE_JS = r"""
const D=window.DATA;let R={};const $=s=>document.querySelector(s);let hover=null;
// only the pictures still unrated when the page opened (user 12.12.: "zeig mir immer nur die neu zu bewertenden bilder");
// fixed at load, so a card does not vanish while it is being rated; the box shows the rated ones again
let OPEN=new Set(),ALL=false;const vis=k=>ALL||OPEN.has(k.id);
const view=()=>D.cases.map(c=>({...c,models:c.models.map(m=>({...m,cards:m.cards.filter(vis)})).filter(m=>m.cards.length)})).filter(c=>c.models.length);
async function load(){try{R=await (await fetch('ratings')).json()}catch(e){R={}}
 OPEN=new Set(D.cases.flatMap(c=>c.models.flatMap(m=>m.cards.map(k=>k.id))).filter(i=>!(R[i]&&R[i].wahl)));if(!OPEN.size)ALL=true;
 const b=$('#all');if(b){b.checked=ALL;b.onchange=()=>{ALL=b.checked;draw()}}draw()}
function save(id){fetch('rate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id,v:R[id]||{}})});count()}
function count(){for(const c of view()){const ids=c.models.flatMap(m=>m.cards.map(k=>k.id));const n=ids.filter(i=>R[i]&&R[i].wahl).length;
 const t=document.querySelector(`[data-tab="${c.id}"] .n`);if(t)t.textContent=` ${n}/${ids.length}`}}
function card(c,m,k){const r=R[k.id]||{};const best=(R[c.id+'-'+m.key]||{}).best===k.id;
 const w=v=>`<button class="w ${r.wahl===v?'sel':''}" data-id="${k.id}" data-w="${v}">${v}</button>`;
 const f=D.faults.map(([n,t])=>`<label><input type=checkbox data-id="${k.id}" data-c="${n}" ${(r.fehler||[]).includes(n)?'checked':''}> ${n} ${t}</label>`).join('');
 return `<div class="card ${best?'best':''}"><div class=title>${k.label}</div>
 <div class=ab><button data-ab=A data-img="${k.id}">A: Original</button><button class=on data-ab=B data-img="${k.id}">B: Ergebnis</button>
 <a class=meta href="${k.src}" target=_blank style="margin-left:auto">100 %</a>${k.full?` · <a class=meta href="${k.full}" target=_blank>ungeschnitten</a>`:''}</div>
 <img id="i-${k.id}" src="${k.src}" data-a="${c.orig}" data-b="${k.src}" data-s=B>
 <div class=meta>${k.meta}</div><div>${w('gut')}${w('gut mit Fehler')}${w('schlecht')}
 <button class="b ${best?'sel':''}" data-best="${k.id}" data-grp="${c.id}-${m.key}">bestes</button></div><div class=f>${f}</div>
 <input class=note data-id="${k.id}" placeholder="Notiz" value="${(r.notiz||'').replace(/"/g,'&quot;')}"></div>`}
function draw(){const V=view();document.querySelectorAll('.tab').forEach(x=>x.hidden=!V.some(c=>c.id===x.dataset.tab));
 const s=$('#cases');if(!V.length){s.innerHTML='<p>Alles bewertet.</p>';return}s.innerHTML=V.map(c=>`<section id="s-${c.id}" hidden><h2>${c.head}</h2><div class=what>${c.what}</div>
 ${c.models.map(m=>`<h3>${m.label}</h3><div class=row>${m.cards.map(k=>card(c,m,k)).join('')}</div>`).join('')}</section>`).join('');
 count();tab(localStorage.getItem('es-tab')||V[0].id)}
function tab(id){const V=view();if(!V.some(c=>c.id===id))id=V[0].id;document.querySelectorAll('.tab').forEach(x=>x.classList.toggle('on',x.dataset.tab===id));
 document.querySelectorAll('section').forEach(x=>x.hidden=x.id!=='s-'+id);try{localStorage.setItem('es-tab',id)}catch(e){}}
function show(im,ab){im.src=ab==='A'?im.dataset.a:im.dataset.b;im.dataset.s=ab;
 im.parentNode.querySelectorAll('[data-ab]').forEach(b=>b.classList.toggle('on',b.dataset.ab===ab))}
document.addEventListener('mouseover',e=>{if(e.target.tagName==='IMG')hover=e.target});
document.addEventListener('keydown',e=>{if(e.code==='Space'&&hover&&e.target.tagName!=='INPUT'){e.preventDefault();show(hover,hover.dataset.s==='A'?'B':'A')}});
document.addEventListener('click',e=>{const t=e.target;
 if(t.classList.contains('tab')||t.parentNode.classList?.contains('tab')){tab((t.dataset.tab?t:t.parentNode).dataset.tab);return}
 if(t.tagName==='IMG'&&t.dataset.a){show(t,t.dataset.s==='A'?'B':'A');return}
 if(t.dataset.ab){show(document.getElementById('i-'+t.dataset.img),t.dataset.ab);return}
 if(t.classList.contains('w')){const r=R[t.dataset.id]||(R[t.dataset.id]={});r.wahl=r.wahl===t.dataset.w?'':t.dataset.w;save(t.dataset.id);redraw(t)}
 if(t.dataset.best){const g=R[t.dataset.grp]||(R[t.dataset.grp]={});g.best=g.best===t.dataset.best?'':t.dataset.best;save(t.dataset.grp);redraw(t)}});
function redraw(t){const y=window.scrollY;draw();window.scrollTo(0,y)}
document.addEventListener('change',e=>{const t=e.target;if(!t.dataset.id)return;const r=R[t.dataset.id]||(R[t.dataset.id]={});
 if(t.type==='checkbox'){const f=r.fehler||(r.fehler=[]);const i=f.indexOf(t.dataset.c);if(t.checked&&i<0)f.push(t.dataset.c);if(!t.checked&&i>=0)f.splice(i,1);save(t.dataset.id)}
 if(t.classList.contains('note')){r.notiz=t.value;save(t.dataset.id)}});
load();
"""


def cmd_recompose(a) -> int:
    """A again without GPU: the model's crop (A-modell) laid in with the soft edge of G (imaging.outer_feather), so
    nothing outside the selection changes."""
    from pccomfy import imaging
    out = Path(a.folder).resolve()
    n = 0
    for cid in (a.cases or CASES):
        src = out / "eingabe" / f"{cid}.png"
        if not src.exists():
            continue
        pic = Image.open(src).convert("RGB")
        sel = Image.open(out / "eingabe" / f"{cid}-auswahl.png").convert("L").resize(pic.size)
        bbox = imaging.mask_bbox(sel)
        lm = imaging.outer_feather(sel, imaging.feather_radius(bbox.w, bbox.h, FEATHER_PCT))
        for mk in MODELS:
            f = out / "bilder" / f"{mk}-{cid}-A-modell.png"
            if not f.exists():
                continue
            Image.composite(Image.open(f).convert("RGB"), pic, lm).save(out / "bilder" / f"{mk}-{cid}-A-sel.png")
            n += 1
    print(f"{n} pictures recomposed in {out / 'bilder'} (*-A-sel.png).")
    return 0


def snapback(image: Image.Image, ref: Image.Image, sel: Image.Image, limit: Image.Image | None = None) -> Image.Image:
    """ComfyUI's Ideogram46Snapback (comfy_extras/nodes_ideogram4.py) in numpy: keep what the model changed (mean RGB
    difference >= threshold after a Gaussian blur) plus the selection, fade over `feather` px to the original, shift the
    colours to the original in the ring just outside (in RGB here, the node does it in Lab)."""
    import numpy as np
    from pccomfy import fillmask
    im = np.asarray(image.convert("RGB"), dtype=np.float32)
    rf = np.asarray(ref.convert("RGB"), dtype=np.float32)
    diff = Image.fromarray(np.clip(np.abs(im - rf).mean(-1), 0, 255).astype(np.uint8))
    diff = np.asarray(diff.filter(ImageFilter.GaussianBlur(SNAP["blur"])), dtype=np.float32)
    core = (diff >= SNAP["change_threshold"]) | (np.asarray(sel.convert("L")) > 127)
    if not core.any():
        return ref.copy()
    dist = np.array(fillmask._distance(core), dtype=np.float32)
    dist[core] = 0.0
    a = np.clip(1.0 - dist / SNAP["feather"], 0.0, 1.0)
    a = a * a * (3 - 2 * a)
    if limit is not None:                       # form A: never past the crop, fading out towards its sides
        a = np.minimum(a, np.asarray(limit.convert("L"), dtype=np.float32) / 255.0)
    ring = (dist > 0) & (dist <= SNAP["feather"])
    if ring.sum() > 50:
        im = np.clip(im + (rf[ring] - im[ring]).mean(0), 0, 255)
    out = rf + (im - rf) * a[..., None]
    return Image.fromarray(out.round().astype(np.uint8))


def cmd_snapback(a) -> int:
    """A and G again without GPU: the saved model output (A-modell, G-modell) laid back with snapback()."""
    out = Path(a.folder).resolve()
    n = 0
    for cid in (a.cases or CASES):
        src = out / "eingabe" / f"{cid}.png"
        if not src.exists():
            continue
        pic = Image.open(src).convert("RGB")
        sel = Image.open(out / "eingabe" / f"{cid}-auswahl.png").convert("L").resize(pic.size)
        from pccomfy import fillmask, imaging
        W, H = pic.size
        region = imaging.grow_box(imaging.mask_bbox(sel), (W, H), CONTEXT)       # the crop of form A, as in form_a
        inner = (region.x > 0, region.y > 0, region.x + region.w < W, region.y + region.h < H)
        fade = fillmask.crop_fade(sel.crop(region.pil()), 0, inner)
        limit = Image.new("L", pic.size, 0)
        limit.paste(fade, (region.x, region.y))
        for mk in MODELS:
            for form in ("A", "G"):
                f = out / "bilder" / f"{mk}-{cid}-{form}-modell.png"
                if f.exists():
                    snapback(Image.open(f).convert("RGB").resize(pic.size), pic, sel,
                             limit if form == "A" else None).save(
                        out / "bilder" / f"{mk}-{cid}-{form}-snap.png")
                    n += 1
    print(f"{n} pictures laid back with snapback in {out / 'bilder'} (*-snap.png).")
    return 0


def rate_data(out: Path) -> dict:
    write_view(out)                              # makes the originals with the red selection (eingabe/<case>-zeigen.png)
    recs = json.loads((out / "records.json").read_text(encoding="utf-8"))
    cases = []
    for cid, (_n, prompt, what, risk, _b) in CASES.items():
        if not (out / "eingabe" / f"{cid}.png").exists() or (CASES_ONLY and cid not in CASES_ONLY):
            continue
        mods = []
        for mk in MODELS:
            cards = []
            for form, suffix, label in CARDS:
                if ONLY and suffix not in ONLY:
                    continue
                r = recs.get(f"{mk}-{cid}-{form}")
                f = out / "bilder" / f"{mk}-{cid}-{form}-{suffix}.png"
                if r is None or "error" in r or not f.exists():
                    continue
                meta = f"{r['seconds']} s"
                if form != "F" and suffix == "ausgl":
                    meta += f" · Versatz {r['drift']} {r['px']} px" + (f", Ton {r['tone']}" if r.get("tone") else "")
                full = out / "bilder" / f"{mk}-{cid}-{form}-modell.png"
                cards.append({"id": f"{mk}-{cid}-{form}-{suffix}", "label": label, "src": f"bilder/{f.name}",
                              "full": f"bilder/{full.name}" if full.exists() else "", "meta": html.escape(meta)})
            if cards:
                label = next((r["label"] for k, r in recs.items() if k.startswith(mk + "-") and "label" in r), mk)
                mods.append({"key": mk, "label": html.escape(label), "cards": cards})
        cases.append({"id": cid, "orig": f"eingabe/{cid}-zeigen.png", "models": mods,
                      "head": html.escape(f"{cid} · {risk}: „{prompt}“"), "what": html.escape(f"Auswahl: {what}")})
    return {"cases": cases, "faults": FAULTS}


def write_rate_page(out: Path) -> Path:
    d = rate_data(out)
    data = json.dumps(d, ensure_ascii=False).replace("</", "<\\/")
    tabs = "".join(f'<button class=tab data-tab="{c["id"]}">{c["id"]}<span class=n></span></button>' for c in d["cases"])
    page = out / "bewertung.html"
    page.write_text("<!doctype html><html lang=de><head><meta charset=utf-8><title>Edit mit Auswahl bewerten</title>"
                    f"<style>{RATE_CSS}</style></head><body><h1>Edit mit Auswahl, Probe P1: bewerten</h1>"
                    f"<details class=crit open><summary><b>Erklärung und Kriterien</b> (Klick: zu- / aufklappen)</summary>{CRITERIA}</details><div class=tabs>{tabs}<label style=margin-left:8px><input type=checkbox id=all> auch schon bewertete zeigen</label></div><div id=cases></div>"
                    f"<script>window.DATA={data};</script><script>{RATE_JS}</script></body></html>", encoding="utf-8")
    return page


def cmd_rate(a) -> int:
    import functools
    import http.server
    import webbrowser
    out = Path(a.folder).resolve()
    ONLY.update(a.only or ())
    CASES_ONLY.update(a.cases or ())
    page = write_rate_page(out)
    rfile = out / "bewertung.json"

    class Handler(http.server.SimpleHTTPRequestHandler):
        def _send(self, code, body: bytes, ctype="application/json; charset=utf-8"):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = self.path.split("?")[0].lstrip("/")
            if path == "ratings":
                self._send(200, rfile.read_bytes() if rfile.exists() else b"{}")
            elif path in ("", page.name) or (path.startswith(("bilder/", "eingabe/")) and ".." not in path):
                if not path:
                    self.path = "/" + page.name
                super().do_GET()
            else:
                self.send_error(404)

        def do_POST(self):
            if self.path != "/rate":
                self.send_error(404)
                return
            try:
                n = int(self.headers.get("Content-Length") or 0)
                if n > 20000:
                    raise ValueError("request too large")
                body = json.loads(self.rfile.read(n).decode("utf-8"))
                data = json.loads(rfile.read_text(encoding="utf-8")) if rfile.exists() else {}
                data[str(body["id"])] = body["v"]
                rfile.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
            except (ValueError, KeyError, AttributeError) as e:
                self._send(400, str(e).encode("utf-8"), "text/plain; charset=utf-8")
                return
            self._send(200, b'{"ok": true}')

        def log_message(self, fmt, *args):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", a.port), functools.partial(Handler, directory=str(out)))
    url = f"http://127.0.0.1:{a.port}/{page.name}"
    print(f"Rating page: {url}  (saved into {rfile})", flush=True)
    if not a.no_open:
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    o = sub.add_parser("open")
    o.add_argument("--images", default=str(PHOTOS))
    t = sub.add_parser("take")
    t.add_argument("--into")
    r = sub.add_parser("run")
    r.add_argument("--into")
    r.add_argument("--boxes", action="store_true", help="the script's fixed boxes instead of his selections")
    r.add_argument("--dry", action="store_true", help="fake ComfyUI, nothing queued")
    r.add_argument("--models", nargs="*", choices=MODELS)
    r.add_argument("--cases", nargs="*", choices=list(CASES))
    r.add_argument("--forms", nargs="*", choices=list(FORMS), help="default A G; F = today's Fill Selection")
    v = sub.add_parser("view")
    v.add_argument("folder")
    b = sub.add_parser("rate")
    b.add_argument("folder")
    b.add_argument("--port", type=int, default=8772)
    b.add_argument("--no-open", action="store_true")
    b.add_argument("--only", nargs="*", help="card suffixes to show, e.g. sel")
    b.add_argument("--cases", nargs="*", choices=list(CASES))
    sn = sub.add_parser("snapback")
    sn.add_argument("folder")
    sn.add_argument("--cases", nargs="*", choices=list(CASES))
    c = sub.add_parser("recompose")
    c.add_argument("folder")
    c.add_argument("--cases", nargs="*", choices=list(CASES))
    a = ap.parse_args(argv)
    if a.cmd == "rate":
        return cmd_rate(a)
    if a.cmd == "recompose":
        return cmd_recompose(a)
    if a.cmd == "snapback":
        return cmd_snapback(a)
    if a.cmd == "open":
        return cmd_open(a)
    if a.cmd == "take":
        return cmd_take(a)
    if a.cmd == "view":
        print(write_view(Path(a.folder)).as_uri())
        return 0
    return 1 if cmd_run(a) else 0


if __name__ == "__main__":
    sys.exit(main())
