# Layout engine

Every frame in a PythonNative app is computed by [Yoga](https://www.yogalayout.dev/) 3.2.1, a
flexbox engine written in C++. It's built into the
[renderer core](architecture.md#the-renderer-core), so iOS, Android, the browser preview, and your
tests all lay out with the same code. This page explains when layout runs, how text and controls
get their sizes, and why some of your containers never become native views. To learn how to
arrange a screen, read the [Layout guide](../guides/layout.md) instead.

## When layout runs

Layout is part of every commit. When Python sends a set of changes, the core:

1. applies them to its shadow tree, a copy of your view tree that holds only styles, props, and
   frames;
2. asks Yoga to lay out what the changes affected, against the size of the screen;
3. sends each view's new frame to the UI thread along with the view changes.

A frame is an x, a y, a width, and a height, in points on iOS and dp on Android. The UI thread
sets them directly, so Auto Layout and Android's own layout containers don't take part.

Some changes start on the native side, and most of those don't need Python at all. When an image
finishes loading, a text field grows as someone types, or the user picks a larger font size, the
platform tells the core. The core lays out again on a worker thread and sends the UI thread new
frames. A new screen size goes through Python first, because hooks such as
[`use_window_dimensions`][pythonnative.use_window_dimensions] report it.

## How a view gets its size

A container's size comes from its style and its children. A view without children has to be
measured, and each kind has its own way:

| View | Size comes from |
| --- | --- |
| [`Text`][pythonnative.Text] | The platform's text engine, given the font and the available width |
| [`Image`][pythonnative.Image] | The loaded image's own size, scaled down to fit. Before it loads, nothing |
| [`Svg`][pythonnative.Svg] | Its `view_box` |
| [`FlatList`][pythonnative.FlatList] and [`SectionList`][pythonnative.SectionList] | The space that's available |
| Buttons, text fields, switches, and other controls | A real control, configured with your props and asked how big it wants to be |
| Your own native components | Whatever [measurement mode](../guides/custom-native-components.md#measurement) you give them |

Then `width`, `height`, and the `min_` and `max_` limits apply on top.

Because an image has no size until it loads, the content under it jumps when it does. Give the
image a `width` and `height`, or an `aspect_ratio`, to reserve the space.

Text and controls are measured by the platform, so their sizes differ a little between iOS and
Android. The rules for placing them don't.

## Read a frame

You rarely need a frame, but when you do, there are three ways to get one. `on_layout` calls you
with the frame after the first layout and whenever it changes:

```python live="layout-engine-on-layout" height="230" alt="A blue box that reports its own width and height"
import pythonnative as pn


@pn.component
def App() -> pn.Node:
    wide, set_wide = pn.use_state(False)
    size, set_size = pn.use_state("")

    def measured(event: pn.LayoutEvent) -> None:
        set_size(f"{event.width:.0f} x {event.height:.0f}")

    return pn.Column(
        pn.View(
            pn.Text(size, style=pn.style(color="#FFFFFF", bold=True, font_size=18)),
            on_layout=measured,
            style=pn.style(
                width="100%" if wide else "50%",
                padding=24,
                border_radius=12,
                background_color="#2F6F9F",
            ),
        ),
        pn.Button("Change the width", on_press=lambda: set_wide(not wide)),
        style=pn.style(padding=20, gap=16),
    )
```

A [ref](../api/handles.md) gives you the other two. `ref.current.frame` is the last frame,
relative to the parent, and it's up to date by the time a layout effect runs.
`await ref.current.measure_in_window()` returns the position within the whole screen instead, which is what
you need to place a menu next to a button.

Only views with a ref or an `on_layout` handler send their frames back to Python. The rest stay
in the core.

## View flattening

A container that only arranges its children doesn't need to exist as a native view. If you write
this:

```python
pn.Column(
    pn.Row(
        pn.Text("Ada"),
        pn.Text("Lovelace"),
        style=pn.style(padding=8, gap=4),
    ),
    style=pn.style(background_color="#FFFFFF"),
)
```

the core lays out all four views but creates three. The two texts go directly into the column, and
their frames include the row's position and padding:

```mermaid
flowchart TB
    subgraph write [What you write]
        C1[Column] --> R1[Row]
        R1 --> T1[Text]
        R1 --> T2[Text]
    end
    subgraph get [What's mounted]
        C2[Column] --> T3[Text]
        C2 --> T4[Text]
    end
    write ~~~ get
```

This is called flattening. It keeps the native view hierarchy shallow, so you can nest `Row` and
`Column` freely.

A [`View`][pythonnative.View], [`Row`][pythonnative.Row], [`Column`][pythonnative.Column], or
[`Spacer`][pythonnative.Spacer] is flattened when both of these are true:

- **It only has layout styles**, such as sizes, padding, gaps, flex keys, and positions. Anything
  you can see or touch keeps the view: a background, a border, a shadow, opacity, a transform,
  `overflow`, `display`, an event handler, a gesture, or an animation. So do accessibility props
  and `test_id`, because screen readers and UI tests need a view to find.
- **Its parent can take over its children.** The plain containers can, and so can
  [`Pressable`][pythonnative.Pressable], [`SafeAreaView`][pythonnative.SafeAreaView],
  [`KeyboardAvoidingView`][pythonnative.KeyboardAvoidingView],
  [`LinearGradient`][pythonnative.LinearGradient], and [`BlurView`][pythonnative.BlurView]. The
  content of a [`ScrollView`][pythonnative.ScrollView] or a list row, for example, keeps its own
  outer view.

A ref and `on_layout` don't prevent flattening, because the core knows the frame either way.

When a flattened view gets a background later, the core creates it and moves its children into it
in the same update. When the background goes away, so does the view. Your components, their state,
and queries in tests don't notice.

You'll notice in two places. A flattened view doesn't show up in Xcode's or Android Studio's view
debugger, and a command sent to one through a ref fails with "view #N isn't mounted (it only
affects layout)". Give the view a `test_id` to keep it, or start the app with `PN_FLATTEN=0` in the
environment to turn flattening off while you debug.

## Content that lives in its own container

Some content isn't laid out inside its parent's box, because the platform puts it somewhere else:
the rows of a list, the content of a [`Modal`][pythonnative.Modal] or
[`Portal`][pythonnative.Portal], the screens of a navigator, and custom header views. The core lays
out each of these as a separate tree, against the size the platform reports for its container. A
percentage height in a modal, for example, is a percentage of the modal, not of the component that
rendered it.

A row in a vertical list gets the list's width and as much height as it wants. In a horizontal
list it's the other way around.

## Differences from CSS

If you know flexbox from the web, most of it carries over. These are the differences that surprise
people:

- `flex_direction` is `"column"` by default.
- `flex_shrink` is 0 by default, so children overflow instead of getting smaller. Scrolling
  containers are the exception: they shrink to the space that's left.
- `flex=1` means grow by 1, shrink by 1, and start from a size of 0.
- Everything uses border-box sizing. A `width` includes the padding and the border.
- Margins never collapse.
- There's no grid, float, table, or inline layout, and no `position="fixed"`. Use a
  [`Portal`][pythonnative.Portal] to put something over the whole screen.

The core reads the style keys listed in `pythonnative.style.LAYOUT_STYLE_KEYS`. All other keys are
applied by the [component managers](native-views.md#component-managers).

## Check a layout in a test

Tests lay out with the shipping core, so you can assert on frames:

```python
import pytest

import pythonnative as pn
from pythonnative.testing import render


def test_the_second_column_is_twice_as_wide() -> None:
    screen = render(
        pn.Row(
            pn.View(test_id="a", style=pn.style(flex=1, height=20)),
            pn.View(test_id="b", style=pn.style(flex=2, height=20)),
            style=pn.style(width=310, gap=10),
        )
    )
    a, b = screen.get_by_test_id("a"), screen.get_by_test_id("b")
    assert a.frame[2] == pytest.approx(100)
    assert b.frame[0] == pytest.approx(110)
```

Text and controls have fixed, made-up sizes in tests, which makes the numbers predictable. It also
means a test can't tell you whether a real label fits. See
[Testing layouts](../guides/testing.md#testing-layouts).

## Next steps

- [Layout guide](../guides/layout.md): the flexbox keys, with examples you can run.
- [Native views](native-views.md): what the UI thread does with the frames.
- [Debugging](../guides/debugging.md#native-view-debuggers): how to inspect the views that are
  mounted.
