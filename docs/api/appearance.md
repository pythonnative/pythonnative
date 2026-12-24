# Appearance

Whether the app is in light or dark mode, and how to override the system's choice.
Components read it with [`use_color_scheme`][pythonnative.use_color_scheme], or
through the colors of [`use_theme`][pythonnative.use_theme].

```python
import pythonnative as pn

pn.appearance.set_color_scheme("dark")  # always dark
pn.appearance.set_color_scheme(None)  # follow the system again
```

[](){ #pythonnative.appearance }

::: pythonnative.appearance
    options:
      show_root_heading: false
      show_root_toc_entry: false

## See also

- [Theme](theme.md): colors for each mode
