# Layout

Layout in PythonNative is flexbox: a container lines its children up in a column or a row, and
each child says how much of the leftover space it takes. The same engine measures every screen on
iOS, on Android, and in the browser preview, so the same styles put things in the same places.

Sizes are plain numbers in the platform's density-independent unit (points on iOS, dp on Android).
You never deal with pixels.

## Stack things in a column or a row

[`Column`][pythonnative.Column] places children top to bottom, and [`Row`][pythonnative.Row]
places them left to right. Nest them to build almost anything.

```python live="layout-column-row" height="248" alt="A tall blue box above a row of three yellow boxes"
import pythonnative as pn


@pn.component
def Box(label: str, height: float, color: str) -> pn.Node:
    return pn.View(
        pn.Text(label, style=pn.style(color="#12202C", bold=True)),
        style=pn.style(
            flex_grow=1,
            height=height,
            border_radius=12,
            background_color=color,
            align_items="center",
            justify_content="center",
        ),
    )


@pn.component
def App() -> pn.Node:
    return pn.Column(
        Box("1", height=120, color="#7CC4EC"),
        pn.Row(
            Box("2", height=76, color="#F6CE53"),
            Box("3", height=76, color="#F6CE53"),
            Box("4", height=76, color="#F6CE53"),
            style=pn.style(gap=12),
        ),
        style=pn.style(gap=12, padding=20),
    )
```

[`View`][pythonnative.View] is the general container. It lays out as a column unless you set
`flex_direction`, so reach for it when the direction can change:

```python
wide = pn.use_window_dimensions().width >= 600
pn.View(photo, caption, style=pn.style(flex_direction="row" if wide else "column"))
```

A container has two axes. The main axis is the direction it stacks in, and the cross axis runs
the other way. Most layout keys act on one or the other, so the same key does something different
in a row and in a column:

| | In a `Column` | In a `Row` |
| --- | --- | --- |
| `justify_content` (main axis) | Moves children up and down | Moves children left and right |
| `align_items` (cross axis) | Moves children left and right | Moves children up and down |
| `flex` | Shares out height | Shares out width |

## Add space

Three keys make space, and each has one job:

- **`gap`** goes on the container and separates its children. Use it first; it never leaves a
  stray margin after the last child.
- **`padding`** goes on the container too, and keeps its children away from its edges.
- **`margin`** goes on one child that needs different spacing from its siblings.

```python live="layout-spacing" height="230" alt="Three boxes with even gaps inside a padded card, the last one set further apart"
import pythonnative as pn

BOX = pn.style(height=36, border_radius=8, background_color="#0287C3")


@pn.component
def App() -> pn.Node:
    return pn.View(
        pn.Column(
            pn.View(style=BOX),
            pn.View(style=BOX),
            pn.View(style=[BOX, pn.style(margin_top=16)]),
            style=pn.style(
                padding=20,
                gap=8,
                border_radius=16,
                background_color="#D9EDF9",
            ),
        ),
        style=pn.style(padding=20),
    )
```

`padding` and `margin` take one number for all four edges, or a key per edge or axis:
`padding_top`, `padding_horizontal`, `margin_left`, and so on. A dictionary works too:
`padding={"horizontal": 16, "vertical": 8}`. `row_gap` and `column_gap` set `gap` for one axis,
which matters once children [wrap](#wrap-onto-more-lines).

Margins add up instead of collapsing into each other as they do on the web, and a view's `width`
and `height` include its padding and border.

## Share the space that's left

A child is as big as its content until you give it `flex`. Children with `flex` divide what's
left of the main axis in proportion to their numbers.

```python live="layout-flex" height="250" alt="Three rows: one box growing, two boxes sharing equally, and two boxes sharing one to two"
import pythonnative as pn


@pn.component
def Cell(label: str, flex: float | None = None) -> pn.Node:
    size = pn.style(width=84) if flex is None else pn.style(flex=flex)
    color = "#7CC4EC" if flex is None else "#F6CE53"
    return pn.View(
        pn.Text(label, style=pn.style(color="#12202C", font_size=15)),
        style=[pn.style(padding=16, border_radius=10, background_color=color), size],
    )


@pn.component
def App() -> pn.Node:
    row = pn.style(gap=8)
    return pn.Column(
        pn.Row(Cell("width 84"), Cell("flex 1", flex=1), style=row),
        pn.Row(Cell("flex 1", flex=1), Cell("flex 1", flex=1), style=row),
        pn.Row(Cell("flex 1", flex=1), Cell("flex 2", flex=2), style=row),
        style=pn.style(gap=12, padding=20),
    )
```

`flex=1` is shorthand for "start from zero, grow into the free space, and shrink if there isn't
enough." When you want a child to keep its natural size and only then grow, set `flex_grow=1`
by itself. Children don't shrink below their size unless they have `flex` or `flex_shrink`.

!!! tip "Give text in a row `flex=1`"
    Text next to something else in a row can ask for more width than the row has left, and it
    then runs past the edge. With `flex=1`, it takes the width that remains and wraps inside it.

```python live="layout-text-in-row" height="140" alt="An avatar beside a name and a message that wraps within the row"
import pythonnative as pn

AVATAR = pn.style(width=48, height=48, border_radius=24, background_color="#F6CE53")


@pn.component
def App() -> pn.Node:
    theme = pn.use_theme()
    text = pn.style(color=theme.colors.text, font_size=16)
    return pn.Row(
        pn.View(style=AVATAR),
        pn.Column(
            pn.Text("Ada Lovelace", style=[text, pn.style(bold=True)]),
            pn.Text(
                "The engine weaves patterns just as the loom weaves flowers.",
                style=text,
            ),
            style=pn.style(flex=1, gap=4),
        ),
        pn.Text("9:41", style=pn.style(color=theme.colors.text_secondary)),
        style=pn.style(gap=12, padding=20),
    )
```

### Push things apart

To send one child to the far end of a row, let something else absorb the free space. Put a
[`Spacer`][pythonnative.Spacer] between them, or give the child an automatic margin:

```python
pn.Row(pn.Text("Inbox"), pn.Spacer(flex=1), pn.Text("12"))
pn.Row(pn.Text("Inbox"), pn.Text("12", style=pn.style(margin_left="auto")))
```

An automatic margin takes all the free space on its side, so `justify_content` has nothing left
to distribute in that row.

## Align children

### Along the main axis

`justify_content` decides where the free space goes when no child has claimed it with `flex`.

```python live="layout-justify" height="380" alt="Six rows of three dots, one for each justify_content value"
from typing import get_args

import pythonnative as pn
from pythonnative.style import JustifyContent


@pn.component
def Sample(justify: JustifyContent) -> pn.Node:
    theme = pn.use_theme()
    dot = pn.style(width=28, height=28, border_radius=8, background_color="#0287C3")
    return pn.Column(
        pn.Text(
            justify, style=pn.style(color=theme.colors.text_secondary, font_size=13)
        ),
        pn.Row(
            *[pn.View(style=dot) for _ in range(3)],
            style=pn.style(
                justify_content=justify,
                gap=4,
                border_radius=8,
                background_color="#D9EDF9",
            ),
        ),
        style=pn.style(gap=4),
    )


@pn.component
def App() -> pn.Node:
    return pn.Column(
        [Sample(value).with_key(value) for value in get_args(JustifyContent)[:6]],
        style=pn.style(gap=10, padding=20),
    )
```

### Along the cross axis

`align_items` positions children across the container. The default, `"stretch"`, makes each child
fill the cross axis, which is why the boxes above are as wide as their column. A child overrides
its parent with `align_self`.

```python live="layout-align" height="180" alt="Four columns showing stretch, flex_start, center, and flex_end"
import pythonnative as pn
from pythonnative.style import AlignItems


@pn.component
def Sample(align: AlignItems) -> pn.Node:
    theme = pn.use_theme()
    box = pn.style(flex=1, border_radius=6, background_color="#E5B32A")
    return pn.Column(
        pn.Row(
            pn.View(style=[box, pn.style(min_height=44)]),
            pn.View(style=[box, pn.style(min_height=24)]),
            style=pn.style(
                height=110,
                gap=4,
                padding=6,
                align_items=align,
                border_radius=10,
                background_color="#FCEFC5",
            ),
        ),
        pn.Text(align, style=pn.style(font_size=13, color=theme.colors.text_secondary)),
        style=pn.style(flex=1, gap=6),
    )


@pn.component
def App() -> pn.Node:
    return pn.Row(
        Sample("stretch"),
        Sample("flex_start"),
        Sample("center"),
        Sample("flex_end"),
        style=pn.style(gap=10, padding=20),
    )
```

In a row that mixes text sizes, `align_items="baseline"` lines up the letters instead of the
boxes around them.

To center something in both directions, set both keys on a container that fills the space:

```python
pn.View(
    pn.ActivityIndicator(),
    style=pn.style(flex=1, align_items="center", justify_content="center"),
)
```

## Wrap onto more lines

By default, children stay on one line even when they don't fit. `flex_wrap="wrap"` starts a new
line instead, which suits tags, chips, and simple grids.

```python live="layout-wrap" height="190" alt="Chips flowing onto three lines"
import pythonnative as pn

TAGS = ["Hiking", "Coffee", "Photography", "Jazz", "Birding", "Typography", "Baking"]


@pn.component
def Chip(label: str) -> pn.Node:
    return pn.View(
        pn.Text(label, style=pn.style(color="#04699A", font_size=15)),
        style=pn.style(
            padding_horizontal=14,
            padding_vertical=8,
            border_radius=9999,
            background_color="#D9EDF9",
        ),
    )


@pn.component
def App() -> pn.Node:
    return pn.Row(
        [Chip(tag).with_key(tag) for tag in TAGS],
        style=pn.style(flex_wrap="wrap", gap=8, padding=20),
    )
```

`align_content` distributes the lines when the container is taller than all of them together. For
a grid with more than a screenful of cells, use [`FlatList`](lists.md#show-a-grid) with
`num_columns`, which only creates the rows on screen.

## Set a size

A number is a fixed size, and a string such as `"50%"` is a share of the parent's content box.
`min_width`, `max_width`, `min_height`, and `max_height` set limits, and `aspect_ratio` (width
divided by height) works out one dimension from the other.

```python live="layout-sizes" height="320" alt="Bars at 100, 75, and 50 percent above a wide 16 to 9 panel"
import pythonnative as pn


@pn.component
def Panel(label: str, style: pn.Style) -> pn.Node:
    base = pn.style(padding=10, border_radius=10, background_color="#7CC4EC")
    return pn.View(pn.Text(label, style=pn.style(color="#12202C")), style=[base, style])


@pn.component
def App() -> pn.Node:
    return pn.Column(
        Panel("100%", pn.style(width="100%")),
        Panel("75%", pn.style(width="75%")),
        Panel("50%", pn.style(width="50%")),
        Panel(
            "aspect_ratio 16 / 9",
            pn.style(width="80%", aspect_ratio=16 / 9, background_color="#F6CE53"),
        ),
        style=pn.style(gap=10, padding=20),
    )
```

Prefer `flex`, `max_width`, and `aspect_ratio` to fixed widths and heights. Phones differ in size,
and people who enlarge their system font need the text to have somewhere to go: a fixed height cuts
it off, while `min_height` or padding lets the box grow.

## Place things on top of each other

`position="absolute"` takes a view out of the flow and pins it to its parent's edges with `top`,
`right`, `bottom`, and `left`. Setting two opposite edges also sets the size.

```python live="layout-absolute" height="260" alt="A photo-like panel with a Live badge in one corner, a caption bar along the bottom, and a round button"
import pythonnative as pn


@pn.component
def App() -> pn.Node:
    white = pn.style(color="#FFFFFF", bold=True)
    panel = pn.View(
        pn.View(
            pn.Text("LIVE", style=[white, pn.style(font_size=12)]),
            style=pn.style(
                position="absolute",
                top=12,
                left=12,
                padding_horizontal=8,
                padding_vertical=4,
                border_radius=6,
                background_color="#D92D20",
            ),
        ),
        pn.View(
            pn.Text("Harbor camera", style=white),
            style=pn.style(
                position="absolute",
                left=0,
                right=0,
                bottom=0,
                padding=12,
                background_color="#80000000",
            ),
        ),
        style=pn.style(
            flex=1, border_radius=16, overflow="hidden", background_color="#0287C3"
        ),
    )
    return pn.View(panel, style=pn.style(flex=1, padding=20))
```

- [`pn.ABSOLUTE_FILL`][pythonnative.style.ABSOLUTE_FILL] is a ready-made style that covers the
  parent, for scrims and loading overlays. `inset=12` pins all four edges at once.
- Edges are measured from inside the parent's border and ignore its padding.
- Later siblings draw over earlier ones. Set `z_index` when that order isn't the one you want.
- An overlay blocks touches to what's under it. Add `pointer_events="none"` to let them through,
  or `"box_none"` when the overlay holds buttons that should still work.
- Keep absolutely positioned children inside their parent's bounds. Android clips what sticks out,
  so give the parent room for a badge that overhangs its icon.

Content that has to escape its parent altogether, such as a toast, belongs in a
[`Portal`][pythonnative.Portal].

## Stay clear of notches and system bars

Phones reserve the edges of the screen for the status bar, the camera, and the home indicator.
[`SafeAreaView`][pythonnative.SafeAreaView] pads its children by whatever the current device
needs, on top of any padding you set yourself, and updates when the phone rotates.

```python
import pythonnative as pn


@pn.component
def App() -> pn.Node:
    return pn.SafeAreaView(
        pn.Text("Good morning", style=pn.style(font_size=28, bold=True)),
        style=pn.style(flex=1, padding=20),
    )
```

Navigators already handle the edges they draw on: a stack's header clears the status bar, and a
tab bar clears the home indicator. Name the edges that are left, or the space is added twice:

- `edges=("bottom",)` for a screen under a stack header
- `edges=("top",)` for a tab screen that hides its header

For anything more particular, [`use_safe_area_insets`][pythonnative.use_safe_area_insets] returns
the four numbers.

The keyboard covers part of the screen too. Wrap a form in a
[`KeyboardAvoidingView`][pythonnative.KeyboardAvoidingView] with `flex=1`, and it adds padding at
the bottom while the keyboard is up so the focused field stays visible.

## Scroll when it doesn't fit

Content taller than the screen doesn't scroll by itself. Wrap it in a
[`ScrollView`][pythonnative.ScrollView]. It has two styles: `style` is for the frame that stays
put, and `content_container_style` is for the content that moves.

```python live="layout-scroll" height="300" alt="A horizontal carousel of colored cards above a list of rows"
import pythonnative as pn

COLORS = ["#F6CE53", "#7CC4EC", "#F2A08B", "#9BD3A8", "#C7B6EE"]


@pn.component
def App() -> pn.Node:
    theme = pn.use_theme()
    card = pn.style(width=200, height=110, border_radius=16)
    row = pn.style(height=56, border_radius=12, background_color=theme.colors.border)
    carousel = pn.ScrollView(
        [
            pn.View(key=color, style=[card, pn.style(background_color=color)])
            for color in COLORS
        ],
        horizontal=True,
        shows_scroll_indicator=False,
        snap_to_interval=212,
        content_container_style=pn.style(gap=12, padding_horizontal=20),
    )
    return pn.ScrollView(
        carousel,
        pn.Column(
            *[pn.View(style=row) for _ in range(6)],
            style=pn.style(gap=12, padding_horizontal=20),
        ),
        style=pn.style(flex=1),
        content_container_style=pn.style(gap=20, padding_vertical=20),
    )
```

A `ScrollView` creates everything inside it at once. That's fine for a form or an article. For
rows of data that can run long, use a [list](lists.md), which creates rows as they come on screen.
Don't put a vertical list inside a vertical `ScrollView`: the list then has unlimited height, so it
can't tell which rows are visible. Pass the surrounding content as the list's `list_header`
instead.

## Adapt to the screen

[`use_window_dimensions`][pythonnative.use_window_dimensions] returns the space your app has and
renders the component again when it changes: on rotation, in split view, and on foldables.

```python live="layout-responsive" height="250" alt="Four cards arranged two per row"
import pythonnative as pn

COLORS = ["#F6CE53", "#7CC4EC", "#F2A08B", "#9BD3A8"]


@pn.component
def App() -> pn.Node:
    window = pn.use_window_dimensions()
    columns = 4 if window.width >= 600 else 2
    gap = 12
    card_width = (window.width - 40 - gap * (columns - 1)) / columns
    return pn.Row(
        [
            pn.View(
                key=color,
                style=pn.style(
                    width=card_width,
                    aspect_ratio=1.4,
                    border_radius=16,
                    background_color=color,
                )
            )
            for color in COLORS
        ],
        style=pn.style(flex_wrap="wrap", align_items="flex_start", gap=gap, padding=20),
    )
```

Press Edit and change `600` to `300` to see the other arrangement.

The window size is `0` by `0` until the first layout pass, so treat small numbers as a phone. When
a component cares about its own width instead of the window's, ask for it with `on_layout`, which
passes a [`LayoutEvent`][pythonnative.LayoutEvent] after each layout that changed the view:

```python
import pythonnative as pn


@pn.component
def Chart(values: list[float]) -> pn.Node:
    width, set_width = pn.use_state(0.0)
    bar = width / len(values) if values else 0
    return pn.Row(
        *[pn.View(style=pn.style(width=bar, height=value)) for value in values],
        on_layout=lambda frame: set_width(frame.width),
        style=pn.style(align_items="flex_end"),
    )
```

## Common screens

### A footer that stays at the bottom

Give the middle `flex=1`. It takes all the height that the header and footer leave, and the footer
sits at the bottom whether the content is short or long.

```python live="layout-footer" height="340" alt="A scrolling list of order lines above a fixed footer with a total and a Pay button"
import pythonnative as pn

LINES = [("Flat white", 4.50), ("Almond croissant", 5.25), ("Orange juice", 4.00)]


@pn.component
def App() -> pn.Node:
    theme = pn.use_theme()
    text = pn.style(font_size=17, color=theme.colors.text)

    def line(name: str, price: float, *styles: pn.Style) -> pn.Element:
        return pn.Row(
            pn.Text(name, style=[text, *styles]),
            pn.Text(f"${price:.2f}", style=[text, *styles]),
            style=pn.style(justify_content="space_between"),
        )

    return pn.Column(
        pn.ScrollView(
            [line(name, price).with_key(name) for name, price in LINES],
            style=pn.style(flex=1),
            content_container_style=pn.style(padding=20, gap=16),
        ),
        pn.Column(
            line("Total", sum(price for _, price in LINES), pn.style(bold=True)),
            pn.Button(
                "Pay",
                style=pn.style(
                    height=48,
                    border_radius=12,
                    background_color="#F6CE53",
                    color="#12202C",
                ),
            ),
            style=pn.style(
                gap=16,
                padding=20,
                border_top_width=1,
                border_color=theme.colors.border,
            ),
        ),
        style=pn.style(flex=1),
    )
```

### A two-column form row

Equal columns come from `flex=1` on both children, whatever is inside them:

```python
pn.Row(
    pn.TextInput(placeholder="City", style=pn.style(flex=1)),
    pn.TextInput(placeholder="ZIP code", style=pn.style(flex=1)),
    style=pn.style(gap=12),
)
```

### A floating action button

Make it the last child of the screen's root, so it draws over the content:

```python
pn.View(
    screen_content,
    pn.Pressable(
        pn.Icon("plus", color="#12202C"),
        accessible=True,
        accessibility_label="New note",
        style=pn.style(
            position="absolute",
            right=20,
            bottom=20,
            width=56,
            height=56,
            border_radius=28,
            align_items="center",
            justify_content="center",
            background_color="#F6CE53",
        ),
    ),
    style=pn.style(flex=1),
)
```

### Right-to-left layouts

`direction="rtl"` on a container mirrors every row inside it. Write `margin_start`, `padding_end`,
`start`, and `end` instead of their left and right versions, and one set of styles serves both
directions.

## When a layout looks wrong

- **Something is missing.** Its size is probably zero. A `View` with no children needs a height,
  and `flex=1` only works when every ancestor up to the screen has a height too, usually from
  `flex=1` of its own.
- **Text or an image runs off the edge of a row.** Give it `flex=1`.
- **Wrapped items with an `aspect_ratio` have no height.** Set `align_items="flex_start"` on the
  container that wraps them. The default, `"stretch"`, flattens them.
- **A screen doesn't scroll.** The `ScrollView` is as tall as its content because something above
  it isn't bounded. Give the screen's root `flex=1`.
- **Padding on a `Text` or a `Button` looks uneven.** Put the padding on a `View` around it.
- **You can't tell which box is which.** Give the suspects a loud `background_color`, or open the
  [inspector](devtools.md) and tap them.

## Next steps

- Make the boxes look good with [Styling](styling.md).
- Show long or changing collections with [Lists](lists.md).
- Learn how the engine works, and what it measures, in [Layout engine](../concepts/layout.md).
