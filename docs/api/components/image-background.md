# ImageBackground

A container with a picture behind its children.

```python
import pythonnative as pn


@pn.component
def Hero() -> pn.Node:
    return pn.ImageBackground(
        pn.Text("Lisbon", style=pn.style(font_size=32, bold=True, color="#FFFFFF")),
        source="https://example.com/lisbon.jpg",
        scale_type="cover",
        style=pn.style(height=220, padding=20, justify_content="flex_end"),
    )
```

`style` applies to the container, and the picture fills it.

## Reference

::: pythonnative.components.ImageBackground
    options:
      heading_level: 3

## See also

- [`Image`](image.md)
- [`BlurView`](blur-view.md): keep text readable over a busy picture
