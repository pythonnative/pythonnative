# Assets

Files in `app/assets/` ship with your app. Name one with
[`pn.asset`][pythonnative.asset], then pass it to a component or read it:

```python
import pythonnative as pn

logo = pn.Image(pn.asset("images/logo.png"), style=pn.style(width=120, height=40))
config = pn.asset("data/config.json").read_text()
```

::: pythonnative.assets
    options:
      show_root_heading: false
      show_root_toc_entry: false
      filters: ["!^_", "!^FontFace$", "!^FontParseError$", "!^read_font_face$", "!^weight_from_name$"]

## Fonts

PythonNative reads the family name out of each bundled `.ttf` and `.otf` file, so
`font_family` can use it.

::: pythonnative.assets.fonts
    options:
      show_root_heading: false
      show_root_toc_entry: false

## See also

- [Images, fonts, and icons](../guides/assets.md): sizes for dense screens, custom
  fonts, and icons
- [Images](images.md): prefetch and measure pictures
