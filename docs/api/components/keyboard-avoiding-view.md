# KeyboardAvoidingView

A container that makes room when the on-screen keyboard appears, so the focused input stays visible.

```python
import pythonnative as pn


@pn.component
def Chat() -> pn.Node:
    draft, set_draft = pn.use_state("")
    return pn.KeyboardAvoidingView(
        pn.ScrollView(style=pn.style(flex=1)),
        pn.TextInput(value=draft, placeholder="Message", on_change=set_draft),
        behavior="padding",
        style=pn.style(flex=1),
    )
```

`behavior` picks how it moves: `"padding"` shortens the content from the bottom, `"height"` shortens the container, and `"position"` slides the container up without resizing it.

## Reference

::: pythonnative.components.KeyboardAvoidingView
    options:
      heading_level: 3

## See also

- [`use_keyboard_height`][pythonnative.use_keyboard_height]: the keyboard's height, for custom layouts
- [`TextInput`](text-input.md)
