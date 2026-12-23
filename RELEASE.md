# Static frontend releases

Edit `src/app.js` and `src/app.css`, then run:

```sh
python scripts/build-assets.py
python tests/assets-release.py
node --check src/app.js
```

Commit the source changes, updated index and generated hashed assets together.
Do not edit existing hashed assets or the legacy `assets/app.js` and
`assets/app.css` files. Old HTML documents may still reference them.
Keep old hashed assets so cached HTML can load the matching version.
Before reporting deployment, verify the public HTML references assets
with the expected content hashes. Keep the server configuration independent.
Browser tests use synthetic data, not real Telegram or MAX accounts.
