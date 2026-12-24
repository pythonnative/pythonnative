# LinearGradient

A container whose background blends from one color to another.

```python live="component-linear-gradient" height="170" alt="A card shading from blue to purple with the word Premium"
import pythonnative as pn


@pn.component
def PlanCard() -> pn.Node:
    return pn.View(
        pn.LinearGradient(
            pn.Text(
                "Premium", style=pn.style(font_size=24, bold=True, color="#FFFFFF")
            ),
            pn.Text("Every feature included", style=pn.style(color="#FFFFFF")),
            colors=["#0287C3", "#7A45C2"],
            start_point=(0, 0),
            end_point=(1, 1),
            style=pn.style(padding=24, gap=6, border_radius=20),
        ),
        style=pn.style(padding=24),
    )
```

`start_point` and `end_point` are fractions of the view's size, so `(0, 0)` to `(1, 1)` runs corner to corner.

## Reference

::: pythonnative.components.LinearGradient
    options:
      heading_level: 3

## See also

- [Styling](../../guides/styling.md)
