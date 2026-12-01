# src/capy_theme/themes/active.py

**What it is:** decides **which themes a domain gets** — a default light theme and a default dark theme — and caches the answer so a normal page load doesn't query the database. There's no per-request, per-viewer resolution: a consumer fetches a theme's assets from the catalog and switches between the light and dark defaults with its own toggle.

**The rules, per scheme (light and dark), in order:**

1. A running scheduled assignment for this domain, then this domain's undated default.
2. A running scheduled assignment for every site (the blank site), then the every-site undated default.

If schedules overlap, the most recently started wins. A theme is the default for its own scheme only.

**Main functions:**

- `default_themes(request)`: `{"light": theme or None, "dark": theme or None}` for the request's domain, each with its live revision.
- `primary_theme(request)`: the domain's default light theme, or its dark one if there's no light default — for a single-theme consumer such as an email or a PWA manifest.
- `offered_themes()`: the published themes offered to visitors, by name (for the catalog).
- `catalog_theme(slug, request)`: a published theme a consumer may fetch by slug — one offered to visitors, or `"default"` / its own slug for a domain default.
- `default_theme(scheme, site)`: the undated default theme for one scheme on a site, or None. Read from the database, not the cache. The admin and the editor use it to decide whether to offer activating (#273).
- `activate(theme, site)`: makes the theme the default for **its** scheme, for every site or one domain. Raises `NotPublished` if it was never published, or `UnknownBase` if its base no longer exists in daisyUI (so it has no scheme). First drops any stale undated default the theme still held for the *other* scheme, so activating can't leave two defaults.
- `theme_at(when, scheme, site)`: uncached; the admin's schedule page uses it.
- `scheduled_assignments(site)`

**Caching:**

- The state per domain is cached for `CAPY_THEME_CACHE_SECONDS`, but expires early at the next schedule start or end, so schedules switch on time. A cache outage falls back to the database, and a database outage falls back to no theme, so even the 500 page renders.
- `clear_cache()` changes a "generation" key, which drops every domain's cache at once. `signals.py` calls it on every change.
- **The user-facing messages** (`not_published_message`, `unknown_base_message`, `default_dropped_message`): built here from the theme, never read back from an exception, so nothing else can leak into them (CodeQL).
