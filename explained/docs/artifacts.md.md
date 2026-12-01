# docs/artifacts.md

**Covers:** how other code gets the theme.

- `get_artifacts()` and `{% theme_artifacts %}`: everything published, as data
- **the JSON API:** the themes catalog (`/theme/themes.json`) and per-theme assets (`/theme/themes/<slug>.json`), with ETag/304 caching
- `CAPY_THEME_API` (plain Django view or a DRF view that appears in generated API docs)
- **design tokens** in the W3C format, for Figma and similar tools
- **daisyUI theme blocks** for projects that compile the theme into their own Tailwind build

**Code it describes:** `src/capy_theme/artifacts/`.
