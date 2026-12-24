# ErrorBoundary

Shows a fallback when something inside it raises, instead of losing the whole screen.

```python live="component-error-boundary" height="170" alt="A message reading Something went wrong with a Try again button"
from collections.abc import Callable

import pythonnative as pn


@pn.component
def Chart(broken: bool) -> pn.Node:
    if broken:
        raise ValueError("no data points")
    return pn.Text("The chart is back.", style=pn.style(font_size=17))


@pn.component
def Report() -> pn.Node:
    broken, set_broken = pn.use_state(True)

    def fallback(error: Exception, reset: Callable[[], None]) -> pn.Node:
        def retry() -> None:
            set_broken(False)
            reset()

        return pn.Column(
            pn.Text("Something went wrong", style=pn.style(font_size=18, bold=True)),
            pn.Text(str(error)),
            pn.Button("Try again", on_press=retry),
            style=pn.style(gap=8, align_items="flex_start"),
        )

    return pn.View(
        pn.ErrorBoundary(Chart(broken=broken), fallback=fallback),
        style=pn.style(padding=24),
    )
```

- It catches errors raised while rendering and in effects. An error in an event handler goes to [`set_error_handler`][pythonnative.set_error_handler].
- `reset` remounts the children with fresh state.

## Reference

::: pythonnative.components.ErrorBoundary
    options:
      heading_level: 3

::: pythonnative.components.structural.set_error_fallback
    options:
      heading_level: 3

## See also

- [Error boundaries](../../guides/error-boundaries.md)
