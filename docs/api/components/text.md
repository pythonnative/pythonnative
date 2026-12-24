# Text

Text, with styled spans inside it when you need them.

```python live="component-text" height="200" alt="A heading, a paragraph with a bold word and a blue link, and a line cut off with an ellipsis"
import pythonnative as pn


@pn.component
def Terms() -> pn.Node:
    opened, set_opened = pn.use_state(False)
    link = pn.style(color="#0287C3", text_decoration="underline")
    return pn.Column(
        pn.Text("One last step", style=pn.style(font_size=24, bold=True)),
        pn.Text(
            "Your trial is ",
            pn.Text("free", style=pn.style(bold=True)),
            " for 14 days. Read the ",
            pn.Text("terms", on_press=lambda: set_opened(True), style=link),
            ".",
            style=pn.style(font_size=16, line_height=24),
        ),
        pn.Text(
            (
                "Opened the terms."
                if opened
                else "This line is too long to fit, so it ends early."
            ),
            style=pn.style(font_size=15, max_lines=1),
        ),
        style=pn.style(padding=24, gap=12),
    )
```

- Nested `Text` elements become spans of one paragraph, so lines wrap across them. A span inherits the outer text's style and overrides what it sets.
- `max_lines` is a style property. `ellipsize_mode` decides where the cut goes.
- Text grows with the reader's text-size setting. Leave `allow_font_scaling` on unless a layout truly can't stretch.

## Reference

::: pythonnative.components.Text
    options:
      heading_level: 3

::: pythonnative.components.EllipsizeMode
    options:
      heading_level: 3

## See also

- [Styling](../../guides/styling.md): fonts, weights, and text styles from the theme
- [Style properties](../component-properties.md#text)
