# DatePicker

The platform's own date and time picker.

```python live="component-date-picker" height="130" alt="A date field showing May 31, 2026"
import pythonnative as pn


@pn.component
def DueDate() -> pn.Node:
    due, set_due = pn.use_state("2026-05-31")
    return pn.Column(
        pn.Text("Due date", style=pn.style(font_size=15)),
        pn.DatePicker(value=due, mode="date", minimum="2026-01-01", on_change=set_due),
        style=pn.style(padding=24, gap=10, align_items="flex_start"),
    )
```

Values are ISO 8601 strings. Convert them with `date.fromisoformat()` and `isoformat()` from the standard library.

## Reference

::: pythonnative.components.DatePicker
    options:
      heading_level: 3

## See also

- [Forms](../../examples/forms.md)
