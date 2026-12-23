"""Build content-addressed static assets; retain older assets for cached HTML."""
import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
html_path = ROOT / "index.html"
html = html_path.read_text(encoding="utf-8")
for ext in ("js", "css"):
    source = (ROOT / "src" / f"app.{ext}").read_bytes()
    digest = hashlib.sha256(source).hexdigest()[:16]
    name = f"app.{digest}.{ext}"
    path = ROOT / "assets" / name
    if path.exists() and path.read_bytes() != source:
        raise RuntimeError(f"Asset hash collision: {name}")
    if not path.exists():
        path.write_bytes(source)
    html, count = re.subn(
        rf"(?<=\./assets/)app(?:\.[0-9a-f]{{16}})?\.{ext}(?:\?v=[^\"]+)?(?=\")",
        name, html,
    )
    if count != 1:
        raise RuntimeError(f"Expected exactly one {ext} asset link, got {count}")
if html_path.read_text(encoding="utf-8") != html:
    html_path.write_text(html, encoding="utf-8")
