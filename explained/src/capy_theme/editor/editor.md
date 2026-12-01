# src/capy_theme/editor/

**The server side of the live theme editor.** That's the panel staff use on capy-theme's own live edit page (`/theme/live-edit/`) to change a theme's draft and see it on the page straight away, in their browser only.

**How it fits together:**

1. The live edit page (`live_edit_view.py` renders `live_edit.html`) includes `mount.html` in its `<head>`, which adds the editor's script and settings. The editor is capy-theme's own tool on its own page, not injected into a project's pages.
2. The script (`static/capy_theme/editor/`) loads the draft from `state/`, and sends every change to `preview/`, which returns CSS made by **the same code as publishing**.
3. **Save draft** calls `save/`; **Save and publish** and **Save, publish and activate** call `publish/`; **Revert** goes back to the saved draft without a request. Uploads go to `upload/`.
4. The **Components view** is its own page (`components/`) in an iframe.

Every endpoint requires staff with the change-theme permission (publishing also needs `publish_theme`), uses Django's CSRF protection for POSTs, and never caches.

| File | Job |
| --- | --- |
| `access.py` | Who can edit or publish; which theme the editor edits |
| `state.py` | Everything the panel needs: the draft, the controls, the URLs |
| `preview.py` | Applies unsaved values and previews them (writes nothing) |
| `saving.py` | Save draft; color suggestions |
| `page_images.py` | The draft's logos and icon, for previewing them on the page |
| `views.py` | The JSON endpoints |
| `live_edit_view.py` | The live edit page at `/theme/live-edit/` (the header and every component, with the editor open) |
| `components_view.py` | The Components view page and icon preview |
| `images_panel.py` | The Components view's images section |
| `custom_css_view.py` | The draft's custom CSS for the Components view |
