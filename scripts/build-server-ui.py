"""Generate an opt-in same-origin UI bundle for the existing Python gateway."""
import argparse
import hashlib
import re
from pathlib import Path
root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument("destination",type=Path,help="New staging folder, not a live application")
args=parser.parse_args()
out=args.destination
if out.exists() and any(out.iterdir()):
    raise SystemExit("Use an empty staging folder; never overwrite the server directly.")
out.mkdir(parents=True,exist_ok=True)
html=(root/"index.html").read_text()
html=re.sub(r'<meta name="api-origin-config"[^>]+>\n','',html)
html=html.replace("connect-src 'self' https://*.trycloudflare.com;","connect-src 'self';")
# The older Python static handler only allows app.js and app.css.
# Keep its existing paths; leave install metadata on the public Pages build.
html=re.sub(r'<link rel="(?:manifest|icon|apple-touch-icon)"[^>]+>\n','',html)
for ext in ("js","css"):
    data=(root/"src"/f"app.{ext}").read_bytes()
    digest=hashlib.sha256(data).hexdigest()[:16]
    html=re.sub(rf'\./assets/app\.[0-9a-f]{{16}}\.{ext}',f'/assets/app.{ext}?v={digest}',html)
    (out/f"app.{ext}").write_bytes(data)
(out/"index.html").write_text(html)
print("Staged same-origin bundle",out)
