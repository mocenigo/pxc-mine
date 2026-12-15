# tags: upscale, models, workflows
"""Kandinsky ImageSR 2.0 (user 15.12., docs/plan/kandinsky-sr.md): an Upscale-only model through the pack kandinsky-imagesr.
The graph against the pack's node inputs, the full paths of its loader, what locks it (pack, files, ComfyUI on another
computer), 2x only, its two versions. The window: tests/test_kandinsky_window.py.

    python tests/test_kandinsky.py
"""
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_settings_ui as su  # noqa: E402  (installs the Tk stub and a temporary PCCOMFY_HOME)
import test_reference_mode as T  # noqa: E402
from pccomfy import comfy, downloads, inventory, kandinsky as K, manifest, models, variants, workflows  # noqa: E402
from pccomfy.bridge import MAX_SCALE_MP, BridgeError, Request  # noqa: E402

WF = ROOT / "workflows" / "kandinsky-imagesr-upscale.json"
NODES = {K.LOADER, K.UPSCALER}
# the inputs of the pack's two nodes (kandinsky-imagesr 0.1.2, comfyui/__init__.py): (required, optional)
SCHEMA = {K.LOADER: ({"model": str, "transformer_weights": str, "compile_vae_decoder": bool},
                     {"compile_vae_encoder": bool, "compile_dit": bool, "attention": str}),
          K.UPSCALER: ({"imagesr_model": list, "image": list, "scale": ("x1", "x2", "x4"), "creativity": range(0, 9)}, {})}


def comfy_folder(weights=K.STANDARD, bundle=K.BUNDLE_FILES, sub="") -> Path:
    """A models folder with the (empty) files of the model."""
    m = Path(tempfile.mkdtemp()) / "ComfyUI" / "models"
    for f in [f"diffusion_models/{sub}{weights}"] * bool(weights) + [f"{K.BUNDLE}/" + n.replace("\\", "/") for n in bundle]:
        (m / f).parent.mkdir(parents=True, exist_ok=True)
        (m / f).write_bytes(b"")
    (m / "diffusion_models").mkdir(parents=True, exist_ok=True)
    (m / "unet").mkdir(exist_ok=True)
    return m


def listing(m: Path) -> list:
    """What ComfyUI answers at /experiment/models."""
    return [{"name": "vae", "folders": [str(m / "vae")]},
            {"name": "diffusion_models", "folders": [str(m / "unet"), str(m / "diffusion_models")], "extensions": [".safetensors"]}]


def inv_of(m: Path, unet=(K.STANDARD,), nodes=NODES, local=True, mapping=None) -> inventory.Inventory:
    got = K.read(listing(m), local)
    return inventory.Inventory({"unet": list(unet), "bundle": got["bundle"]}, nodes, mapping,
                               model_folders=got["model_folders"], elsewhere=got["elsewhere"])


def schema_ok(g: dict) -> None:
    for n in g.values():
        if n["class_type"] not in SCHEMA:
            continue
        need, opt = SCHEMA[n["class_type"]]
        assert set(need) <= set(n["inputs"]) <= set(need) | set(opt), n
        for k, v in n["inputs"].items():
            want = {**need, **opt}[k]
            assert isinstance(v, want) if isinstance(want, type) else v in want, (k, v)


def run(scale=2.0, creativity=None, inv=None, mode="upscale", **kw):
    pc, _, b = T.make(tempfile.mkdtemp(), with_sel=False)
    b.comfy = T.FakeComfy()
    if inv is not None:
        queue = b.comfy.queue
        b.comfy.queue = lambda g, *a, **k: (inv.apply_names(g), queue(g, *a, **k))[1]        # as comfy.name_fixer does
    req = Request(mode=mode, workflow=str(WF), scale=scale, **({} if creativity is None else {"creativity": creativity}), **kw)
    req.params = workflows.GenParams(prompt="", seed=7)
    b.run(req)
    return b.comfy.graphs


def refused(text, **kw):
    try:
        run(**kw)
    except BridgeError as e:
        assert text in str(e), e
        return
    raise AssertionError(f"not refused: {kw}")


def graph_checks():
    g = json.loads(WF.read_text(encoding="utf-8"))
    schema_ok(g)
    assert workflows.has_upscale_slot(g) and K.in_graph(g) and not workflows.prompt_writers(g) and not workflows.sampler_values(g)
    m = comfy_folder()
    out = run(creativity=6, inv=inv_of(m))[0]
    schema_ok(out)
    load, up = (next(n["inputs"] for n in out.values() if n["class_type"] == c) for c in (K.LOADER, K.UPSCALER))
    # full paths: a name alone would be taken for a Hugging Face ID
    assert Path(load["model"]) == m / K.BUNDLE and Path(load["transformer_weights"]) == m / "diffusion_models" / K.STANDARD, load
    assert up["scale"] == "x2" and up["creativity"] == 6, up
    assert out[up["image"][0]]["class_type"] == "LoadImage" and out[up["imagesr_model"][0]]["class_type"] == K.LOADER
    assert next(n["inputs"]["creativity"] for n in run(inv=inv_of(m))[0].values() if n["class_type"] == K.UPSCALER) == K.CREATIVITY_START == 8      # the start value
    # sent again (after "out of memory"): the paths stay; the model file in a sub-folder is found too
    inv = inv_of(m)
    again = json.loads(json.dumps(out))
    assert inv.apply_names(again) == 0 and again == out
    m2 = comfy_folder(sub="kandinsky/")
    out = run(inv=inv_of(m2, unet=["kandinsky\\" + K.STANDARD]))[0]
    assert Path(next(n for n in out.values() if n["class_type"] == K.LOADER)["inputs"]["transformer_weights"]) == m2 / "diffusion_models" / "kandinsky" / K.STANDARD
    # a file that went away after ComfyUI was read: a clear error, nothing is sent
    (m / K.BUNDLE / "model_index.json").unlink()
    (m2 / "diffusion_models" / "kandinsky" / K.STANDARD).unlink()
    for i, word in ((inv, K.BUNDLE), (inv_of(m2), K.STANDARD)):
        try:
            i.apply_names(json.loads(WF.read_text(encoding="utf-8")))
            raise AssertionError("no error")
        except comfy.ComfyError as e:
            assert word in str(e), e


def factor_checks():
    # all four factors (user 15.12. late); the node knows x2 and x4, 1.5x and 3x are scaled down behind it
    assert K.SCALES == (1.5, 2.0, 3.0, 4.0) and models.KANDINSKY.modes["upscale"].scales == K.SCALES
    for f in (1.0, 2.5, 8.0):
        refused("1.5x or 2x or 3x or 4x only", scale=f)
    for f, native, by in ((1.5, "x2", 0.75), (2.0, "x2", None), (3.0, "x4", 0.75), (4.0, "x4", None)):
        g = run(scale=f)[0]
        schema_ok(g)
        up = next(k for k, n in g.items() if n["class_type"] == K.UPSCALER)
        assert g[up]["inputs"]["scale"] == native, (f, g[up])
        down = [k for k, n in g.items() if n["class_type"] == "ImageScaleBy"]
        shown = next(n["inputs"]["images"] for n in g.values() if "pc:output" in n["_meta"]["title"])
        if by is None:
            assert not down and shown == [up, 0], g
        else:
            assert len(down) == 1 and shown == [down[0], 0] and g[down[0]]["inputs"]["image"] == [up, 0], g
            assert g[down[0]]["inputs"]["scale_by"] == by, g
    # Refine Image: the same graph at 1x, whatever factor Upscale has (user 15.12. evening)
    for f in (2.0, 1.5):
        up = next(n["inputs"] for n in run(mode="refine", scale=f, creativity=3)[0].values() if n["class_type"] == K.UPSCALER)
        assert (up["scale"], up["creativity"]) == ("x1", 3), up
    assert MAX_SCALE_MP == 16.0
    # a picture of more than 4 MP: the result would be over the 16 MP limit
    from pccomfy.bridge import Bridge
    from PIL import Image
    b = Bridge.__new__(Bridge)
    req = Request(mode="upscale", workflow=str(WF), scale=2.0)
    try:
        b._plan(req, req.params, Image.new("RGB", (2100, 2000)), None, (2100, 2000), [str(WF)], True, False)
        raise AssertionError("over 16 MP accepted")
    except BridgeError as e:
        assert "the limit is 16" in str(e), e
    assert [K.clamp_creativity(v) for v in (-1, 0, 4.4, 9, "x")] == [0, 0, 4, 8, K.CREATIVITY_START]


def lock_checks():
    key, full = K.KEY, comfy_folder()
    assert inv_of(full).tab_status(key).state == "ready" and inventory.preflight(inv_of(full), key, "upscale") == []
    # the pack is missing: only this model is locked, the pack and its page are named
    lists = su.td.full_lists()
    inv = inventory.Inventory(lists, su.NODES - NODES)
    assert [m.key for m in models.MODELS if inv.tab_status(m.key).state != "ready"] == [key]
    lines = inventory.preflight(inv, key, "upscale")
    assert len(lines) == 2 and all("install kandinsky-imagesr (https://github.com/kandinskylab/kandinsky-image-sr)" in x for x in lines), lines
    assert inventory.lock_reason(inv.tab_status(key)) == "install kandinsky-imagesr in ComfyUI"
    # every file of its own, one at a time
    for name in (K.STANDARD, *K.BUNDLE_FILES):
        m = comfy_folder(weights="" if name == K.STANDARD else K.STANDARD, bundle=[n for n in K.BUNDLE_FILES if n != name])
        st = inv_of(m, unet=[] if name == K.STANDARD else [K.STANDARD]).tab_status(key)
        assert st.state == "missing" and [f.name for f in st.missing] == [name], (name, st)     # vae\config.json never stands for transformer\config.json
        assert inventory.lock_reason(st) == "model files missing"
    # ComfyUI on another computer, or behind a tunnel (its folders do not exist here): locked with that reason, no download list
    far = [inv_of(full, local=False), inventory.Inventory({"unet": [K.STANDARD]}, NODES, **{k: v for k, v in K.read(
        [{"name": "diffusion_models", "folders": ["/srv/nowhere/models/diffusion_models", "Q:\\nowhere\\diffusion_models"]}], True).items() if k != "bundle"})]
    for inv in far:
        st = inv.tab_status(key)
        assert st.state == "missing" and st.note == K.ONLY_LOCAL and not st.missing, st
        assert inventory.short_message(inventory.preflight(inv, key, "upscale")) == K.ONLY_LOCAL + "."
        assert inventory.tooltip_text(st) == K.ONLY_LOCAL + "." and inventory.lock_reason(st) == K.ONLY_LOCAL
        row = next(r for r in inv.rows() if r["key"] == key)
        assert [f.name for f, _found, _lv in row["files"]] == [K.STANDARD]
    # nothing known about the folders (an old ComfyUI): missing files, not "another computer"
    assert K.read(None, True) == {"bundle": [], "model_folders": [], "elsewhere": False}

    # comfy.py asks ComfyUI for its folders only on this computer
    class C(comfy.ComfyUI):
        asked = []

        def _json(self, path, payload=None):
            self.asked.append(path)
            return listing(full)
    got = C("http://127.0.0.1:1")._kandinsky_folders()
    assert C.asked == ["/experiment/models"] and got["bundle"] == list(K.BUNDLE_FILES) and not got["elsewhere"], got
    C.asked.clear()
    assert C("http://192.168.1.20:8188")._kandinsky_folders() == {"bundle": [], "model_folders": [], "elsewhere": True} and not C.asked


def error_checks():
    """The pack is there, ComfyUI's Python lacks what it needs: one clear sentence, from the websocket and from /history."""
    raw = ("Kandinsky ImageSR requires Diffusers 0.41.0 or newer (found 0.37.0). Update Diffusers in ComfyUI's Python "
           "environment, then restart ComfyUI.")          # comfyui/__init__.py of the pack
    want = "Kandinsky ImageSR needs diffusers 0.41.0 or newer in ComfyUI's Python; installed is 0.37.0."
    assert K.explain(raw) == want and "pip" not in want
    assert "needs comfy-kitchen in ComfyUI's Python" in K.explain("ImageSR ConvRot requires comfy-kitchen. Install kandinsky-image-sr[convrot].")
    c = comfy.ComfyUI("http://127.0.0.1:1")
    c.history = lambda pid: {"status": {"status_str": "error", "completed": False, "messages": [
        ["execution_error", {"node_type": K.LOADER, "exception_message": msg}]]}}

    class WS:          # the websocket reports the error first
        def settimeout(self, s): pass
        def recv(self): return json.dumps({"type": "execution_error", "data": {"prompt_id": "p", "node_type": "X", "exception_message": msg}})
        def close(self): pass
    for msg, texts in ((raw, (want, want)), ("boom", ("ComfyUI reported an error: boom", "Error in node X: boom"))):
        for ws, text in zip((None, WS()), texts):
            try:
                c.wait("p", ws=ws) if ws else c.wait("p")
                raise AssertionError("no error")
            except comfy.ComfyError as e:
                assert str(e) == text, (ws, str(e))


def file_checks():
    for n in (K.STANDARD, *K.BUNDLE_FILES):
        f = manifest.FILES[n]
        assert f.url.startswith("https://huggingface.co/kandinskylab/") and f.url.endswith("/resolve/main/" + n.replace("\\", "/")), f
        assert f.size and len(f.sha256) == 64
    base = Path(tempfile.mkdtemp())
    assert downloads.target_for(base, manifest.FILES["vae\\config.json"]) == (base / K.BUNDLE / "vae" / "config.json").resolve()
    assert manifest.FILES["model_index.json"].size_text == "1 KB"
    # both versions of the model file are in models.json, only the standard one is a download (kandinsky.STANDARD switches)
    raw = {e["name"]: e for e in json.loads(manifest.MODELS_JSON.read_text(encoding="utf-8"))["files"]}
    assert {K.INT8, K.W4A8} <= set(raw) and {K.STANDARD, K.OTHER} == {K.INT8, K.W4A8} and K.OTHER not in manifest.FILES
    # the other version counts when it is alone or picked in Model Links; its path goes out then
    m = comfy_folder(weights=K.OTHER)
    tpl = json.loads(WF.read_text(encoding="utf-8"))
    alone = inv_of(m, unet=[K.OTHER])
    assert alone.tab_status(K.KEY).state == "ready" and variants.in_use(tpl, alone.found).file == K.OTHER
    alone.apply_names(tpl)
    assert tpl["2"]["inputs"]["transformer_weights"].endswith(K.OTHER)
    both = [K.INT8, K.W4A8]
    assert inv_of(m, unet=both).found(K.STANDARD) == K.STANDARD
    assert inv_of(m, unet=both, mapping={K.STANDARD: K.OTHER}).found(K.STANDARD) == K.OTHER


def main():
    graph_checks()
    factor_checks()
    lock_checks()
    error_checks()
    file_checks()
    print("ALL OK (Kandinsky ImageSR)")


if __name__ == "__main__":
    main()
