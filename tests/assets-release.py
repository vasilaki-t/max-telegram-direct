"""Check consistency between entry point and immutable release assets."""
import hashlib,re,subprocess,sys
from pathlib import Path

root=Path(__file__).resolve().parents[1]
index=root/'index.html'
original=index.read_bytes()
subprocess.run([sys.executable,str(root/'scripts/build-assets.py')],check=True)
assert index.read_bytes()==original, "Run scripts/build-assets.py before release"
for ext in ('js','css'):
    source=(root/'src'/f'app.{ext}').read_bytes()
    digest=hashlib.sha256(source).hexdigest()[:16]
    name=f'app.{digest}.{ext}'
    assert f'./assets/{name}"' in original.decode()
    assert (root/'assets'/name).read_bytes()==source
# Older cached HTML still loads exactly the last pre-migration bundles.
for name,expected in {
 'app.js':'873194da1aff89a6c0677d5361156f62f2513c7cab0e8e610b3a1ddc2b8be3a4',
 'app.css':'2f840db2f6dfd60a8dadc94ce794ccdf10514de388a62aa6f04668949ad5942f',
}.items():
    assert hashlib.sha256((root/'assets'/name).read_bytes()).hexdigest()==expected
# All retained hashed bundles must continue matching their URL.
for asset in (root/'assets').glob('app.*.*'):
    digest=asset.name.split('.')[1]
    assert hashlib.sha256(asset.read_bytes()).hexdigest()[:16]==digest
print('Current HTML matches exact asset bytes; legacy bundles preserved; build is idempotent.')
