# Button

A button with a text label, drawn by the platform.

```python live="component-button" height="220" alt="Three buttons: a default one, a blue one, and a disabled one"
import pythonnative as pn


@pn.component
def Buttons() -> pn.Node:
    taps, set_taps = pn.use_state(0)
    filled = pn.style(
        background_color="#0287C3", color="#FFFFFF", border_radius=12, height=48
    )
    return pn.Column(
        pn.Button("Default", on_press=lambda: set_taps(taps + 1)),
        pn.Button(
            f"Tapped {taps} times", on_press=lambda: set_taps(taps + 1), style=filled
        ),
        pn.Button("Disabled", disabled=True),
        style=pn.style(padding=24, gap=12),
    )
```

- `on_press` can be an `async def`. It runs as a task, and unmounting the component cancels it.
- For a button with an icon or a custom layout, wrap your own views in a [`Pressable`](pressable.md).

## Reference

::: pythonnative.components.Button
    options:
      heading_level: 3

## See also

- [`Pressable`](pressable.md)
- [Async and data](../../guides/async.md): show progress while a tap does its work
