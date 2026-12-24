# Picker

A menu for choosing one value from a list.

```python live="component-picker" height="130" alt="A menu button showing Medium"
import pythonnative as pn

SIZES = [
    {"value": "s", "label": "Small"},
    {"value": "m", "label": "Medium"},
    {"value": "l", "label": "Large"},
]


@pn.component
def SizePicker() -> pn.Node:
    size, set_size = pn.use_state("m")
    return pn.Column(
        pn.Text("T-shirt size", style=pn.style(font_size=15)),
        pn.Picker(
            value=size, items=SIZES, on_change=set_size, placeholder="Choose a size"
        ),
        style=pn.style(padding=24, gap=10),
    )
```

`on_change` receives the chosen item's `value`, not its label or index.

## Reference

::: pythonnative.components.Picker
    options:
      heading_level: 3

## See also

- [`SegmentedControl`](segmented-control.md): when all the choices fit on one line
- [`Alert.choose`][pythonnative.alerts.Alert.choose]: ask for a one-time choice
