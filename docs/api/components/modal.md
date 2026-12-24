# Modal

Presents content over the whole app, using the platform's own dialog.

```python live="component-modal" height="340" alt="A dialog titled Order 1042 over a dimmed window, with a Done button"
import pythonnative as pn


@pn.component
def Details() -> pn.Node:
    visible, set_visible = pn.use_state(True)
    theme = pn.use_theme()
    panel = pn.style(
        margin=32,
        padding=24,
        gap=16,
        border_radius=20,
        background_color=theme.colors.surface,
    )
    return pn.View(
        pn.Button("Show details", on_press=lambda: set_visible(True)),
        pn.Modal(
            pn.View(
                pn.Column(
                    pn.Text("Order 1042", style=pn.style(font_size=20, bold=True)),
                    pn.Text("Arriving Thursday before noon."),
                    pn.Button("Done", on_press=lambda: set_visible(False)),
                    style=panel,
                ),
                style=pn.style(flex=1, justify_content="center"),
            ),
            visible=visible,
            transparent=True,
            animation_type="fade",
            on_request_close=lambda: set_visible(False),
        ),
        style=pn.style(flex=1, justify_content="center"),
    )
```

- You own `visible`. The Android back button, a sheet's pull-down, and a backdrop tap only call `on_request_close`, so set `visible` to `False` there.
- For a modal that belongs to navigation, with its own route and header, present a screen modally instead.

## Reference

::: pythonnative.components.Modal
    options:
      heading_level: 3

## See also

- [`BottomSheet`](bottom-sheet.md): a sheet the user can drag between heights
- [`Alert`][pythonnative.Alert]: a system dialog in one call
- [Navigation](../../guides/navigation.md)
