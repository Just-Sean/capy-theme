# src/capy_theme/templates/capy_theme/editor/mount.html

**What it is:** what the live edit page includes in its `<head>` (`{% include %}`, for staff who can edit) to load the editor:

- the editor's stylesheet (`editor.css`)
- `editor.js`, then each section script in `controls/`, including `image-slot.js`, `image-sections.js` and `page-images.js` (#271)

The editor's settings ride as **data attributes on the script tag**: the theme's ID and name, every endpoint URL, the CSRF token, and whether to show the corner button. They go there because a `<div>` isn't allowed in `<head>`. The panel itself is built by the JavaScript. Only the live edit page includes this template, and only for staff who can edit; it's never added to a project's own pages.
