# Async and data fetching

PythonNative runs your app on a standard `asyncio` event loop, so you can `await` anywhere: in an
event handler, in an effect, or in a component itself. Work that a component starts is canceled when
the component goes away.

## Await in an event handler

Make the handler an `async def`. While it waits, the app keeps responding:

```python live="async-handler" height="170" alt="A Send button above the text Not sent yet"
import asyncio

import pythonnative as pn


@pn.component
def Feedback() -> pn.Node:
    status, set_status = pn.use_state("Not sent yet")

    async def send() -> None:
        set_status("Sending...")
        await asyncio.sleep(1)  # stands in for a request
        set_status("Sent. Thanks!")

    return pn.Column(
        pn.Button("Send", on_press=send, disabled=status == "Sending..."),
        pn.Text(status, style=pn.style(font_size=17)),
        style=pn.style(padding=24, gap=16, align_items="center"),
    )
```

System dialogs are awaitable as well, which keeps a decision and its result together:

```python
async def delete() -> None:
    if await pn.Alert.confirm("Delete this note?", confirm_label="Delete"):
        await remove_note(note_id)
        nav.go_back()
```

A handler sees the state from the render it was created in, even after an `await`. To build on the
latest value, pass the setter a function: `set_count(lambda current: current + 1)`.

## Load data with `use_query`

[`use_query`][pythonnative.use_query] runs an async function when the component appears and gives you
its result, whether it's loading, and what went wrong:

```python live="async-query" height="270" alt="A forecast for Lisbon with the temperature for three days and a Refresh button"
import asyncio
import itertools

import pythonnative as pn

degrees = itertools.cycle([18, 21, 19, 23, 20])


async def load_forecast(city: str) -> list[str]:
    await asyncio.sleep(1)  # stands in for a request
    return [f"{day}: {next(degrees)} degrees" for day in ("Mon", "Tue", "Wed")]


@pn.component
def Forecast(city: str) -> pn.Node:
    forecast = pn.use_query(lambda: load_forecast(city), [city])

    if forecast.error is not None:
        return pn.Button("Couldn't load. Try again", on_press=forecast.refetch)
    if forecast.data is None:
        return pn.ActivityIndicator()
    return pn.Column(
        *[pn.Text(line, style=pn.style(font_size=17)) for line in forecast.data],
        pn.Button("Refresh", on_press=forecast.refetch, disabled=forecast.loading),
        style=pn.style(gap=10),
    )


@pn.component
def App() -> pn.Node:
    return pn.Column(
        pn.Text("Lisbon", style=pn.style(font_size=28, bold=True)),
        Forecast("Lisbon"),
        style=pn.style(padding=24, gap=16),
    )
```

The list holds the function's inputs. When `city` changes, the query cancels what it was doing,
`data` goes back to `None`, and the new city loads. `refetch` is different: it keeps the old data on
the screen while it loads, and keeps it if the request fails. That's why the example checks `data`
rather than `loading` to decide on the spinner.

### Share a result between components

By default, a query belongs to the component that calls it. Give it a `key`, and every component
that uses the same key shares one request and one result:

```python
profile = pn.use_query(lambda: api.load_profile(user_id), key=("profile", user_id))
```

Put every input in the key. A shared result stays fresh for 30 seconds: a component that appears
within that time gets it at once, without a request. After you change the data on the server,
mark the key as out of date, and the components that show it load it again:

```python
from pythonnative.query import default_client


async def rename(name: str) -> None:
    await api.rename_profile(user_id, name)
    default_client().invalidate(("profile", user_id))
```

## Change data with `use_mutation`

[`use_mutation`][pythonnative.use_mutation] tracks an action that someone starts, such as saving a
form. It returns the action's state and a function that runs it:

```python live="async-mutation" height="190" alt="A name field containing Ada, a Save button, and the text Not saved yet"
import asyncio

import pythonnative as pn


async def save_name(name: str) -> str:
    await asyncio.sleep(1)  # stands in for a request
    if not name.strip():
        raise ValueError("Enter a name first.")
    return f"Saved as {name}"


@pn.component
def NameForm() -> pn.Node:
    name, set_name = pn.use_state("Ada")
    saving, save = pn.use_mutation(save_name)
    result = str(saving.error or saving.data or "Not saved yet")
    outline = pn.style(height=44, border_width=1, border_color="#8A9BA8", border_radius=10)

    async def submit() -> None:
        try:
            await save(name)
        except ValueError:
            pass  # shown below, from saving.error

    return pn.Column(
        pn.TextInput(value=name, on_change=set_name, placeholder="Name", style=outline),
        pn.Button("Save", on_press=submit, disabled=saving.loading),
        pn.Text("Saving..." if saving.loading else result),
        style=pn.style(padding=24, gap=12),
    )
```

`await save(name)` returns the result or raises the error, so the handler can act on either. Catch
the errors you expect there. One that leaves the handler counts as uncaught, even though it's also
in `saving.error`.

## Await inside a component

A component can itself be an `async def`. It awaits what it needs and then returns its content. A
[`Suspense`][pythonnative.Suspense] around it shows a fallback in the meantime:

```python live="async-suspense" height="160" alt="A book title, The Left Hand of Darkness, and its author"
import asyncio

import pythonnative as pn


async def load_book(id: int) -> dict[str, str]:
    await asyncio.sleep(1)  # stands in for a request
    return {"title": "The Left Hand of Darkness", "author": "Ursula K. Le Guin"}


@pn.component
async def Book(id: int) -> pn.Node:
    book = await pn.use_resource(lambda: load_book(id), [id])
    return pn.Column(
        pn.Text(book["title"], style=pn.style(font_size=20, bold=True)),
        pn.Text(book["author"]),
        style=pn.style(gap=6),
    )


@pn.component
def App() -> pn.Node:
    return pn.View(
        pn.Suspense(Book(7), fallback=pn.ActivityIndicator()),
        style=pn.style(padding=24),
    )
```

`Book` has no loading flag and no empty case. The loading state belongs to whoever places it, and one
`Suspense` can cover several components. An error raised while loading goes to the nearest
[`ErrorBoundary`](error-boundaries.md).

[`use_resource`][pythonnative.use_resource] starts the request and keeps its result until the listed
inputs change. Without it, the component would send the request again every time it renders. In a
regular component, call `.read()` on what it returns instead of awaiting it.

What people see when something loads again:

- **The component's own state changed an input.** The old content stays until the new content is
  ready.
- **Its parent passed a new input.** The fallback shows again, and the content comes back when it's
  ready. State in the hidden content is kept.
- **It has a new key.** The fallback shows, and the component starts over.

### Load things side by side

Two components inside one `Suspense` load one after the other, because the second isn't rendered
until the first is ready. Give each its own `Suspense`, or start both requests in one component
before waiting for either:

```python
@pn.component
async def Dashboard(user_id: int) -> pn.Node:
    profile = pn.use_resource(lambda: api.load_profile(user_id), [user_id])
    orders = pn.use_resource(lambda: api.load_orders(user_id), [user_id])
    return Summary(profile=await profile, orders=await orders)
```

### Query or Suspense?

They do the same job. `use_query` suits a component that keeps showing data while it refreshes, or
data that several components share. `Suspense` suits a screen that has nothing to show until its data
arrives, and lets one loading state cover several parts.

## Know what gets canceled

| You started it with | It's canceled when |
| --- | --- |
| An `async def` effect | Its dependencies change, or the component unmounts |
| `use_query`, `use_resource` | Its inputs change, or the last component using it unmounts |
| An `async def` handler, `use_mutation`, or [`pn.run_async`][pythonnative.run_async] | The component unmounts |
| [`run_application_task`][pythonnative.runtime.run_application_task] | You cancel it |

Cancellation is `asyncio`'s own: `CancelledError` is raised at the `await` the task has reached, and
`finally` blocks run.

Notice the third row. If someone presses **Save** and leaves the screen, the save is canceled along
with it. For work that should finish regardless, start it as an application task:

```python
from pythonnative.runtime import run_application_task


def save_and_close() -> None:
    run_application_task(upload(draft))
    nav.go_back()
```

This keeps running while the app is open. To finish an upload after someone leaves the app, see
[Background tasks](capabilities/background.md).

### Set a time limit, or run things together

These come from the standard library:

```python
async with asyncio.timeout(5):
    position = await find_position()

async with asyncio.TaskGroup() as group:
    weather = group.create_task(load_weather(position))
    trains = group.create_task(load_trains(position))
```

A search field that waits for a pause in typing is an effect with a sleep. Each keystroke changes
`query`, which cancels the previous run before its request goes out:

```python
async def search() -> None:
    await asyncio.sleep(0.3)
    set_results(await api.search(query))


pn.use_effect(search, [query])
```

## Keep slow code off the event loop

Your components, handlers, and coroutines share one thread. Scrolling, native animations, and
worklets run elsewhere and stay smooth, but while your code is busy, presses wait and nothing you
render appears. Functions that block, such as `time.sleep`, `requests.get`, or a large file read,
go to a worker thread:

```python
async def open_report() -> None:
    text = await asyncio.to_thread(path.read_text)
    set_report(text)
```

State setters are safe to call from any thread, so a library with its own threads can call one
directly.

A thread doesn't make heavy computation in Python free, because threads take turns running Python
code. If that's the slow part, do it in smaller steps with `await asyncio.sleep(0)` between them, or
use a library that computes in native code.

## Keep typing responsive

When each keystroke renders something large, let the large part fall behind.
[`use_deferred_value`][pythonnative.use_deferred_value] returns a copy of a value that catches up
when there's time:

```python live="async-deferred" height="320" alt="A search field above a list of matching four-digit numbers"
import pythonnative as pn


@pn.memo
@pn.component
def Matches(query: str) -> pn.Node:
    found = [str(number) for number in range(1000, 10000) if query in str(number)]
    return pn.Column(
        pn.Text(f"{len(found)} matches", style=pn.style(font_size=18, bold=True)),
        *[pn.Text(number) for number in found[:200]],
        style=pn.style(gap=6),
    )


@pn.component
def Search() -> pn.Node:
    query, set_query = pn.use_state("27")
    shown = pn.use_deferred_value(query)
    outline = pn.style(height=44, border_width=1, border_color="#8A9BA8", border_radius=10)
    return pn.Column(
        pn.TextInput(value=query, on_change=set_query, placeholder="Digits", style=outline),
        pn.ScrollView(Matches(shown), style=pn.style(flex=1)),
        style=pn.style(flex=1, padding=24, gap=16),
    )
```

The field updates at once. `Matches` follows in a separate render, and if another key is pressed
before it's done, PythonNative drops that render and starts over with the newer text.
[`pn.memo`][pythonnative.memo] is what lets the first, quick render skip `Matches`.

When you'd rather mark the update than the value, [`use_transition`][pythonnative.use_transition]
does the same for state changes, and tells you while one is pending:

```python
is_pending, start_transition = pn.use_transition()


def choose(tab: str) -> None:
    start_transition(lambda: set_tab(tab))
```

Neither makes the slow part faster. For long lists, start with a [`FlatList`](lists.md), which
renders only what's near the screen.

## Load code when it's needed

[`pn.lazy`][pythonnative.lazy] postpones importing a component until it first renders, for one that
brings a large package with it:

```python
def load_chart() -> Callable[..., pn.Element]:
    from app.chart import Chart

    return Chart


LazyChart = pn.lazy(load_chart)
```

The import still runs on the event loop, so this moves the cost out of startup rather than removing
it.

## Test async code { #testing-async-code }

[`render`][pythonnative.testing.render] waits for quick work to finish. With
[`fake_clock`][pythonnative.testing.fake_clock], you decide when time passes, so a test of a
one-second delay doesn't take a second:

```python
from pythonnative.testing import fake_clock, render


def test_feedback_is_sent() -> None:
    with fake_clock() as clock:
        result = render(Feedback())
        result.press(result.get_by_text("Send"))
        assert result.get_by_text("Sending...")

        clock.advance(1)
        result.settle()
        assert result.get_by_text("Sent. Thanks!")
```

[Testing](testing.md) covers the rest of the toolkit.

## Next steps

- [Networking](networking.md): make the requests these examples pretend to make.
- [Handling errors](error-boundaries.md): where an error in a task, a query, or a component ends up.
- [Managing state](state.md): what to do with data once it's yours to edit.
- [Runtime API](../api/runtime.md): the event loop, task scopes, and calls from other threads.
