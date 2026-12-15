r"""Manual check (not part of run_all.py): Kandinsky ImageSR 2.0 in plain ComfyUI, K1 INT8 against W4A8 (docs/plan/kandinsky-sr.md,
"Stand 15.12.", docs/tests/kandinsky-sr-ergebnis.md). No plugin code: the graph is built here (LoadImage -> Load Kandinsky
ImageSR 2.0 -> Upscale with Kandinsky ImageSR 2.0 -> SaveImage) with the nodes of the official pack kandinsky-imagesr.
GPU: remind the user first (he must not use ComfyUI), start only on his word.

K1: 11 photos (testpics magnific\2MP, shrunk to 1 MP) x {2x, 4x} x {INT8, W4A8}, creativity 4 = 44 runs. All runs of one file
come in a row (the model stays loaded), VRAM is freed between the two files. Finished pictures are skipped on a re-run; a
failed run (out of memory at 4x) is noted in report.md and the next one goes on.

    python tests\live_kandinsky_sr.py run --images <folder> [--creativity 4] [--scales 2,4] [--photos 01,05] [--out <old run>] [--dry]
    python tests\live_kandinsky_sr.py rate [run folder]      (the usual rating page, one picture at a time against the original: click or
                                                              space switches, G / S, crosses 1 to 8, note N; blind; saved into the run)
    python tests\live_kandinsky_sr.py k2 --pictures 01_gesicht=<file> 02_schrift=<file> ... [--weights int8] [--levels 0,2,4,6,8]
                                                             (K2: every picture at 2x with each Creativity, then rate and summary as K1)
    python tests\live_kandinsky_sr.py summary [run folder]   (ratings with the key, into ergebnis.md)

Output: data\kandinsky-sr\<time>\<photo>\kandinsky_<f>x_<int8|w4a8>.png, report.md, key.json.
"""
import argparse
import json
import os
import random
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from PIL import Image  # noqa: E402

from pccomfy import config as cfgmod  # noqa: E402

DATA = cfgmod.CONFIG_DIR
BASE = DATA / "kandinsky-sr"
PAGE = "vergleich-kandinsky-sr.html"
PORT = 8767
GRADES = ("gut", "mittel", "schlecht")
FAULT = "Fehler sichtbar (Gesicht, Schrift, erfundenes Detail, Naht)"
PHOTOS = ["01_emotional-pet-having", "02_environmental-pollution-industry", "03_father-with-little", "04_front-view-boy",
          "05_full-shot-kid", "06_happy-family-park", "07_man-with-tablet", "08_psychological-therapy-support",
          "09_students-working-study", "10_trees-growing-forest", "11_view-modern-construction"]
FILES = {"int8": "Kandinsky-ImageSR-2.0-INT8-ConvRot.safetensors", "w4a8": "Kandinsky-ImageSR-2.0-W4A8-ConvRot.safetensors"}
# the ComfyUI folder: PCCOMFY_LIVE_COMFY, else the first of the usual ones that exists on this PC
_HOMES = [Path(r"C:\programs\ComfyUI-Easy-Install\ComfyUI"), Path(r"C:\programs\ComfyUI-Easy-Install Cuda13\ComfyUI")]
COMFY_HOME = Path(os.environ.get("PCCOMFY_LIVE_COMFY") or next((p for p in _HOMES if p.is_dir()), _HOMES[0]))
BUNDLE = str(COMFY_HOME / "models" / "kandinsky-sr-bundle")
WEIGHTS = COMFY_HOME / "models" / "diffusion_models"


def graph(weights: str, image: str, factor: int, creativity: int) -> dict:
    return {"1": {"class_type": "LoadImage", "inputs": {"image": image}},
            "2": {"class_type": "LoadKandinskyImageSR", "inputs": {"model": BUNDLE, "transformer_weights": weights, "compile_vae_decoder": False}},
            "3": {"class_type": "KandinskyImageSRUpscale", "inputs": {"imagesr_model": ["2", 0], "image": ["1", 0], "scale": f"x{factor}", "creativity": creativity}},
            "4": {"class_type": "SaveImage", "inputs": {"images": ["3", 0], "filename_prefix": "pccomfy-kandinsky"}}}


def shrink(im: Image.Image, mp: float = 1.0) -> Image.Image:
    k = (mp * 1e6 / (im.width * im.height)) ** 0.5
    return im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)


def jobs(photos, scales):
    return [(p, v, f) for v in FILES for p in photos for f in scales]


def cmd_run(a):
    folder = Path(a.images)
    scales = [int(s) for s in a.scales.split(",")]
    photos = [p for p in PHOTOS if not a.photos or p[:2] in a.photos.split(",")]
    missing = [p for p in photos if not (folder / f"{p}.png").exists()]
    if missing:
        sys.exit(f"Missing in {folder}: {', '.join(missing)}")
    for v, name in FILES.items():
        if not (WEIGHTS / name).exists():
            sys.exit(f"Missing {WEIGHTS / name}")
    todo = jobs(photos, scales)
    if a.dry:
        print(f"ok: {len(todo)} runs, files and photos present")
        return
    from pccomfy.comfy import ComfyError, ComfyUI
    comfy = ComfyUI(cfgmod.load()["comfyui"]["url"])
    if "LoadKandinskyImageSR" not in str(comfy._json("/object_info/LoadKandinskyImageSR")):
        sys.exit("ComfyUI does not list the Kandinsky nodes (restart it after installing the pack)")
    root = Path(a.out) if a.out else BASE / time.strftime("%Y%m%d-%H%M%S")
    rows = ["| photo | file | factor | size | time (s) |", "|---|---|---|---|---|"]
    uploaded, t_start, last_v = {}, time.time(), None
    fails = {}            # 4x failures per file: after 3 the rest of that file's 4x runs are skipped (user 15.12.)
    for n, (photo, v, f) in enumerate(todo, 1):
        d = root / photo
        d.mkdir(parents=True, exist_ok=True)
        if photo not in uploaded:
            im = shrink(Image.open(folder / f"{photo}.png").convert("RGB"))
            im.save(d / "source.png")
            uploaded[photo] = comfy.upload_image(im, f"pccomfy-kandinsky-{photo}.png")
        dest = d / f"kandinsky_{f}x_{v}.png"
        if dest.exists():
            continue
        if f == 4 and fails.get(v, 0) >= 3:
            rows.append(f"| {photo} | {v} | {f}x | SKIPPED after 3 failed 4x runs | 0 |")
            continue
        if v != last_v:       # the other file: free the GPU first, so the first run of each file is a cold start
            try:
                comfy._json("/free", {"unload_models": True, "free_memory": True})
            except Exception as e:
                print("  /free failed:", str(e)[:80])
            time.sleep(3)
            last_v = v
        t0 = time.time()
        try:
            res = comfy.output_images(comfy.wait(comfy.queue(graph(str(WEIGHTS / FILES[v]), uploaded[photo], f, a.creativity))))[0]
        except (ComfyError, OSError) as e:
            if f == 4:
                fails[v] = fails.get(v, 0) + 1
            rows.append(f"| {photo} | {v} | {f}x | FAILED: {str(e)[:80].replace('|', '/')} | {time.time() - t0:.0f} |")
            print(rows[-1], flush=True)
            if isinstance(e, OSError):
                sys.exit("ComfyUI not reachable: stopping (run again with --out to skip the finished ones)")
            continue
        res.save(dest)
        rows.append(f"| {photo} | {v} | {f}x | {res.width}x{res.height} | {time.time() - t0:.0f} |")
        left = (time.time() - t_start) / n * (len(todo) - n)
        print(f"{n}/{len(todo)} {v} {f}x {photo}: {time.time() - t0:.0f} s (about {left / 60:.0f} min left)", flush=True)
    (root / "report.md").write_text("\n".join([f"# Kandinsky ImageSR {root.name} (creativity {a.creativity})", "", *rows, ""]), encoding="utf-8")
    print(f"\nDONE in {(time.time() - t_start) / 60:.1f} min: {root}\nNext: python tests\\live_kandinsky_sr.py viewer --serve", flush=True)


def cmd_k2(a):
    """K2: one file, 2x, every Creativity on every picture; the level is part of the variant name, so rate and summary work as for K1."""
    from pccomfy.comfy import ComfyError, ComfyUI
    pics = dict(p.split("=", 1) for p in a.pictures)
    gone = [p for p in pics.values() if not Path(p).is_file()]
    if gone or not all(n[:2].isdigit() for n in pics):
        sys.exit(f"Missing pictures: {gone}; names start with a number (01_gesicht)")
    comfy = ComfyUI(cfgmod.load()["comfyui"]["url"])
    root = Path(a.out) if a.out else BASE / (time.strftime("%Y%m%d-%H%M%S") + "-k2")
    rows, levels = ["| picture | creativity | size | time (s) |", "|---|---|---|---|"], [int(x) for x in a.levels.split(",")]
    for name, file in pics.items():
        d = root / name
        d.mkdir(parents=True, exist_ok=True)
        im = shrink(Image.open(file).convert("RGB"))
        im.save(d / "source.png")
        up = comfy.upload_image(im, f"pccomfy-kandinsky-{name}.png")
        for c in levels:
            dest = d / f"kandinsky_2x_{a.weights}-c{c}.png"
            if dest.exists():
                continue
            t0 = time.time()
            try:
                res = comfy.output_images(comfy.wait(comfy.queue(graph(str(WEIGHTS / FILES[a.weights]), up, 2, c))))[0]
            except ComfyError as e:
                rows.append(f"| {name} | {c} | FAILED: {str(e)[:80].replace('|', '/')} | {time.time() - t0:.0f} |")
            else:
                res.save(dest)
                rows.append(f"| {name} | {c} | {res.width}x{res.height} | {time.time() - t0:.0f} |")
            print(rows[-1], flush=True)
    (root / "report.md").write_text("\n".join([f"# Kandinsky ImageSR K2 {root.name} ({a.weights})", "", *rows, ""]), encoding="utf-8")
    print(f"\nDONE: {root}", flush=True)


def latest(folder):
    if folder:
        return Path(folder)
    runs = sorted(p for p in BASE.iterdir() if (p / "report.md").exists()) if BASE.exists() else []
    if not runs:
        sys.exit(f"No finished run in {BASE}")
    return runs[-1]


# the usual rating page (tools/rate_viewer_template.html, as the Fill rounds): one picture at a time, click or space = original / result
FAULTS = (
    ("1", "face", "Gesicht / Haut verändert oder künstlich"),
    ("2", "text", "Schrift kaputt oder erfunden"),
    ("3", "invented", "erfundene Details"),
    ("4", "seam", "Naht / Kachelrand sichtbar"),
    ("5", "artifact", "Artefakte (Muster, Ringe, Rauschen)"),
    ("6", "smooth", "zu glatt / wachsig"),
    ("7", "color", "Farbe oder Kontrast verändert"),
    ("8", "lost", "Details verloren / Struktur falsch"),
)


def prepare(run: Path) -> dict:
    """The blind items: random ids, the pictures under bilder, the source under eingabe; the key stays in key.json."""
    kf = run / "key.json"
    if kf.exists():
        return json.loads(kf.read_text(encoding="utf-8"))
    rng = random.Random(11)
    found = [(d.name, f.stem) for d in sorted(run.glob("[0-9]*")) if (d / "source.png").exists() for f in sorted(d.glob("kandinsky_*.png"))]
    rng.shuffle(found)
    (run / "bilder").mkdir(exist_ok=True)
    (run / "eingabe").mkdir(exist_ok=True)
    items, order = {}, []
    for n, (photo, stem) in enumerate(found, 1):
        fid = f"k{n:02d}"
        _, fac, v = stem.split("_", 2)
        shutil.copyfile(run / photo / f"{stem}.png", run / "bilder" / f"{fid}.png")
        if not (run / "eingabe" / f"{photo}.png").exists():
            shutil.copyfile(run / photo / "source.png", run / "eingabe" / f"{photo}.png")
        items[fid] = {"input": f"{photo}.png", "text": photo[3:].replace("-", " "), "photo": photo, "factor": fac, "variant": v}
        order.append(fid)
    key = {"items": items, "order": order}
    kf.write_text(json.dumps(key, indent=1, ensure_ascii=False), encoding="utf-8")
    return key


def cmd_rate(a):
    import http.server
    import threading
    run = latest(a.folder)
    key = prepare(run)
    lock = threading.Lock()
    fout = run / "bewertung.json"

    def read_data():
        return json.loads(fout.read_text(encoding="utf-8")) if fout.exists() else {}

    class H(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kw):
            super().__init__(*args, directory=str(run), **kw)

        def log_message(self, *args):
            pass

        def end_headers(self):
            self.send_header("Cache-Control", "no-store")
            super().end_headers()

        def _send(self, body: bytes, ctype: str):
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = self.path.split("?")[0]
            if path in ("/", "/index.html", "/rate"):
                tpl = (ROOT / "tools" / "rate_viewer_template.html").read_text(encoding="utf-8")
                self._send(tpl.replace("__FAULTS__", json.dumps(FAULTS, ensure_ascii=False)).encode("utf-8"), "text/html; charset=utf-8")
            elif path == "/api/state":
                shown = {f: {"input": it["input"], "text": it["text"]} for f, it in key["items"].items()}   # no file name: blind
                with lock:
                    data = read_data()
                self._send(json.dumps({"items": shown, "order": key["order"], "data": data}, ensure_ascii=False).encode("utf-8"), "application/json")
            elif path.startswith(("/eingabe/", "/bilder/")) and ".." not in path:
                super().do_GET()
            else:
                self.send_error(404)

        def do_POST(self):
            if self.path != "/api/save":
                self.send_error(404)
                return
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            rec, fid = body.get("rec") or {}, str(body.get("id", ""))
            if fid not in key["items"]:
                self.send_error(400)
                return
            with lock:
                data = read_data()
                data[fid] = {"wahl": rec.get("wahl", ""), "notiz": str(rec.get("notiz", "")).strip(),
                             "fehler": [c for _, c, _ in FAULTS if c in rec.get("fehler", [])]}
                fout.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
            self._send(b"{}", "application/json")

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", a.port), H)
    print(f"Rating page: http://127.0.0.1:{a.port}/  (folder {run}; Ctrl+C ends it)", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


def summarize(run: Path) -> str:
    """Per factor and file: fehlerfrei gut (good without any cross) apart from gut mit Fehler, mittel, schlecht; the crosses by
    label; then every picture with its crosses and note word for word."""
    key = prepare(run)
    f = run / "bewertung.json"
    data = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    names = {c: t for _, c, t in FAULTS}
    rows: dict = {}
    for fid, rec in data.items():
        it = key["items"][fid]
        r = rows.setdefault((it["factor"], it["variant"]), {"ok": [], "gutf": [], "schlecht": [], "faults": {}, "open": 0})
        if rec.get("wahl") == "gut":
            r["gutf" if rec.get("fehler") else "ok"].append(it["photo"][:2])
        elif rec.get("wahl") == "schlecht":
            r["schlecht"].append(it["photo"][:2])
        else:
            r["open"] += 1
        for c in rec.get("fehler", []):
            r["faults"][c] = r["faults"].get(c, 0) + 1
    lines = [f"# Kandinsky ImageSR K1 {run.name}", "", f"Bewertet: {sum(1 for r in data.values() if r.get('wahl'))} von {len(key['order'])} Bildern (blind).", "",
             "| Faktor | Datei | fehlerfrei gut | gut mit Fehler | schlecht | fehlerfrei gut bei | Kreuze |", "|---|---|---|---|---|---|---|"]
    for (fac, v) in sorted(rows):
        r = rows[(fac, v)]
        lines.append(f"| {fac} | {v} | {len(r['ok'])} | {len(r['gutf'])} | {len(r['schlecht'])} | {', '.join(sorted(r['ok']))} | "
                     + ", ".join(f"{names.get(c, c)}: {n}" for c, n in r["faults"].items()) + " |")
    lines += ["", "Je Bild (Wahl, Kreuze, Notiz wortgleich):", ""]
    for fid, rec in sorted(data.items(), key=lambda kv: (key["items"][kv[0]]["photo"], key["items"][kv[0]]["variant"])):
        it = key["items"][fid]
        lines.append(f"- {it['photo']} {it['variant']} {it['factor']}: {rec.get('wahl') or 'offen'}"
                     + (f"; Kreuze: {', '.join(names.get(c, c) for c in rec.get('fehler', []))}" if rec.get("fehler") else "")
                     + (f"; Notiz: „{rec['notiz']}“" if rec.get("notiz") else ""))
    return "\n".join(lines) + "\n"


def cmd_summary(a):
    run = latest(a.folder)
    text = summarize(run)
    (run / "ergebnis.md").write_text(text, encoding="utf-8")
    print(text)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--images", required=True, help="the folder with the 2 MP test photos (testpics magnific\\2MP)")
    r.add_argument("--creativity", type=int, default=4)
    r.add_argument("--scales", default="2,4", help="comma list of 2 and 4")
    r.add_argument("--photos", default="", help="only these photo numbers, e.g. 01,05")
    r.add_argument("--dry", action="store_true")
    r.add_argument("--out", help="an earlier run folder to continue (finished files are skipped)")
    k = sub.add_parser("k2")
    k.add_argument("--pictures", nargs="+", required=True, help="NN_name=<file>, e.g. 01_gesicht=C:\\x.png")
    k.add_argument("--weights", default="int8", choices=list(FILES))
    k.add_argument("--levels", default="0,2,4,6,8")
    k.add_argument("--out", help="an earlier K2 folder to continue")
    v = sub.add_parser("rate")
    v.add_argument("folder", nargs="?")
    v.add_argument("--port", type=int, default=PORT)
    s = sub.add_parser("summary")
    s.add_argument("folder", nargs="?")
    a = ap.parse_args()
    {"run": cmd_run, "k2": cmd_k2, "rate": cmd_rate, "summary": cmd_summary}[a.cmd](a)


if __name__ == "__main__":
    main()
