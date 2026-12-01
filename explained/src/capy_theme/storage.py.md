# src/capy_theme/storage.py

**What it is:** the storage capy-theme saves and serves its uploads (theme images, icons, fonts) from.

**The key idea:** `theme_storage()` returns the storage named by the `CAPY_THEME_STORAGE` setting — an entry in the project's `STORAGES` setting (default `"default"`). A project whose default storage is private (e.g. a capy-project starter where media is staff-only) points `CAPY_THEME_STORAGE` at a public storage, so theme assets stay reachable by visitors.

It's passed to model `FileField`s as a **callable** (`storage=theme_storage`), not a fixed storage instance. Django keeps the reference and resolves the storage from the setting at startup, so the choice never gets baked into a migration and the host keeps control of the backend.
