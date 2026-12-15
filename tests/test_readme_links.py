# tags: release
"""README for humans (5.11.2026): every jump link (#section) points at a real heading, and every file or picture the README
links to exists in the repo. The quick start, the install sections and the help table must stay in place.

    python tests/test_readme_links.py
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# the public pages the README links to (since 1.3.5, user 15.12.); tools/export_release.py DOCS_KEEP lists the same files,
# so they travel to the public repo (checked below when tools/ is here)
PAGES = ("docs/install-windows.md", "docs/install-linux.md", "docs/install-macos.md", "docs/update.md", "docs/help.md",
         "docs/manual-install.md", "docs/styles.md", "docs/model-downloads.md", "docs/usage-tips.md")
texts = {"README.md": (ROOT / "README.md").read_text(encoding="utf-8")}
for name in PAGES:
    assert (ROOT / name).exists(), f"public page missing: {name}"
    texts[name] = (ROOT / name).read_text(encoding="utf-8")
text = texts["README.md"]
alltext = "\n".join(texts.values())


def slug(heading: str) -> str:
    """GitHub's anchor: lower case, punctuation removed, spaces become hyphens."""
    s = re.sub(r"[^\w\- ]", "", heading.strip().lower())
    return s.replace(" ", "-")


def headings_of(page: str) -> list[str]:
    """Headings outside code fences, also the folded ones (<summary><h2>)."""
    body, fenced = [], False
    for line in page.splitlines():
        if line.strip().startswith("```"):
            fenced = not fenced
            continue
        if not fenced:
            body.append(line)
    found = [re.sub(r"^#+\s*", "", l) for l in body if re.match(r"^#{1,6}\s", l)]
    return found + re.findall(r"<summary><h[1-6]>([^<]+)</h[1-6]>", page)


def anchors_of(page: str) -> set[str]:
    return {slug(h) for h in headings_of(page)} | set(re.findall(r'<a id="([^"]+)"></a>', page))


headings = headings_of(text)
anchors = anchors_of(text)
page_anchors = {name: anchors_of(t) for name, t in texts.items()}

# 1. the sections a newcomer is sent to: the README keeps Before you start, the rest has a page of its own (1.3.5)
assert "Before you start" in headings, "heading missing: Before you start"
for name, want in (("docs/install-windows.md", "Install on Windows"), ("docs/install-linux.md", "Install on Linux"),
                   ("docs/install-macos.md", "Install on macOS (beta)"), ("docs/help.md", "Help"), ("docs/update.md", "Update"),
                   ("docs/manual-install.md", "Manual install and known limitations"), ("docs/model-downloads.md", "Model downloads"),
                   ("docs/styles.md", "Style prompt examples"), ("docs/usage-tips.md", "Documentation / Usage Tips")):
    assert headings_of(texts[name])[0] == want, f"{name} must start with the heading {want}"
    assert "[← Back to the README](../README.md)" in texts[name], f"{name}: link back to the README missing"
for gone in ("Licences of the models", "First start", "Quick start", "How it fits together", "Technical details", "Good to know", "Functions at a glance", "More features"):      # removed 16.11. (user: absolute minimum); 17.11.: one full install section per system, Quick start became Before you start; How it fits together 28.11. (README check U1)
    assert gone not in headings, f"heading back: {gone}"
# Credits came back 28.11. (issue #6, user: "B ... ganz unten credits"): the last heading, naming the upstream fork
assert headings and re.findall(r"^## (.+)$", text, re.M)[-1] == "Credits", "Credits must be the last section"
credits = text.split("## Credits", 1)[1]
assert "photocraft-comfyui-bridge" in credits and "Peszemeszek" in credits, "Credits must name the upstream"
assert "Photos: Magnific, Freepik, Pexels" in credits, "photo credit line missing"
assert "every line of it was written" not in text, "PxC is not all new code: the upstream code is still in it"

# 2. jump links: #anchor inside the page, page.md#anchor to another page (relative to the folder of the page)
def local_links(page_text: str):
    """(target, anchor) of every markdown link or href that is not an address on the web."""
    for target in re.findall(r"\]\(([^)\s]+)\)|href=\"([^\"]+)\"", page_text):
        t = target[0] or target[1]
        if t.startswith(("http:", "https:", "mailto:", "../../actions/")):
            continue
        yield (t.split("#", 1) + [""])[:2]


assert re.findall(r"\]\(#([^)]+)\)", text), "no jump links"
for name, page_text in texts.items():
    folder = (ROOT / name).parent
    for target, anchor in local_links(page_text):
        dest = (folder / target).resolve() if target else ROOT / name
        assert dest.exists(), f"{name}: linked file missing: {target}"
        if anchor:
            rel = dest.relative_to(ROOT).as_posix()
            assert rel in texts, f"{name}: the anchor #{anchor} points into {rel}, which this test does not read"
            assert anchor in page_anchors[rel], f"{name}: link to {target}#{anchor} has no heading"
    # pictures (src and srcset) relative to the page
    for target in re.findall(r"(?:src|srcset)=\"((?!https?:)[^\"]+)\"", page_text):
        assert (folder / target).resolve().exists(), f"{name}: picture missing: {target}"

# 2b. every file the README or a page links to is in the public export (tools/ is private: skipped where it is not here)
if (ROOT / "tools" / "export_release.py").exists():
    sys.path.insert(0, str(ROOT / "tools"))
    import export_release as ex  # noqa: E402
    assert set(PAGES) == set(ex.DOCS_KEEP), "the public pages and export_release.DOCS_KEEP must be the same list"
    for name, page_text in texts.items():
        folder = (ROOT / name).parent
        for target, _anchor in local_links(page_text):
            if target:
                rel = (folder / target).resolve().relative_to(ROOT).as_posix()
                assert not ex.excluded(rel), f"{name} links {rel}, which the release export leaves out"

# 3b. badges (17.11.): a CI badge is a relative GitHub link (../../actions/...), so the README names no repository (check 5) and
# works in whichever repo it is exported to; the workflow it points at must exist. No hard-coded test counts (a static number
# drifts: the companion project's badge said 194 while its text said 152). The Install matrix badge was taken out by the user
# on pxc (25.11.); licence, platform and Python stay.
if "../../actions/workflows/install-matrix.yml/badge.svg" in text:
    assert (ROOT / ".github" / "workflows" / "install-matrix.yml").exists(), "the CI badge points at a workflow that is gone"
badge_lines = [l for l in text.splitlines() if l.startswith("[![")]
assert len(badge_lines) >= 3, "the badge block is incomplete"
assert not re.search(r"badge/tests?-", text, re.I), "no static test-count badge"

# 4. the window screenshots: the old ones were deleted (user 24.11.: "die alten readme screenshots kannst du inzwischen
# löschen"); new ones come with the README pictures (docs/plan/readme-bilder.md); every picture linked is checked in 3.

# 5. a placeholder repository is fine until the public repo exists, but no private path or name may sneak in
private = ("C:\\" + "programs", "Phil" + "ipp", "phil-" + "had" + "erer")     # built from parts: the export scan must not find the names in this file
example = "C:\\" + "programs\\pxc"     # the README's example install folder is allowed (user 11.11.), nothing else under it
clone = "github.com/" + "phil-" + "had" + "erer" + "/pxc.git"     # the public clone address (user 18.11.), nothing else with the name
checked = alltext.replace(example, "").replace(clone, "")
assert not any(x in checked for x in private), [x for x in private if x in checked]

# 6. the examples (18.11., replaces the fold of 17.11.): the README shows a short teaser with a button to EXAMPLES.md, both
# written by tools/make_more_examples.py between its markers; EXAMPLES.md holds every example in the user's order, no outer
# fold (closing it left the reader far down the README)
assert text.count("<!-- examples:start -->") == 1 and text.count("<!-- examples:end -->") == 1, "examples markers"
ex = text[text.index("<!-- examples:start -->"):text.index("<!-- examples:end -->")]
assert '<a id="examples"></a>' in ex and "## Examples" in ex and "<details>" not in ex, "the Examples teaser is wrong"
assert '<a href="EXAMPLES.md"><img src="readme-images/all-examples.svg"' in ex, "the button to EXAMPLES.md is missing"
assert (ROOT / "readme-images" / "all-examples.svg").exists(), "the button picture is missing"
assert text.index("<!-- examples:start -->") < text.index("## Before you start"), "examples belong at the top"
assert ex.index("<table>") < ex.index('<a href="EXAMPLES.md"><img src="readme-images/all-examples.svg"'), \
    "the button goes below the two main pictures (user 18.11.)"
assert "Photos: Magnific" not in ex, "no photo credit in the README: the credited photos are only on EXAMPLES.md (user 18.11.)"
# the front page (1.3.5, user 15.12.): New in <newest version> at the top, then Examples, New features, Features, Before you start
# and the links to everything else; the older "New in" lists live in the CHANGELOG
order = ["## New in 1.3.5", "<!-- examples:start -->", "<!-- examples:end -->", "## New features", "## Features",
         "**[Documentation / Usage Tips](docs/usage-tips.md)**", "## Before you start", "## More pages", "## License", "## Credits"]
pos = [text.index(x) for x in order]
assert pos == sorted(pos), "the order of the front page is wrong"
assert len(re.findall(r"^## New in ", text, re.M)) == 1, "the README shows only the newest version's features"
assert "Functions at a glance" not in headings and "Good to know" not in text, "details belong to docs/usage-tips.md"
feat = text[text.index("## Features"):text.index("## Before you start")]
assert "**Supported models:**" in feat and "**Eight generation modes**" in feat, "Features list"
assert feat.index("**Supported models:**") < feat.index("**Eight generation modes**"), "the models come first (user 18.11.)"
# every function of the list links to its place in Functions at a glance
tips = texts["docs/usage-tips.md"]
tips_fn = tips[tips.index("## Functions at a glance"):tips.index("## Which model offers which function")]
for fn in ("Text to Image", "Layout to Image", "Expand Image", "Fill Selection", "Add something new", "Edit what's there",
           "Remove Selection", "Edit", "Edit image", "Multi image edit", "Sketch to image", "Scribble on photo",
           "Scribble with reference", "Refine Image", "Upscale"):
    assert re.search(rf"^#{{3,4}} {re.escape(fn)}$", tips_fn, re.M), f"usage tips: no heading for {fn}"
    assert f"(docs/usage-tips.md#{slug(fn)})" in feat, f"Features: {fn} does not link to its place in Functions at a glance"
for model in ("Ideogram 4.6", "Qwen Image 2.1", "Flux 3 Klein", "Flux 2 Klein", "Fibo 2.0 Edit Turbo", "MiniMax H3 Image", "MOSS Image",
              "Ideogram 4", "Krea 2 Turbo", "Z-Image Turbo", "Kandinsky ImageSR 2.0"):
    assert re.search(rf"^  - {re.escape(model)}(?: \(|$)", feat, re.M), f"Supported models: {model} missing"
for bad in ("TODO", "TBD", "XXX", "lorem", "coming soon", "to be added"):
    assert bad.lower() not in alltext.lower(), f"placeholder text on a page: {bad}"
assert "(docs/styles.md)" in text, "the style examples have their own page; the README must link it"
page = (ROOT / "EXAMPLES.md").read_text(encoding="utf-8")
pics = re.findall(r'<img src="(readme-images/examples/[^"]+)"', page)
assert len(set(pics)) >= 10, "too few example pictures"
missing = [x for x in set(pics) if not (ROOT / x).exists()]
assert not missing, f"EXAMPLES.md pictures missing: {missing}"
assert "[← Back to the README](README.md)" in page and "Photos: Magnific, Freepik, Pexels" in page
assert not page.lstrip().startswith("<details>") and "<summary><h2>" not in page, "no outer fold on the examples page"
order = ["Text to Image", "Edit image", "Layout to Image", "Edit image › Prompt Templates (built in)", "Fill Selection", "Remove Selection",
         "Multi image edit", "Sketch to image", "Scribble on photo", "Scribble with reference", "Expand Image"]   # user 18.11.
found = [h for h in re.findall(r"<b>([^<]+)</b>", page) if h in order]
assert found == [h for h in order if h in found] and len(found) >= 8, f"order of the examples: {found}"
assert not any(x in page for x in private), "private name on the examples page"

# the logo and the function icons (user 18.11.): one blue file each since 29.11. (srcset is not caught above)
for target in re.findall(r'srcset="([^"]+)"', text):
    assert (ROOT / target).exists(), f"dark-mode picture missing: {target}"
assert 'src="readme-images/logo.png"' in text and (ROOT / "readme-images/logo.png").exists(), "logo"   # one picture on the window's grey (18.11.)
for name in ("text-to-image", "expand", "fill", "remove", "edit", "refine", "upscale"):     # two functions again (22.11.)
    assert f'<img src="readme-images/icons/{name}.png"' in text and (ROOT / f"readme-images/icons/{name}.png").exists(), f"icon {name}"
    assert not (ROOT / f"readme-images/icons/{name}-dark.png").exists(), f"old dark icon left: {name}"
assert '<img src="readme-images/icons/cut.png"' in text and 'icons/pick.png' not in text, "one Cut out button since 30.11. (the Pick object icon of 29.11. went)"
# the button icons of More features and the gear steps (user 29.11.: "1,2,3"), each made by tools/make_readme_icons.py
sys.path.insert(0, str(ROOT / "tools"))
import make_readme_icons  # noqa: E402
for name in make_readme_icons.BUTTONS:
    assert (f'<img src="readme-images/icons/{name}.png"' in text or f'<img src="../readme-images/icons/{name}.png"' in alltext) and (ROOT / f"readme-images/icons/{name}.png").exists(), f"icon {name}"
table = tips_fn
for name in make_readme_icons.FUNCTIONS:
    assert f'icons/{name}.png' in table, f"function icon missing under Functions at a glance: {name}"
assert alltext.count('icons/gear.png') >= 4, "gear icon in install step 4 and the update section"

print("ALL OK (readme links)")
sys.exit(0)
