# SafeAreaView

A container that keeps its children clear of the notch, the status bar, and the home indicator.

```python
import pythonnative as pn


@pn.component
def Player() -> pn.Node:
    return pn.SafeAreaView(
        pn.Text("Now playing"),
        edges=("top", "bottom"),
        style=pn.style(flex=1, background_color="#12202C"),
    )
```

- The background still reaches the screen's edges, because the insets are added as padding.
- Pass `edges` when something else already covers the others. A screen with a navigation bar doesn't need `"top"`, and one with a tab bar doesn't need `"bottom"`.

## Reference

::: pythonnative.components.SafeAreaView
    options:
      heading_level: 3

## See also

- [`use_safe_area_insets`][pythonnative.use_safe_area_insets]: the same numbers, for your own layout math
- [Layout](../../guides/layout.md): how safe areas fit into a screen
