# Capy Theme

Theming for Django projects.

A self-contained Django app (`capy_theme`) that any project on Python 3.14+ and
Django 6.1+ can install. It has no project of its own: its tests run against a tiny
stand-in project in `tests/`, and `demo/` is a small site for trying it out.

## What it does

Whoever runs the site controls its look from the Django admin, with no code
changes or redeploys. The project needs a Tailwind CSS 4 / daisyUI 5 stylesheet.

- **Live theme editor:** staff edit a theme live on capy-theme's own page (below),
  with color pickers, shape controls, contrast ratings and palette suggestions
  (from the primary color or the logo). Every change shows instantly, for that user
  only, until they **Save draft** or **Save and publish**. The admin form stays as a
  plain fallback.
- **Live edit page** at `/theme/live-edit/`: capy-theme's own page for building a
  theme. It has the header (logo, tagline, Light / Dark / Auto) and every daisyUI
  component, with the editor open, and works the same in any project (the admin's
  **Edit live** opens it). Staff who can edit themes only.
- **Themes** are based on any of daisyUI's 35 built-in themes: each theme is a
  single scheme (light or dark), based on one of them. A project can limit which
  are offered.
- **Colors:** override any of the 20 colors (one set per theme), in
  any format (hex, rgb, hsl, oklch). Readable text colors and background shades
  are worked out automatically, and every color pair shows its WCAG contrast
  rating.
- **Fonts:** a shared font library with body, heading, monospace and display
  roles. Fonts come from 13 system font stacks (nothing to download), 30 bundled
  open-license fonts, uploads (any WOFF2/WOFF/TTF/OTF, converted to WOFF2 and
  trimmed to a character set), Google Fonts (downloaded once and served from your
  own site), or external stylesheets like Adobe Fonts. Plus a type scale (base
  size, heading scale, line height, heading weight) and font preloading.
- **Shape and effects:** corner radii, control sizes, border width, depth and noise.
- **Branding and images:** a site name and tagline, and uploaded images (see
  Safe uploads below), each uploaded and chosen right where it's used, in the
  admin and the live editor, with what it's for explained beside it, editable alt
  text, and a **Media** list to manage what's been uploaded:
  - a main logo, plus five optional versions (stacked, mark, wordmark, email,
    print) with fallbacks, served as responsive AVIF/WebP/PNG at
    the header height;
  - every favicon and app icon made from one square icon;
  - a 1200 × 630 sharing image for link previews;
  - optional login and page background images.
- **Theme data for other apps:** `get_artifacts()` (and `{% theme_artifacts %}`)
  give every color, font, logo, icon and image as plain data, so an email module,
  app shell or PWA module can use the theme. capy-theme exposes the data and applies
  nothing itself — the consumer links the stylesheet and builds its own chrome
  (a light/dark toggle, a theme picker) from it.
- **JSON API and downloads** for front ends, apps and design tools: a **catalog** of
  the available themes (`/theme/themes.json`) and each theme's **assets**
  (`/theme/themes/<slug>.json`), with ETags and DRF views documented by
  drf-spectacular when the project uses DRF, plus W3C design tokens and daisyUI theme
  blocks. See [docs/developers.md](docs/developers.md).
- **Export and import** a theme between sites (admin buttons or management
  commands), arriving as a draft.
- **Drafts and publishing:** editing a theme changes only its draft. Publishing
  saves a numbered revision, recording who published it and when, and the site
  shows that. Every revision is kept; any two can be compared, and an old one
  restored (as a new revision).
- **Default themes:** a default light theme and a default dark theme (and one pair
  per domain, see Multiple sites). **Activate** on the admin's theme list, or **Save,
  publish and activate** on the theme's page, makes a theme the default for its
  scheme. They're cached, so pages don't query the database for them.
- **Using it in a page:** a consumer links the theme's stylesheet (its URL comes from
  the catalog or a theme's assets) and reads `{% theme_artifacts %}` for the logo,
  colors (including hex for HTML emails) and the rest. capy-theme injects nothing into
  the page itself.
- **Light and dark mode:** each theme is one scheme; a consumer loads a default light
  theme and a default dark theme together (they compose — the device setting picks one)
  and builds its own toggle that forces one with `data-theme` on `<html>`.
- **Several themes and scheduling:** the admin offers themes for a consumer to let
  visitors pick among (via the catalog); themes can be scheduled between two dates
  (e.g. a holiday theme) and the default returns afterwards; visitors' "reduce motion"
  and "more contrast" device settings are respected.
- **Components view** in the editor: every daisyUI component and the theme's
  images and icons in the draft theme, updating as you edit.
- **Custom CSS** for anything the settings don't cover, published with the theme
  and served as its own file after the theme stylesheet. Only people with the
  `edit_custom_css` permission see or change it, and a project can turn it off.
- **Multiple sites:** one install can give each domain its own theme (and its
  own schedules).
- **Safe uploads:** images and fonts are checked by their content, not their name.
  Camera details and GPS locations are removed, SVGs are cleaned of scripts, and
  size limits (including for animated images) limit how much work one upload can
  cause.
- **Project settings** (all optional, with sensible defaults): see
  [Settings](#settings).
- **Permissions:** only users with `publish_theme` can publish, activate,
  restore, schedule or give a domain its own theme; `edit_custom_css` and
  `import_theme` cover custom CSS and imports. Permission to add fonts lets
  someone add an external font, whose stylesheet (any HTTPS address) then loads
  on every page once a theme using it is published, so treat it like custom CSS.

## Add it to a project

1. Install it, from a folder next to your project or from GitHub:

   ```bash
   uv add --editable ../capy-theme                     # while developing it
   uv add git+https://github.com/Just-Sean/capy-theme --tag vX.Y.Z   # a pinned release: use the latest tag
   ```

2. Add it to the project's `INSTALLED_APPS` in `config/settings.py`:

   ```python
   INSTALLED_APPS = [
       ...,
       "capy_theme",
   ]
   ```

3. Add its URLs to the project's `urls.py`, under `/theme/`:

   ```python
   from django.urls import include, path

   urlpatterns = [
       ...,
       path("theme/", include("capy_theme.urls")),
   ]
   ```

4. **Configure a theme in the admin and link its stylesheet.** Add a theme (its
   colors, fonts, logo and branding) in the Django admin, then publish and activate it
   (see below). A consumer links the active theme's stylesheet and reads its data from
   `{% theme_artifacts %}` — capy-theme injects nothing into your page itself:

   ```django
   {% load capy_theme %}
   {% theme_artifacts as theme %}
   {% if theme %}<link rel="stylesheet" href="{{ theme.stylesheet_url }}">{% endif %}
   ```

   `theme` holds the active theme's data (`stylesheet_url`, `branding`, `colors`,
   `logos`, `icons`, …; see [docs/artifacts.md](docs/artifacts.md)). To let visitors
   pick among several themes, read the catalog (`/theme/themes.json`) and a theme's
   assets (`/theme/themes/<slug>.json`) and link the chosen stylesheet. Light/dark/auto
   and any switching are the consumer's: the stylesheet follows the device, or the
   consumer forces a mode by setting `data-theme="capy-light"` / `"capy-dark"` on
   `<html>` and builds its own toggle.

   The stylesheet uses daisyUI's classes, and Tailwind only builds classes it finds in
   scanned files, so add capy-theme's templates to the project's Tailwind source with an
   `@source` line pointing at the installed `capy_theme/templates` folder. This prints
   where that is:

   ```bash
   uv run python -c "import capy_theme, pathlib; print(pathlib.Path(capy_theme.__file__).parent / 'templates')"
   ```

   If the project doesn't have Tailwind CSS and daisyUI yet, see
   [Tailwind and daisyUI for a new project](#tailwind-and-daisyui-for-a-new-project) below.

5. Make sure the project stores and serves uploaded files, for theme images,
   icons and fonts.
   Set `MEDIA_ROOT` and `MEDIA_URL` in `settings.py`. While developing, serve them
   from `urls.py`; in production, serve that folder from the web server or a
   storage service:

   ```python
   from django.conf import settings
   from django.conf.urls.static import static

   urlpatterns = [
       ...,
       *static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT),  # DEBUG only
   ]
   ```

   In production, send `X-Content-Type-Options: nosniff` and
   `Content-Security-Policy: default-src 'none'; style-src 'unsafe-inline'; sandbox`
   with everything under `MEDIA_URL`. capy-theme cleans uploaded SVGs, and these
   headers are a second layer if someone opens one directly.

   If `MEDIA_URL` is on another origin (S3, a CDN or a media subdomain), the
   storage must also send `Access-Control-Allow-Origin` with your site's origin for
   files under `capy_theme/fonts/`. Browsers refuse cross-origin font files without
   it, and the page silently falls back to the next font.

   If the project's **default** storage is private (visitors can't read it), point
   capy-theme at a public one with `CAPY_THEME_STORAGE` (see [Settings](#settings)) —
   otherwise theme images and fonts won't be readable by visitors (typically a 403
   or 404). Set it before uploading theme assets (see the setting's note).

6. Create its database tables and, in production, collect its static files (the
   editor, admin and bundled font files):

   ```bash
   uv run python manage.py migrate
   uv run python manage.py collectstatic
   ```

   It needs `USE_TZ = True` (Django's default), since schedules are stored with
   time zones.

To show the theme's logo, read it from `{% theme_artifacts %}` — e.g.
`artifacts.logos.logo_main`, or another logo slot (see
[Logos](docs/images.md#logos)), each with responsive `variants`. `{% theme_artifacts
as artifacts %}` holds the active theme's published data: `theme` (with its `scheme`),
`stylesheet_url`, `branding` (`site_name`, `tagline`, `logo_alt`), `colors` (and
`colors_hex` for HTML emails), `fonts`, `logos`, `icons`, `sharing_image` and
`backgrounds` — or `None` if no theme is active (see
[docs/artifacts.md](docs/artifacts.md)).

Once you link the stylesheet, pages show the **active** theme's **published** colors.
Until a theme is published and activated in the admin, they show daisyUI's defaults.

The module's tables go into the project's database. Supported databases are
SQLite and PostgreSQL (the ones its tests run on).

**In production**, run the project's app server with a worker timeout and a
memory limit (e.g. gunicorn's `--timeout`, which is 30 seconds by default, and a
container memory limit). capy-theme checks uploads before processing them, so a
file that's too big is refused with a clear message, but these limits are the
backstop if any upload (or anything else) ever takes too long or too much memory.

**With a wildcard `ALLOWED_HOSTS`** (e.g. `.example.com`), each subdomain a
request names gets its own cached copy of the theme, so made-up subdomains can
fill the cache. List the exact hosts where you can.

**Fonts are converted in a separate process,** started with Python's
`multiprocessing` ("spawn"), which limits its own memory and time
(`CAPY_THEME_FONT_MAX_MEMORY_BYTES`, `CAPY_THEME_FONT_MAX_SECONDS`). So:

- **Keep `CAPY_THEME_FONT_MAX_SECONDS` below the worker timeout.** Its default,
  30, equals gunicorn's default `--timeout`, so the worker could be stopped
  before the "too complex" message shows; raise the timeout (e.g. 60) or lower
  the setting. Fonts are converted one after another, so a theme import or a
  Google font with many files takes longer than one font: allow for that too.
- **It can't start from a daemonic process,** such as a `multiprocessing` pool
  worker; upload fonts from a normal web request or management command. A
  project's own script that handles fonts needs the usual
  `if __name__ == "__main__":` guard, because the new process imports it again.
- **Leave memory for it:** size the server or container for its workers plus
  `CAPY_THEME_FONT_MAX_MEMORY_BYTES` (512 MB) for each font upload that can run at
  the same time, or lower the setting.
- **Where the server's `sys.executable` isn't Python** (some uWSGI and mod_wsgi
  setups), call `multiprocessing.set_executable()` with the path to the Python
  interpreter when the project starts.
- **The limits must fit the server's own:** neither limit can be above a hard
  limit the operating system already sets for the process (`ulimit -H -v` and
  `-t`); if one is, font uploads fail with a server error.
- **macOS doesn't enforce the memory limit,** and Windows has no limits at all, so
  only the time limit applies there (the parent stops waiting after it).

### Tailwind and daisyUI for a new project

capy-theme themes a daisyUI 5 stylesheet; it doesn't build one. A project without
Tailwind CSS can add it without Node, with django-tailwind-cli (the same set-up as
the demo):

1. Install it and the daisyUI plugin files:

   ```bash
   uv add django-tailwind-cli
   mkdir -p tailwind static
   gh release download v5.7.50 --repo saadeghi/daisyui -p daisyui.mjs -p daisyui-theme.mjs -D tailwind
   ```

2. In `settings.py`, add `"django_tailwind_cli"` to `INSTALLED_APPS`, and:

   ```python
   STATICFILES_DIRS = [BASE_DIR / "static"]
   TAILWIND_CLI_VERSION = "4.3.4"
   TAILWIND_CLI_SRC_CSS = "tailwind/source.css"
   TAILWIND_CLI_DIST_CSS = "css/site.css"
   ```

3. Create `tailwind/source.css`, with your templates and capy-theme's (the path
   printed by the command above, relative to `tailwind/`):

   ```css
   @import "tailwindcss";
   @source "../templates";
   @source "../.venv/lib/python3.14/site-packages/capy_theme/templates";
   @plugin "./daisyui.mjs";
   ```

4. Link your own built stylesheet in the base template
   (`<link rel="stylesheet" href="{% static 'css/site.css' %}">`), alongside the theme
   stylesheet from `{% theme_artifacts %}` (step 4 above), then build it:

   ```bash
   uv run python manage.py tailwind build       # once, or for production
   uv run python manage.py tailwind runserver   # while developing: rebuilds on changes
   ```

## Backing up

capy-theme keeps its data in the project's database and media storage, so the
project's own backups need to include:

- **Database:** back up the whole project database. capy-theme's tables
  (`capy_theme_*`: themes, their published revisions, schedules and site
  assignments, the font library, and uploaded images' records) are part of it
  and link to the project's user table (who published each revision).
- **Uploaded files** under `MEDIA_ROOT/capy_theme/` (or the project's file
  storage):
  - `assets/<slot>/`: every uploaded image, as checked and cleaned. These are
    the originals and can't be made again.
  - `fonts/`: every font in the library (uploaded, imported from Google Fonts or
    added with `capy_theme_add_fonts`).
  - `assets/<slot>/variants/` (logo copies and the sharing image's crop) and
    `icons/` (favicons and app icons) are made from the originals. If they're lost,
    `uv run python manage.py theme_rebuild_images` makes them again.

Restore the database and the media files from the same point in time (each
image and font record points to a file), then run `theme_rebuild_images` if any
generated files are missing. Restore only backups you trust: restored files
don't go through the upload checks again.

To keep a single theme as a portable file (its draft, images and fonts), use
`theme_export` (see [Export and import](docs/themes.md#export-and-import)). It
doesn't replace a backup: it leaves out the revision history, the other themes,
and site assignments and schedules. It does include the theme's custom CSS, so
handle export files like the theme itself.

## Logging

capy-theme logs its important events through loggers named after its modules,
all under `capy_theme`. It sets up no handlers itself, so the project's `LOGGING`
setting decides where the messages go (and Django's default shows nothing below
WARNING).

- **INFO:** a theme published (with the revision number and the publisher's user
  ID), restored to an earlier revision, activated (for every site or one domain)
  or imported, and a Google font imported.
- **WARNING:** Google Fonts couldn't be reached; or the cache backend is
  unavailable, so the active theme is served from the database instead (logged at
  most once a minute, so an outage can't flood the log).
- **ERROR:** the database couldn't be reached, so the page is served with no theme
  (even the error page renders). capy-theme stays up and logs the outage so it
  stays visible.

Messages never include personal data such as names or email addresses. To see
them, e.g. on the console:

```python
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,  # keep Django's own logging
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "loggers": {"capy_theme": {"handlers": ["console"], "level": "INFO"}},
}
```

## Settings

Optional settings a project can add to its `settings.py` (all defaults are in
`src/capy_theme/conf.py`):

| Setting | Default | What it does |
| --- | --- | --- |
| `CAPY_THEME_BUILTIN_THEMES` | all 35 | Which built-in daisyUI themes can be used as a theme's base, e.g. `["light", "dark"]`. Listing an unknown theme raises an error that names it. |
| `CAPY_THEME_CACHE_SECONDS` | `300` | How long the active theme is cached, in seconds. Publishing or activating clears the cache straight away; this limit makes every server process catch up when the project's cache isn't shared between processes (e.g. Django's default in-memory cache). |
| `CAPY_THEME_API` | `"auto"` | How the themes catalog and per-theme assets endpoints are served: `"auto"` (DRF views if Django REST Framework is installed, so drf-spectacular documents them; otherwise plain Django views), `"drf"` or `"django"`. See [docs/artifacts.md](docs/artifacts.md). |
| `CAPY_THEME_STORAGE` | `"default"` | Which entry in the project's `STORAGES` setting capy-theme saves and serves its uploads (logos, icons, backgrounds, fonts) from. Set it to a public storage in a project whose default storage is private (e.g. staff-only media), so visitors can load theme images. The storage must serve **stable, public URLs**: capy-theme writes image URLs into the theme CSS, which is cached for a year, so a storage that returns signed, expiring URLs (such as S3's default) would break them. It's read at startup, so set it before uploading theme assets; changing it later leaves existing files in the old storage (copy them, under `capy_theme/`, if you move it). |
| `CAPY_THEME_CUSTOM_CSS` | `True` | Allow custom CSS. `False` switches it off for the whole project: no theme's custom CSS is loaded, and nobody (not even superusers) sees the Custom CSS section. See [docs/colors-and-css.md](docs/colors-and-css.md#custom-css). |
| `CAPY_THEME_EDITOR_BUTTON` | `True` | Show the live editor's **Edit theme** button in the corner of every page, for staff who can edit. `False` hides it (the editor still opens with `?edit=<theme id>`, e.g. from **Edit live** in the admin). |
| `CAPY_THEME_FONT_MAX_BYTES` | `5242880` (5 MB) | The largest font file that can be uploaded, in bytes. |
| `CAPY_THEME_FONT_MAX_UNPACKED_BYTES` | `31457280` (30 MB) | The most a WOFF or WOFF2 font file may unpack to, in bytes. Fonts are compressed, so a small file could otherwise unpack to gigabytes. Real fonts unpack to well under this (the largest, with every Chinese, Japanese or Korean character, to about 15–20 MB); it matches the default of Google's WOFF2 library. Must be a positive whole number. |
| `CAPY_THEME_FONT_MAX_MEMORY_BYTES` | `536870912` (512 MB) | The most memory reading and converting one font may use, in bytes. fontTools does this in its own process with this limit, because a small crafted font can otherwise need gigabytes. A 4 MB Chinese font needs well under it. Must be a positive whole number. On macOS and Windows there's no memory limit, only the time limit. |
| `CAPY_THEME_FONT_MAX_SECONDS` | `30` | The most time reading and converting one font may take, in seconds; slower fonts are refused. Must be a positive whole number. |
| `CAPY_THEME_IMAGE_MAX_BYTES` | `None` (each slot's own limit) | A cap on every image upload, in bytes. Each slot keeps its own limit (1 to 5 MB, in `images/slots.json`) when that's lower. |
| `CAPY_THEME_IMAGE_MAX_PIXELS` | `25000000` (25 million) | The most pixels an uploaded still image can have in all (width × height), checked before it's decoded. A small, highly compressed file can state a huge size, and decoding one of 36 million pixels used about 850 MB. Must be a positive whole number. |
| `CAPY_THEME_ANIMATION_MAX_FRAMES` | `500` | The most frames an uploaded animated image (GIF, animated WebP or PNG) can have. Must be a positive whole number, like the next two. |
| `CAPY_THEME_ANIMATION_MAX_SIZE` | `2000` | The most pixels an uploaded animated image can be wide or high (still images keep their slot's limit). This caps the memory each frame needs while it's processed: about 80 MB for an animation at the default size, before counting its frames. |
| `CAPY_THEME_ANIMATION_MAX_PIXELS` | `50000000` (50 million) | The most pixels an uploaded animated image can have in all (frames × width × height). Saving an animation keeps its frames in memory, at about 2 bytes per pixel, so this caps the memory and time one upload can use: about 150 MB and 1 second at the defaults (measured). Raising it raises both. |
| `CAPY_THEME_IMPORT_MAX_BYTES` | `52428800` (50 MB) | The largest theme import, in bytes: both the uploaded zip and all the files in it, unpacked. |
| `CAPY_THEME_IMPORT_MAX_FILES` | `200` | The most files a theme import zip can hold. Must be a positive whole number. |

## Develop it

```bash
uv sync                    # installs Python, Django and the test tools
uv run pre-commit install  # checks every commit for secrets and lint (once per clone; see below)
uv run pytest              # runs the tests on SQLite, no setup needed
uv run pytest --cov        # the same, plus which lines the tests never run
uv run ruff check .        # finds problems
uv run ruff format .       # formats the code
# before every PR, also check dependencies with pip-audit (see "Dependency vulnerabilities and test coverage" below)
```

To run the tests on Postgres instead (needed before each release):

```bash
DATABASE_URL=postgres://app:app@localhost:5432/module_tests uv run pytest
```

If you don't have Postgres running, use a throwaway Docker container. It's
removed when stopped, and keeps no data:

```bash
docker run -d --rm --name capy-theme-pg-test -e POSTGRES_USER=app -e POSTGRES_PASSWORD=app \
  -e POSTGRES_DB=module_tests -p 127.0.0.1:55432:5432 postgres:17
docker exec capy-theme-pg-test pg_isready -U app        # repeat until it says "accepting connections"
DATABASE_URL=postgres://app:app@127.0.0.1:55432/module_tests uv run pytest
docker stop capy-theme-pg-test                            # stops and removes it
```

(`docker rmi postgres:17` deletes the downloaded image when you no longer need it.)

### Checks on every commit (pre-commit)

`.pre-commit-config.yaml` runs these checks each time you commit, and blocks the
commit if one fails:

- **gitleaks**: finds passwords, keys and tokens in the changes being committed.
- **ruff check** and **ruff format --check**: lint and formatting, with the
  project's own ruff.

Set it up once in each clone, after `uv sync`:

```bash
uv run pre-commit install          # runs the checks on every commit from now on
uv run pre-commit run --all-files  # runs ruff on every file, any time
```

gitleaks only looks at what's staged for a commit, so `--all-files` doesn't scan
anything for secrets. To scan **every file** or the **whole git history**, use
gitleaks' official Docker image (the same version as the hook, pinned to its exact
image, with the repo mounted read-only):

```bash
docker run --rm -v "$PWD:/repo:ro" ghcr.io/gitleaks/gitleaks:v8.30.1@sha256:c00b6bd0aeb3071cbcb79009cb16a60dd9e0a7c60e2be9ab65d25e6bc8abbb7f dir /repo --redact   # every file
docker run --rm -v "$PWD:/repo:ro" ghcr.io/gitleaks/gitleaks:v8.30.1@sha256:c00b6bd0aeb3071cbcb79009cb16a60dd9e0a7c60e2be9ab65d25e6bc8abbb7f git /repo --redact   # the whole history
```

If gitleaks blocks a commit, remove the secret instead of skipping the check. If
the secret was ever pushed, treat it as leaked and replace it.

If a ruff check fails with "files were modified by this hook" and `uv.lock` has
changed, `pyproject.toml` was changed without updating the lock file (`uv run`
updated it). Stage `uv.lock` and commit again.

**Updating gitleaks:** the hook is pinned to a commit, not a tag, because tags can
be moved. Run `uv run pre-commit autoupdate --freeze` and check the version in its
`# frozen:` comment (it can pick an older tag; if so, set the commit of the version
you want by hand). Then update the Docker commands above, and `GITLEAKS_IMAGE` in
`.github/workflows/ci.yml`, to the same version and its digest (`docker pull ghcr.io/gitleaks/gitleaks:<version>`, then
`docker inspect ghcr.io/gitleaks/gitleaks:<version> --format '{{index .RepoDigests 0}}'`).

### Dependency vulnerabilities and test coverage

Before every PR, check the dependencies for known security problems and look at
what the tests cover:

```bash
(f=$(mktemp) && trap 'rm -f "$f"' EXIT && uv export --locked --format requirements-txt --no-emit-project --quiet -o "$f" && uv run pip-audit --disable-pip --require-hashes -r "$f")
uv run pytest --cov
```

- **pip-audit** checks the packages in `uv.lock` (their exact versions and hashes,
  including the dev tools) against the public vulnerability databases. It prints
  "No known vulnerabilities found", or each problem with the version that fixes
  it. The usual fix is upgrading that package (`uv lock --upgrade-package
  <name>`), as its own change.
  - The command writes the lock file's packages to a temporary file first, so if
    that step fails (e.g. `uv.lock` is out of date with `pyproject.toml`, which
    `--locked` treats as an error) the whole command fails instead of auditing
    nothing.
  - It only checks packages used on **this** platform. On Linux with standard
    Python it skips `tzdata` and `colorama` (Windows only) and `brotlicffi`,
    `cffi` and `pycparser` (PyPy only).
  - It doesn't cover the build tool (`uv_build`), uv itself, or the gitleaks hook.
- **Coverage** is set up in `pyproject.toml` (`[tool.coverage.*]`): it measures
  `capy_theme` (not the migrations), checks both sides of every `if`, and lists
  the lines no test runs, leaving fully covered files out. **`uv run pytest --cov`
  fails if total coverage drops below 80%.** Plain `uv run pytest` doesn't measure
  coverage, so it never fails for this. `uv run pytest --cov --cov-report=html`
  also writes a browsable report to `htmlcov/` (git-ignored).

### Checks on every PR (GitHub Actions)

`.github/workflows/ci.yml` runs the same checks on GitHub for every pull request
and every push to `main`, so every PR shows whether they pass, even if someone
skipped the hooks locally. The results are on the PR's **Checks** tab (and the
repo's **Actions** tab). Each check is its own job:

- **Lint:** `ruff check` and `ruff format --check`.
- **Tests:** `pytest --cov -rs` (fails below 80% coverage; lists any skipped
  tests), once on **SQLite** and once on **Postgres 17**. It downloads the
  Tailwind CLI first and checks it against Tailwind's published SHA-256, so the
  daisyUI build test runs (instead of being skipped) with a verified binary.
- **Dependency vulnerabilities:** the pip-audit command above.
- **Secrets:** gitleaks over the whole git history, with the same pinned image as
  the commands above.

The workflow can only read the repo, and every action in it is pinned to a commit
hash (with its version in a comment). When updating:

- **gitleaks:** change `GITLEAKS_IMAGE` in the workflow too.
- **uv:** change `UV_VERSION` in the workflow, and the `uv_build` range in
  `pyproject.toml`'s `[build-system]` to the same minor version (e.g. uv 0.13.x:
  `uv_build>=0.13,<0.14`), or every build warns.
- **the Tailwind CLI** (`TAILWIND_CLI_VERSION` in `demo/demo_site/settings.py`):
  change `TAILWIND_CLI` and `TAILWIND_CLI_SHA256` in the workflow. The hash is the
  `tailwindcss-linux-x64` line of that release's `sha256sums.txt`:
  `gh release download v<version> --repo tailwindlabs/tailwindcss -p sha256sums.txt -O - | grep linux-x64$`

## Commands

Every command in one place. Details are in the linked pages.

| Command | What it does |
| --- | --- |
| `uv sync` | Install Python, Django and the test tools |
| `uv run pytest` | Run the tests (SQLite) |
| `DATABASE_URL=postgres://… uv run pytest` | Run the tests on Postgres (see above for a throwaway Docker database) |
| `uv run ruff check .` / `uv run ruff format .` | Lint / format |
| `uv run pytest --cov` | Run the tests, show which lines they never run, and fail below 80% coverage |
| `(f=$(mktemp) && trap 'rm -f "$f"' EXIT && uv export --locked --format requirements-txt --no-emit-project --quiet -o "$f" && uv run pip-audit --disable-pip --require-hashes -r "$f")` | Check the locked dependencies for known vulnerabilities |
| `uv run pre-commit install` | Run gitleaks and ruff on every commit (once per clone) |
| `uv run pre-commit run --all-files` | Run ruff on every file (gitleaks only checks staged changes) |
| `docker run --rm -v "$PWD:/repo:ro" ghcr.io/gitleaks/gitleaks:v8.30.1@sha256:c00b6bd0aeb3071cbcb79009cb16a60dd9e0a7c60e2be9ab65d25e6bc8abbb7f dir /repo --redact` | Scan every file for secrets |
| `docker run --rm -v "$PWD:/repo:ro" ghcr.io/gitleaks/gitleaks:v8.30.1@sha256:c00b6bd0aeb3071cbcb79009cb16a60dd9e0a7c60e2be9ab65d25e6bc8abbb7f git /repo --redact` | Scan the whole git history for secrets |
| `uv run pre-commit autoupdate --freeze` | Update the gitleaks hook (see "Updating gitleaks") |
| `uv run django-admin makemigrations capy_theme --settings=tests.settings --pythonpath=.` | Make migrations after changing a model |
| `uv run python demo/manage.py migrate` | Create or update the demo database |
| `uv run python demo/manage.py createsuperuser` | Make a demo admin account |
| `uv run python demo/manage.py tailwind runserver` | Run the demo site at http://localhost:8000/ (with Tailwind) |
| `uv run python demo/manage.py runserver` | Run the demo without rebuilding Tailwind |
| `uv run python manage.py tailwind build` / `tailwind runserver` | Build the project's Tailwind/daisyUI stylesheet, or run the server rebuilding it (projects using django-tailwind-cli, [below](#tailwind-and-daisyui-for-a-new-project)) |
| `uv run python manage.py theme_export <slug> [-o FILE]` | Export a theme as a zip ([themes](docs/themes.md#from-the-command-line)) |
| `uv run python manage.py theme_import FILE [--publish] [--activate]` | Import an exported theme (as a draft, or published and made the site's theme) |
| `uv run python manage.py theme_publish <slug> [--note TEXT] [--activate]` | Publish a theme's draft (and optionally make it the site's theme) |
| `uv run python manage.py theme_rebuild_images [<slug>]` | Remake logo copies, sharing-image crops and icons (after an update, or for logos from before 0.5) |
| `uv run python manage.py capy_theme_add_fonts` | Add the 30 bundled fonts to a project's font library ([fonts](docs/fonts.md)) |
| `uv run python scripts/fetch_curated_fonts.py` | Re-download the bundled fonts from Fontsource ([fonts](docs/fonts.md)) |
| `uv run python scripts/generate_builtin_themes.py` | Regenerate daisyUI's built-in themes after a daisyUI update ([development](docs/development.md)) |
| `uv run python scripts/build_components_css.py` | Rebuild the stylesheet of the Components view and the live edit page, after changing their templates ([editor](docs/editor.md)) |
| `gh release download v5.7.50 --repo saadeghi/daisyui -p daisyui.mjs -p daisyui-theme.mjs` | Download daisyUI's plugin files for the demo when updating daisyUI ([development](docs/development.md)) |
| `curl -sSfL -o tests/artifacts/dtcg/format-2025.10.json https://www.designtokens.org/schemas/2025.10/format.json` | Refresh the Design Tokens format schema the tests use ([tests/artifacts/dtcg](tests/artifacts/dtcg/README.md)) |
| `uv build` | Build the package ([below](#build-the-package)) |
| `git tag vX.Y.Z && git push origin vX.Y.Z` | Tag a release ([below](#release-a-version)) |

## Documentation

| Page | About |
| --- | --- |
| [docs/themes.md](docs/themes.md) | Theme settings, the admin page, branding, drafts and publishing, the live theme, scheduling, the visitor theme picker, multiple sites, light and dark mode, permissions, export and import |
| [docs/colors-and-css.md](docs/colors-and-css.md) | Colors and contrast, address-bar/focus/email colors, type scale, shape, accessibility settings, the theme stylesheet, custom CSS |
| [docs/fonts.md](docs/fonts.md) | The font library: system stacks, bundled fonts, uploads, Google Fonts, external stylesheets |
| [docs/images.md](docs/images.md) | Uploads and SVG cleaning, logo slots, icons, the sharing image, backgrounds |
| [docs/editor.md](docs/editor.md) | The live editor and its Components view |
| [docs/artifacts.md](docs/artifacts.md) | What other apps get: `get_artifacts()` / `{% theme_artifacts %}`, the themes catalog (`/theme/themes.json`) and per-theme assets (`/theme/themes/<slug>.json`, with DRF/drf-spectacular support), the design tokens download (`/theme/tokens.json`) and daisyUI theme blocks (`/theme/daisyui-theme.css`) |
| [docs/developers.md](docs/developers.md) | **For developers using the theme from their own code:** every CSS variable, the JSON API with an example, the downloads |
| [docs/development.md](docs/development.md) | The demo site and updating daisyUI |
| [docs/PLAN.md](docs/PLAN.md), [docs/DECISIONS.md](docs/DECISIONS.md) | The build plan, and why things are the way they are |
| [explained/](explained/capy-theme.md) | A file-by-file explanation of the whole project, mirroring its folders: each folder has `<folder>.md`, each file `<file name>.md` (e.g. `explained/src/capy_theme/css/shape.py.md`). Update it when files are added, removed or change job |

## Upgrading

Run `uv run python manage.py migrate` and, in production,
`uv run python manage.py collectstatic` after every update. Version notes, newest
first:

- **From 1.x to 2.0 (breaking):** v2 makes capy-theme **configure and expose** only — it
  no longer switches modes, remembers a visitor's choice, or injects/applies anything
  into a page. See the [CHANGELOG](CHANGELOG.md) for the full breaking-change list. What
  a project must do:
  - **Run `migrate`** (through migration `0020`). **Upgrading deletes every existing
    theme:** a theme is now a single scheme (light or dark), and the old two-scheme
    themes can't be converted, so migration `0019` removes them all (with their
    revisions, assignments and uploaded images). Back up first if you need them, and
    recreate your themes after upgrading.
  - **Your templates must change.** These are gone: `{% theme_head %}`,
    `{% theme_html_attrs %}`, `{% theme_logo %}`, `{% theme_mode_toggle %}`,
    `{% theme_picker %}` (and `{% theme_mode_state %}` / `{% theme_picker_state %}`), the
    `capy_theme.context_processors.theme` context processor, the `/theme/api.json`
    endpoint, the `set_mode` / `choose_theme` endpoints and their cookies, and the
    `CAPY_THEME_VISITOR_THEMES` setting. Instead, **link the theme's stylesheet yourself**
    (from `{% theme_artifacts %}` or the catalog `/theme/themes.json` + per-theme
    `/theme/themes/<slug>.json`), and **build your own** light/dark toggle and theme
    picker from the exposed data (see [docs/artifacts.md](docs/artifacts.md), including
    "Building an accessible control"). Remove the context processor from your `TEMPLATES`
    setting.
- **From 0.7 to 1.0:**
  - Migrations: `0014_sitetheme` adds Site themes; `0015` renames `Font.licence`
    to `Font.license` (code that reads `licence` must change); `0016` checks font
    values (below). Restart every worker right after `migrate`, since workers
    still running the old code can't read fonts once the column is renamed.
  - **Re-run `uv run python manage.py theme_rebuild_images`** once: images
    uploaded in the admin's Images list before 1.0 got no smaller copies or
    sharing image, and animated logos now use their original instead of still
    copies. Then **publish each theme again**: the command replaces the copies,
    and a published revision keeps pointing at the copies it was published with,
    so a copy that's gone (e.g. an animated logo's old still copy) shows as a
    broken image until the theme is published again.
  - **Rename any theme whose slug is `default`** in the admin: that slug is now
    reserved for the visitor theme picker's "Site default", and a theme using it
    can't be saved or published until it's renamed.
  - **Permissions tightened:** importing a theme that adds an external font needs
    *Can add font*; Export and Restore leave custom CSS alone for users without
    `edit_custom_css`; **Offer to visitors** needs `publish_theme`. Check your
    editors' groups.
  - **Colors are now limited to real OKLCH values** (lightness 0–100%, chroma up
    to 0.5). A theme saved with a value outside that must be corrected before it
    can be saved again.
  - **Font values are now checked:** a font's family name (letters, digits,
    spaces and hyphens), fallback fonts and character range (`U+…`). Pages are
    already protected from values that don't fit, but a font saved earlier with one can't
    be saved in the admin until it's corrected, and exporting a theme that uses
    it gives a file the import refuses. Open each font in the admin and save it
    to check.
  - **Dependencies:** new `defusedxml` and `brotli` (`brotlicffi` on PyPy);
    fontTools 4.60.2 or newer; Pillow no longer has an upper version cap.
  - **New settings,** all optional with safe defaults (see Settings):
    `CAPY_THEME_CUSTOM_CSS`, `CAPY_THEME_IMAGE_MAX_BYTES`,
    `CAPY_THEME_IMAGE_MAX_PIXELS`, `CAPY_THEME_IMPORT_MAX_BYTES`,
    `CAPY_THEME_IMPORT_MAX_FILES`, the three `CAPY_THEME_ANIMATION_*` limits and
    the three font limits `CAPY_THEME_FONT_MAX_UNPACKED_BYTES`,
    `CAPY_THEME_FONT_MAX_MEMORY_BYTES` and `CAPY_THEME_FONT_MAX_SECONDS`. Fonts
    are now converted in a separate process; check the notes in "In production"
    above.
  - **Edit live** opens capy-theme's own page, `/theme/live-edit/`, which needs
    the Django admin included under its usual `admin` namespace.
  - The mode toggle marks the current mode with `aria-current="true"` instead of
    `aria-pressed`; update project CSS or tests that look for `[aria-pressed]`.
  - Internal modules renamed: `themes/catalogue.py` is `themes/catalog.py` and
    `colors/maths.py` is `colors/color_math.py`. Only code that imported them
    directly needs changing.
- **From 0.6:** the showcase page and its settings (`CAPY_THEME_SHOWCASE`,
  `CAPY_THEME_BASE_TEMPLATE`) are gone; remove them from your settings. The
  editor's **Show all components** replaces it.
- **From 0.5:** migration `0011_remove_app_and_social_settings` removes the web
  app manifest and link-preview settings (the manifest view and the tags are
  gone; the icons and sharing image stay, available through the artifacts and
  the API).
- **From 0.4:** migration `0010_logo_slots` moves each theme's old logo into its
  main slot (light). Make its smaller copies with
  `uv run python manage.py theme_rebuild_images`. Revisions published before 0.5
  keep showing their old logo until the theme is published again.

## Build the package

To build the installable package (a wheel and an sdist, written to `dist/`) and
check what's in it:

```bash
uv build
unzip -l dist/capy_theme-*.whl     # should list only capy_theme/ files, nothing from demo/ or scripts/
```

`dist/` is git-ignored.

## Release a version

Each release has its own issue (e.g. "1.10 Release v0.1.0"). Before it, run
the tests on SQLite and on Postgres (above), and check the package with
`uv build` (see [Build the package](#build-the-package)). Nothing is pushed
straight to `main`:

1. On the release issue's branch, change `version` in `pyproject.toml` and add an
   entry to `CHANGELOG.md`. Commit, push the branch and open a PR that closes the issue.
2. After the PR is merged, tag the merged `main` and push only the tag:

   ```bash
   git checkout main
   git pull
   git tag v0.2.0
   git push origin v0.2.0
   ```

3. In each project, update the tag in its `uv add` line when you want the new version.

## License

capy-theme is under the MIT License (`LICENSE`). It includes daisyUI's theme
data, CSS built with daisyUI and Tailwind CSS (both MIT), and 30 fonts under the
SIL Open Font License; their notices are in `THIRD_PARTY_NOTICES.md` and next to
each font. Both files ship in the package.

## Rules that keep it pluggable

- Never import from a project or from another module.
- Link to users with `settings.AUTH_USER_MODEL`, never a project's `User` class.
- Keep templates in `src/capy_theme/templates/capy_theme/` and static
  files in `src/capy_theme/static/capy_theme/`, so names never clash.
- Read any settings the project can change with a `CAPY_THEME_` prefix
  and a sensible default, e.g. `getattr(settings, "CAPY_THEME_CACHE_SECONDS", 300)`.

## Code layout

One Django app, `capy_theme`, organized in sections. Each Python file does one
job and stays under about 300 lines.

| Folder (in `src/capy_theme/`) | What's in it |
| --- | --- |
| `portability/` | Exporting a theme to a zip and importing it as a draft (with the export file's schema) |
| `themes/` | The `Theme`, `ThemeRevision` and assignment models (`models/`), settings validation (+ `settings.schema.json`), daisyUI's built-in themes (`catalog.py`, `builtin_themes.json`, generated), the per-scheme defaults and the cache (`active.py`), publishing, history (compare and restore), branding and signals |
| `colors/` | Color names and groups, color math (OKLCH, contrast, readable text, shades), a theme's color values, palette suggestions, the color form field |
| `css/` | Writing the theme stylesheet: `stylesheet.py` plus shape, type scale, backgrounds, accessibility; and the view that serves it |
| `fonts/` | `Font` and `FontFile` models, the library (roles, stacks, `@font-face`), uploads (with the unpacking check and fontTools in its own process with limits), Google Fonts import, `curated.json` |
| `images/` | `ThemeAsset` and `ThemeAssetVariant` models, image slots and their explanations, upload checks, SVG cleaning, logo slots, logo copies, the logo `<picture>` builder (`logo_html`), icons, the sharing image |
| `editor/` | The live editor: who can use it, its state and controls, preview, saving, adding it to pages, its JSON views and the Components view |
| `artifacts/` | `get_artifacts()`: everything other apps get, and the JSON API (plain Django and DRF views) |
| `admin/` | The theme form (one file per area: colors, type, shape, images, custom CSS) and its tabs and fieldsets, the image slots and Media, the theme admin page, the Save and publish area and the theme list's row buttons, the Revisions and Restore pages, export and import, inlines, fonts, Site themes and the theme schedule |
| `templatetags/capy_theme.py` | The template tags; each calls its section |
| `models.py`, `urls.py`, `apps.py` | Django's entry points |
| `templates/capy_theme/`, `static/capy_theme/` | Templates and static files (the editor's JavaScript is one file per section in `static/capy_theme/editor/controls/`) |
| `migrations/`, `management/commands/` | Database migrations and the management commands (`capy_theme_add_fonts`, `theme_export`, `theme_import`, `theme_publish`, `theme_rebuild_images`) |

Outside the package: `tests/` (in the same sections), `demo/` (development only,
never shipped), `scripts/` (generate daisyUI's themes, fetch the bundled fonts,
build the Components view's CSS), `docs/`, `explained/` (a file-by-file explanation
of the project, see [Documentation](#documentation)), and `LICENSE` and
`THIRD_PARTY_NOTICES.md` (both also shipped in the package, see [License](#license)).
