# Checkbox

A box to check, with an optional label that toggles it too.

```python live="component-checkbox" height="150" alt="Two checkboxes, Milk checked and Eggs unchecked"
import pythonnative as pn


@pn.component
def Groceries() -> pn.Node:
    milk, set_milk = pn.use_state(True)
    eggs, set_eggs = pn.use_state(False)
    return pn.Column(
        pn.Checkbox(value=milk, on_change=set_milk, label="Milk", color="#2F9E58"),
        pn.Checkbox(value=eggs, on_change=set_eggs, label="Eggs", color="#2F9E58"),
        style=pn.style(padding=24, gap=16),
    )
```

iOS has no checkbox of its own, so PythonNative draws one from a button there.

## Reference

::: pythonnative.components.Checkbox
    options:
      heading_level: 3

## See also

- [`Switch`](switch.md): for settings that apply at once
- [Forms](../../examples/forms.md)
