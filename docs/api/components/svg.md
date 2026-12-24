# Svg

Draws vector shapes: paths, circles, rectangles, lines, and groups.

```python live="component-svg" height="190" alt="A yellow circle with a smiling face"
import pythonnative as pn
from pythonnative import svg


@pn.component
def Smile() -> pn.Node:
    return pn.View(
        pn.Svg(
            svg.Circle(
                cx=12, cy=12, r=11, fill="#F6CE53", stroke="#12202C", stroke_width=1
            ),
            svg.Circle(cx=8.5, cy=9.5, r=1.4, fill="#12202C"),
            svg.Circle(cx=15.5, cy=9.5, r=1.4, fill="#12202C"),
            svg.Path(
                d="M7 14a5.5 5.5 0 0 0 10 0",
                stroke="#12202C",
                stroke_width=1.4,
                fill="none",
            ),
            view_box="0 0 24 24",
            accessibility_label="Smiling face",
            style=pn.style(width=140, height=140),
        ),
        style=pn.style(padding=24, align_items="center"),
    )
```

Coordinates are in `view_box` units and scale to the view's size.

## Reference

::: pythonnative.components.Svg
    options:
      heading_level: 3

::: pythonnative.components.PreserveAspectRatio
    options:
      heading_level: 3

## See also

- [Icons, SVG, and gradients](../graphics.md): every shape, and [`svg.load`][pythonnative.svg.load] for `.svg` files
- [`Icon`](icon.md)
