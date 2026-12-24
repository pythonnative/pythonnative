# Managing state

State is anything the app has to remember: the text in a field, the items in a cart, who's signed
in. This guide helps you choose where each piece belongs and shows how to change it safely.

| State | Where it goes |
| --- | --- |
| Used by one component | [`use_state`](#start-in-the-component) in that component |
| Shared by a few nearby components | [Their closest shared parent](#share-it-by-moving-it-up) |
| Read all over one part of the app | [A context](#pass-it-down-with-a-context) |
| Read and changed from anywhere, including outside components | [A `Store`](#share-it-everywhere-with-a-store) |
| Needed after a restart | [Storage](#keep-it-after-a-restart), on top of any of the above |
| Owned by a server | [A query](async.md#load-data-with-use_query), which fetches and refreshes it |
| Which screen is open | [Navigation](navigation.md), which passes params to the screen |

Start at the top of the table and move down when you have a reason to. Local state is the easiest to
follow, test, and delete.

## Start in the component

[`use_state`][pythonnative.use_state] is enough for most state. Before you add a second one, check
that you can't compute it from what you have:

```python
items, set_items = pn.use_state(load_items)
query, set_query = pn.use_state("")

matches = [item for item in items if query.lower() in item.name.lower()]  # not state
```

If `matches` were state, every change to `items` or `query` would have to remember to update it.

### Update lists and dataclasses

PythonNative decides whether to render by comparing the old value with the new one. If you change a
list in place, both are the same list, and the screen doesn't update. Build a new value instead.
Frozen dataclasses and [`replace`][dataclasses.replace] make that natural, and Python refuses an
accidental change:

```python live="state-basket" height="240" alt="A basket with 2 lemons, 1 bread, and 3 eggs, each with plus and minus buttons, and a total of $15"
from collections.abc import Callable
from dataclasses import dataclass, replace
from functools import partial

import pythonnative as pn


@dataclass(frozen=True)
class Item:
    name: str
    price: int
    count: int


@pn.component
def ItemRow(item: Item, on_add: Callable[[int], None]) -> pn.Node:
    return pn.Row(
        pn.Text(item.name, style=pn.style(flex=1)),
        pn.Button("-", on_press=lambda: on_add(-1), disabled=item.count == 0),
        pn.Text(str(item.count), style=pn.style(width=24, text_align="center")),
        pn.Button("+", on_press=lambda: on_add(1)),
        style=pn.style(align_items="center"),
    )


@pn.component
def Basket() -> pn.Node:
    items, set_items = pn.use_state(
        [Item("Lemons", 1, 2), Item("Bread", 4, 1), Item("Eggs", 3, 3)]
    )

    def add(target: Item, change: int) -> None:
        changed = replace(target, count=target.count + change)
        set_items([changed if item == target else item for item in items])

    total = sum(item.price * item.count for item in items)
    return pn.Column(
        [ItemRow(item, on_add=partial(add, item)).with_key(item.name) for item in items],
        pn.Text(f"Total ${total}", style=pn.style(bold=True)),
        style=pn.style(padding=24, gap=12),
    )
```

The usual changes, for a list and a dictionary:

```python
set_tasks([*tasks, task])  # add
set_tasks([t for t in tasks if t.id != task.id])  # remove
set_tasks([replace(t, done=True) if t.id == task.id else t for t in tasks])  # change one
set_votes({**votes, name: votes.get(name, 0) + 1})  # add or change a key
```

In development, setting state to the list, dictionary, or set it already holds prints a warning.

If a handler can run several times before the next render, or awaits something first, pass the setter
a function (`set_tasks(lambda current: [*current, task])`) so it starts from the latest value.

## Share it by moving it up

When two components need the same value, keep it in their closest shared parent. Pass the value down
as one prop and a function that changes it as another:

```python live="state-lift" height="260" alt="A slider for the text size above a paragraph from a book at that size"
from collections.abc import Callable

import pythonnative as pn

OPENING = (
    "The Mole had been working very hard all the morning, "
    "spring-cleaning his little home."
)


@pn.component
def SizePicker(size: float, on_change: Callable[[float], None]) -> pn.Node:
    colors = pn.use_theme().colors
    return pn.Row(
        pn.Icon("a-large-small", size=28, color=colors.text),
        pn.Slider(
            value=size,
            min_value=14,
            max_value=28,
            step=1,
            on_change=on_change,
            style=pn.style(flex=1),
        ),
        style=pn.style(gap=16, align_items="center"),
    )


@pn.component
def Page(size: float) -> pn.Node:
    text = pn.style(
        font_size=size, line_height=size * 1.4, color=pn.use_theme().colors.text
    )
    return pn.Text(OPENING, style=text)


@pn.component
def Reader() -> pn.Node:
    size, set_size = pn.use_state(20.0)
    return pn.Column(
        SizePicker(size, on_change=set_size),
        Page(size),
        style=pn.style(padding=24, gap=20),
    )
```

`SizePicker` has no state of its own, so it can't disagree with the page, and you can use it anywhere.
PythonNative's own inputs work the same way: `TextInput(value=..., on_change=...)`.

## Collect related changes in a reducer

Some state has rules. An undo history, for example, has to update three values together. With
[`use_reducer`][pythonnative.use_reducer], one function holds the rules. It takes the current state
and an action, and returns the next state. Components only say what happened.

```python live="state-undo" height="280" alt="A large teal square, three small color swatches, and Undo and Redo buttons"
from dataclasses import dataclass
from typing import Literal

import pythonnative as pn

TEAL, ORANGE, PURPLE = "#0E8A7D", "#E8743B", "#7A45C2"


@dataclass(frozen=True)
class History:
    now: str = TEAL
    past: tuple[str, ...] = ()
    future: tuple[str, ...] = ()


@dataclass(frozen=True)
class Pick:
    color: str


def update(state: History, action: Pick | Literal["undo", "redo"]) -> History:
    match action:
        case Pick(color):
            return History(color, past=(*state.past, state.now))
        case "undo" if state.past:
            return History(state.past[-1], state.past[:-1], (state.now, *state.future))
        case "redo" if state.future:
            return History(state.future[0], (*state.past, state.now), state.future[1:])
    return state


def square(color: str, size: int) -> pn.Style:
    return pn.style(width=size, height=size, border_radius=size / 4, background_color=color)


@pn.component
def Paint() -> pn.Node:
    state, send = pn.use_reducer(update, History())
    return pn.Column(
        pn.View(style=square(state.now, 88)),
        pn.Row(
            pn.Pressable(on_press=lambda: send(Pick(TEAL)), style=square(TEAL, 36)),
            pn.Pressable(on_press=lambda: send(Pick(ORANGE)), style=square(ORANGE, 36)),
            pn.Pressable(on_press=lambda: send(Pick(PURPLE)), style=square(PURPLE, 36)),
            style=pn.style(gap=12),
        ),
        pn.Row(
            pn.Button("Undo", on_press=lambda: send("undo"), disabled=not state.past),
            pn.Button("Redo", on_press=lambda: send("redo"), disabled=not state.future),
        ),
        style=pn.style(padding=20, gap=16, align_items="center"),
    )
```

Because `update` is a plain function, you can test every rule without rendering anything. Its
annotations also check `send`: a misspelled action is a type error.

## Pass it down with a context

Passing a value through five components that don't use it gets tedious. A context hands it to
everything beneath a provider. Create one with [`create_context`][pythonnative.create_context], wrap
part of the app in its `Provider`, and read it with [`use_context`][pythonnative.use_context]:

```python live="state-context" height="210" alt="A segmented control with Small, Medium, and Large above a short paragraph at medium size"
import pythonnative as pn

SIZES = {"Small": 14, "Medium": 18, "Large": 24}
TextSize = pn.create_context(18, name="TextSize")


@pn.component
def Paragraph(text: str) -> pn.Node:
    size = pn.use_context(TextSize)
    return pn.Text(text, style=pn.style(font_size=size))


@pn.component
def Article() -> pn.Node:
    return pn.Column(
        Paragraph("The lighthouse keeper logged one ship that week."),
        Paragraph("It wasn't on any schedule."),
        style=pn.style(gap=12),
    )


@pn.component
def Reader() -> pn.Node:
    index, set_index = pn.use_state(1)
    names = list(SIZES)
    return pn.Column(
        pn.SegmentedControl(segments=names, selected_index=index, on_change=set_index),
        TextSize.Provider(Article(), value=SIZES[names[index]]),
        style=pn.style(padding=24, gap=20),
    )
```

`Article` never mentions the size. The value passed to `create_context` is what readers get when
there's no provider above them.

Every reader renders again when the value changes, even if it uses one field of it. That suits values
that change rarely: the signed-in user, a theme, a service object. For values that change often, or
that components read different parts of, use a store.

## Share it everywhere with a `Store`

A [`Store`][pythonnative.Store] is an object that holds one value outside the component tree. Any
component can read it with [`use_store`][pythonnative.use_store], and any code can change it:

```python live="state-store" height="220" alt="A header reading 1 unread above three messages, the first one bold"
from dataclasses import dataclass, replace

import pythonnative as pn


@dataclass(frozen=True)
class Message:
    id: int
    text: str
    read: bool = True


inbox = pn.Store[tuple[Message, ...]](
    (
        Message(1, "Your table is ready", read=False),
        Message(2, "See you soon"),
        Message(3, "Running late"),
    )
)


def set_read(message: Message, read: bool) -> None:
    changed = replace(message, read=read)
    inbox.update(lambda current: tuple(changed if m == message else m for m in current))


@pn.component
def UnreadCount() -> pn.Node:
    unread = pn.use_store(inbox, lambda messages: sum(not m.read for m in messages))
    return pn.Text(f"{unread} unread", style=pn.style(font_size=24, bold=True))


@pn.component
def MessageRow(message: Message) -> pn.Node:
    return pn.Pressable(
        pn.Text(message.text, style=pn.style(font_size=17, bold=not message.read)),
        on_press=lambda: set_read(message, not message.read),
        style=pn.style(padding_vertical=12),
    )


@pn.component
def Inbox() -> pn.Node:
    messages = pn.use_store(inbox)
    return pn.Column(
        UnreadCount(),
        [MessageRow(message).with_key(message.id) for message in messages],
        style=pn.style(padding=24, gap=4),
    )
```

- **Change it with plain functions.** `set_read` isn't tied to a component, so a push notification or
  a background sync can call it, too. `inbox.update(fn)` replaces the value with `fn(current)`, and
  `inbox.set(value)` replaces it outright.
- **Read only what you need.** The second argument to `use_store` selects part of the value.
  `UnreadCount` renders when the count changes, not on every new message.
- **Read it outside a component** with `inbox.get()`, which returns the new value as soon as the
  change is made, on any thread.

When one action makes several changes, `with inbox.batch():` tells subscribers once, at the end.

Use a store per subject (a session, an inbox, playback) rather than one for the whole app. For state
that isn't app-wide but still outgrows a component, such as one open document, create the store in a
component and hand it down through a context:

```python
document = pn.use_memo(lambda: pn.Store(Document()), [])
return CurrentDocument.Provider(Editor(), value=document)
```

To read something that isn't a `Store`, such as another library's event source, use
[`use_subscription`][pythonnative.use_subscription], which `use_store` is built on.

## Save it across restarts { #keep-it-after-a-restart }

[`use_persisted_state`][pythonnative.use_persisted_state] is `use_state` with a storage key. It saves
each change on the device and loads it the next time:

```python
@pn.component
def UnitsPicker() -> pn.Node:
    units, set_units = pn.use_persisted_state("settings.units", "metric")
    return pn.SegmentedControl(
        segments=["metric", "imperial"],
        selected_index=["metric", "imperial"].index(units),
        on_change=lambda index: set_units("imperial" if index else "metric"),
    )
```

The first render gets the initial value, and the saved one arrives just after. The value has to be
something JSON can hold, and tuples come back as lists.

Each component that calls the hook has a copy of its own, even with the same key, so a change in one
doesn't reach another that's already on the screen. If several screens use a setting, call the hook once
near the top of the app and share the value with a [context](../concepts/hooks.md#read-a-shared-value-use_context-and-use_store),
or keep the setting in a store and save that.

!!! warning "Key the component when the storage key varies"
    With a storage key like `f"draft.{chat_id}"`, render the component with a key as well:
    `Draft(chat_id).with_key(chat_id)`. If the same component switches to another storage key after an
    edit, it saves the old text over the new key's value.

To save a store, load it once when the app starts and write it after each change. This uses
[`AsyncStorage`][pythonnative.AsyncStorage], the key-value storage beneath `use_persisted_state`:

```python
from collections.abc import Callable
from dataclasses import asdict


async def restore() -> None:
    saved = await pn.AsyncStorage.get_json("inbox")
    if saved is not None:
        inbox.set(tuple(Message(**fields) for fields in saved))


def save() -> None:
    pn.run_async(pn.AsyncStorage.set_json("inbox", [asdict(m) for m in inbox.get()]))


@pn.component
def App() -> pn.Node:
    async def restore_then_follow() -> Callable[[], None]:
        await restore()
        return inbox.subscribe(save)

    pn.use_effect(restore_then_follow, [])
    return Inbox()
```

Passwords and tokens belong in [`SecureStore`][pythonnative.SecureStore], which uses the device's
encrypted storage. Large collections belong in a file or a SQLite database; the
[Field Notes example](../examples/fieldnotes.md) shows one.

## Test state without the screen

Reducers and store functions are ordinary Python:

```python
def test_marking_as_read() -> None:
    hello = Message(1, "Hello", read=False)
    inbox.set((hello,))
    set_read(hello, True)
    assert inbox.get()[0].read
```

A module-level store keeps its value from one test to the next, so set it at the start of each test.

## Next steps

- [Async and data](async.md): load server data without copying it into state.
- [Lifecycle](../concepts/lifecycle.md): when state is kept, and how to reset it with a key.
- [Forms](../examples/forms.md): state, validation, and focus in a complete screen.
- [Testing](testing.md): render components and press their buttons in a test.
