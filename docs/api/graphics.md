# Icons and SVG

The bundled Lucide icons, and the shapes you draw inside an
[`Svg`](components/svg.md). [`Icon`](components/icon.md),
[`LinearGradient`](components/linear-gradient.md), and
[`BlurView`](components/blur-view.md) have pages of their own.

```python
import pythonnative as pn
from pythonnative import svg

pn.Icon("heart", color="#DC2626")

pn.Svg(
    svg.Circle(cx=12, cy=12, r=10, fill="#FDE68A"),
    svg.Path(d="M8 13 q4 5 8 0", stroke="#B45309", stroke_width=2, fill="none"),
    style=pn.style(width=48, height=48),
)
```

The [images, fonts, and icons guide](../guides/assets.md) covers when to use which.

## Icons

[](){ #pythonnative.icons.IconName }
[](){ #pythonnative.IconName }

`IconName` is the type of every bundled icon's name. Call
[`icon_names`][pythonnative.icons.icon_names] for the list, or browse
[lucide.dev/icons](https://lucide.dev/icons).

[](){ #pythonnative.icons }

::: pythonnative.icons
    options:
      show_root_heading: false
      show_root_toc_entry: false
      filters: ["!^_", "!^Icon$", "!^IconName$"]

## SVG shapes and parsing

[](){ #pythonnative.svg }

::: pythonnative.svg
    options:
      show_root_heading: false
      show_root_toc_entry: false
      members_order: source
      filters: ["!^_"]
