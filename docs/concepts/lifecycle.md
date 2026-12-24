# Lifecycle

A component appears, updates any number of times, and goes away. This page shows how to run code at
each point, what happens to state along the way, and what changes when a screen is covered or the
app goes to the background.

## Mount, update, unmount

- **Mount.** The component is on the screen for the first time. Its state starts from the initial
  values, and all its effects run.
- **Update.** Its state changed, its parent rendered it again, or a context or store it reads
  changed. The body runs again, and so do the effects whose dependencies changed.
- **Unmount.** Its parent stopped rendering it. Its effects are cleaned up, its running tasks are
  canceled, and its state is gone.

Press the buttons to see one component go through all three:

```python live="lifecycle-log" height="280" alt="A Remove button, a Brighter than 1 button, and a log that reads effect: level 1"
from collections.abc import Callable

import pythonnative as pn


@pn.component
def Lamp(log: Callable[[str], None]) -> pn.Node:
    level, set_level = pn.use_state(1)

    def follow() -> Callable[[], None]:
        log(f"effect: level {level}")
        return lambda: log(f"cleanup: level {level}")

    pn.use_effect(follow, [level, log])
    return pn.Button(f"Brighter than {level}", on_press=lambda: set_level(level + 1))


@pn.component
def App() -> pn.Node:
    shown, set_shown = pn.use_state(True)
    lines, set_lines = pn.use_state(tuple[str, ...]())
    log = pn.use_callback(lambda line: set_lines(lambda old: (*old, line)[-6:]), [])
    return pn.Column(
        pn.Button("Remove" if shown else "Add", on_press=lambda: set_shown(not shown)),
        Lamp(log) if shown else None,
        [pn.Text(line, key=str(index)) for index, line in enumerate(lines)],
        style=pn.style(padding=24, gap=10),
    )
```

Pressing **Brighter** logs `cleanup: level 1`, then `effect: level 2`. Removing the lamp logs one
last cleanup, and adding it again starts from level 1.

## Choose when an effect runs

[`use_effect`][pythonnative.use_effect] takes a function and a list of dependencies:

| Dependencies | The effect runs |
| --- | --- |
| `[]` | Once, when the component mounts |
| `[user_id, sort]` | On mount, and whenever `user_id` or `sort` changes |
| Left out | After every render of this component |

If the function returns another function, that's its cleanup. It runs before the effect's next run
and on unmount. The cleanup closes over the same values as the run it belongs to, so
`cleanup: level 1` above still refers to the first level.

```python
def join() -> Callable[[], None]:
    connection = chat.connect(room_id)
    return connection.close


pn.use_effect(join, [room_id])
```

When `room_id` changes, this closes the old connection and opens the new one. You don't write that
case separately.

### Async effects

The function can be an `async def`. It runs as a task, and cleaning it up cancels the task at
whatever `await` it has reached. Use `try` and `finally`, or a context manager, for anything it has
to release:

```python
async def follow_prices() -> None:
    async with pn.WebSocket(f"wss://example.com/prices/{symbol}") as socket:
        async for message in socket:
            set_price(str(message))


pn.use_effect(follow_prices, [symbol])
```

An async effect can also finish and return a cleanup function, for something that should stay open
after the coroutine is done.

## Keep state, or start over

State belongs to a component's place in the tree. As long as the same component is rendered in the
same position, it keeps its state, whatever props it gets. When you want a fresh start instead, give
it a key. A new key means a new component.

```python live="lifecycle-key" height="210" alt="Two tabs, Ada and Grace, above a text field with the placeholder Note to Ada"
import pythonnative as pn

PEOPLE = ["Ada", "Grace"]


@pn.component
def Note(person: str) -> pn.Node:
    text, set_text = pn.use_state("")
    outline = pn.style(height=44, border_width=1, border_color="#8A9BA8", border_radius=10)
    return pn.Column(
        pn.TextInput(
            value=text, placeholder=f"Note to {person}", on_change=set_text, style=outline
        ),
        pn.Text(f"{len(text)} characters", style=pn.style(font_size=14)),
        style=pn.style(gap=8),
    )


@pn.component
def App() -> pn.Node:
    index, set_index = pn.use_state(0)
    person = PEOPLE[index]
    return pn.Column(
        pn.SegmentedControl(segments=PEOPLE, selected_index=index, on_change=set_index),
        Note(person).with_key(person),
        style=pn.style(padding=24, gap=20),
    )
```

Type a note and switch: the field is empty for the other person. Remove `.with_key(person)`, and the
text you typed for Ada follows you to Grace. Rows in a list need keys for the same reason; see
[Components](components.md).

## What happens in an update

1. **Render.** The component's body runs and returns elements. Nothing on the screen has changed
   yet. Children render after their parent.
2. **Commit.** PythonNative works out what's different and sends those changes to the native views
   in one batch, laid out and ready.
3. **Layout effects.** [`use_layout_effect`][pythonnative.use_layout_effect] functions run, children
   before parents.
4. **Effects.** [`use_effect`][pythonnative.use_effect] functions run, also children before parents.

Setting state never renders on the spot. All the setters called in one event handler, one effect, or
one stretch of a coroutine between two `await`s are collected into a single update that starts when
that code is done. So a handler can set three values and the screen changes once.

If an effect sets state, another update follows. A component that does so on every render would never
stop, so after fifty rounds PythonNative raises "Too many re-renders" and names the component.

### Measure a view after layout

Use [`use_layout_effect`][pythonnative.use_layout_effect] when you need a view's size or want to
scroll it before other effects run:

```python live="lifecycle-measure" height="170" alt="A yellow card with a line of text, and below it the card's measured width and height"
import pythonnative as pn


@pn.component
def Measured() -> pn.Node:
    card = pn.use_ref()
    size, set_size = pn.use_state("")

    def measure() -> None:
        frame = card.current.frame
        if frame is not None:
            set_size(f"{frame.width:.0f} by {frame.height:.0f} points")

    pn.use_layout_effect(measure, [])
    return pn.Column(
        pn.View(
            pn.Text("How big is this card?", style=pn.style(font_size=18, color="#12202C")),
            ref=card,
            style=pn.style(padding=20, border_radius=14, background_color="#F6CE53"),
        ),
        pn.Text(size),
        style=pn.style(padding=24, gap=12),
    )
```

The native side draws on its own thread, so the first frame can be visible before the effect's change
arrives. If you only want to know when a view's size changes, pass `on_layout` instead.

## When a screen is covered

Pushing a screen doesn't unmount the one beneath it, and neither does switching tabs. Both keep their
state, so going back shows the screen as you left it. Their effects keep running too: a timer on a
covered screen still ticks.

For work that should stop when the screen isn't visible, use
[`use_focus_effect`][pythonnative.use_focus_effect]. It takes the same arguments as `use_effect`, runs
when the screen gains focus, and cleans up when it loses it:

```python
async def refresh_forever() -> None:
    while True:
        set_departures(await load_departures(stop_id))
        await asyncio.sleep(30)


pn.use_focus_effect(refresh_forever, [stop_id])
```

It's also how you reload something each time someone comes back to a screen. The order of one screen's
cleanup and the next screen's effect isn't fixed, so don't have the two share a resource that only one
can hold.

To change what's rendered, [`use_is_focused`][pythonnative.use_is_focused] returns the same fact as a
value.

## When the app goes to the background

[`use_app_state`][pythonnative.use_app_state] returns `"active"`, `"inactive"` (briefly, while the
system switches apps or shows something over yours), or `"background"`:

```python
state = pn.use_app_state()


def save_when_leaving() -> None:
    if state == "background":
        pn.run_async(save_draft(text))


pn.use_effect(save_when_leaving, [state])
```

!!! note "Focus effects and the background"
    On Android, sending the app to the background also takes focus from the current screen, so its
    focus effects are cleaned up. On iOS they aren't. If something has to stop in the background on
    both platforms, check `use_app_state` as well.

The system can end an app in the background without running any more of its code, so don't count on
unmount cleanups to save anything. For work that has to happen while the app isn't open, see
[Background tasks](../guides/capabilities/background.md).

## Find lifecycle bugs early

[`pn.StrictMode`][pythonnative.StrictMode] makes hidden problems visible while you develop. Beneath
it, each component's body runs twice per render, and each effect runs, cleans up, and runs again on
mount. Code that's correct doesn't notice. An effect that forgets to unsubscribe shows up as a double
subscription, and a body that changes something outside itself does it twice.

```python
@pn.component
def App() -> pn.Node:
    return pn.StrictMode(pn.NavigationContainer(Root))
```

New projects start with it. In a release build it does nothing.

## Next steps

- [Hooks](hooks.md): the hooks these examples use, and the rules for calling them.
- [Async and data fetching](../guides/async.md): which tasks are canceled when, and how to outlive a
  component on purpose.
- [Navigation](../guides/navigation.md): how screens are pushed, covered, and removed.
- [Reconciliation](reconciliation.md): how PythonNative decides that two elements are the same
  component.
