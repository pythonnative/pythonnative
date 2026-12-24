# Style types

The functions and types behind the `style` prop. For what each key does, see
[Style properties](component-properties.md).

A style is a plain dict that the [`Style`][pythonnative.Style] `TypedDict`
describes, so a type checker catches a misspelled key. Components accept one dict,
a list of them (later entries win, and `None` is skipped), or `None`.

::: pythonnative.style
    options:
      show_root_heading: false
      show_root_toc_entry: false
      members_order: source
      filters: ["!^_"]

## See also

- [Styling](../guides/styling.md): how to organize styles in an app
- [Theme](theme.md): design tokens and dark mode
