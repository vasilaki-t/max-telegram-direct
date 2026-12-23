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

## Independent Python-server frontend

The public Pages frontend and standalone browser frontend share the same
`src/app.js` and `src/app.css`. To prepare a same-origin bundle for an existing
Python backend that advertises `browser_login: true`:

```sh
python scripts/build-server-ui.py /tmp/max-ui-staging
```

Review and replace only the three frontend files on the authorized server
after backing them up. The builder removes the cross-origin configuration
and keeps the existing backend asset routes. It neither changes server
configuration nor touches Telegram sessions. The access key form is only
enabled on the same origin when the server explicitly enables browser
authentication, never on GitHub Pages.
