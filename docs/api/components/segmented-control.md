# SegmentedControl

A short row of choices, one selected at a time.

```python live="component-segmented-control" height="120" alt="A control with Day, Week, and Month segments, Week selected"
import pythonnative as pn

RANGES = ["Day", "Week", "Month"]


@pn.component
def RangePicker() -> pn.Node:
    index, set_index = pn.use_state(1)
    return pn.Column(
        pn.SegmentedControl(segments=RANGES, selected_index=index, on_change=set_index),
        pn.Text(
            f"Showing this {RANGES[index].lower()}", style=pn.style(text_align="center")
        ),
        style=pn.style(padding=24, gap=16),
    )
```

It suits two to five short labels. Past that, use a [`Picker`](picker.md).

## Reference

::: pythonnative.components.SegmentedControl
    options:
      heading_level: 3

## See also

- [`TabNavigator`][pythonnative.TabNavigator]: switch between whole screens
