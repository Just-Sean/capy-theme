# src/capy_theme/templatetags/capy_theme.py

**What it is:** the template tags a project uses to read the active theme's **data**. capy-theme exposes data; it does not render UI or apply the theme to the page. A consumer links the stylesheet and builds its own chrome from the data. Load them with `{% load capy_theme %}`.

| Tag / filter | Where | Gives |
| --- | --- | --- |
| `{% theme_artifacts as a %}` | anywhere | the active theme's artifacts (`get_artifacts()`), e.g. `{{ a.stylesheet_url }}` or `{{ a.logos.logo_email.url }}`; `None` if no theme is published. URLs are absolute |
| `{% theme_catalog as themes %}` | anywhere | the available themes as data, for a consumer to render its own picker — each is `{slug, name, scheme, default, swatch, background, assets_url, stylesheet_url}`; the same data as `/theme/themes.json`, an empty list when nothing is published |
| `{% theme_assets "ocean" as assets %}` | anywhere | one theme's assets by slug (or `"default"`), same shape as `{% theme_artifacts %}`; `None` for an unknown, unpublished or not-offered theme |
| `capy_get` filter | anywhere | looks up a dict value by a variable key, e.g. `{{ swatches\|capy_get:mode }}` (and for keys with dots, `{{ a.icons\|capy_get:"icon-192.png" }}`) |

`{% theme_artifacts %}` and `{% theme_assets %}` return `None` when no theme is published, and `{% theme_catalog %}` returns an empty list, so a fresh install doesn't break pages.
