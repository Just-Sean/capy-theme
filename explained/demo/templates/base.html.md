# demo/templates/base.html

**What it is:** the demo's page layout, which other pages extend. It shows how a **v2 consumer** puts capy-theme on its pages: capy-theme **exposes** the theme's data and the page links and renders it itself — capy-theme injects nothing.

**How it uses capy-theme:**

- `{% load tailwind_cli capy_theme %}` loads the tags.
- `{% theme_artifacts as theme %}` reads the published theme's data (stylesheet URL, logos, branding, …) into `theme`.
- In `<head>`, after `{% tailwind_css %}`, the page links the theme's own stylesheet itself: `{% if theme %}<link rel="stylesheet" href="{{ theme.stylesheet_url }}">{% endif %}`.
- `class="... capy-bg-pattern"` on `<body>` shows the theme's background pattern image, if one is set.
- **The header:**
  - the logo is the page's own markup: if `theme.logos.logo_main` is set it renders an `<img class="capy-logo">` with the logo's URL, alt, width and height (its height comes from the theme's stylesheet, so no size classes); otherwise it shows `theme.branding.site_name` (or "Capy Theme demo").
  - `theme.branding.tagline`, when set, shows next to the logo.
- An Admin link, and `<main>` holding each page's content.

The page sets no `data-theme` and builds no light/dark toggle: a theme is a single scheme, and the stylesheet carries it. capy-theme adds no template tags that inject a stylesheet, HTML attributes, a toggle or a theme picker — a v2 consumer links the stylesheet itself and builds its own chrome from the exposed data.
