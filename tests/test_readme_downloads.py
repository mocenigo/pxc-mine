# tags: release, models
"""Download menus (7.11.2026; since 1.3.5 on the page docs/model-downloads.md, the README only links it): the block between
the model-downloads markers is exactly what tools/update_readme_downloads.py makes from manifest.py and models.json, every
model has a menu, every download link of the manifest appears, every file link of the README and the pages is listed there,
and the custom node packs are named with their links.

    python tests/test_readme_downloads.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
if not (ROOT / "tools" / "update_readme_downloads.py").exists():     # tools/ is private since 17.11. (release export)
    print("  (tools/ not here: README download menus not checked)")
    sys.exit(0)
sys.path.insert(0, str(ROOT / "tools"))
import update_readme_downloads as u  # noqa: E402
from pccomfy import manifest  # noqa: E402

text = (ROOT / "README.md").read_text(encoding="utf-8")
assert u.START not in text and u.END not in text, "the download lists live on docs/model-downloads.md only (1.3.5)"
assert "(docs/model-downloads.md)" in text, "the README must link the downloads page"
doc = u.DOC.read_text(encoding="utf-8")     # the public page (user 16.11.: up to date, written by the tool)
assert u.START in doc and u.END in doc, "markers missing in docs/model-downloads.md"
assert u.update(doc) == doc, "docs/model-downloads.md is out of date: run python tools/update_readme_downloads.py"
assert "[← Back to the README](../README.md)" in doc

block = doc[doc.index(u.START):doc.index(u.END)]
from pccomfy import models  # noqa: E402
for key, title in u.TITLES.items():
    # a model hidden for the release (Ming, user 8.12. late) has no menu; every other one has
    assert (f"<b>{title}</b>" in block) == (key not in models.RELEASE_HIDDEN), f"menu for {title}"
assert block.count("<details>") == block.count("</details>") == len(set(u.TITLES) - set(models.RELEASE_HIDDEN)) + 1      # without hidden models (8.12.); + Cut out models (Remove background and SAM 3 in one tab, 9.12.)
assert "<b>Cut out models</b> (Cut out window" in block and "sam3.1_multiplex_fp16.safetensors" in block and "RMBG-3.0-Comfy" in block

# every file that has a link and belongs to a tab appears with its link; a model built but not shown yet
# (models.PENDING) gets its README menu when it is shown; SDXL, shown since SX5 (3.12.), gets its menu with SX7 (README_LATER;
# then tools/update_readme_downloads.py TITLES needs it and this exception goes)
from pccomfy import models  # noqa: E402
README_LATER = {"sdxl"}
hidden = {m.key for m in models.PENDING} | README_LATER
used = {n for k, t in manifest.TABS.items() if k not in hidden for n in (*t.required, *t.optional,
                                                    *[x for s in t.modes.values() for x in (*s.requires, *s.optional)])}
for n in sorted(used):
    f = manifest.FILES.get(n)
    if f is not None and f.url:
        assert f.url in block, f"link missing in the README: {n}"

# the custom node packs, named with a link
for name, url in (("ComfyUI-KJNodes", "https://github.com/kijai/ComfyUI-KJNodes"), ("ComfyUI-GGUF", "https://github.com/city96/ComfyUI-GGUF")):
    assert f"[{name}]({url})" in text + doc + (ROOT / "docs" / "usage-tips.md").read_text(encoding="utf-8"), f"custom node {name} without a link"
assert any(url == "https://github.com/kijai/ComfyUI-KJNodes" for _p, _n, url in manifest.NODE_PACKS)
for _p, _n, url in manifest.NODE_PACKS:
    if url == "https://github.com/comfyanonymous/ComfyUI":
        continue      # ComfyUI itself: named as "ComfyUI 0.4x or newer" under the models
    assert url in doc, f"the downloads page does not link the node pack {url}"

# every file download link anywhere in the README or a public page is listed on the downloads page
import re  # noqa: E402
file_url = re.compile(r"\]\((https://(?:huggingface\.co/[^)]+/resolve/|civitai\.com/api/download/|raw\.githubusercontent\.com/)[^)]*)\)")
for page in ["README.md", *(f"docs/{n}" for n in ("install-windows.md", "install-linux.md", "install-macos.md", "update.md", "help.md",
                                                  "manual-install.md", "styles.md", "usage-tips.md"))]:
    f = ROOT / page
    if f.exists():
        for url in file_url.findall(f.read_text(encoding="utf-8")):
            assert url in doc, f"{page} links a download that the downloads page does not list: {url}"

# the smaller variants (user 22.11.): only tested ones that unlock the model alone, each with its link, the base in the needed list
from pccomfy import variants  # noqa: E402
for key, items in u.SMALLER.items():
    assert key in manifest.TABS
    for name, folder, size, url, base in items:
        v = next((v for v in variants.VARIANTS if v.file == name), None)
        assert v is not None and v.alias and v.base == base, f"{name} is no tested variant of {base}"
        assert base in manifest.TABS[key].required and 0 < size < manifest.FILES[base].size
        assert url in block and url.endswith("/" + name) and folder.startswith("models/")
assert "about 29.4 GB with the smaller variant" in block      # MiniMax: the outpaint LoRA counts as Expand only (G47, 9.12.)

# Z-Image Base (9.12.): an other version with its link, a tested variant of the Turbo file
from pccomfy import variants  # noqa: E402
for key, rows in u.OTHER.items():
    for name, folder, size, url, base, what in rows:
        v = next((v for v in variants.VARIANTS if v.file == name), None)
        assert v is not None and v.base == base and base in manifest.TABS[key].required, name
        assert url in block and url.endswith("/" + name) and what in block
assert "Other version (pick it in the settings under Model Links" in block and "z_image_int8_convrot.safetensors" in block
print("ALL OK (readme downloads)")
