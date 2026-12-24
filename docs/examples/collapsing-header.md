# Collapsing header

A header that slides away as you scroll down and comes back as soon as you
scroll up, like the toolbar in a browser. Scroll the list, then change
direction:

```python live="collapsing-header" height="440" alt="An indigo header reading Trails above a list of hiking trails with their distances"
import pythonnative as pn

HEADER = 64.0
TRAILS = ["Fern Loop", "Heron Marsh", "Eagle Ridge", "Old Mill", "Birch Hollow"]
TRAILS += ["Lost Lake", "Granite Steps", "Fox Meadow", "Twin Falls", "Cedar Point"]
TRAILS += ["Windy Gap", "Beaver Dam", "Sunset Bluff", "Pine Cone Pass", "Long Way Home"]


@pn.component
def Trail(name: str, miles: int) -> pn.Node:
    colors = pn.use_theme().colors
    row = pn.style(flex_direction="row", justify_content="space_between", padding=16)
    line = pn.style(border_bottom_width=1, border_color=colors.border)
    return pn.View(
        pn.Text(name, style=pn.style(font_size=17, color=colors.text)),
        pn.Text(f"{miles} mi", style=pn.style(font_size=17, color=colors.text_secondary)),
        style=[row, line],
    )


@pn.component
def Trails() -> pn.Node:
    last_y = pn.use_shared_value(0.0)
    hidden = pn.use_shared_value(0.0)  # 0 is fully shown, HEADER is fully hidden

    @pn.worklet
    def track(event: pn.ScrollEvent) -> None:
        moved = event.y - last_y.value
        last_y.value = event.y
        if event.y <= 0:
            hidden.value = 0
        elif moved != 0:
            hidden.value = pn.clamp(hidden.value + moved, 0, HEADER)

    @pn.worklet
    def settle(event: pn.ScrollEvent) -> None:
        target = HEADER if hidden.value > HEADER / 2 and event.y > HEADER else 0
        hidden.value = pn.with_timing(target, duration=150)

    slid = pn.use_animated_style(lambda: {"transform": [{"translate_y": -hidden.value}]})
    faded = pn.use_animated_style(
        lambda: {"opacity": pn.interpolate(hidden.value, (0, HEADER / 2), (1, 0), "clamp")}
    )
    bar = pn.style(position="absolute", top=0, left=0, right=0, height=HEADER)
    paint = pn.style(background_color="#4F46E5", justify_content="center", padding_left=16)
    title = pn.style(font_size=22, bold=True, color="#FFFFFF")
    return pn.View(
        pn.ScrollView(
            *[Trail(name, 2 + index % 7) for index, name in enumerate(TRAILS)],
            on_scroll=track,
            on_scroll_end_drag=settle,
            on_momentum_scroll_end=settle,
            style=pn.style(flex=1),
            content_container_style=pn.style(padding_top=HEADER),
        ),
        pn.View(pn.Text("Trails", style=[title, faded]), style=[bar, paint, slid]),
        style=pn.style(flex=1, overflow="hidden"),
    )
```

## How it works

**Following the scroll.** `track` runs on every scroll event. It adds the
distance since the last event to `hidden` and clamps the result between 0 and
the header's height. Because it adds up changes instead of using the scroll
position, the header reacts to the direction, wherever you are in the list. At
the very top it's always shown.

**Drawing it.** Two animated styles read `hidden`. One slides the whole bar up,
and the other fades the title out over the first half of the way. They change
only `transform` and `opacity`, so scrolling never causes a layout pass.

**Settling.** `settle` runs when the finger lifts and again when the list coasts
to a stop. If the header is half hidden, it animates to the nearer end. Writing
to `hidden` would cancel that animation, so `track` leaves it alone when the
list hasn't moved.

**Leaving room.** The header is positioned over the list, and
`content_container_style` pads the list's content by the same height, so the
first row starts below it.

`track` and `settle` are [worklets](../guides/worklets.md), so the header keeps
up with the finger even while Python is busy.

## Next steps

- [Motion](../guides/motion.md#event-worklets): learn how scroll-linked
  animation works from the beginning.
- [Gestures](../guides/gestures.md#bottomsheet): add a bottom sheet, which
  settles the same way.
- [Lists](../guides/lists.md): use a `FlatList` when there are more than a few
  dozen rows.
