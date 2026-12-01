# src/capy_theme/artifacts/daisyui_block.py

**What it is:** `build_block(theme, revision)` writes the theme as one daisyUI theme block named `<slug>`. A theme has a single scheme (light **or** dark), so the block is the `default` when the theme is light and `prefersdark` when it's dark.

```css
@plugin "daisyui/theme" { name: "main"; default: true; color-scheme: light; --color-primary: ...; }
```

It's for projects that compile the theme into their **own** Tailwind stylesheet instead of loading capy-theme's. Only daisyUI's own variables are included (colors, radii, sizes, border, depth, noise). Fonts, the type scale, logos and the rest come from the theme's assets — `get_artifacts()`, `{% theme_artifacts %}` or the per-theme API — and the consumer links the stylesheet itself.
