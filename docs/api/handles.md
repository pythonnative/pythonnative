# Handles

What a `ref` gives you once a built-in component is on screen: a way to focus it,
scroll it, or measure it. Create the ref with
[`use_ref`][pythonnative.use_ref] and pass it as `ref=`. Its `current` is `None`
until the component mounts and after it unmounts.

| Component | Handle |
| --- | --- |
| [`TextInput`](components/text-input.md) | [`TextInputHandle`][pythonnative.TextInputHandle] |
| [`ScrollView`](components/scroll-view.md) | [`ScrollViewHandle`][pythonnative.ScrollViewHandle] |
| [`WebView`](components/web-view.md) | [`WebViewHandle`][pythonnative.WebViewHandle] |
| [`FlatList`](components/flat-list.md), [`SectionList`](components/section-list.md) | [`ListController`][pythonnative.ListController] |
| [`BottomSheet`](components/bottom-sheet.md) | [`BottomSheetHandle`][pythonnative.BottomSheetHandle] |
| [`Swipeable`](components/swipeable.md) | [`SwipeableHandle`][pythonnative.SwipeableHandle] |
| Every other component that accepts `ref` | [`ViewHandle`][pythonnative.ViewHandle] |

Components without a `ref`, such as `ProgressBar`, need a [`View`](components/view.md)
around them to be measured.

```python
import pythonnative as pn


@pn.component
def Search() -> pn.Node:
    field = pn.use_ref()

    def focus_field() -> None:
        if field.current is not None:
            field.current.focus()

    pn.use_effect(focus_field, [])
    return pn.TextInput(placeholder="Search", ref=field)
```

::: pythonnative.handles
    options:
      show_root_heading: false
      show_root_toc_entry: false
      members_order: source
      filters: ["!^_"]

## See also

- [Hooks](../concepts/hooks.md): refs, and handles for your own components
- [Lists](../guides/lists.md): scroll a list from code
