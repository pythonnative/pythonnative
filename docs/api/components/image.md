# Image

Shows a picture from the app's bundle, the network, or a file.

```python
import pythonnative as pn


@pn.component
def Cover() -> pn.Node:
    failed, set_failed = pn.use_state(False)
    if failed:
        return pn.Text("Couldn't load the photo")
    return pn.Image(
        "https://example.com/lake.jpg",
        scale_type="cover",
        placeholder_color="#D9EDF9",
        on_error=lambda message: set_failed(True),
        accessibility_label="A lake at sunrise",
        style=pn.style(aspect_ratio=16 / 9, border_radius=12),
    )
```

- Give a network image a size or an `aspect_ratio`, so the layout doesn't jump when it arrives.
- Bundled images live in `app/assets/`. Name them with [`pn.asset`][pythonnative.asset], and add `@2x` and `@3x` versions beside them.
- Describe the picture with `accessibility_label`, unless it's only decoration.

## Reference

::: pythonnative.components.Image
    options:
      heading_level: 3

::: pythonnative.components.ImageSource
    options:
      heading_level: 3

## See also

- [Images, fonts, and icons](../../guides/assets.md)
- [`Images`][pythonnative.Images]: prefetch pictures and measure them
