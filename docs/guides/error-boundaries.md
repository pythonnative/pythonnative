# Handling errors

Some errors you expect: the network drops, a form is incomplete. Others are bugs. This guide shows how
to handle the first kind where it happens, keep the second kind from taking down the whole app, and
find out about both.

## Handle what you expect

If you know a call can fail, catch the error next to it and keep a message in state:

```python live="errors-expected" height="190" alt="A field containing the word three, a Reserve button, and the text How many seats?"
import pythonnative as pn


@pn.component
def Reserve() -> pn.Node:
    seats, set_seats = pn.use_state("three")
    message, set_message = pn.use_state("How many seats?")
    outline = pn.style(height=44, border_width=1, border_color="#8A9BA8", border_radius=10)

    def reserve() -> None:
        try:
            count = int(seats)
        except ValueError:
            set_message("Enter a number, such as 3.")
        else:
            set_message(f"Reserved {count} seats.")

    return pn.Column(
        pn.TextInput(value=seats, on_change=set_seats, style=outline),
        pn.Button("Reserve", on_press=reserve),
        pn.Text(message),
        style=pn.style(padding=24, gap=12),
    )
```

Catch the specific exception. A bare `except Exception` also hides the typo two lines up. For requests,
[Networking](networking.md#handle-failures) lists what can go wrong, and
[`use_query`](async.md#load-data-with-use_query) keeps the error for you.

## Contain what you don't

When a component raises while rendering, there's nothing to show in its place. An
[`ErrorBoundary`][pythonnative.ErrorBoundary] catches the error and shows a fallback there instead.
Everything outside it carries on:

```python live="errors-boundary" height="230" alt="The heading 1,200 visitors today above a yellow card that says Couldn't draw the chart, with a Try again button"
import itertools
from collections.abc import Callable

import pythonnative as pn

responses = itertools.chain([[], []], itertools.repeat([8, 13, 21]))


@pn.component
def Chart() -> pn.Node:
    points = next(responses)
    return pn.Text(f"Busiest hour: {max(points)} visitors", style=pn.style(color="#12202C"))


def failed(error: BaseException, reset: Callable[[], None]) -> pn.Element:
    return pn.Column(
        pn.Text("Couldn't draw the chart.", style=pn.style(color="#12202C")),
        pn.Button("Try again", on_press=reset, style=pn.style(color="#0B5CAD")),
        style=pn.style(gap=8),
    )


@pn.component
def Dashboard() -> pn.Node:
    card = pn.style(padding=20, border_radius=14, background_color="#F6CE53")
    return pn.Column(
        pn.Text("1,200 visitors today", style=pn.style(font_size=20, bold=True)),
        pn.View(pn.ErrorBoundary(Chart(), fallback=failed, on_error=print), style=card),
        style=pn.style(padding=24, gap=16),
    )
```

`max([])` raises, and the boundary replaces only the chart. **Try again** calls `reset`, which mounts
the children again with fresh state. Here, the data arrives on a later try.

The fallback can be an element, or a function that takes nothing, the error, or the error and `reset`.
Show people a sentence they can act on, and keep the error's own text for your reports.

Passing the boundary new children doesn't clear the error. If the content changes, such as when
someone picks another article, give the boundary a key so it starts over:
`pn.ErrorBoundary(...).with_key(article_id)`.

### Choose where boundaries go

Put one where the rest of the screen is still useful without the part inside: around a chart, a map,
an embedded feed, or each screen of a navigator. A boundary around every component is too many. The
fallback has to make sense in the space it's given, and a form with one missing field is worse than
one that says it couldn't load.

## Know where an error goes

A boundary sees the errors that happen while its children render. Code that runs at another time
reports elsewhere:

| The error is raised in | It goes to |
| --- | --- |
| A component's body, including an `async def` component | The nearest boundary |
| A [`use_resource`][pythonnative.use_resource] function | The nearest boundary, when the component reads it |
| A regular effect or layout effect | The nearest boundary |
| A `use_query` or `use_mutation` function | The `error` it returns |
| An event handler | The error handler |
| An `async def` effect, or an effect's cleanup | The error handler |
| A coroutine passed to [`pn.run_async`][pythonnative.run_async] | The future it returns |

If no boundary catches a rendering error, it goes to the error handler as well. The error handler is
the function you set in [the next section](#find-out-about-errors).

To show an event handler's or a task's error in a boundary, put it in state and raise it when the
component renders:

```python
problem, set_problem = pn.use_state(cast(Exception | None, None))
if problem is not None:
    raise problem
```

!!! warning "Errors in `pn.run_async` are easy to miss"
    Nothing reports an error in a coroutine you start this way unless you look at the future. Catch
    errors inside the coroutine, or make the handler an `async def` and await the work there.

A mutation's error is in its state *and* raised where you await it. Catch it there too, or it also
counts as an uncaught error in your handler. [Async and data](async.md#change-data-with-use_mutation) has an
example.

## Find out about errors

[`pn.set_error_handler`][pythonnative.diagnostics.set_error_handler] registers one function for every
uncaught error, in development and release builds alike. Call it at the top of `app/main.py`:

```python
import pythonnative as pn


def report(error: BaseException, phase: str) -> None:
    print(f"Uncaught during {phase}: {error!r}")


pn.set_error_handler(report)
```

`phase` says what was running, such as `"event"` or `"async effect"`. Replace `print` with a call to
your crash reporter. A reporter with a pure Python client works like any other
[package](pypi-packages.md).

An error that a boundary catches is handled, so it isn't reported here, and it isn't printed
anywhere either, even in development. Give each boundary an `on_error` so you hear about it:

```python
pn.ErrorBoundary(Chart(), fallback=failed, on_error=lambda error: report(error, "chart"))
```

## What people see when nothing catches it

**In development**, an uncaught error covers the app with an error screen: the message, the component
it came from, and the traceback. Fix the file and save to carry on.

**In a release build**, an uncaught error in a handler or task leaves the screen as it is. An uncaught
rendering error replaces the app with "Something went wrong" and a **Try again** button, which starts
the interface over on the screen where it happened.

Design that screen yourself with [`pn.set_error_fallback`][pythonnative.set_error_fallback]. It takes
the same kinds of fallback as a boundary:

```python
from collections.abc import Callable

import pythonnative as pn


def app_failed(error: BaseException, reset: Callable[[], None]) -> pn.Element:
    return pn.Column(
        pn.Text("Trailhead hit a problem", style=pn.style(font_size=22, bold=True)),
        pn.Text("Your saved hikes are safe."),
        pn.Button("Reopen", on_press=reset),
        style=pn.style(flex=1, gap=12, align_items="center", justify_content="center"),
    )


pn.set_error_fallback(app_failed)
```

If the screen fails again as soon as it reopens, people are stuck there. When your state is saved on
the device, consider a second button that clears it.

## Fix "Too many re-renders"

This error means that a component set its own state after every render, fifty times in a row. The
cause is almost always an effect that sets state and has no dependencies, or lists a value that's new
each time:

```python
def count_up() -> None:
    set_total(total + 1)


pn.use_effect(count_up)  # runs after every render, and causes the next one
```

Give the effect the dependencies it needs. If it only computes a value from other state, remove it and
compute the value [while rendering](state.md#start-in-the-component).

## Next steps

- [Debugging](debugging.md): read a traceback, set a breakpoint, and inspect the running app.
- [Async and data](async.md): tasks, cancellation, and errors in loading code.
- [Testing](testing.md): check that a screen shows the right thing when a request fails.
