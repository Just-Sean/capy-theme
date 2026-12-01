# src/capy_theme/themes/models/theme.py

**What it is:** the `Theme` model, a theme's **draft**.

**Fields:**

- `name`, `slug`: admin labels. Renaming needs no publish.
- `base`: the name of the built-in daisyUI theme to start from. It's checked in `clean()` rather than stored as fixed choices, because the allowed list depends on a setting. A theme is a **single scheme** (light or dark); the `scheme` property derives it from the base (`None` if the base is unknown).
- `settings`: a JSON field holding **every override** (colors, shape, fonts, type, images, branding, custom CSS). Because a theme is one scheme, the overrides are one set, not split by mode. It's validated against `settings.schema.json` on every save.
- `offered_to_visitors`: lists the theme in the themes catalog, so a consumer can offer it to visitors once it's published.
- `live_revision`: the published revision pages use. Only publishing changes it.
- `public_id`, `created_at`, `updated_at`.

**The three extra permissions** are defined here: `publish_theme`, `edit_custom_css`, `import_theme`.

**Important behavior:**

- **`save()`:**
  - validates settings even when called from code, not just forms
  - **never overwrites `live_revision`** in an ordinary save, so a stale copy can't undo someone's publish
  - calls **`_drop_mismatched_defaults()`**: a theme is the default for its own scheme only, so if its base (and therefore its scheme) changed, any undated default assignment it still held for the *other* scheme is dropped — the theme stops being a default until it's activated again. What was dropped is recorded on `defaults_dropped` so the admin and editor can tell the user. An unknown base (no scheme) is left alone.
- **`clean()`:**
  - chosen fonts must exist in the library
  - chosen images must be this theme's own, uploaded for that slot
  - the base must be allowed
- **`scheme`:** the theme's scheme, `"light"` or `"dark"`, read from the base (`None` if the base no longer exists in daisyUI).
- **`snapshot()`:** the draft's whole look as a dict, which is what a revision stores:
  - the base **and its full daisyUI values** (plus the derived `scheme`), so a later daisyUI update can't change a published theme
  - the settings
  - details of the chosen images and fonts
- **`base_changes()`:** notes for the admin when daisyUI has changed or removed a published theme's base.
- **`has_unpublished_changes`:** whether the draft differs from the live revision.
