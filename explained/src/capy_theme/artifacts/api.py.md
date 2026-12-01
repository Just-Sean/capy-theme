# src/capy_theme/artifacts/api.py

**What it is:** the public, read-only **JSON API** for React or Vue front ends, mobile apps and other services. It has two endpoints:

- **`/theme/themes.json`** — the themes **catalog** (the available themes as a list). Served by `theme_catalog_api` / `catalog_payload()`, which never return None; an empty catalog is `[]`.
- **`/theme/themes/<slug>.json`** — one theme's **assets** (same shape as `build_artifacts()`; `<slug>` may be `default`). Served by `theme_assets_api` / `theme_payload()`.

- Both carry an **ETag**, a hash of the data, and answer **304 Not Modified** when the client sends back a matching ETag in `If-None-Match`.
- The assets endpoint is a 404 with `{"error": ...}` when there's no such published theme.
- Responses are cacheable for 60 seconds; they're keyed by slug, not by a cookie, so there's no `Vary: Cookie`.
- **`api_mode()` / `catalog_view()` / `assets_view()`:** pick the view once, when the URLs load, from `CAPY_THEME_API`:
  - `"auto"` uses DRF if the project has it
  - `"drf"` always uses DRF, and errors if DRF isn't installed
  - `"django"` always uses the plain view

capy-theme sets no CORS headers. A project allows other domains itself, e.g. with `django-cors-headers`.
