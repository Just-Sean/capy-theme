# src/capy_theme/urls.py

**What it is:** the app's URL routes. A project includes them with `path("theme/", include("capy_theme.urls"))`, so all of these sit under `/theme/`.

| URL | What |
| --- | --- |
| `live-edit/` | The live editor page (staff only) |
| `editor/<id>/state/`, `preview/`, `suggestions/`, `save/`, `upload/`, `publish/` | The live editor's JSON endpoints (staff only) |
| `editor/<id>/components/`, `icon-preview.png`, `custom.css` | The Components view and its helpers (staff only) |
| `themes.json` | The public JSON API: the themes catalog |
| `themes/<slug>.json` | The public JSON API: one theme's assets (`<slug>` may be `default`) |
| `tokens.json`, `daisyui-theme.css` | Downloads: design tokens, the daisyUI theme block |
| `custom/<version>.css` | A revision's custom CSS |
| `<version>.css` | A revision's theme stylesheet |

Each API view (plain Django or DRF) is chosen once, when the URLs load (`catalog_view()` / `assets_view()`). The stylesheet route comes last because it matches any `<something>.css`.
