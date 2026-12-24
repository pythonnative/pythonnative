# Worklets

A worklet is a Python function that the renderer core compiles and runs on the
UI thread, the thread that draws. Use worklets to react to a finger, a scroll,
or a frame without waiting for the rest of your Python code.

[Motion](motion.md) covers the hooks and animations that call them. This page
covers what you can write inside one, how to get back to Python, and what
happens when a worklet fails.

## Write a worklet

Decorate a function with [`@pn.worklet`][pythonnative.worklet], in a component
or at module level:

```python
@pn.worklet
def track(event: pn.ScrollEvent) -> None:
    offset.value = event.y


pn.ScrollView(rows, on_scroll=track)
```

The decorator matters most on event props and gesture callbacks, which also
accept ordinary Python functions. An unmarked function, including a lambda, runs
in Python there.

Everywhere else, a lambda is enough. The motion hooks, `on_finish=`, and custom
layout animations only accept worklets, so they treat a lambda as one. Pass them
a named function and it needs the decorator.

A worklet is still a Python function, so you can call it from Python and test it
like any other:

```python
import pythonnative as pn


@pn.worklet
def rubber_band(offset: float, limit: float) -> float:
    if offset <= limit:
        return offset
    return limit + (offset - limit) * 0.35


assert rubber_band(150, 100) == 117.5
```

## Use values from the component

A worklet can read names from around it, the way any nested function can. What
it gets depends on what the name holds:

- **Shared values** are live. Reading and writing `.value` uses the current
  value on the UI thread.
- **Numbers, strings, booleans, and tuples, lists, and dicts of them** are
  copied in. The copy is refreshed each time the component renders, so props and
  state are always the latest render's.
- **An attribute or index of any other object**, such as `theme.colors.primary`,
  is read at each render and copied in the same way.
- **Other worklets** can be called.

An ordinary Python function can't be called directly. Pass it to
`run_on_python` instead.

## Call Python from a worklet

[`run_on_python`][pythonnative.run_on_python] queues a call to any function your
worklet can name, and carries on without waiting for it. Use it to set state,
save, or navigate:

```python
@pn.worklet
def release(event: gestures.GestureEvent) -> None:
    if event.translation_x > 120:
        pn.run_on_python(archive, message_id)
    x.value = pn.with_spring(0)
```

Arguments can be numbers, strings, booleans, `None`, and lists, tuples, and
dicts of them. The function's return value is dropped. Call it when something
crosses a line, not on every frame. Each call is work for the application thread, and
a stream of them can put it behind the finger.

## What you can write

| Kind | Supported |
| --- | --- |
| Statements | Assignment, `+=` and friends, tuple unpacking, `if`, `for`, `break`, `continue`, `return`, `pass` |
| Loops | `for` over `range(...)` or a sequence |
| Values | Numbers, strings, booleans, `None`, tuples, lists, and dicts with string keys |
| Operators | `+ - * / // % **`, comparisons, `in`, `is`, `and`, `or`, `not`, and `a if test else b` |
| Comprehensions | List comprehensions and generator expressions with one `for` |
| Built-ins | `abs`, `min`, `max`, `round`, `int`, `float`, `bool`, `len` |
| `math` | Constants, and most functions that take and return numbers, such as `sin`, `sqrt`, `hypot`, and `floor` |
| Animations | Every `with_*` function, `interpolate`, `interpolate_color`, `clamp`, and `snap_point` |

What's supported behaves as it does in Python: `//` rounds down, `round` rounds
halves to even, and dividing by zero is an error.

What isn't supported, and what to write instead:

| Instead of | Write |
| --- | --- |
| `while` | `for i in range(limit)` with a `break` |
| f-strings and `str()` | String concatenation, or format the text in Python |
| `sum`, `sorted`, and other built-ins | A loop, or compute it during render and use the result |
| Methods such as `items.append(x)` | A comprehension, or `items + [x]` |
| `items[0] = x` | A new list |
| Default parameters | Pass every argument |
| `try` | Check the value first with `if` |
| Nested functions and lambdas | A separate `@pn.worklet` |

Imports, classes, `match`, sets, slices, and `:=` aren't supported either, and a
worklet can't call itself.

## Run code on every frame

[`use_frame_callback`][pythonnative.use_frame_callback] runs a worklet on each
frame, for motion that has no end point. Press Play to start the planets:

```python live="worklets-orbit" height="330" alt="Three planets on circular orbits around a yellow sun, with a Play button below"
import math

import pythonnative as pn

PLANETS = [(52, 14, "#F472B6"), (86, 20, "#60A5FA"), (124, 16, "#34D399")]


@pn.component
def Planet(orbit: int, size: int, color: str, time: pn.SharedValue[float]) -> pn.Node:
    angle = pn.use_derived_value(lambda: orbit + time.value * 200 / orbit)
    moved = pn.use_animated_style(
        lambda: {
            "transform": [
                {"translate_x": math.cos(angle.value) * orbit},
                {"translate_y": math.sin(angle.value) * orbit},
            ]
        }
    )
    ring = pn.style(width=orbit * 2, height=orbit * 2, border_radius=orbit)
    line = pn.style(position="absolute", border_width=1, border_color="#407C8C99")
    dot = pn.style(width=size, height=size, border_radius=size / 2)
    paint = pn.style(position="absolute", background_color=color)
    return pn.Fragment(pn.View(style=[ring, line]), pn.View(style=[dot, paint, moved]))


@pn.component
def Orbits() -> pn.Node:
    playing, set_playing = pn.use_state(False)
    time = pn.use_shared_value(0.0)

    @pn.worklet
    def tick(frame: pn.FrameInfo) -> None:
        time.value += frame.delta_ms / 1000

    pn.use_frame_callback(tick, active=playing)
    sun = pn.style(width=48, height=48, border_radius=24, background_color="#F6CE53")
    return pn.Column(
        pn.View(
            pn.View(style=sun),
            *[Planet(*planet, time=time) for planet in PLANETS],
            style=pn.style(height=260, align_items="center", justify_content="center"),
        ),
        pn.Button(
            "Pause" if playing else "Play", on_press=lambda: set_playing(not playing)
        ),
        style=pn.style(padding_top=12),
    )
```

Multiply by `frame.delta_ms` rather than adding a fixed step, so the speed is
the same on 60 Hz and 120 Hz displays. After a stall, `delta_ms` is at most 64,
so nothing jumps.

An active frame callback runs on every frame and uses battery even when nothing
moves, so pass `active=False` when there's nothing to do. If the motion does have an end
point, [`with_timing`][pythonnative.with_timing] or
[`with_repeat`][pythonnative.with_repeat] does the same job with less code.

## Write a layout animation

The `entering`, `exiting`, and `layout` props take a worklet when the
[presets](motion.md#animate-layout-changes) don't fit. Drop a few marbles:

```python live="worklets-marbles" height="280" alt="Three colored marbles resting in a row at the bottom, under Drop and Clear buttons"
from typing import Any

import pythonnative as pn
from pythonnative.motion import LayoutValues

COLORS = ["#F472B6", "#F6CE53", "#34D399", "#60A5FA", "#A78BFA", "#FB923C"]


@pn.worklet
def drop(values: LayoutValues) -> dict[str, Any]:
    fall = pn.with_timing(0, duration=700, easing="bounce")
    return {
        "initial": {"translate_y": -values.target_y - values.target_height},
        "animate": {"translate_y": fall},
    }


@pn.worklet
def pop(values: LayoutValues) -> dict[str, Any]:
    shrink = pn.with_timing(0, duration=60 + 2 * values.current_x)
    return {"initial": {"scale": 1}, "animate": {"scale": shrink}}


@pn.component
def Marbles() -> pn.Node:
    count, set_count = pn.use_state(3)
    marble = pn.style(width=40, height=40, border_radius=20)
    return pn.Column(
        pn.Row(
            pn.Button("Drop", on_press=lambda: set_count(count + 1), disabled=count == 6),
            pn.Button("Clear", on_press=lambda: set_count(0)),
            style=pn.style(gap=12, padding=12),
        ),
        pn.Row(
            [
                pn.View(
                    key=str(index),
                    entering=drop,
                    exiting=pop,
                    style=[marble, pn.style(background_color=COLORS[index])],
                )
                for index in range(count)
            ],
            style=pn.style(flex=1, align_items="flex_end", gap=9, padding=16),
        ),
        style=pn.style(flex=1),
    )
```

The worklet receives a [`LayoutValues`][pythonnative.motion.LayoutValues] with
where the view is, where it's going, and the size of the window. It returns two
dicts: `initial` holds the starting values, and `animate` holds an animation or
a final value for each key.

Alongside style keys, you can use `x`, `y`, `width`, and `height` for the frame,
and transform names such as `translate_y`, `scale`, and `rotate` directly.

## When a worklet fails

### Before it runs

Code outside the supported subset raises a
[`WorkletError`][pythonnative.motion.WorkletError] in the render that uses the
worklet, with the file, line, and column:

```text
WorkletError: app/screen.py:9:5: `while` loops can't run on the UI thread; use `for i in range(n)`
```

So does calling an ordinary function:

```text
WorkletError: worklet track can't call log on the UI thread; mark it @pn.worklet, or call it with run_on_python()
```

It's a render error like any other, so an [error boundary](error-boundaries.md)
catches it. [`pn lint`](linting.md) finds most of these without running the app.
`PN201` reports syntax a worklet can't use, `PN202` reports a function that needs
the decorator, and `PN203` reports a shared value read during render.

### While it runs

A worklet that divides by zero, returns a style key that can't be animated, or
runs past its limit of 50,000 instructions stops. That one worklet stays off,
and the rest of the app keeps going.

The error is logged once. To send it to your crash reporter, handle the
`"worklet"` phase in [`set_error_handler`][pythonnative.set_error_handler]:

```python
def report(error: BaseException, phase: str) -> None:
    crash_reporter.capture(error, tags={"phase": phase})


pn.set_error_handler(report)
```

## Release builds

A release app doesn't contain your source code, so the core can't compile a
worklet there. `pn build` compiles every worklet it finds and ships the
result. If one can't be compiled, the build fails with the same error you'd see
in development.

The build finds functions decorated with `@pn.worklet` and lambdas written
directly in a call. A lambda kept in a variable first isn't found, so decorate a
named function instead.

## Under the hood

Worklets don't run in CPython. The core has a small interpreter of its own,
written in C++, that never touches Python's objects or its global lock. That's
why a worklet keeps running while Python is in the middle of something slow, and
why only a subset of the language is available.

On each frame, the core does these steps in order:

1. Advances the running animations.
2. Runs frame callbacks.
3. Recomputes the derived values, reactions, and animated styles whose shared
   values changed.
4. Advances layout animations, and sends every changed style to the platform at
   once.

Shared values live in the core. Python reads the most recent value the core has
published, which can be a frame old, and a write from Python is applied before
the next frame.

## Next steps

- [Gestures](gestures.md): use worklets to drag, throw, and snap.
- [Motion API](../api/motion.md): look up the helpers and animations a worklet
  can call.
- [Linting](linting.md#pn201-worklets-must-compile): check worklets in your
  editor and in CI.
