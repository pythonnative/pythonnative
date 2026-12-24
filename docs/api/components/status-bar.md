# StatusBar

Sets how the system's status bar looks: light or dark icons, or hidden.

```python
import pythonnative as pn


@pn.component
def PhotoScreen() -> pn.Node:
    return pn.View(
        pn.StatusBar(bar_style="light"),
        style=pn.style(flex=1, background_color="#000000"),
    )
```

It draws nothing itself. `bar_style` names the color of the icons, so use `"light"` over dark content.

## Reference

::: pythonnative.components.StatusBar
    options:
      heading_level: 3

## See also

- [`SafeAreaView`](safe-area-view.md)
- [Navigation](../../guides/navigation.md): header colors
