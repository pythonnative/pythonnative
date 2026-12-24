# Lists

Three things nearly every list needs sooner or later: search, a delete people can take back, and selecting several rows at
once. Each is a small amount of state beside the data, and each example here runs on its own.

For how [`FlatList`][pythonnative.FlatList] itself works, with row heights, paging, and pull-to-refresh, read the
[lists guide](../guides/lists.md).

## Search and filter

Keep the full list and the search text, and work out the visible rows while rendering. There's no second list to keep in
step:

```python live="lists-search" height="420" alt="A search field above a list of birds with their Latin names"
import pythonnative as pn

BIRDS = {
    "Barn swallow": "Hirundo rustica",
    "Common crane": "Grus grus",
    "Eurasian wren": "Troglodytes troglodytes",
    "Great tit": "Parus major",
    "Gray heron": "Ardea cinerea",
    "Kingfisher": "Alcedo atthis",
    "Tawny owl": "Strix aluco",
    "White stork": "Ciconia ciconia",
}


@pn.component
def App() -> pn.Node:
    colors = pn.use_theme().colors
    query, set_query = pn.use_state("")
    words = query.casefold().split()
    found = [
        (bird, latin)
        for bird, latin in BIRDS.items()
        if all(word in f"{bird} {latin}".casefold() for word in words)
    ]

    def row(item: tuple[str, str], index: int) -> pn.Element:
        return pn.Column(
            pn.Text(item[0], style=pn.style(font_size=17, color=colors.text)),
            pn.Text(item[1], style=pn.style(font_size=13, color=colors.text_secondary)),
            style=pn.style(height=56, justify_content="center", padding_horizontal=20),
        )

    empty = pn.Text(
        f'No birds match "{query}"',
        style=pn.style(margin=32, text_align="center", color=colors.text_secondary),
    )
    return pn.Column(
        pn.View(
            pn.TextInput(
                value=query, on_change=set_query, placeholder="Search", clear_button=True
            ),
            style=pn.style(padding=16),
        ),
        pn.FlatList(
            data=found,
            render_item=row,
            key_extractor=lambda item, index: item[0],
            item_height=56,
            list_empty=empty,
            style=pn.style(flex=1),
        ),
        style=pn.style(flex=1),
    )
```

Splitting the query into words lets "gr he" find the gray heron, in any order. `casefold` compares names in every language,
which `lower` doesn't quite. `list_empty` takes the place of the rows when there are none, and it says what was searched for,
so a typo explains itself.

If filtering gets slow, with tens of thousands of rows, pass the text through
[`use_deferred_value`][pythonnative.use_deferred_value] so typing stays smooth, or run the search in a query as
[Field Notes](fieldnotes.md#search-as-someone-types) does.

## Delete with an undo

A dialog that asks "Are you sure?" teaches people to press yes. Deleting right away and offering an undo is faster for
everyone, and it forgives a slip. Hide the row at once, and make it final only when the offer runs out:

```python live="lists-undo" height="360" alt="A shopping list where each row has a delete button"
import asyncio

import pythonnative as pn
from pythonnative.motion import FadeIn, FadeOut, LinearTransition

ITEMS = ["Tomatoes", "Basil", "Olive oil", "Bread"]


@pn.component
def App() -> pn.Node:
    colors = pn.use_theme().colors
    items, set_items = pn.use_state(ITEMS)
    leaving, set_leaving = pn.use_state("")

    async def expire() -> None:
        if leaving:
            await asyncio.sleep(4)
            set_items(lambda current: [item for item in current if item != leaving])
            set_leaving("")

    pn.use_effect(expire, [leaving])

    def remove(item: str) -> None:
        set_items([other for other in items if other != leaving])
        set_leaving(item)

    def row(item: str) -> pn.Element:
        return pn.Row(
            pn.Text(item, style=pn.style(flex=1, font_size=17, color=colors.text)),
            pn.Pressable(
                pn.Icon("trash", size=20, color=colors.text_secondary),
                on_press=lambda: remove(item),
                hit_slop=12,
                accessible=True,
                accessibility_label=f"Delete {item}",
            ),
            exiting=FadeOut(),
            layout=LinearTransition(),
            style=pn.style(
                align_items="center",
                padding=16,
                border_radius=12,
                background_color=colors.surface,
            ),
        )

    bar = pn.Row(
        pn.Text(f"{leaving} deleted", style=pn.style(flex=1, color="#FFFFFF")),
        pn.Pressable(
            pn.Text("Undo", style=pn.style(bold=True, color="#F6CE53")),
            on_press=lambda: set_leaving(""),
        ),
        entering=FadeIn(),
        exiting=FadeOut(),
        style=pn.style(padding=16, border_radius=12, background_color="#26343F"),
    )
    return pn.Column(
        [row(item).with_key(item) for item in items if item != leaving],
        pn.Spacer(flex=1),
        bar.with_key("undo") if leaving else None,
        style=pn.style(flex=1, gap=8, padding=16, background_color=colors.background),
    )
```

The item stays in `items` the whole time the bar is up, so undoing is one line that clears `leaving`, and the row returns to
its old place. The countdown is an effect that depends on `leaving`: deleting something else cancels it and starts a new one,
and so does an undo.

In an app that saves, do the real delete where `expire` updates `items`. To reveal the button with a swipe, wrap the row in a
[`Swipeable`](../api/components/swipeable.md), and keep another way to delete for people who can't swipe.

## Select several rows

Selection is a set of keys, kept apart from the rows themselves. Holding a row starts selecting, and from then on a tap adds
or removes one:

```python live="lists-select" height="400" alt="A list of photo albums with a hint to hold one to select it"
import pythonnative as pn

ALBUMS = ["Spring", "Lisbon", "Birthdays", "The old house", "Fern tour"]


@pn.component
def App() -> pn.Node:
    colors = pn.use_theme().colors
    chosen: frozenset[str] = frozenset()
    selected, set_selected = pn.use_state(chosen)
    opened, set_opened = pn.use_state("Hold an album to select it")

    def press(album: str) -> None:
        if selected:
            set_selected(selected ^ {album})
        else:
            set_opened(f"Opened {album}")

    def row(album: str) -> pn.Element:
        on = album in selected
        return pn.Pressable(
            pn.Icon(
                "circle-check" if on else "image",
                size=22,
                color=colors.primary if on else colors.text_secondary,
            ),
            pn.Text(album, style=pn.style(font_size=17, color=colors.text)),
            on_press=lambda: press(album),
            on_long_press=lambda: set_selected(selected | {album}),
            accessibility_state={"selected": on},
            style=pn.style(
                flex_direction="row",
                align_items="center",
                gap=14,
                padding=14,
                border_radius=12,
                background_color=colors.surface,
            ),
        )

    header = f"{len(selected)} selected" if selected else opened
    return pn.Column(
        pn.Row(
            pn.Text(header, style=pn.style(flex=1, font_size=16, color=colors.text)),
            pn.Button("Done", on_press=lambda: set_selected(chosen)) if selected else None,
            style=pn.style(height=36, align_items="center"),
        ),
        [row(album).with_key(album) for album in ALBUMS],
        style=pn.style(flex=1, gap=8, padding=16, background_color=colors.background),
    )
```

There's no "selection mode" to store: you're selecting when the set isn't empty. `^` adds a key that's missing and removes one
that's there, so a tap is one expression.

Keep keys in the set, not rows or positions. A row that's edited is a new object, and one that's sorted moves, but its key is
still its key.

## Test it

Type into the search field, and look for what a person would see:

```python
from app.main import App

from pythonnative.testing import render


def test_filters_by_any_word() -> None:
    screen = render(App())
    screen.change_text(screen.get_by_placeholder_text("Search"), "gr he")
    assert screen.get_by_text("Gray heron")
    assert screen.query_by_text("Great tit") is None


def test_says_when_nothing_matches() -> None:
    screen = render(App())
    screen.change_text(screen.get_by_placeholder_text("Search"), "penguin")
    assert screen.get_by_text('No birds match "penguin"')
```

A test of the undo bar needs the [`pn_clock`](../guides/testing.md) fixture. `pn_clock.advance(4)` runs out the four
seconds at once.

## Next steps

- [Lists guide](../guides/lists.md): paging, pull-to-refresh, sticky headers, and long lists that scroll well.
- [Update lists in state](../guides/state.md#update-lists-and-dataclasses) without changing them in place.
- [Animate rows](../guides/motion.md) as they come, go, and move.
- [Open a row on its own screen](navigation.md) in the next example.
