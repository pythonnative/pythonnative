# Lists

[`FlatList`][pythonnative.FlatList] shows a scrolling collection of any length. You give it the data
and a function that builds one row, and it creates only the rows near the screen, so ten thousand
items scroll as smoothly as ten.

```python live="lists-basic" height="300" alt="A scrolling list of numbered stations with separators"
import pythonnative as pn

STATIONS = [f"Station {number}" for number in range(1, 10_001)]


@pn.component
def StationRow(name: str) -> pn.Node:
    color = pn.use_theme().colors.text
    return pn.View(
        pn.Text(name, style=pn.style(font_size=17, color=color)),
        style=pn.style(height=52, padding_horizontal=20, justify_content="center"),
    )


def render_station(name: str, index: int) -> pn.Element:
    return StationRow(name)


def station_key(name: str, index: int) -> str:
    return name


@pn.component
def App() -> pn.Node:
    line = pn.style(height=1, background_color=pn.use_theme().colors.border)
    return pn.FlatList(
        data=STATIONS,
        render_item=render_station,
        key_extractor=station_key,
        item_height=52,
        item_separator=pn.View(style=line),
        style=pn.style(flex=1),
    )
```

A list scrolls inside its own frame, so it needs one with a limited height. `flex=1` in a
full-height screen gives it that. For a short, fixed set of things, such as the fields of a form, a
[`ScrollView`](layout.md#scroll-when-it-doesnt-fit) is easier.

## Give every row a key

`key_extractor` returns a string that identifies an item, and the list uses it to follow the item
when the data changes. With keys, inserting a row at the top moves the other rows down. Without
them, rows are matched by position: a checkbox that was ticked in row 3 stays in row 3, even though
a different item is there now.

Use something that belongs to the item, such as its ID, and never its index. Two items with the same
key raise a `ValueError`.

## Set the row height

| Your rows | Pass |
| --- | --- |
| All the same height | `item_height=52` |
| Different heights that you can work out | `get_item_height=lambda item, index: ...` |
| Different heights that depend on their content | `estimated_item_height=80`, a typical height |

With known heights, the list can place any row without building it, which makes jumping to row 5,000
exact. With an estimate, it measures each row as it appears and corrects itself, so the scroll
indicator may shift a little.

`separator_height=8` leaves a plain gap between rows. `item_separator` draws something there, and
skips the last row.

## Show something when the list is empty

`list_empty` replaces the rows when there's no data. `list_header` and `list_footer` go above and
below the rows and scroll with them.

```python live="lists-empty" height="300" alt="A search field above a list of cities"
import pythonnative as pn

CITIES = ["Accra", "Bergen", "Cusco", "Dakar", "Ghent", "Hanoi", "Izmir", "Kyoto"]


def render_city(name: str, index: int) -> pn.Element:
    return pn.View(
        pn.Text(name, style=pn.style(font_size=17)),
        style=pn.style(height=44, justify_content="center"),
    )


@pn.component
def App() -> pn.Node:
    query, set_query = pn.use_state("")
    matches = [name for name in CITIES if query.lower() in name.lower()]
    muted = pn.style(color=pn.use_theme().colors.text_secondary)
    return pn.Column(
        pn.TextInput(value=query, on_change=set_query, placeholder="Search cities"),
        pn.FlatList(
            data=matches,
            render_item=render_city,
            key_extractor=lambda name, index: name,
            item_height=44,
            list_empty=pn.Text(f'No cities match "{query}"', style=muted),
            style=pn.style(flex=1),
        ),
        style=pn.style(flex=1, gap=12, padding=20),
    )
```

Type "zebra" to see the empty state. While the first load is still running, show an
[`ActivityIndicator`][pythonnative.ActivityIndicator] instead of the list, so "nothing here" never
flashes up before the data arrives.

## Pull to refresh

Pass a [`RefreshControl`][pythonnative.RefreshControl]. The spinner shows for as long as you say
`refreshing` is true, so set it before the work and clear it after:

```python
import asyncio

import pythonnative as pn


@pn.component
def Departures() -> pn.Node:
    departures, set_departures = pn.use_state(["Riverside, 4 min", "Airport, 9 min"])
    refreshing, set_refreshing = pn.use_state(False)

    async def refresh() -> None:
        set_refreshing(True)
        await asyncio.sleep(1)  # stands in for a request
        set_departures(["Riverside, 3 min", "Airport, 8 min"])
        set_refreshing(False)

    return pn.FlatList(
        data=departures,
        render_item=lambda text, index: pn.Text(text),
        item_height=48,
        refresh_control=pn.RefreshControl(refreshing=refreshing, on_refresh=refresh),
        style=pn.style(flex=1),
    )
```

The browser preview supports pull to refresh on a `ScrollView` but not on a list yet, so try this one
on a phone.

If the request can fail, put `set_refreshing(False)` in a `finally` block. A
[query](async.md) keeps track of loading and errors for you.

## Load more as the user scrolls

`on_end_reached` runs when the end of the list comes within half a screen. Set
`on_end_reached_threshold=1` to start a full screen earlier. It fires once, then waits for the data
to change before it fires again.

```python live="lists-infinite" height="300" alt="A list of numbered photos that keeps growing as you scroll"
import asyncio

import pythonnative as pn

PAGE = 20


def render_photo(number: int, index: int) -> pn.Element:
    return pn.View(
        pn.Text(f"Photo {number}", style=pn.style(font_size=17)),
        style=pn.style(height=52, padding_horizontal=20, justify_content="center"),
    )


@pn.component
def App() -> pn.Node:
    photos, set_photos = pn.use_state(list(range(1, PAGE + 1)))
    done = len(photos) >= 100

    async def load_more() -> None:
        if done:
            return
        await asyncio.sleep(1)  # stands in for a request
        start = len(photos) + 1
        set_photos([*photos, *range(start, start + PAGE)])

    footer = pn.Text("That's all of them") if done else pn.ActivityIndicator()
    return pn.FlatList(
        data=photos,
        render_item=render_photo,
        key_extractor=lambda number, index: str(number),
        item_height=52,
        on_end_reached=load_more,
        list_footer=pn.View(footer, style=pn.style(padding=20, align_items="center")),
        style=pn.style(flex=1),
    )
```

A page that doesn't fill the screen counts as reaching the end, so the next one loads without
anyone scrolling. If a request fails, the data hasn't changed and the callback won't fire again,
so put a Retry button in the footer.

## Group rows into sections

[`SectionList`][pythonnative.SectionList] takes a list of [`Section`][pythonnative.Section] records,
each with a key, a title, and its own data. `sticky_section_headers` keeps the current header at the
top until the next one pushes it away.

```python live="lists-sections" height="300" alt="Contacts grouped under sticky A, B, and C headers"
import pythonnative as pn

NAMES = [
    "Ada",
    "Alan",
    "Annie",
    "Barbara",
    "Blaise",
    "Carol",
    "Claude",
    "Cleo",
    "Edsger",
]
LETTERS = sorted({name[0] for name in NAMES})
SECTIONS = [
    pn.Section(key=letter, title=letter, data=[n for n in NAMES if n[0] == letter])
    for letter in LETTERS
]


@pn.component
def Header(title: str) -> pn.Node:
    colors = pn.use_theme().colors
    return pn.View(
        pn.Text(title, style=pn.style(bold=True, color=colors.text)),
        style=pn.style(
            height=32,
            padding_horizontal=20,
            justify_content="center",
            background_color=colors.border,
        ),
    )


def render_name(name: str, item_index: int, section_index: int) -> pn.Element:
    return pn.View(
        pn.Text(name, style=pn.style(font_size=17)),
        style=pn.style(height=48, padding_horizontal=20, justify_content="center"),
    )


@pn.component
def App() -> pn.Node:
    return pn.SectionList(
        sections=SECTIONS,
        render_item=render_name,
        render_section_header=lambda section, index: Header(section.title or ""),
        item_height=48,
        section_header_height=32,
        sticky_section_headers=True,
        style=pn.style(flex=1),
    )
```

Give sticky headers an opaque background, or the rows show through as they pass underneath. A
`SectionList` is always vertical, and has no grid mode.

## Show a grid

`num_columns` puts several items side by side. `horizontal=True` turns the list on its side, and
then `item_height` means the width of an item.

```python live="lists-grid" height="310" alt="A three-column grid of colored tiles"
import pythonnative as pn

COLORS = ["#F6CE53", "#7CC4EC", "#F2A08B", "#9BD3A8", "#C7B6EE"]


def render_tile(number: int, index: int) -> pn.Element:
    return pn.View(
        pn.View(
            pn.Text(str(number), style=pn.style(color="#12202C", bold=True)),
            style=pn.style(
                flex=1,
                align_items="center",
                justify_content="center",
                border_radius=12,
                background_color=COLORS[index % len(COLORS)],
            ),
        ),
        style=pn.style(height=100, padding=5),
    )


@pn.component
def App() -> pn.Node:
    return pn.FlatList(
        data=list(range(1, 301)),
        render_item=render_tile,
        num_columns=3,
        item_height=100,
        style=pn.style(flex=1),
    )
```

Cells have no gap of their own, so pad each one as above. The last line stretches to fill the width
when it has fewer items than columns. To keep its cells the usual size, pad the data with `None`
and render an empty `View` for those.

## Swipe a row for actions

Wrap the row in a [`Swipeable`][pythonnative.Swipeable] and give it something to reveal:

```python live="lists-swipe" height="210" alt="Three messages with a hint to swipe one to the left"
from collections.abc import Callable

import pythonnative as pn


@pn.component
def MessageRow(text: str, on_delete: Callable[[], None]) -> pn.Node:
    colors = pn.use_theme().colors
    return pn.Swipeable(
        pn.View(
            pn.Text(text, style=pn.style(font_size=17, color=colors.text)),
            style=pn.style(height=64, padding_horizontal=20, justify_content="center"),
        ),
        right_actions=pn.Pressable(
            pn.Text("Delete", style=pn.style(color="#FFFFFF", bold=True)),
            on_press=on_delete,
            style=pn.style(
                flex=1,
                align_items="center",
                justify_content="center",
                background_color="#D92D20",
            ),
        ),
        right_width=96,
    )


@pn.component
def App() -> pn.Node:
    messages, set_messages = pn.use_state(
        ["Swipe me left", "Dinner at 7?", "On my way"]
    )

    def delete(text: str) -> None:
        set_messages([message for message in messages if message != text])

    return pn.FlatList(
        data=messages,
        render_item=lambda text, index: MessageRow(text, lambda: delete(text)),
        key_extractor=lambda text, index: text,
        item_height=64,
        style=pn.style(flex=1),
    )
```

Swiping is quick for people who know about it and invisible to those who don't. Offer the same action
somewhere else too, such as on the row's detail screen.

## Add, remove, and reorder rows

Change the data and the list follows. To animate the difference, pass a transition for each kind
of change:

```python live="lists-animated" height="340" alt="Shuffle and Add buttons above a list of colored rows"
import random

import pythonnative as pn
from pythonnative.motion import FadeIn, FadeOut, LinearTransition

COLORS = ["#F6CE53", "#7CC4EC", "#F2A08B", "#9BD3A8", "#C7B6EE"]


def render_track(number: int, index: int) -> pn.Element:
    return pn.View(
        pn.Text(f"Track {number}", style=pn.style(color="#12202C", bold=True)),
        style=pn.style(
            height=44,
            padding_horizontal=16,
            justify_content="center",
            border_radius=10,
            background_color=COLORS[number % len(COLORS)],
        ),
    )


@pn.component
def App() -> pn.Node:
    tracks, set_tracks = pn.use_state([1, 2, 3, 4])

    return pn.Column(
        pn.Row(
            pn.Button(
                "Shuffle",
                on_press=lambda: set_tracks(random.sample(tracks, len(tracks))),
            ),
            pn.Button("Add", on_press=lambda: set_tracks([len(tracks) + 1, *tracks])),
            style=pn.style(gap=12, justify_content="center"),
        ),
        pn.FlatList(
            data=tracks,
            render_item=render_track,
            key_extractor=lambda number, index: str(number),
            item_height=44,
            separator_height=8,
            item_entering=FadeIn(duration=200),
            item_exiting=FadeOut(duration=150),
            item_layout=LinearTransition(),
            style=pn.style(flex=1),
        ),
        style=pn.style(flex=1, gap=12, padding=20),
    )
```

Rows need keys for this to work. The `entering` and `exiting` props on the row itself have no
effect, because the list creates and removes rows while scrolling too. There's no built-in way to
drag rows into a new order.

### Pass new data, not changed data

Give the list a new sequence when something changes, as with any state. If you have to change a list
in place, pass a `data_revision` that goes up each time so the `FlatList` knows to look again.

### Edit very large lists

Copying a list of 100,000 items to change one of them is wasteful. [`ListData`][pythonnative.ListData]
holds the items by key and tells the list exactly what changed:

```python
from dataclasses import dataclass, replace

import pythonnative as pn


@dataclass(frozen=True)
class Message:
    id: str
    text: str
    read: bool = False


messages = pn.ListData(
    [Message("a", "Hello"), Message("b", "Are you there?")],
    key=lambda message: message.id,
)


def mark_read(id: str) -> None:
    messages.update(id, replace(messages.get(id), read=True))


def render_message(message: Message, index: int) -> pn.Element:
    return pn.Text(message.text, style=pn.style(bold=not message.read))


@pn.component
def Inbox() -> pn.Node:
    return pn.FlatList(
        data=messages, render_item=render_message, style=pn.style(flex=1)
    )
```

It also has `append`, `insert`, `remove`, `move`, and `clear`, and `with messages.batch():` groups
several edits into one update. `ListData` already knows its keys, so leave `key_extractor` out. Edit
it from event handlers, effects, and coroutines, not from other threads.

## Scroll to a row { #imperative-scrolling }

Pass a ref, and the list puts a [`ListController`][pythonnative.ListController] in it:

```python
import pythonnative as pn


@pn.component
def Chapters(titles: list[str]) -> pn.Node:
    controller = pn.use_ref()

    return pn.Column(
        pn.Button("Last chapter", on_press=lambda: controller.current.scroll_to_end()),
        pn.FlatList(
            data=titles,
            render_item=lambda title, index: pn.Text(title),
            item_height=44,
            ref=controller,
            style=pn.style(flex=1),
        ),
        style=pn.style(flex=1),
    )
```

`scroll_to_index(20)` goes to a row and `scroll_to_offset(0)` returns to the top. All three animate
unless you pass `animated=False`. To open the list partway down, pass `initial_scroll_index`.

### Start at the bottom, like a chat

`inverted=True` flips the list: the first item sits at the bottom, and the user scrolls up for
more. Keep the data newest first, and `on_end_reached` then loads older messages.

## Keep a long list fast

- **Pass the same functions on every render.** Defining `render_item` at module level or wrapping it
  in [`use_callback`][pythonnative.use_callback] lets the list keep the rows it has. A new function
  each time makes it render every visible row again, which is fine for a short list and noticeable
  in a heavy one.
- **Know your heights.** `item_height` saves measuring.
- **Make each row a component** and do its work there. Rows that are off screen are never built.
- **Compute before you render.** Sort, filter, and format the data in
  [`use_memo`][pythonnative.use_memo], not in `render_item`.
- **Ask your server for thumbnails.** A full-size photo in a 60-point row still has to be downloaded.

To find out which rows are on screen, for example to mark messages as read, use
`on_viewable_items_changed`.

## Next steps

- Add search, undo for deletes, and multiple selection with the [Lists example](../examples/lists.md).
- Load and cache the data behind the list with [Async and data fetching](async.md).
- Open a detail screen from a row with [Navigation](navigation.md).
- Tune how rows arrive and leave with [Motion](motion.md#list-items).
