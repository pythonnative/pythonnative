---
search:
  boost: 1
---

# Mental model

You write functions that say what the screen should look like for the data you have.
PythonNative calls them when the data changes, works out what's different, and updates the
native views to match. This page is about that idea and the few that follow from it.

## The screen is a function of state

This lamp has one piece of state: whether it's on. The component doesn't say how to turn a dark
room into a bright one. It says what the room looks like in each case. To try an example from these
pages in your own project, paste it into `app/main.py` and rename its last component to `App`.

```python live="mental-model-lamp" height="260" alt="A dark blue room with a moon icon and a button labeled Turn on"
import pythonnative as pn


@pn.component
def Lamp() -> pn.Node:
    on, set_on = pn.use_state(False)
    ink = "#12202C" if on else "#F1F6FA"
    return pn.View(
        pn.Icon("sun" if on else "moon", size=64, color=ink),
        pn.Text(
            "Good morning" if on else "Good night",
            style=pn.style(font_size=22, bold=True, color=ink),
        ),
        pn.Button(
            "Turn off" if on else "Turn on", on_press=lambda: set_on(not on)
        ),
        style=pn.style(
            flex=1,
            gap=16,
            align_items="center",
            justify_content="center",
            background_color="#F6CE53" if on else "#17222C",
        ),
    )
```

In many toolkits you'd find the label and change its text, then find the background and change
its color, and you'd have to get that right for every path between states. Here you only change
`on`. If the screen looks wrong, there's one place to look: what the function returns for that
state.

What `Lamp` returns isn't a view. `pn.Text(...)` creates a small description, called an
**element**, and elements are cheap to make and throw away. That's why it's fine to describe the
whole screen again on every change.

## What happens when state changes

Tapping the button calls `set_on(True)`. Then:

1. **Render.** PythonNative calls `Lamp` again. `use_state` now returns `True`, and the function
   returns a new tree of elements.
2. **Commit.** PythonNative compares that tree with the last one. The icon, the text, the
   button's title, and the background are different, so it updates those and leaves everything
   else alone. A native view that stays on the screen keeps its scroll position, focus, and
   selection.
3. **Effects.** Code you registered with [`use_effect`][pythonnative.use_effect] runs after the
   screen is up to date. That's where timers, subscriptions, and requests go.

Only the component whose state changed runs again, along with the components it returns.
Several changes made in one event handler produce one render, not several.

A render can happen at any time and more than once, so a component's body should only compute
what to show. Read props and state, return elements, and leave anything that reaches outside
to event handlers and effects.

## Data goes down, events come up

A component gets its data from its parent as arguments, and it reports what happened by calling a
function its parent gave it. `Stepper` below knows nothing about bills or tips. It shows a value
and says when someone wants a different one:

```python live="mental-model-tip" height="250" alt="A tip calculator with a people counter, a tip percentage counter, and the amount each person pays"
from collections.abc import Callable

import pythonnative as pn


@pn.component
def Stepper(
    label: str, value: int, step: int, on_change: Callable[[int], None]
) -> pn.Node:
    return pn.Row(
        pn.Text(label, style=pn.style(font_size=17, flex=1)),
        pn.Button("-", on_press=lambda: on_change(max(value - step, step))),
        pn.Text(
            str(value),
            style=pn.style(font_size=17, width=32, text_align="center"),
        ),
        pn.Button("+", on_press=lambda: on_change(value + step)),
        style=pn.style(align_items="center", gap=8),
    )


@pn.component
def SplitTheBill() -> pn.Node:
    people, set_people = pn.use_state(3)
    tip, set_tip = pn.use_state(20)
    each = 84 * (1 + tip / 100) / people
    return pn.Column(
        pn.Text(f"${each:.2f} each", style=pn.style(font_size=34, bold=True)),
        pn.Text(f"$84.00 bill, {tip}% tip", style=pn.style(font_size=16)),
        Stepper("People", people, step=1, on_change=set_people),
        Stepper("Tip", tip, step=5, on_change=set_tip),
        style=pn.style(padding=24, gap=16),
    )
```

Two habits keep this simple as an app grows:

- **Give each value one owner.** `people` lives in `SplitTheBill`, because that's the lowest
  component that contains everything using it. Two copies of a value drift apart.
- **Compute what you can.** `each` isn't state. It follows from the bill, the tip, and the
  number of people, so it's worked out on every render and is never stale.

When passing a value down through many layers gets tedious, share it with a context or a store.
[Managing state](../guides/state.md) helps you choose.

## Where your code runs

Your app contains a regular CPython interpreter, and your components run in it on a thread of
their own. The views are real ones, made by Swift and Kotlin code on the platform's UI thread:
`pn.Text` is a `UILabel` on iOS and a `TextView` on Android.

Between them sits the renderer core, a C++ library that checks each change, computes the layout,
and hands the result to the UI thread. The [browser preview](../guides/browser-preview.md) runs
the same core, compiled to WebAssembly, and draws browser widgets instead of native ones. That's
why layout matches your phone there, while fonts and controls look different.

```mermaid
flowchart LR
    A["Your components<br/>(application thread)"] -->|what changed| B["Renderer core<br/>(validation and layout)"]
    B -->|view updates| C["Native views<br/>(UI thread)"]
    C -->|taps, text, scrolling| A
```

Because these are separate threads, you'll notice two things:

- **Slow Python doesn't freeze scrolling or animations, but it does delay your app's
  response.** While one event handler runs a long loop, the next tap waits. Use `await` for
  requests, and break up long computations; see
  [Async and data](../guides/async.md).
- **Something that follows a finger can't wait for Python on every frame.** Mark the handler
  with [`@pn.worklet`][pythonnative.worklet], and the core runs it on the UI thread. See
  [Worklets](../guides/worklets.md).

## It's still Python

Nothing is translated to another language. `print` shows up in your terminal, a traceback points
at your line, breakpoints work, and `import` finds the packages your app bundles. If a traceback
goes through `pythonnative`, you can open that file and read it.

## Next steps

- [Components](components.md): props, children, conditional rendering, and keys.
- [Hooks](hooks.md): state, effects, and writing hooks of your own.
- [Managing state](../guides/state.md): where a value should live once several screens need it.
- [Coming from React Native](coming-from-react-native.md): what's the same, and what isn't.
