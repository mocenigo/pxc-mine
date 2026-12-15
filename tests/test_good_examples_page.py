# tags: tools
"""The page of the good pictures saves his OK and note per row (tools/collect_good_examples.py --serve)."""
import json
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import collect_good_examples as cg  # noqa: E402

with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp)
    (folder / "info.json").write_text(json.dumps({"edit/hund/a.webp": {"function": "edit", "motif": "hund"}}), encoding="utf-8")
    srv = cg.make_server(0, folder)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}/auswahl"

    def post(row, ok, note, origin=None):
        req = urllib.request.Request(url, json.dumps({"id": row, "ok": ok, "note": note}).encode(), method="POST")
        if origin:
            req.add_header("Origin", origin)
        try:
            return urllib.request.urlopen(req, timeout=5).status
        except urllib.error.HTTPError as e:
            return e.code

    saved = lambda: json.loads((folder / "auswahl.json").read_text(encoding="utf-8"))     # noqa: E731
    assert json.loads(urllib.request.urlopen(url, timeout=5).read()) == {}
    assert post("edit/hund", True, "schön") == 204 and saved() == {"edit/hund": {"ok": True, "note": "schön"}}
    assert json.loads(urllib.request.urlopen(url, timeout=5).read()) == saved()
    assert post("edit/katze", True, "") == 400 and post("edit/hund", True, "", "http://example.com") == 403
    assert saved() == {"edit/hund": {"ok": True, "note": "schön"}}
    assert post("edit/hund", False, "nur Notiz") == 204 and saved()["edit/hund"]["ok"] is False
    assert post("edit/hund", False, "") == 204 and saved() == {}
    srv.shutdown()
    srv.server_close()
print("ok")
