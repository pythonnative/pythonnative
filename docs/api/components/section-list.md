# SectionList

A long list split into sections, each with a header that can stick to the top.

```python live="component-section-list" height="300" alt="A contact list with headers A and G"
import pythonnative as pn

CONTACTS = [
    pn.Section(
        key="A", title="A", data=("Ada Lovelace", "Alan Turing", "Annie Easley")
    ),
    pn.Section(key="G", title="G", data=("Grace Hopper", "Guido van Rossum")),
    pn.Section(key="K", title="K", data=("Katherine Johnson", "Ken Thompson")),
]


@pn.component
def Contacts() -> pn.Node:
    theme = pn.use_theme()

    def header(section: pn.Section[str], index: int) -> pn.Element:
        return pn.View(
            pn.Text(str(section.title), style=pn.style(font_size=14, bold=True)),
            style=pn.style(
                padding_horizontal=20,
                padding_vertical=6,
                background_color=theme.colors.surface,
            ),
        )

    def row(name: str, index: int, section: int) -> pn.Element:
        return pn.View(
            pn.Text(name, style=pn.style(font_size=17)),
            style=pn.style(padding_horizontal=20, padding_vertical=12),
        )

    return pn.SectionList(
        sections=CONTACTS,
        render_item=row,
        render_section_header=header,
        key_extractor=lambda name, index: name,
        style=pn.style(flex=1),
    )
```

## Reference

::: pythonnative.components.SectionList
    options:
      heading_level: 3

::: pythonnative.list_data.Section
    options:
      heading_level: 3

## See also

- [Lists](../../guides/lists.md)
- [`FlatList`](flat-list.md): one ungrouped list
