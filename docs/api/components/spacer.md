# Spacer

Empty space between siblings: a fixed gap, or one that grows to push them apart.

```python live="component-spacer" height="90" alt="The word Total at the left edge and $42.00 at the right edge"
import pythonnative as pn


@pn.component
def TotalRow() -> pn.Node:
    return pn.Row(
        pn.Text("Total", style=pn.style(font_size=18)),
        pn.Spacer(flex=1),
        pn.Text("$42.00", style=pn.style(font_size=18, bold=True)),
        style=pn.style(padding=24),
    )
```

For even spacing between every child, set `gap` on the container instead.

## Reference

::: pythonnative.components.Spacer
    options:
      heading_level: 3

## See also

- [View, Column, and Row](view.md)
- [Layout](../../guides/layout.md)
