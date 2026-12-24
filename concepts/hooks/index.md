# Hooks

A component is a function, and its local variables are gone when it returns. Hooks give it things
that last from one render to the next: a value it remembers, work that starts and stops with it, a
handle to a native view. They're ordinary function calls whose names start with `use_`.

## Remember a value: `use_state`

[`use_state`][pythonnative.use_state] returns the current value and a function that replaces it.
Calling that function renders the component again with the new value.

```python live="hooks-likes" height="180" alt="A post titled Sunrise over the bay, with a Like button and the text 12 likes"
import pythonnative as pn


@pn.component
def Post() -> pn.Node:
    liked, set_liked = pn.use_state(False)
    likes = 12 + liked
    return pn.Column(
        pn.Text("Sunrise over the bay", style=pn.style(font_size=20, bold=True)),
        pn.Text(f"{likes} likes", style=pn.style(font_size=16)),
        pn.Button("Unlike" if liked else "Like", on_press=lambda: set_liked(not liked)),
        style=pn.style(padding=24, gap=12, align_items="center"),
    )
```

`likes` isn't state. It's computed from `liked` on every render, so the two can't disagree. Keep the
smallest value you can in state and compute the rest.

### State is a snapshot

`liked` is an ordinary variable, and it doesn't change while a render's handlers run. The setter
changes what the *next* render sees. That matters when one update builds on another:

```python
def add_two() -> None:
    set_count(count + 1)
    set_count(count + 1)  # the same count, so this adds one in total


def add_two_properly() -> None:
    set_count(lambda current: current + 1)
    set_count(lambda current: current + 1)
```

Pass a function when the new value depends on the old one. It always receives the latest value,
including in a handler that awaited something first.

Setting a value equal to the current one does nothing. That's also why you replace a list or a
dataclass instead of changing it in place: a list you appended to is still the same list, so nothing
renders. [Managing state](../guides/state.md#update-lists-and-dataclasses) has the patterns.

If the first value is slow to compute, pass a function: `pn.use_state(load_draft)` calls it once,
on the first render.

## Connect to something outside: `use_effect`

Rendering should only describe the screen. Anything that reaches further, such as a timer, a
subscription, or a request, goes in an effect. [`use_effect`][pythonnative.use_effect] runs its
function after the screen has been updated.

```python live="hooks-timer" height="180" alt="A timer reading 0 s with a Start button"
import asyncio

import pythonnative as pn


@pn.component
def Timer() -> pn.Node:
    seconds, set_seconds = pn.use_state(0)
    running, set_running = pn.use_state(False)

    async def tick() -> None:
        while running:
            await asyncio.sleep(1)
            set_seconds(lambda current: current + 1)

    pn.use_effect(tick, [running])

    return pn.Column(
        pn.Text(f"{seconds} s", style=pn.style(font_size=44, bold=True)),
        pn.Button("Pause", on_press=lambda: set_running(False))
        if running
        else pn.Button("Start", on_press=lambda: set_running(True)),
        style=pn.style(padding=24, gap=16, align_items="center"),
    )
```

The list at the end holds the effect's dependencies. The effect runs when the component first
appears and again whenever one of them changes. Before it runs again, and when the component goes
away, the previous run is cleaned up. An `async def` effect like this one is canceled. A regular
function returns its own cleanup:

```python
def listen() -> Callable[[], None]:
    unsubscribe = pn.NetInfo.add_listener(on_change)
    return unsubscribe


pn.use_effect(listen, [])
```

List every value from the component that the effect reads. [`pn lint`](../guides/linting.md) reports
the ones you miss. [Lifecycle](lifecycle.md) covers when effects run and what each form of the list
means.

### When you don't need an effect

- **To compute something from props or state.** Compute it in the component body.
- **To respond to a tap or a text change.** Do it in the event handler, where you know what happened.
- **To load data.** [`use_query`](../guides/async.md#load-data-with-use_query) handles loading,
  errors, and cancellation.

## Hold on to something quietly: `use_ref`

[`use_ref`][pythonnative.use_ref] returns an object with one attribute, `current`, that survives
renders. Changing `current` doesn't cause one, so use a ref for something the screen doesn't show: a
running task, the previous value, the time of the last tap.

### Refs and handles

A ref can also hold a native view. Pass it as `ref=`, and `current` becomes a handle with the
view's commands:

```python live="hooks-focus" height="180" alt="An empty search field with a Clear and type again button below it"
import pythonnative as pn


@pn.component
def Search() -> pn.Node:
    field = pn.use_ref()
    query, set_query = pn.use_state("")

    def start_over() -> None:
        set_query("")
        field.current.focus()

    outline = pn.style(height=44, border_width=1, border_color="#8A9BA8", border_radius=10)
    return pn.Column(
        pn.TextInput(
            value=query,
            placeholder="Search recipes",
            on_change=set_query,
            ref=field,
            style=outline,
        ),
        pn.Button("Clear and type again", on_press=start_over),
        style=pn.style(padding=24, gap=16),
    )
```

`current` is `None` until the view exists and again after it's gone, so use it in handlers and
effects, never while rendering. Text inputs, scroll views, lists, and web views each have their own
methods, and every handle has the view's measured `frame`. [Handles](../api/handles.md) lists them.

The examples here call the handle directly, because the view is on the screen whenever its button is.
If the view can be missing, check `if field.current is not None:` first.

To give a component of your own a handle, accept a `ref` parameter and fill it in with
[`use_imperative_handle`][pythonnative.use_imperative_handle].

## Read a shared value: `use_context` and `use_store`

[`use_context`][pythonnative.use_context] reads a value that a component further up provides, and
[`use_store`][pythonnative.use_store] reads one that lives outside the component tree. Either way,
the component renders again when the value changes:

```python
user = pn.use_context(CurrentUser)
unread = pn.use_store(inbox, lambda state: state.unread)
```

[`use_theme`][pythonnative.use_theme] is the context you'll use most: it holds the app's colors,
spacing, and text styles. [Managing state](../guides/state.md) explains when to reach for a context
and when for a store.

## Skip work you've already done: `use_memo`

[`use_memo`][pythonnative.use_memo] keeps a computed value until its dependencies change:

```python
matches = pn.use_memo(lambda: search(catalog, query), [catalog, query])
```

A component also renders whenever its parent does. If that's slow, wrap the component in
[`pn.memo`][pythonnative.memo], which skips it while its props are equal to the last ones:

```python
@pn.memo
@pn.component
def Chart(points: tuple[float, ...], on_select: Callable[[int], None]) -> pn.Node: ...
```

A function defined in the parent's body is a new object on each render, so passing one to `Chart`
defeats the memo. [`use_callback`][pythonnative.use_callback] returns the same function until its
dependencies change:

```python
select = pn.use_callback(lambda index: set_selected(index), [])
```

Most components don't need any of this. Remembering has its own cost, so
[measure](../guides/dev-workflow.md#profiling) before you add it. If the slow part is a large list
that filters as someone types, [`use_deferred_value`](../guides/async.md#keep-typing-responsive) is
usually the better tool.

## Write your own hook

When two components need the same behavior, move the hook calls into a function whose name starts
with `use_`. Each component that calls it gets its own state.

```python live="hooks-custom" height="210" alt="Two settings with switches: Wi-Fi only is on and Autoplay is off"
from collections.abc import Callable

import pythonnative as pn


def use_toggle(initial: bool) -> tuple[bool, Callable[[], None], Callable[[], None]]:
    value, set_value = pn.use_state(initial)

    def toggle() -> None:
        set_value(lambda current: not current)

    return value, toggle, lambda: set_value(initial)


@pn.component
def Setting(name: str, initial: bool) -> pn.Node:
    enabled, toggle, reset = use_toggle(initial)
    theme = pn.use_theme()
    return pn.Row(
        pn.Text(name, style=pn.style(flex=1, font_size=17, color=theme.colors.text)),
        pn.Button("Reset", on_press=reset) if enabled != initial else None,
        pn.Switch(value=enabled, on_change=lambda _: toggle(), accessibility_label=name),
        style=pn.style(
            height=56,
            padding_horizontal=16,
            align_items="center",
            border_radius=12,
            background_color=theme.colors.surface,
        ),
    )


@pn.component
def Settings() -> pn.Node:
    canvas = pn.use_theme().colors.background
    return pn.Column(
        Setting("Wi-Fi only", initial=True),
        Setting("Autoplay", initial=False),
        style=pn.style(flex=1, padding=20, gap=12, background_color=canvas),
    )
```

## Rules of hooks

PythonNative matches each hook call to its stored value by position: the first `use_state` in a
component gets the first slot, the second gets the second. The rules keep those positions the same
on every render.

1. **Call hooks at the top level.** Not in an `if`, a loop, a comprehension, a `try`, or a nested
   function, and not after an early `return`.
2. **Call hooks only from components and other hooks.**

```python
# Wrong: when `user` is None, every later hook moves up one position.
if user is not None:
    name, set_name = pn.use_state(user.name)

# Right: always call the hook, and put the condition around what uses it.
name, set_name = pn.use_state(user.name if user else "")
```

Separately, a component's body has to be free of side effects. PythonNative may run it more than
once for a single update, or abandon a render partway through, so change things only in handlers and
effects.

[`pn lint`](../guides/linting.md) checks these rules in your editor and in CI. In development, a
hook that moves raises [`HookOrderError`][pythonnative.HookOrderError] with the component's name and
the position. Release builds skip that check, and the component reads the wrong state instead.

## Find a hook

| To do this | Use |
| --- | --- |
| Remember a value, or several that change together | [`use_state`][pythonnative.use_state], [`use_reducer`][pythonnative.use_reducer] |
| Keep a value after the app restarts | [`use_persisted_state`][pythonnative.use_persisted_state] |
| Run code after an update | [`use_effect`][pythonnative.use_effect], [`use_layout_effect`][pythonnative.use_layout_effect] |
| Run code while a screen is visible | [`use_focus_effect`][pythonnative.use_focus_effect], [`use_is_focused`][pythonnative.use_is_focused] |
| Load or change data on a server | [`use_query`][pythonnative.use_query], [`use_mutation`][pythonnative.use_mutation], [`use_resource`][pythonnative.use_resource] |
| Keep the app responsive during slow updates | [`use_deferred_value`][pythonnative.use_deferred_value], [`use_transition`][pythonnative.use_transition] |
| Read shared values | [`use_context`][pythonnative.use_context], [`use_store`][pythonnative.use_store], [`use_subscription`][pythonnative.use_subscription] |
| Style from the theme | [`use_theme`][pythonnative.use_theme], [`use_styles`][pythonnative.use_styles], [`use_color_scheme`][pythonnative.use_color_scheme] |
| Move between screens | [`use_navigation`][pythonnative.use_navigation], [`use_route`][pythonnative.use_route], [`use_screen_options`][pythonnative.use_screen_options] |
| Handle Android's back button | [`use_back_handler`][pythonnative.use_back_handler] |
| Animate | [`use_shared_value`][pythonnative.use_shared_value], [`use_animated_style`][pythonnative.use_animated_style], [`use_derived_value`][pythonnative.use_derived_value] |
| Lay out for the device | [`use_window_dimensions`][pythonnative.use_window_dimensions], [`use_safe_area_insets`][pythonnative.use_safe_area_insets], [`use_keyboard_height`][pythonnative.use_keyboard_height] |
| React to the device | [`use_app_state`][pythonnative.use_app_state], [`use_net_info`][pythonnative.use_net_info], [`use_reduce_motion`][pythonnative.use_reduce_motion], [`use_locales`][pythonnative.use_locales] |

## Next steps

- [Managing state](../guides/state.md): decide where each piece of state belongs.
- [Lifecycle](lifecycle.md): see when effects run, and what happens when a screen is covered.
- [Async and data](../guides/async.md): load data without writing the effect yourself.
- [Hooks API](../api/hooks.md): every hook's parameters and return value.
