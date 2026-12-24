# ActivityIndicator

The platform's loading spinner.

```python live="component-activity-indicator" height="110" alt="A small gray spinner beside a large blue one"
import pythonnative as pn


@pn.component
def Loading() -> pn.Node:
    return pn.Row(
        pn.ActivityIndicator(),
        pn.ActivityIndicator(size="large", color="#0287C3"),
        style=pn.style(
            padding=24, gap=32, align_items="center", justify_content="center"
        ),
    )
```

To show one while content loads, make it the `fallback` of a [`Suspense`](suspense.md) boundary.

## Reference

::: pythonnative.components.ActivityIndicator
    options:
      heading_level: 3

## See also

- [`ProgressBar`](progress-bar.md): when you know how far along the work is
