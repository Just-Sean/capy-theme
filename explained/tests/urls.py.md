# tests/urls.py

**What it is:** the stand-in project's URLs:

- the admin
- capy-theme's URLs under `/theme/`
- an ordinary project page at `/page/` that reads `{% theme_artifacts %}` and links the theme's stylesheet from that data (`t.stylesheet_url`), the way a v2 consumer does — capy-theme injects nothing into the page itself

The editor-access tests load `/page/` to confirm the editor is never injected into a consumer page, and a color-limits test loads it too.
