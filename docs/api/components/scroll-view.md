# ScrollView

A container that scrolls, vertically or horizontally, with the platform's own physics.

```python live="component-scroll-view" height="190" alt="A row of colored cards that runs past the right edge of the window"
import pythonnative as pn

COLORS = ["#0287C3", "#F6CE53", "#2F9E58", "#E8743B", "#7A45C2"]


@pn.component
def Carousel() -> pn.Node:
    card = pn.style(width=200, height=120, border_radius=16)
    return pn.ScrollView(
        [
            pn.View(key=color, style=[card, {"background_color": color}])
            for color in COLORS
        ],
        horizontal=True,
        shows_scroll_indicator=False,
        snap_to_interval=212,
        style=pn.style(height=160),
        content_container_style=pn.style(padding=20, gap=12),
    )
```

- `style` sizes the scroll view itself. `content_container_style` lays out what's inside it, so padding and `gap` usually go there.
- A vertical scroll view needs a bounded height to scroll within. Give it `flex=1` in a full-height parent.
- Every child is mounted, even off screen. For long or unbounded data, use a [`FlatList`](flat-list.md).

## Reference

::: pythonnative.components.ScrollView
    options:
      heading_level: 3

## See also

- [`RefreshControl`](refresh-control.md): pull to refresh
- [`ScrollViewHandle`][pythonnative.ScrollViewHandle]: scroll from code
- [`ScrollEvent`][pythonnative.ScrollEvent]: what `on_scroll` receives
- [Motion](../../guides/motion.md): effects that follow the scroll position
