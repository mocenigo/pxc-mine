r"""Manual check (not part of run_all.py): probe P3 of docs/plan/edit-auswahl.md, Fill Selection with a prompt that can
change, replace and add (user 12.12.: "das modell erfährt wo, und pxc setzt sauber wieder ein"; "außerhalb der auswahl
... tabu").

The one way for every model: a crop around the selection (Context 0.4, scaled up to base_res² when smaller) goes to the
model's Edit with the user's sentence UNCHANGED (factory settings of Edit, seed 1234); the result is laid back only in
the shape of the selection, twice:
    weich  opaque over the selection, a soft edge just outside it as wide as the model's Fill Edge feather says
           (bridge.flat_layer_mask, the way Fill with an empty field lays back; lasso shape)
    hart   exactly the selection, no soft edge
The model's whole crop is kept as well ("modell").

The pictures and selections come from PhotoCraft (his Unsplash photos, d0-d4; the probe script live_edit_selection's
take does not know them, so a run folder is made with `take`). Big photos are scaled down to a long side of 2560 px
first (the crop goes to the model at its working size anyway).

    python tests\live_fill_prompt_p3.py take                     (the open pictures with a selection -> data\edit-auswahl\p3-<time>)
    python tests\live_fill_prompt_p3.py run --into <folder> [--models qwen flux3] [--cases d1a d2b] [--dry]
    python tests\live_fill_prompt_p3.py ausgleich <folder>       (no GPU: shift and tone taken back, *-ausgl.png)
    python tests\live_fill_prompt_p3.py rate <folder>            (rating page, http://127.0.0.1:8772/, bewertung.json)
    python tests\live_fill_prompt_p3.py fokus <folder> [--variant echt-c --ref echt --port 8774]
                                   (one big picture: Space original/result, V the reference, G/F/S rate and go on)

The GPU run: remind the user first. Nothing in the plugin changes.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from PIL import Image  # noqa: E402

import live_edit_selection as L  # noqa: E402

MODELS = ("qwen", "flux2", "flux3", "fibo", "ideogram46")      # the models with Fill
CONTEXT = 0.4
LONG_SIDE = 2560
# case: (picture, sentence, kind from his list of 12.12.)
CASES = {
    "d1a": ("d1", "Turn the car into a vintage car.", "Objekt modifizieren"),
    "d1b": ("d1", "Make the car red.", "Farbe"),
    "d2a": ("d2", "Change the T-shirt into a business suit.", "Kleidung"),
    "d2b": ("d2", "Make the T-shirt red.", "Farbe"),
    "d2c": ("d2", "Change the T-shirt into a striped shirt.", "Textur / Muster"),
    "d3a": ("d3", "Turn the brick wall into a white plaster wall.", "Textur"),
    "d3b": ("d3", "Replace the windows with arched windows.", "Architektur"),
    "d3c": ("d3", "Make the ivy bloom.", "Vegetation"),
    "d0a": ("d0", "Add a floor lamp.", "Hinzufügen"),
    "d0b": ("d0", "Add a sofa.", "Hinzufügen"),
    "d0c": ("d0", "Make the floor marble.", "Material"),
    "d4a": ("d4", "Add an armchair.", "Hinzufügen"),
    "d4b": ("d4", "Turn the concrete floor into a wooden floor.", "Material"),
    "d4c": ("d4", "Add a fireplace with a fire.", "Hinzufügen / Effekt"),
}
# part 2 (user 12.12.: "diese läufe gleich umsetzen"; no whole pictures, "das ist aufgabe von edit image"), the folder p3b
CASES_B = {
    "e0a": ("d0", "Make the table marble.", "Material"),
    "e0b": ("d0", "Make the table round.", "Objektform"),
    "e1a": ("d1", "Replace the bicycle with a motorcycle.", "Objekt ersetzen"),
    "e3a": ("d3", "Give him long hair.", "Frisur"),
    "e3b": ("d3", "Make him smile.", "Gesichtsausdruck"),
    "e4a": ("d4", "Raise the man's arm.", "Körperhaltung"),
    "e5a": ("d5", "Add fog over the water.", "Effekt"),
    "e6a": ("d6", "Make the tree bloom in pink.", "Vegetation"),
    "e2a": ("d2", "Remove all cars and replace the floor with wooden planks.", "Entfernen und Material"),
}
# the P1 cases of live_edit_selection (copied from folder 20261211-174513 to p3r-20261212, user 12.12.: way C probe "alle"), pictures eingabe/r*.png
CASES_R = {
    "r1": ("r1", "Turn the goat into a sheep.", "falsches Ziel"),
    "r2a": ("r2a", "Turn the goat into a horse.", "wächst"),
    "r2b": ("r2b", "Give the man a tall top hat.", "wächst"),
}
PICTURES_R = {"r1": "die weiße Ziege", "r2a": "eng um die braune Ziege rechts", "r2b": "eng um den Kopf des Mannes hinten"}
PICTURES_B = {"d0": "Esstisch", "d1": "Radfahrer auf der Straße", "d2": "Kopfsteinpflaster-Straße, untere Hälfte", "d3": "Mann im Sakko", "d4": "Mann mit Haube",
              "d5": "See mit Raum darüber", "d6": "Baum an der Gracht"}
# variants of a job (user 12.12.: "mach auch den vorgeschlagenen ideogram testlauf für die fälle die nicht funktioniert
# haben"): Magic Prompt (req.enhance) off, the Fill size 1536, both; a second seed
VARIANTS = {"mp0": {"enhance": False}, "1536": {"enhance": True, "base_res": 1536}, "mp0-1536": {"enhance": False, "base_res": 1536},
            "seed2": {"seed": 1235},
            # way E (user 12.12.: "E proben"): the model sees the whole crop, but only the selection (with the soft edge) is
            # drawn anew: the sampler starts from the encoded crop with that area as its noise mask (SetLatentNoiseMask)
            "latent": {"latent_mask": True},
            # through the real Fill code (user 12.12.: "ich möchte nicht vorschnell werte ändern", then "Ja, so machen"):
            # the window's Fill request with its factory values and the switch of way P3 (bridge.FILL_PLAIN_ENV), the
            # bridge crops, lays back and fixes itself; "echt-c04" the same with Context 0.4 (Fibo's Fill has 0.1)
            "echt": {"real_fill": True}, "echt-c04": {"real_fill": True, "context": 0.4},
            # way C (user 12.12.: "alle"): as echt with "Mask follows object" (req.fill_object, Qwen has it already) and
            # the window's "Edit what's there" button, so Ideogram runs its Magic Prompt as the window does now
            "echt-c": {"real_fill": True, "fill_object": True, "way_button": True},
            # probe B (13.12.): way C on "Add something new" too; "add" is the window's Add of today (no way P3, the mark
            # and the Fill sentence frame as before) as the reference, "add-c" the same with "Mask follows object"
            "add": {"real_fill": True, "add": True}, "add-c": {"real_fill": True, "add": True, "fill_object": True}}
LATENT_PX = {"qwen": 8}                  # pixels per latent cell; the flux2-vae models (Flux 2, Flux 3, Fibo, Ideogram) 16


def with_noise_mask(comfy, mk: str, mask: Image.Image):
    """A queue that puts the noise mask into every graph: pc:image scaled to the sampler's latent, encoded, the mask set."""
    queue = comfy.queue

    def patched(graph, *k, **kw):
        nodes = {nid: n for nid, n in graph.items() if isinstance(n, dict) and "class_type" in n}
        title = lambda n: n.get("_meta", {}).get("title", "")       # noqa: E731
        samp = [nid for nid, n in nodes.items() if n["class_type"] in ("KSampler", "SamplerCustomAdvanced")]
        img = [nid for nid, n in nodes.items() if n["class_type"] == "LoadImage" and title(n).startswith("pc:image")]
        vae = [n["inputs"]["vae"] for n in nodes.values() if n["class_type"] == "VAEDecode"]
        if len(samp) != 1 or len(img) != 1 or not vae:
            raise RuntimeError(f"noise mask: sampler {samp}, picture {img}, vae {len(vae)}")
        f = LATENT_PX.get(mk, 16)
        name = comfy.upload_image(mask.convert("RGB"), f"p3-latentmask-{mk}.png")
        s = nodes[samp[0]]["inputs"]
        graph.update({
            "e_size": {"class_type": "GetLatentSize", "inputs": {"latent": s["latent_image"]}},
            "e_w": {"class_type": "ComfyMathExpression", "inputs": {"expression": f"a*{f}", "values.a": ["e_size", 0]}},
            "e_h": {"class_type": "ComfyMathExpression", "inputs": {"expression": f"a*{f}", "values.a": ["e_size", 1]}},
            "e_img": {"class_type": "ImageScale", "inputs": {"image": [img[0], 0], "upscale_method": "lanczos",
                                                             "width": ["e_w", 1], "height": ["e_h", 1], "crop": "disabled"}},
            "e_enc": {"class_type": "VAEEncode", "inputs": {"pixels": ["e_img", 0], "vae": vae[0]}},
            "e_mload": {"class_type": "LoadImage", "inputs": {"image": name}},
            "e_mask": {"class_type": "ImageToMask", "inputs": {"image": ["e_mload", 0], "channel": "red"}},
            "e_lat": {"class_type": "SetLatentNoiseMask", "inputs": {"samples": ["e_enc", 0], "mask": ["e_mask", 0]}},
        })
        s["latent_image"] = ["e_lat", 0]
        return queue(graph, *k, **kw)

    return patched
PICTURES = {"d0": "Küche, Boden und Wand links", "d1": "Gracht, das Auto", "d2": "Mann, das T-Shirt",
            "d3": "Ziegelhaus, die Fassade oben", "d4": "leerer Raum, großer Teil"}
CARDS = (("weich", "weicher Rand wie Fill ohne Prompt"), ("hart", "harter Rand, genau die Auswahl"),
         ("ausgl", "weich, Versatz und Farbe ausgeglichen"))
CARDS_ONLY: set[str] = set()                     # rate --only: card suffixes to show (empty = all)
VARIANTS_ONLY: set[str] = set()                  # rate --variants: only the runs of these variants (empty = all)


def case(cid: str):
    return CASES.get(cid) or CASES_B.get(cid) or CASES_R[cid]


def take(a) -> int:
    """Every open picture with a selection, as d<index>: picture and selection (both scaled to LONG_SIDE)."""
    from pccomfy.bridge import Bridge
    pc, ex = L.connect_pc()
    br = Bridge(pc, None, ex)
    out = Path(a.into) if a.into else L.OUT / ("p3-" + time.strftime("%Y%m%d-%H%M%S"))
    (out / "eingabe").mkdir(parents=True, exist_ok=True)
    for d in pc.session().get("documents", []):
        pc.activate(d["index"])
        if not pc.document().get("hasSelection"):
            continue
        pic, mask = br._export(d["index"], f"p3-{d['index']}", need_mask=True)
        k = f"d{d['index']}"
        pic.convert("RGB").save(out / "eingabe" / f"{k}.png")
        mask.convert("L").save(out / "eingabe" / f"{k}-auswahl.png")
        print(k, d.get("name"), pic.size)
    print(out)
    return 0


def scaled(out: Path, key: str) -> tuple[Image.Image, Image.Image]:
    """The picture and its hard selection at LONG_SIDE (made once, kept as <key>-klein.png)."""
    small, smask = out / "eingabe" / f"{key}-klein.png", out / "eingabe" / f"{key}-klein-auswahl.png"
    if not small.exists():
        pic = Image.open(out / "eingabe" / f"{key}.png").convert("RGB")
        sel = Image.open(out / "eingabe" / f"{key}-auswahl.png").convert("L")
        k = min(1.0, LONG_SIDE / max(pic.size))
        size = (round(pic.width * k), round(pic.height * k))
        pic.resize(size, Image.LANCZOS).save(small)
        L.hard(sel.resize(size, Image.BILINEAR)).save(smask)
        L.outlined(Image.open(small).convert("RGB"), Image.open(smask)).save(out / "eingabe" / f"{key}-zeigen.png")
    return Image.open(small).convert("RGB"), L.hard(Image.open(smask))


def profile(out: Path, key: str) -> dict:
    """The colour profile of the picture as PhotoCraft gave it, for the saved results (13.12.: r1-r2b are Adobe RGB; a
    result without it looked shifted in colour over the whole picture in the browser, the pixels were the same)."""
    icc = Image.open(out / "eingabe" / f"{key}-klein.png").info.get("icc_profile")
    return {"icc_profile": icc} if icc else {}


def lay_back(run, req, pic: Image.Image, sel: Image.Image, feather_pct: float, latent: bool = False):
    """(model crop pasted unmasked, weich, hart, info); latent: way E, the soft mask goes along as the noise mask."""
    from pccomfy import fillmask, imaging
    W, H = pic.size
    bbox = imaging.mask_bbox(sel)
    region = imaging.grow_box(bbox, (W, H), CONTEXT)
    crop = pic.crop(region.pil())
    up = crop
    if region.w * region.h < req.base_res ** 2:            # a small thing gets the model's full resolution
        k = (req.base_res ** 2 / (region.w * region.h)) ** 0.5
        up = crop.resize((round(region.w * k), round(region.h * k)), Image.LANCZOS)
    sel_c = sel.crop(region.pil())
    radius = fillmask.room((W, H), region, bbox, imaging.feather_radius(bbox.w, bbox.h, feather_pct))
    nm = imaging.outer_feather(sel_c, radius).resize(up.size, Image.BILINEAR) if latent else None
    model_out, run_info = run(replace(req, native=False, full_size=False), up, nm)
    res = model_out.resize((region.w, region.h), Image.LANCZOS)
    outs = {}
    for name, lm in (("weich", imaging.outer_feather(sel_c, radius)), ("hart", sel_c)):
        o = pic.copy()
        o.paste(res, (region.x, region.y), lm)
        outs[name] = o
    full = pic.copy()
    full.paste(res, (region.x, region.y))
    return full, outs["weich"], outs["hart"], {"region": list(region.pil()), "sent": list(up.size),
                                               "size": run_info.get("size"), "feather_px": radius}


def run(a) -> int:
    import os
    import tempfile
    out = Path(a.into).resolve()
    allc = {"a": CASES, "b": CASES_B, "r": CASES_R}[a.part]
    cases = [c for c in (a.cases or allc) if (out / "eingabe" / f"{case(c)[0]}.png").exists()]
    if not cases:
        sys.exit(f"Keine Bilder in {out / 'eingabe'}.")
    os.environ.setdefault("PCCOMFY_HOME", tempfile.mkdtemp(prefix="pccomfy-p3-"))   # never the user's settings
    import live_teststrecke as TS          # noqa: E402
    from pccomfy import bridge as bridge_mod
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
    save = (lambda: None) if a.dry else (lambda: rf.write_text(json.dumps(recs, indent=1, ensure_ascii=False), encoding="utf-8"))  # noqa: E731
    jobs = [(mk, c, v) for mk in (a.models or MODELS) for c in cases for v in (a.variants or [""])]
    failed, t0, left, last = 0, time.time(), Left(len(jobs)), None
    for i, (mk, cid, var) in enumerate(jobs, 1):
        jid = f"{mk}-{cid}" + (f"~{var}" if var else "")
        if jid in recs and "error" not in recs[jid] and not a.dry:
            continue
        key, prompt, kind = case(cid)
        pic, sel = scaled(out, key)
        comfy = T.FakeComfy() if a.dry else real
        if not a.dry and last is not None and mk != last:
            TS.free_memory(real)
        last = mk
        try:
            vv = VARIANTS.get(var, {})
            if vv.get("real_fill"):
                if vv.get("add"):                # Add: never way P3 (the switch may still be set by an echt job)
                    os.environ.pop(bridge_mod.FILL_PLAIN_ENV, None)
                else:
                    os.environ[bridge_mod.FILL_PLAIN_ENV] = "1"
                if hasattr(app, "v_fill_way"):
                    from pccomfy.gui_modes import FILL_WAY_ADD, FILL_WAY_EDIT
                    app.v_fill_way.set(FILL_WAY_EDIT if vv.get("way_button") else FILL_WAY_ADD)
                elif vv.get("way_button"):
                    raise RuntimeError("the test window has no Fill way buttons")
                req = TS.window_request(app, mk, "inpaint", prompt)
                req.variants = 1
                if vv.get("fill_object"):
                    req.fill_object = True
                if "context" in vv:
                    req.context = vv["context"]
                if req.fill_plain != (not vv.get("add")):
                    raise RuntimeError(f"the Fill request took fill_plain={req.fill_plain} for variant {var}")
                t1 = time.time()
                soft, run_info = TS.run_one(comfy, req, pic, sel)
                if not a.dry:
                    soft.save(out / "bilder" / f"{jid}-weich.png", **profile(out, key))
                    recs[jid] = {"model": mk, "label": TS.models.BY_KEY[mk].label + f" ({var})", "case": cid, "variant": var,
                                 "real_fill": True, "enhance": req.enhance, "prompt": prompt, "kind": kind,
                                 "base_res": req.base_res, "context": req.context,
                                 "fill_object": req.fill_object, "seconds": round(time.time() - t1, 1)}
                    save()
                print(f"{i}/{len(jobs)} {jid}: {round(time.time() - t1, 1)} s" + left(i), flush=True)
                continue
            req = TS.window_request(app, mk, "edit", prompt)
            req.variants = 1
            if "enhance" in vv:
                req.enhance = vv["enhance"]
            if "base_res" in vv:
                req.base_res = vv["base_res"]
            if "seed" in vv:
                req.params = replace(req.params, seed=vv["seed"])
            feather = TS.models.BY_KEY[mk].modes["inpaint"].settings.get("feather_pct", 10.0)
            t1 = time.time()
            def go(r, im, nm, c=comfy, mk=mk):
                if nm is None:
                    return TS.run_one(c, r, im, None)
                q = c.queue
                c.queue = with_noise_mask(c, mk, nm)
                try:
                    return TS.run_one(c, r, im, None)
                finally:
                    c.queue = q

            full, soft, hard_, info = lay_back(go, req, pic, sel, feather, latent=bool(vv.get("latent_mask")))
        except Exception as e:                   # noqa: BLE001  one failing run must not stop the round
            failed += 1
            recs[jid] = {"model": mk, "case": cid, "error": f"{type(e).__name__}: {e}"}
            save()
            print(f"{i}/{len(jobs)} {jid}: FAILED {recs[jid]['error']}", flush=True)
            continue
        if a.dry:                                # a dry run writes nothing into the folder (12.12.: it once did)
            print(f"{i}/{len(jobs)} {jid}: dry", flush=True)
            continue
        for suffix, im in (("modell", full), ("weich", soft), ("hart", hard_)):
            im.save(out / "bilder" / f"{jid}-{suffix}.png", **profile(out, key))
        recs[jid] = {"model": mk, "label": TS.models.BY_KEY[mk].label + (f" ({var})" if var else ""), "case": cid,
                     "variant": var, "enhance": req.enhance, "prompt": prompt, "kind": kind,
                     "base_res": req.base_res, "seconds": round(time.time() - t1, 1), **info}
        save()
        print(f"{i}/{len(jobs)} {jid}: {recs[jid]['seconds']} s" + left(i), flush=True)
    app.root.destroy()
    print(f"\n{'DRY: ' if a.dry else ''}{len(jobs)} Läufe in {(time.time() - t0) / 60:.1f} min, {failed} fehlgeschlagen",
          flush=True)
    return failed


CRITERIA = """<b>Worum es geht:</b> Fill Selection mit Prompt soll ändern, ersetzen und hinzufügen können. Dein Satz geht
<b>unverändert</b> ans Modell (wie bei Edit image), nur ein Ausschnitt um deine Auswahl, auf die Arbeitsgröße des
Modells. Zurück kommt nur deine Auswahl; außerhalb bleibt alles das Original. Je Modell zwei Bilder:
<ul><li><b>weich</b>: der weiche Rand knapp außerhalb der Auswahl, wie bei Fill ohne Prompt (Breite = Edge feather des Modells)</li>
<li><b>hart</b>: genau die Auswahl, ohne weichen Rand</li></ul>
„ungeschnitten“ zeigt den ganzen Ausschnitt des Modells. <b>A/B</b>: A = Original mit Auswahl (rot), B = Ergebnis; Klick
aufs Bild schaltet um.<br><b>gut</b>: Auftrag erfüllt, kein Fehler · <b>gut mit Fehler</b>: brauchbar, Kreuz setzen ·
<b>schlecht</b>: unbrauchbar · <b>bestes</b>: je Modell das bessere der zwei (darf leer bleiben)."""


def ausgleich(a) -> int:
    """No GPU: the saved model crop with its shift and tone around the selection taken back (live_edit_selection.take_back,
    as Remove C8), laid back with the soft edge -> <model>-<case>-ausgl.png."""
    from pccomfy import fillmask, imaging
    out = Path(a.folder).resolve()
    recs = json.loads((out / "records.json").read_text(encoding="utf-8"))
    n = 0
    for jid, r in recs.items():
        if "error" in r or r.get("real_fill"):      # the real Fill fixed shift and tone itself
            continue
        pic, sel = scaled(out, case(r["case"])[0])
        region = imaging.Box(*r["region"][:2], r["region"][2] - r["region"][0], r["region"][3] - r["region"][1])
        res = Image.open(out / "bilder" / f"{jid}-modell.png").convert("RGB").crop(region.pil())
        sel_c = sel.crop(region.pil())
        fixed, info = L.take_back(res, pic.crop(region.pil()), sel_c)
        o = pic.copy()
        o.paste(fixed, (region.x, region.y), imaging.outer_feather(sel_c, r["feather_px"]))
        o.save(out / "bilder" / f"{jid}-ausgl.png")
        r["ausgl"] = info
        n += 1
    (out / "records.json").write_text(json.dumps(recs, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{n} pictures adjusted (*-ausgl.png)")
    return 0


def rate_data(out: Path) -> dict:
    recs = json.loads((out / "records.json").read_text(encoding="utf-8"))
    cases = []
    for cid, (key, prompt, kind) in {**CASES, **CASES_B, **CASES_R}.items():
        mods = []
        for jk, r in recs.items():
            if r.get("case") != cid or "error" in r or (VARIANTS_ONLY and r.get("variant", "") not in VARIANTS_ONLY):
                continue
            mk = jk
            cards = [{"id": f"{mk}-{s}", "label": lab, "src": f"bilder/{mk}-{s}.png",
                      "full": f"bilder/{mk}-modell.png" if (out / f"bilder/{mk}-modell.png").exists() else "",
                      "meta": f"{r['seconds']} s" + (f" · {r['ausgl']}" if s == "ausgl" and r.get("ausgl") else "")}
                     for s, lab in CARDS if (not CARDS_ONLY or s in CARDS_ONLY) and (out / f"bilder/{mk}-{s}.png").exists()]
            mods.append({"key": mk, "label": r["label"], "cards": cards})
        if mods:
            cases.append({"id": cid, "orig": f"eingabe/{key}-zeigen.png", "models": mods,
                          "head": f"{cid} · {kind}: „{prompt}“",
                          "what": f"Auswahl: {(PICTURES_B if cid in CASES_B else PICTURES_R if cid in CASES_R else PICTURES).get(key, key)}"})
    return {"cases": cases, "faults": L.FAULTS}


# ---------- focus page (user 12.12.: "original und resultat an derselben stelle hin und her switchen", "schnell zum nächsten
# bild", rate by shortcut and jump on, a short line what the way checks) ----------
WAY_INFO = {
    "echt": "Fill „Edit what's there“ durch den echten Plugin-Code: dein Satz geht unverändert ans Modell, es sieht einen "
            "Ausschnitt um die Auswahl; eingesetzt wird nur die Auswahl mit weichem Rand, Versatz und Farbe ausgeglichen.",
    "echt-c": "Weg C „Mask follows object“: wie „ohne C“, aber die Maske folgt dem, was das Modell neu gemalt hat, und darf über "
              "die Auswahl hinauswachsen. Prüft: wird nichts mehr am Auswahlrand abgeschnitten (Kreuz 2), und bleibt außerhalb "
              "nichts Falsches stehen oder ein harter Rand (Kreuz 3)?",
    "echt-c04": "Wie „ohne C“, mit Context 0,4 (das Modell sieht mehr Umgebung).",
    "add": "Fill „Add something new“ wie heute im Fenster (Markierung und Fill-Satzrahmen wie bisher).",
    "add-c": "Weg C bei „Add something new“: wie Add heute, aber die Maske folgt dem, was das Modell neu gemalt hat, und "
             "darf über die Auswahl hinauswachsen. Prüft: wird nichts mehr am Auswahlrand abgeschnitten (Kreuz 2), und "
             "bleibt außerhalb nichts Falsches stehen oder ein harter Rand (Kreuz 3)?",
}
WAY_NAMES = {"echt": "ohne C", "echt-c": "Weg C", "echt-c04": "Context 0,4", "add": "Add heute", "add-c": "Add mit C"}
FOCUS_CSS = """:root{color-scheme:dark}*{box-sizing:border-box}body{background:#161616;color:#e8e8e8;font:14px/1.4 Segoe UI,system-ui,sans-serif;margin:0;height:100vh;display:flex;flex-direction:column}
.top{display:flex;gap:12px;align-items:baseline;padding:6px 14px;border-bottom:1px solid #333;flex-wrap:wrap}.top b{font-size:16px}
.mut{color:#9a9a9a}.way{padding:4px 14px 6px;color:#cfd8e3;font-size:13px;border-bottom:1px solid #333}
.stage{flex:1;min-height:0;display:flex;align-items:center;justify-content:center;position:relative;background:#0e0e0e}
.stage img{max-width:100%;max-height:100%;object-fit:contain;display:block;cursor:pointer}
.stage.zw,.stage.z1{display:block;overflow:auto}.stage.zw img{max-width:none;max-height:none;width:100%;height:auto}
.stage.z1 img{max-width:none;max-height:none}.stage.zw .badge,.stage.z1 .badge,.stage.zw #refbox,.stage.z1 #refbox{position:fixed}
.stage.zw .badge,.stage.z1 .badge{top:auto;bottom:130px}.stage.zw #refbox,.stage.z1 #refbox{top:90px!important;right:24px!important}
.badge{position:absolute;top:10px;left:10px;background:rgba(0,0,0,.75);padding:6px 12px;border-radius:6px;font-size:16px;font-weight:600}
.badge.o{color:#ffb347}.badge.r{color:#7fd17f}.badge.v{color:#8ab4ff}
.bar{display:flex;gap:8px;align-items:center;padding:8px 14px;border-top:1px solid #333;flex-wrap:wrap}
button{font:inherit;padding:5px 12px;border-radius:6px;border:1px solid #555;background:#262626;color:#e8e8e8;cursor:pointer}
button.sel{background:#378ef0;border-color:#378ef0;color:#fff}button.f.sel{background:#c9563c;border-color:#c9563c}
kbd{font:12px Consolas,monospace;background:#333;border-radius:3px;padding:0 4px;margin-right:4px;color:#ddd}
input.note{flex:1;min-width:200px;font:inherit;padding:5px;background:#1e1e1e;color:#e8e8e8;border:1px solid #555;border-radius:4px}
.keys{font-size:12px;color:#9a9a9a;padding:0 14px 6px}"""
FOCUS_JS = r"""
const D=window.DATA;let R={},I=0,S='r',ONLYOPEN=true;const $=s=>document.querySelector(s);
const it=()=>D.items[I];const rated=x=>R[x.id]&&R[x.id].wahl;
async function load(){try{R=await (await fetch('ratings')).json()}catch(e){R={}}const k=D.items.findIndex(x=>!rated(x));I=k<0?0:k;draw()}
function save(id){fetch('rate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id,v:R[id]||{}})})}
function pic(){const x=it();const v=S==='o'?x.orig:S==='v'&&x.ref?x.ref.src:x.src;const im=$('#img');if(im.getAttribute('src')!==v)im.src=v;
 tobox();const b=$('#badge');b.className='badge '+S;b.textContent=S==='o'?'Original (Auswahl rot)':S==='v'?'Ergebnis '+D.refname:'Ergebnis '+D.name}
function draw(){const x=it(),r=R[x.id]||{};const n=D.items.filter(rated).length;
 $('#pos').textContent=`Bild ${I+1} von ${D.items.length} · ${n} bewertet`;$('#head').textContent=x.head;$('#model').textContent=x.model;
 $('#what').textContent=x.what;$('#extra').textContent=x.extra||'';
 $('#refrate').textContent=x.ref?(`${D.refname}: `+(x.ref.wahl||'nicht bewertet')+((x.ref.fehler||[]).length?' · Kreuz '+x.ref.fehler.join(', '):'')):'kein Vergleichsbild';
 $('#vbtn').hidden=!x.ref;if(!x.ref&&S==='v')S='r';
 document.querySelectorAll('[data-w]').forEach(b=>b.classList.toggle('sel',r.wahl===b.dataset.w));
 document.querySelectorAll('[data-c]').forEach(b=>b.classList.toggle('sel',(r.fehler||[]).includes(b.dataset.c)));
 const nt=$('#note');if(document.activeElement!==nt)nt.value=r.notiz||'';pic();
 const nx=D.items[(I+1)%D.items.length];new Image().src=nx.src;new Image().src=nx.orig}
// › and the arrow keys go one picture on or back; only after a rating (wahl) does it skip to the next open one (user
// 14.12.: going back several pictures and then one on landed on the picture he had gone back from)
function go(d,skip){const L=D.items.length;if(skip&&ONLYOPEN&&d>0){for(let i=1;i<L;i++){const k=(I+i)%L;if(!rated(D.items[k])){I=k;S='r';draw();return}}}
 I=(I+d+L)%L;S='r';draw()}
function wahl(w){const x=it(),r=R[x.id]||(R[x.id]={});r.wahl=w;save(x.id);draw();setTimeout(()=>go(1,true),180)}
function fault(c){const x=it(),r=R[x.id]||(R[x.id]={}),f=r.fehler||(r.fehler=[]);const i=f.indexOf(c);if(i<0)f.push(c);else f.splice(i,1);save(x.id);draw()}
const W={g:'gut',f:'gut mit Fehler',s:'schlecht'};
// zoom (user 13.12.: "dass ich die bilder auf 100 % sehen kann (oder auf bildschirmbreite maximiert)"): Z cycles
// whole picture -> screen width -> 100 %; kept across pictures and reloads, the scroll place stays when switching
const ZM=['','zw','z1'],ZN={'':'ganzes Bild','zw':'Bildschirmbreite','z1':'100 %'};let Z=localStorage.getItem('fokuszoom')||'';
function zoom(n){if(n!==undefined)Z=n;const s=$('.stage');s.classList.remove('zw','z1');if(Z)s.classList.add(Z);$('#zname').textContent=ZN[Z];
 localStorage.setItem('fokuszoom',Z);ZID=null;tobox()}
// zoomed: each new picture opens with the selection in the middle (items with "box" and "size" in picture pixels)
let ZID=null;function tobox(){const x=it(),s=$('.stage'),im=$('#img');if(!Z||!x.box||!x.box.length||ZID===x.id)return;
 if(!im.complete||!im.clientWidth){im.addEventListener('load',tobox,{once:true});return}ZID=x.id;
 const k=im.clientWidth/x.size[0],cx=(x.box[0]+x.box[2])/2*k,cy=(x.box[1]+x.box[3])/2*k;
 s.scrollLeft=cx-s.clientWidth/2;s.scrollTop=cy-s.clientHeight/2}
document.addEventListener('keydown',e=>{const nt=$('#note');
 if(document.activeElement===nt){if(e.key==='Enter'||e.key==='Escape'){nt.blur();e.preventDefault()}return}
 const k=e.key.toLowerCase();
 if(e.code==='Space'){e.preventDefault();S=S==='o'?'r':'o';pic()}
 else if(k==='v'&&it().ref){S=S==='v'?'r':'v';pic()}
 else if(W[k])wahl(W[k]);else if(/^[1-7]$/.test(k))fault(k);
 else if(k==='arrowright'||k==='enter'){e.preventDefault();go(1)}else if(k==='arrowleft'){e.preventDefault();go(-1)}
 else if(k==='n'){e.preventDefault();nt.focus()}
 else if(k==='z'){e.preventDefault();zoom(ZM[(ZM.indexOf(Z)+1)%3])}});
document.addEventListener('click',e=>{const t=e.target;if(t.id==='img'){S=S==='o'?'r':'o';pic()}
 if(t.dataset.w)wahl(t.dataset.w);if(t.dataset.c)fault(t.dataset.c);if(t.dataset.go)go(+t.dataset.go);
 if(t.id==='vbtn'){S=S==='v'?'r':'v';pic()}if(t.closest&&t.closest('#zbtn'))zoom(ZM[(ZM.indexOf(Z)+1)%3]);if(t.id==='obtn'){S=S==='o'?'r':'o';pic()}});
$('#note').addEventListener('input',e=>{const x=it(),r=R[x.id]||(R[x.id]={});r.notiz=e.target.value;save(x.id)});
$('#open').addEventListener('change',e=>{ONLYOPEN=e.target.checked});
zoom();load();
"""


def focus_data(out: Path, variant: str, ref: str) -> dict:
    recs = json.loads((out / "records.json").read_text(encoding="utf-8"))
    rated = json.loads((out / "bewertung.json").read_text(encoding="utf-8")) if (out / "bewertung.json").exists() else {}
    items = []
    for cid, (key, prompt, kind) in {**CASES, **CASES_B, **CASES_R}.items():
        if CASES_FOCUS and cid not in CASES_FOCUS:
            continue
        for mk in MODELS:
            jid = f"{mk}-{cid}~{variant}"
            r = recs.get(jid)
            if r is None or "error" in r or not (out / "bilder" / f"{jid}-weich.png").exists():
                continue
            rj = f"{mk}-{cid}~{ref}"
            refit = None
            if ref and rj in recs and (out / "bilder" / f"{rj}-weich.png").exists():
                rr = rated.get(f"{rj}-weich", {})
                refit = {"src": f"bilder/{rj}-weich.png", "wahl": rr.get("wahl", ""), "fehler": rr.get("fehler", [])}
            extra = ""
            if mk == "ideogram46" and refit and r.get("enhance") != recs[rj].get("enhance"):
                extra = "Ideogram: hier mit Magic Prompt" + (", der Vergleich ohne" if not recs[rj].get("enhance") else "")
            pics = PICTURES_B if cid in CASES_B else PICTURES_R if cid in CASES_R else PICTURES
            items.append({"id": f"{jid}-weich", "src": f"bilder/{jid}-weich.png", "orig": f"eingabe/{key}-zeigen.png",
                          "head": f"{cid} · {kind}: „{prompt}“", "model": TS_label(mk), "what": f"Auswahl: {pics.get(key, key)}",
                          "ref": refit, "extra": extra})
    return {"items": items, "name": WAY_NAMES.get(variant, variant), "refname": WAY_NAMES.get(ref, ref),
            "info": WAY_INFO.get(variant, variant), "faults": L.FAULTS}


def TS_label(mk: str) -> str:          # noqa: N802
    from pccomfy import models
    return models.BY_KEY[mk].label


CASES_FOCUS: set[str] = set()


def write_focus_page(out: Path, variant: str, ref: str) -> Path:
    d = focus_data(out, variant, ref)
    if not d["items"]:
        sys.exit(f"Keine Bilder der Variante {variant} in {out}.")
    data = json.dumps(d, ensure_ascii=False).replace("</", "<\\/")
    faults = "".join(f'<button class=f data-c="{n}"><kbd>{n}</kbd>{t}</button>' for n, t in L.FAULTS)
    page = out / f"fokus-{variant}.html"
    page.write_text(
        "<!doctype html><html lang=de><head><meta charset=utf-8><title>Fill bewerten</title>"
        f"<style>{FOCUS_CSS}</style></head><body>"
        "<div class=top><b id=head></b><span id=model></span><span class=mut id=what></span><span class=mut id=extra></span>"
        "<span class=mut id=refrate style=margin-left:auto></span><span id=pos></span></div>"
        f"<div class=way><b>Was {d['name']} prüft:</b> {d['info']}</div>"
        "<div class=stage><img id=img alt=''><div id=badge class=badge></div></div>"
        "<div class=bar><button data-go=-1>‹</button><button id=obtn><kbd>Leer</kbd>Original ↔ Ergebnis</button>"
        f"<button id=vbtn><kbd>V</kbd>{d['refname']} zeigen</button>"
        "<span style=width:10px></span><button data-w=gut><kbd>G</kbd>gut</button><button data-w='gut mit Fehler'><kbd>F</kbd>gut mit Fehler</button>"
        "<button data-w=schlecht><kbd>S</kbd>schlecht</button><button data-go=1>›</button>"
        "<button id=zbtn><kbd>Z</kbd>Zoom: <span id=zname></span></button>"
        "<label class=mut><input type=checkbox id=open checked> nur offene</label></div>"
        f"<div class=bar style=padding-top:0>{faults}<input class=note id=note placeholder='Notiz (N, Enter = fertig)'></div>"
        "<div class=keys>Z: Zoom (ganzes Bild, Bildschirmbreite, 100 %; scrollen mit Mausrad) · Leertaste oder Klick ins Bild: Original ↔ Ergebnis an derselben Stelle · V: dasselbe Bild "
        f"{d['refname']} · G / F / S bewerten und weiter · 1–7 Fehlerkreuze (vor G/F/S) · ← → blättern, Enter weiter · "
        "Alles wird sofort gespeichert.</div>"
        f"<script>window.DATA={data};</script><script>{FOCUS_JS}</script></body></html>", encoding="utf-8")
    return page


def fokus(a) -> int:
    out = Path(a.folder).resolve()
    CASES_FOCUS.update(a.cases or ())
    page = write_focus_page(out, a.variant, a.ref)
    L.write_rate_page = lambda _o: page
    a.only, a.cases = None, None
    return L.cmd_rate(a)


def rate(a) -> int:
    CARDS_ONLY.update(a.only or ())
    VARIANTS_ONLY.update(a.variants or ())
    L.rate_data = rate_data
    L.CRITERIA = CRITERIA
    return L.cmd_rate(a)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("take")
    t.add_argument("--into")
    r = sub.add_parser("run")
    r.add_argument("--into", required=True)
    r.add_argument("--dry", action="store_true", help="fake ComfyUI, nothing queued")
    r.add_argument("--models", nargs="*", choices=MODELS)
    r.add_argument("--cases", nargs="*", choices=list(CASES) + list(CASES_B) + list(CASES_R))
    r.add_argument("--part", choices=("a", "b", "r"), default="a",
                   help="b = the cases of part 2 (folder p3b), r = the P1 cases r1, r2a, r2b (folder p3r-20261212)")
    r.add_argument("--variants", nargs="*", choices=list(VARIANTS), help="extra variants of each job")
    b = sub.add_parser("rate")
    b.add_argument("folder")
    b.add_argument("--port", type=int, default=8772)
    b.add_argument("--no-open", action="store_true")
    b.add_argument("--only", nargs="*")
    b.add_argument("--cases", nargs="*")
    b.add_argument("--variants", nargs="*", help="only the runs of these variants, e.g. echt echt-c04")
    f = sub.add_parser("fokus", help="one big picture: Space original/result, V the reference, G/F/S rate and go on")
    f.add_argument("folder")
    f.add_argument("--port", type=int, default=8774)
    f.add_argument("--no-open", action="store_true")
    f.add_argument("--variant", default="echt-c")
    f.add_argument("--ref", default="echt", help="the same job of this variant, shown with V (empty = none)")
    f.add_argument("--cases", nargs="*")
    g = sub.add_parser("ausgleich")
    g.add_argument("folder")
    a = ap.parse_args(argv)
    return {"take": take, "run": run, "rate": rate, "ausgleich": ausgleich, "fokus": fokus}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
