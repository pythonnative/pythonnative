# Icon

One of more than 1,800 bundled [Lucide](https://lucide.dev/icons/) icons, drawn as vectors.

```python live="component-icon" height="190" alt="Six icons in a grid: house, heart, star, bell, camera, and map pin"
import pythonnative as pn


@pn.component
def Icons() -> pn.Node:
    return pn.View(
        pn.Icon("house", size=32),
        pn.Icon("heart", size=32, color="#D6453D", fill="#D6453D"),
        pn.Icon("star", size=32, color="#E5B32A", fill="#F6CE53"),
        pn.Icon("bell", size=32, stroke_width=1.5),
        pn.Icon("camera", size=32, color="#0287C3"),
        pn.Icon("map-pin", size=32, color="#2F9E58", stroke_width=2.5),
        style=pn.style(
            flex_direction="row",
            flex_wrap="wrap",
            gap=48,
            padding=40,
            justify_content="center",
        ),
    )
```

- Names are typed, so your editor completes them and mypy catches a wrong one.
- An icon that's a button's only content needs a label: put `accessibility_label` on the `Pressable`.

## Reference

::: pythonnative.icons.Icon
    options:
      heading_level: 3

## See also

- [`Svg`](svg.md): draw your own
- [Images, fonts, and icons](../../guides/assets.md)
