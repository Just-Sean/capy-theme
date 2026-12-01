# tests/test_project_settings.py

**What it tests:** the `CAPY_THEME_*` settings (issue #61).

- **The README lists every setting with its default,** matching `conf.py`, so the docs can't fall behind.
- Every setting has a default and is read through `conf`.
- **One test per setting, showing it really changes behavior:**
  - built-in themes
  - cache seconds
  - API mode (plain Django vs DRF)
  - custom CSS
  - editor button
  - the font limits (size, unpacked size, memory, time)
  - image size limit, image pixel limit, import size limit, import file count
  - the three animation limits
- The animation limits must be positive whole numbers (0, None and text are configuration errors).
