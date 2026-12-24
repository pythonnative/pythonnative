# Swipeable

A row that slides aside to reveal actions behind it.

```python live="component-swipeable" height="130" alt="A message row reading Lunch on Friday, with a hint to swipe it left"
import pythonnative as pn


@pn.component
def MessageRow() -> pn.Node:
    archived, set_archived = pn.use_state(False)
    theme = pn.use_theme()
    archive = pn.Pressable(
        pn.Icon("archive", color="#FFFFFF"),
        on_press=lambda: set_archived(True),
        accessible=True,
        accessibility_label="Archive",
        style=pn.style(
            width=80,
            height=76,
            align_items="center",
            justify_content="center",
            background_color="#2F9E58",
        ),
    )
    row = pn.Column(
        pn.Text("Lunch on Friday?", style=pn.style(font_size=17, bold=True)),
        pn.Text("Archived" if archived else "Swipe left to archive"),
        style=pn.style(
            height=76,
            justify_content="center",
            padding_horizontal=20,
            gap=2,
            background_color=theme.colors.surface,
        ),
    )
    return pn.View(
        pn.Swipeable(row, right_actions=archive, right_width=80),
        style=pn.style(padding_vertical=24),
    )
```

- The drag runs on the UI thread, so it follows the finger even while Python is busy.
- Give the row a background. It's the lid over the actions.
- Swiping is easy to miss and hard to do with a screen reader, so offer the same action somewhere else too.

## Reference

::: pythonnative.components.swipeable.Swipeable
    options:
      heading_level: 3

::: pythonnative.components.swipeable.SwipeableHandle
    options:
      heading_level: 3

## See also

- [Lists](../../guides/lists.md)
- [Gestures](../../guides/gestures.md)
