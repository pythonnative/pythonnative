# ProgressBar

A bar that fills as work completes, or animates while the end isn't known.

```python live="component-progress-bar" height="130" alt="Three progress bars at different points"
import pythonnative as pn


@pn.component
def Downloads() -> pn.Node:
    return pn.Column(
        pn.ProgressBar(value=0.25),
        pn.ProgressBar(value=0.6, color="#2F9E58", track_color="#DCEFE3"),
        pn.ProgressBar(value=0.9, color="#E8743B", track_color="#FBE3D8"),
        style=pn.style(padding=24, gap=28),
    )
```

`value` runs from 0 to 1. When you can't measure the work, pass `indeterminate=True`. Android animates the bar; iOS and the browser preview draw a spinner.

## Reference

::: pythonnative.components.ProgressBar
    options:
      heading_level: 3

## See also

- [`ActivityIndicator`](activity-indicator.md): a spinner
