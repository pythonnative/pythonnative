# FlatList

A scrolling list that only mounts the rows near the screen, so it stays fast with thousands of items.

```python live="component-flat-list" height="300" alt="A list of numbered rows with separators"
import pythonnative as pn

ITEMS = [f"Row {number}" for number in range(1, 5001)]


@pn.component
def LongList() -> pn.Node:
    theme = pn.use_theme()

    def render_row(item: str, index: int) -> pn.Element:
        return pn.View(
            pn.Text(item, style=pn.style(font_size=17)),
            style=pn.style(height=52, padding_horizontal=20, justify_content="center"),
        )

    return pn.FlatList(
        data=ITEMS,
        render_item=render_row,
        key_extractor=lambda item, index: item,
        item_height=52,
        item_separator=pn.View(
            style=pn.style(height=1, background_color=theme.colors.border)
        ),
        style=pn.style(flex=1),
    )
```

- Give every item a stable key with `key_extractor`, so a row keeps its state when the data changes.
- Pass `item_height` when rows are all the same height. The list then knows every position without measuring.
- The list needs a bounded height, usually from `flex=1`. Don't put it inside a `ScrollView` that scrolls the same way.

## Edit large data in place

::: pythonnative.list_data
    options:
      show_root_heading: false
      show_root_toc_entry: false
      heading_level: 3
      members: [ListData, ViewableItem]

## Reference

::: pythonnative.components.FlatList
    options:
      heading_level: 3

::: pythonnative.components.ListController
    options:
      heading_level: 3

## See also

- [Lists](../../guides/lists.md): keys, performance, loading more, and empty states
- [`SectionList`](section-list.md): grouped rows with headers
- [`ListData`][pythonnative.list_data.ListData]: publish edits to large lists cheaply
