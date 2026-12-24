# Location

Find out where the device is, once or continuously, while your app is open.

[`Location.get_current`][pythonnative.location.Location.get_current] asks for permission if it needs
to and returns one [`Position`][pythonnative.location.Position]:

```python
import pythonnative as pn
from pythonnative.location import Location


@pn.component
def App() -> pn.Node:
    status, set_status = pn.use_state("Where am I?")

    async def locate() -> None:
        set_status("Looking...")
        position = await Location.get_current()
        if position is None:
            set_status("Couldn't find you")
        else:
            set_status(f"{position.latitude:.3f}, {position.longitude:.3f}")

    return pn.Column(
        pn.Text(status, style=pn.style(font_size=20)),
        pn.Button("Locate me", on_press=locate),
        style=pn.style(flex=1, gap=16, align_items="center", justify_content="center"),
    )
```

`None` covers every ordinary way this doesn't work out: the user said no, location services are off,
or no fix came in time. It isn't exceptional, so your screen needs an answer for it.

## Set it up

```toml title="pythonnative.toml"
[plugins]
use = ["location"]

[permissions]
location_when_in_use = "Show the trails near you."
```

iOS shows that sentence in its prompt, so say what the user gets out of it.

## Choose between fast and precise

```python
rough = await Location.get_current(timeout=5)
precise = await Location.get_current(accuracy="high", timeout=20)
```

`"balanced"`, the default, uses Wi-Fi and cell towers. It answers quickly and saves the battery.
`"high"` uses GPS, which takes longer and may find nothing indoors. `timeout` is in seconds.

Check `position.accuracy`, the radius in meters, before you rely on a fix. It and `altitude`, `speed`,
`heading`, and `timestamp` are `None` when the device doesn't report them.

!!! note "Leave time for the prompt on iOS"

    There, the clock starts when you call `get_current`, so the time a user spends reading the
    permission prompt counts against `timeout`. Ask first with
    `await pn.Permissions.request("location_when_in_use")` if you want the whole timeout for the fix.

## Follow the device as it moves

[`Location.watch`][pythonnative.location.Location.watch] is an async iterator that yields a position
for each update. Run it in an effect, and it stops when the screen unmounts:

```python
import pythonnative as pn
from pythonnative.location import Location
from pythonnative.native_modules import NativeModuleError


@pn.component
def Tracker() -> pn.Node:
    text, set_text = pn.use_state("Waiting for a fix...")

    async def follow() -> None:
        try:
            async for position in Location.watch(accuracy="high", distance=10):
                set_text(f"{position.latitude:.5f}, {position.longitude:.5f}")
        except NativeModuleError as error:
            denied = error.code == "permission_denied"
            set_text("Allow location in Settings." if denied else str(error))

    pn.use_effect(follow, [])
    return pn.Text(text)
```

`distance` is how many meters to move before the next update. Unlike `get_current`, `watch` raises
when the user refuses, because a loop that never yields would look like a slow fix.

To let someone pause tracking, make the effect depend on a flag, and return early when it's off. When
the flag changes, the old loop is canceled and the hardware is released.

## Where it works

| | |
| --- | --- |
| iOS | Devices and simulators. Set a simulated place with **Features > Location**, or a simulator finds nothing |
| Android | Devices and emulators, with or without Google Play services. `get_current` may return a fix from up to a minute ago |
| Browser preview | The browser's own location, after its own prompt. `watch` ignores `distance`, and doesn't report a refusal |
| PythonNative Go | The same as in your own build |

Updates arrive only while the app is in the foreground.

## Handle errors

These raise [`NativeModuleError`][pythonnative.native_modules.NativeModuleError]:

| `code` | What happened |
| --- | --- |
| `permission_denied` | The user refused, and you called `watch` |
| `unavailable` | Android: no location provider is turned on |

## Test it

In tests `get_current` returns `None`. To return a place, register a fake. It answers with the plain
values the platform would send:

```python
from collections.abc import Iterator

import pytest
from app.main import App

from pythonnative.native_modules.registry import (
    register_python_module,
    unregister_python_module,
)
from pythonnative.testing import render, wait_for


class InOslo:
    def get_current(self, **options: object) -> dict[str, float]:
        return {"latitude": 59.9139, "longitude": 10.7522}


@pytest.fixture
def oslo() -> Iterator[None]:
    register_python_module("Location", InOslo())
    yield
    unregister_python_module("Location")


def test_shows_the_position(oslo: None) -> None:
    result = render(App())
    result.press(result.get_by_text("Locate me"))
    assert wait_for(lambda: result.get_by_text("59.914, 10.752"))


def test_explains_a_missing_fix() -> None:
    result = render(App())
    result.press(result.get_by_text("Locate me"))
    assert wait_for(lambda: result.get_by_text("Couldn't find you"))
```

For `watch`, give the fake a `start_watching` that returns an ID and a `stop_watching`, then send
positions to that ID with `emit`. Use the `pn_clock` fixture too, because the loop never ends by
itself:

```python
import pythonnative as pn
from pythonnative.location import Location
from pythonnative.native_modules.registry import (
    emit,
    register_python_module,
    unregister_python_module,
)
from pythonnative.testing import FakeClock, render, wait_for


class Walk:
    def start_watching(self, **options: object) -> int:
        return 7

    def stop_watching(self, id: int) -> None:
        pass


@pn.component
def Latitude() -> pn.Node:
    text, set_text = pn.use_state("Waiting")

    async def follow() -> None:
        async for position in Location.watch():
            set_text(f"{position.latitude}")

    pn.use_effect(follow, [])
    return pn.Text(text)


def test_follows_the_device(pn_clock: FakeClock) -> None:
    register_python_module("Location", Walk())
    result = render(Latitude())
    emit("Location", "position", {"id": 7, "value": {"latitude": 59.9, "longitude": 10.8}})
    assert wait_for(lambda: result.get_by_text("59.9"))
    result.unmount()
    unregister_python_module("Location")
```

## Next steps

- [Show a map](maps.md) with the user's position on it.
- [Ask for permissions](../permissions.md) with your own explanation first.
- [Run async work in effects](../async.md), the way `watch` does here.
- [`pythonnative.location`](../../api/location.md) has every argument and field.
