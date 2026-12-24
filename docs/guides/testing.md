# Testing

Render your components in ordinary `pytest` tests, press what a user would press, and check what's
on the screen. The tests run on your computer in milliseconds, with the same hooks, navigation,
layout, and motion code as a device.

```python
import pythonnative as pn
from pythonnative.testing import render


@pn.component
def Counter() -> pn.Node:
    count, set_count = pn.use_state(0)
    return pn.Column(
        pn.Text(f"Tapped {count} times"),
        pn.Button("Tap me", on_press=lambda: set_count(count + 1)),
    )


def test_tapping_counts_up() -> None:
    screen = render(Counter())
    screen.press(screen.get_by_text("Tap me"))
    assert screen.get_by_text("Tapped 1 times")
```

A project from `pn init` has a test like this in `tests/`. Install `pytest` and run it:

```bash
pip install pytest
pytest
```

PythonNative includes a `pytest` plugin that turns on development checks and clears pending tasks,
cached queries, and events between tests, so you don't need a `conftest.py`. Your own stores,
`AsyncStorage`, and registered fakes keep their values, so reset those in a fixture.

## Find what's on the screen

[`render`][pythonnative.testing.render] returns a
[`RenderResult`][pythonnative.testing.RenderResult]. Look things up the way a user would, by text or
by what a screen reader announces:

```python
import pythonnative as pn
from pythonnative.testing import render


@pn.component
def SignIn() -> pn.Node:
    return pn.Column(
        pn.Text("Welcome back", accessibility_role="header"),
        pn.TextInput(placeholder="Email"),
        pn.Button("Sign in", disabled=True),
    )


def test_sign_in_starts_disabled() -> None:
    screen = render(SignIn())
    assert screen.get_by_role("header", name="Welcome back")
    assert screen.get_by_placeholder_text("Email")
    assert screen.get_by_role("button", name="Sign in").disabled
```

| Look up by | Matches |
| --- | --- |
| `text` | The text of a `Text`, or the title of a `Button` |
| `role` | The accessibility role, such as `"button"`, `"textbox"`, `"switch"`, or `"image"`; `name=` narrows it to one label |
| `label` | An `accessibility_label` |
| `placeholder_text` | A text field's placeholder |
| `display_value` | A text field's current value |
| `test_id` | A `test_id` you set, for things with no text or label |
| `type` | The component's native type, such as `"Slider"` |

Finding something by role and name also checks that a screen reader can announce it.

Each lookup has four forms, which differ in what happens when nothing matches:

- `get_by_text("Save")` returns the one match, and raises if there are none or several. The error
  prints the screen.
- `query_by_text("Save")` returns `None`, for checking that something is gone.
- `get_all_by_text("Save")` returns a list, which can be empty.
- `find_by_text("Save")` waits up to a second for it to appear.

Text has to match in full unless you pass `exact=False`, and patterns from `re.compile` work too.
Lookups skip what a user can't see, such as the screens under the current one. Pass `hidden=True`
to include them.

To look inside one part of the screen, such as a row, use
[`within`][pythonnative.testing.within]:

```python
row = within(screen.get_by_test_id("task-rent"))
screen.press(row.get_by_role("button", name="Delete"))
```

## Use the app

| Method | What it does |
| --- | --- |
| `press(view)` | Taps a view. It fails if the view is disabled or hidden, as a tap would. |
| `change_text(view, "Ada")` | Types into a text field |
| `fire(view, "on_change", True)` | Calls any other event, such as a switch's or a slider's |
| `drag(view, dx=-80)` | Moves a finger across a view; see [Test gestures](gestures.md#testing) |
| `back()` | Goes back, and returns whether anything handled it |
| `rerender(element)` | Renders again with new props |
| `unmount()` | Removes the component, which runs its effects' cleanup |

Each of them waits for the renders, effects, and quick async work that it causes, so you can check
the result on the next line.

Prefer `press` over calling a handler yourself. When state changes outside of these methods, in a
[`Store`](state.md) for example, wrap the change in `act` so that the screen catches up:

```python
screen.act(lambda: cart.add("apples"))
```

### Follow navigation

An app with [navigation](navigation.md) needs nothing special. Render it, press the button that
opens a screen, and look for what's on it:

```python
def test_open_an_item() -> None:
    screen = render(App())
    screen.press(screen.get_by_text("Item 42"))
    assert screen.get_by_text("Item 42 details")
    assert screen.back()
    assert screen.get_by_text("Item 42")
```

To start from a saved state or a deep link, or to send the app to the background, pass a
[`FakeHost`][pythonnative.testing.FakeHost] as `host=`.

## Control time { #virtual-time }

Add the `pn_clock` argument to a test, and time moves only when you say so. Delays, timeouts,
animations, and debounced input all follow it:

```python
import asyncio

import pythonnative as pn
from pythonnative.testing import FakeClock, render


@pn.component
def Toast() -> pn.Node:
    visible, set_visible = pn.use_state(True)

    async def hide() -> None:
        await asyncio.sleep(3)
        set_visible(False)

    pn.use_effect(hide, [])
    return pn.View(pn.Text("Saved") if visible else None)


def test_the_toast_goes_away(pn_clock: FakeClock) -> None:
    screen = render(Toast())
    assert screen.get_by_text("Saved")
    pn_clock.advance(3)
    assert screen.query_by_text("Saved") is None
```

The test takes no time, although three seconds pass in the app. Outside of `pytest`, use the
[`fake_clock`][pythonnative.testing.fake_clock] context manager.

!!! tip "A test that takes 50 seconds"
    An effect that never finishes, such as a loop that waits for messages, keeps the app busy, and
    each step of the test waits for it until it gives up. Add `pn_clock` to the test, and it won't.

Work that isn't on the app's clock, such as a thread or a real network call, needs a real wait. Use
a `find_by_` lookup, or [`wait_for`][pythonnative.testing.wait_for] with a condition:

```python
wait_for(lambda: len(uploaded) == 3, timeout=5)
```

See also [Test animations](motion.md#testing) and
[Test async code](async.md#testing-async-code).

## Replace data and services

Tests are easiest when a component gets its data from a function you can swap. Pass it as a prop, or
replace it with `pytest`'s `monkeypatch`:

```python
import pytest

import pythonnative as pn
from pythonnative.testing import render


async def load_name() -> str:
    raise ConnectionError("no network in tests")


@pn.component
def Greeting() -> pn.Node:
    name = pn.use_query(lambda: load_name(), key="name")
    return pn.Text(f"Hello, {name.data}!" if name.data else "Loading...")


def test_greeting(monkeypatch: pytest.MonkeyPatch) -> None:
    async def fake_name() -> str:
        return "Ada"

    monkeypatch.setitem(globals(), "load_name", fake_name)
    screen = render(Greeting())
    assert screen.get_by_text("Hello, Ada!")
```

In your own tests, the function lives in another module, so the line is
`monkeypatch.setattr("app.api.load_name", fake_name)`.

### Fake a device feature

Device features work in tests without a device, and answer as if nothing had happened. For example,
storage and the clipboard keep values in memory, taking a photo returns `None`, and permissions are
`"undetermined"`. To choose the answer, register an object under the module's name:

```python
from collections.abc import Iterator

import pytest

import pythonnative as pn
from pythonnative.native_modules.registry import (
    register_python_module,
    unregister_python_module,
)
from pythonnative.testing import render


class DeniedPermissions:
    async def request(self, permission: str) -> str:
        return "denied"


@pytest.fixture
def camera_denied() -> Iterator[None]:
    register_python_module("Permissions", DeniedPermissions())
    yield
    unregister_python_module("Permissions")


@pn.component
def ScanButton() -> pn.Node:
    message, set_message = pn.use_state("Scan")

    async def scan() -> None:
        if await pn.Permissions.request("camera") == "denied":
            set_message("Allow the camera in Settings to scan")

    return pn.Button(message, on_press=scan)


@pytest.mark.usefixtures("camera_denied")
def test_scanning_without_permission() -> None:
    screen = render(ScanButton())
    screen.press(screen.get_by_text("Scan"))
    assert screen.get_by_text("Allow the camera in Settings to scan")
```

The methods have the same names and keyword arguments as the ones your app calls. To send an event
from a module, such as going offline, use `emit`:

```python
from pythonnative.native_modules.registry import emit

screen.act(lambda: emit("NetInfo", "change", {"type": "none", "is_connected": False}))
```

Each [capability](capabilities/index.md) page shows how to fake that capability.

## Test a hook on its own

[`render_hook`][pythonnative.testing.render_hook] runs a custom hook without a component around it.
`current` is what the hook returned last:

```python
from collections.abc import Callable

import pythonnative as pn
from pythonnative.testing import render_hook


def use_toggle(start: bool = False) -> tuple[bool, Callable[[], None]]:
    on, set_on = pn.use_state(start)
    return on, lambda: set_on(not on)


def test_toggle() -> None:
    hook = render_hook(use_toggle)
    hook.act(lambda: hook.current[1]())
    assert hook.current[0] is True
```

## Test layouts { #testing-layouts }

Layout is real in tests, so you can check positions and sizes. A view's `frame` is
`(x, y, width, height)`, relative to its parent:

```python
import pythonnative as pn
from pythonnative.testing import render


def test_columns_share_the_width() -> None:
    screen = render(
        pn.Row(
            pn.View(test_id="side", style={"flex": 1, "height": 50}),
            pn.View(test_id="main", style={"flex": 2, "height": 50}),
            style={"width": 310, "gap": 10},
        )
    )
    assert screen.get_by_test_id("side").frame == (0, 0, 100, 50)
    assert screen.get_by_test_id("main").frame == (110, 0, 200, 50)
```

The screen is 390 by 844 points unless you pass `viewport=(width, height)`.
[`use_window_dimensions`][pythonnative.use_window_dimensions] doesn't follow it and returns 0. To test
a layout that depends on the hook, call `pythonnative.platform_metrics.set_window_dimensions(768, 1024)`
before you render, and `reset_window_dimensions()` afterward.

Text isn't measured: every `Text` asks for 60 by 16 points, however long it is, and its parent can
still stretch it. Set explicit sizes in a test that depends on them, and
check how text wraps in the preview or on a device.

## See why a test fails

A failed lookup prints the screen, and `print(screen.dump())` prints it any time:

```text
<Column tag=3>
  <Text tag=4 'Tapped 1 times'> @(0,0 390x16)
  <Button tag=5 'Tap me'> @(0,16 390x32)
```

An error in a component raises in the test, at the line that caused it, with the component stack
at the end.

## Check what the platform mounts { #testing-what-the-platform-mounts }

This is for authors of [native components](custom-native-components.md) and for tuning
performance; most app tests don't need it. `screen.backend.native` holds what would exist on a
device, after [layout-only views are removed](../concepts/layout.md#view-flattening):

```python
import pythonnative as pn
from pythonnative.testing import render


def test_the_row_needs_no_native_view() -> None:
    screen = render(pn.Column(pn.Row(pn.Text("a"), pn.Text("b"), style={"padding": 10})))
    assert screen.backend.live_view_count() == 4
    assert screen.backend.mounted_view_count() == 3
    assert screen.backend.native.find("Text")[0].frame[:2] == (10, 10)
```

It also records the commands, module calls, and motion writes that native code would receive. See
[`FakeTransport`][pythonnative.bridge.fake.FakeTransport].

## Know what these tests don't cover

No Swift, Kotlin, or browser code runs, so they can't tell you how a native control looks, whether a
permission prompt appears, or whether text fits. Check those on a device. To run your tests, `mypy`,
and `pn lint` on every push, use the GitHub Actions workflow that `pn init` creates in
`.github/workflows/ci.yml`.

## Next steps

- [Linting](linting.md): catch hook mistakes that a test could miss.
- [Debugging](debugging.md): stop at a breakpoint in the running app.
- [Testing API](../api/testing.md): every lookup, fixture, and fake.
