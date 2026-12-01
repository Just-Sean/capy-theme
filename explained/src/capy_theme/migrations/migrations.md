# src/capy_theme/migrations/

**Database migrations:** Django's step-by-step record of how capy-theme's tables were created and changed. A project applies them with `manage.py migrate`. **Never edit an existing migration.** Each change to the models gets a new one, made with:

    uv run django-admin makemigrations capy_theme --settings=tests.settings --pythonpath=.

Some are **data migrations** (`RunPython`) that move existing data along when the shape of the data changed. Those keep their own frozen copies of any data they need, so later code changes can't break them. Ruff skips this folder, and test coverage doesn't count it.

| Migration | Does |
| --- | --- |
| 0001 | Creates `Theme` |
| 0002 | Creates `ThemeRevision`, `Theme.live_revision`, the unique revision number rule |
| 0003 | Creates `ThemeAssignment` (which theme is active, per site, with schedule dates) |
| 0004 | Revisions store their bases' full values and get a `css_version` (data migration) |
| 0005 | Themes get a logo; old revisions get an empty logo (data migration) |
| 0006 | The extra permissions (publish, custom CSS, import) |
| 0007 | Creates `Font` and `FontFile` |
| 0008 | Adds the 13 system font stacks to the library (data migration) |
| 0009 | Creates `ThemeAsset` and `ThemeAssetVariant` |
| 0010 | Moves each theme's single logo into the main logo slot (data migration) |
| 0011 | Removes the old web app manifest and link-preview settings (data migration, #143) |
| 0012 | Adds `Theme.offered_to_visitors` |
| 0013 | The `ScheduledTheme` admin view (a proxy model) |
| 0014 | The `SiteTheme` admin view (a proxy model) |
| 0015 | Renames `Font.licence` to `Font.license`, keeping the values (#199) |
| 0016 | Adds validators to `Font.fallback_stack`, `Font.family` and `FontFile.unicode_range` |
| 0017 | Points `FontFile.file`, `ThemeAsset.original` and `ThemeAssetVariant.file` at capy-theme's own storage backend |
| 0018 | Rewords the `Theme.offered_to_visitors` help text |
| 0019 | Deletes every theme to make way for single-scheme themes (data migration): a theme is now one scheme, so the old two-scheme data no longer fits; the delete cascades to revisions, assignments and uploaded images. Pre-release, so no real theme is lost. Split from 0020 so the cascade commits before the schema changes (PostgreSQL pending-trigger rule) |
| 0020 | The single-scheme schema change: drops `Theme.light_base`/`dark_base` for one `base`, removes `ThemeAsset.mode`, adds `ThemeAssignment.scheme`, and swaps the per-site default-assignment constraint for a per-site, per-scheme one |

`__init__.py` (empty) makes the folder a package. `__pycache__/` is a build artifact.
