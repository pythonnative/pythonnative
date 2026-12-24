# Switch

An on and off toggle that takes effect right away.

```python live="component-switch" height="90" alt="A settings row reading Notifications with a switch turned on"
import pythonnative as pn


@pn.component
def NotificationSetting() -> pn.Node:
    enabled, set_enabled = pn.use_state(True)
    return pn.Row(
        pn.Text("Notifications", style=pn.style(flex=1, font_size=17)),
        pn.Switch(
            value=enabled,
            on_change=set_enabled,
            on_tint_color="#2F9E58",
            accessibility_label="Notifications",
        ),
        style=pn.style(padding=24, align_items="center"),
    )
```

A switch announces its state, but not what it controls. Give it an `accessibility_label`.

## Reference

::: pythonnative.components.Switch
    options:
      heading_level: 3

## See also

- [`Checkbox`](checkbox.md): for choices the user confirms later
- [`use_persisted_state`][pythonnative.use_persisted_state]: remember a setting between launches
