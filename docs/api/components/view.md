# View, Column, and Row

The containers that lay out everything else. Each one is a flexbox: `Column` stacks its children, `Row` puts them side by side, and `View` does either, depending on its `flex_direction`.

```python live="component-view" height="200" alt="A card with an avatar and a name in a row, above two colored boxes sharing a row"
import pythonnative as pn


@pn.component
def Card() -> pn.Node:
    theme = pn.use_theme()
    avatar = pn.style(width=44, height=44, border_radius=22, background_color="#0287C3")
    return pn.Column(
        pn.Row(
            pn.View(style=avatar),
            pn.Column(
                pn.Text("Ada Lovelace", style=pn.style(font_size=17, bold=True)),
                pn.Text("Online", style=pn.style(color=theme.colors.text_secondary)),
            ),
            style=pn.style(gap=12, align_items="center"),
        ),
        pn.Row(
            pn.View(
                style=pn.style(
                    flex=2, height=56, border_radius=10, background_color="#F6CE53"
                )
            ),
            pn.View(
                style=pn.style(
                    flex=1, height=56, border_radius=10, background_color="#2F9E58"
                )
            ),
            style=pn.style(gap=12),
        ),
        style=pn.style(padding=20, gap=20),
    )
```

- `Column` and `Row` fix `flex_direction`. Use `View` when the direction changes at run time, for example on a wide window.
- Children stretch across the container by default. Set `align_items` to let them keep their own size.
- Containers don't scroll. Put tall content in a [`ScrollView`](scroll-view.md).

## Reference

::: pythonnative.components.View
    options:
      heading_level: 3

::: pythonnative.components.Column
    options:
      heading_level: 3

::: pythonnative.components.Row
    options:
      heading_level: 3

## See also

- [Layout](../../guides/layout.md): flexbox, with a picture for each property
- [Style properties](../component-properties.md): everything a container's `style` accepts
- [`ViewHandle`][pythonnative.ViewHandle]: measure or focus a mounted view
