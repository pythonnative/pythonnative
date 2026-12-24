# Sensors

Read the accelerometer, gyroscope, magnetometer, and barometer as streams of values, in the same units on
every platform.

Each sensor has a `readings()` method you loop over with `async for`. In an effect, the stream lasts as
long as the screen does. This level keeps a line horizontal while you roll the phone:

```python
import math

import pythonnative as pn
from pythonnative.sensors import Accelerometer


@pn.component
def App() -> pn.Node:
    tilt = pn.use_shared_value(0.0)

    async def follow() -> None:
        if Accelerometer.is_available():
            async for reading in Accelerometer.readings(hz=30):
                tilt.value = math.degrees(math.atan2(reading.x, reading.y))

    pn.use_effect(follow, [])
    line = pn.use_animated_style(lambda: {"transform": [{"rotate": tilt.value}]})
    return pn.Column(
        pn.View(
            style=[pn.style(width=240, height=4, background_color="#2563EB"), line],
            test_id="line",
        ),
        style=pn.style(flex=1, align_items="center", justify_content="center"),
    )
```

The reading goes into a [shared value](../motion.md), so the line turns 30 times a second without
rendering `App` again. For something you show as text, put it in state and ask for fewer readings, such as
`hz=5`.

## Set it up

```toml title="pythonnative.toml"
[plugins]
use = ["sensors"]

[permissions]
motion = "Measure air pressure to track your climb."
```

The build needs the `motion` line whichever sensor you use, because the capability includes the barometer and iOS
ends an app that reads it without an explanation. Only
[`Barometer`][pythonnative.sensors.Barometer] on iOS ever shows the prompt.

## Read a sensor

| Sensor | Yields | Unit | At rest, screen up on a table |
| --- | --- | --- | --- |
| [`Accelerometer`][pythonnative.sensors.Accelerometer] | `x`, `y`, `z` | m/s², gravity included | `z` is about 9.81 |
| [`Gyroscope`][pythonnative.sensors.Gyroscope] | `x`, `y`, `z` | rad/s, positive counterclockwise | All about 0 |
| [`Magnetometer`][pythonnative.sensors.Magnetometer] | `x`, `y`, `z` | Microtesla | Depends on where you are |
| [`Barometer`][pythonnative.sensors.Barometer] | `hpa` | Hectopascals | About 1013 at sea level |

`x` points to the right edge of the screen, `y` to its top edge, and `z` out of its face. Every reading also
has a `timestamp` in Unix seconds.

`hz` is how many readings a second you'd like, up to 100. The hardware may give you a little more or less.
Ask for no more than you use, because each reading costs some battery.

## Start and stop

Leaving the loop turns the sensor off, however you leave it. To stop on a button, make the effect depend on
a flag:

```python
import pythonnative as pn
from pythonnative.sensors import Barometer


@pn.component
def Pressure() -> pn.Node:
    running, set_running = pn.use_state(False)
    pressure, set_pressure = pn.use_state(0.0)

    async def measure() -> None:
        if running:
            async for reading in Barometer.readings():
                set_pressure(reading.hpa)

    pn.use_effect(measure, [running])

    def toggle() -> None:
        set_running(not running)

    return pn.Column(
        pn.Text(f"{pressure:.1f} hPa"),
        pn.Button("Stop" if running else "Start", on_press=toggle),
    )
```

## Where it works

| | |
| --- | --- |
| iOS | Devices only. A simulator has no sensors, so `is_available()` is `False` for all four. `Barometer` reports about once a second, whatever `hz` says |
| Android | Whichever sensors the phone has. An emulator has virtual ones, which you set with `adb emu sensor set acceleration 1:2:3` |
| Browser preview | `Accelerometer` and `Gyroscope`, when you open the preview on a phone |
| PythonNative Go | The same as in your own build |

Magnetometer values aren't comparable across platforms. Android corrects for the phone's own magnetism, and
iOS doesn't, so a raw iOS reading can be many times larger.

## Handle errors

`readings` raises [`NativeModuleError`][pythonnative.native_modules.NativeModuleError]:

| `code` | What happened |
| --- | --- |
| `unavailable` | The device doesn't have this sensor. `is_available()` tells you ahead of time |
| `permission_denied` | iOS: the user refused motion access, and you read the barometer |

An `hz` that's 0, negative, or above 100 raises `ValueError`.

## Test it

In tests no sensor is available. Register a fake that has one, and emit readings to the ID its `start`
returned:

```python
import pytest
from app.main import App

from pythonnative.native_modules.registry import (
    emit,
    register_python_module,
    unregister_python_module,
)
from pythonnative.testing import FakeClock, render, settle


class FakeSensors:
    def is_available(self, sensor: str) -> bool:
        return True

    def start(self, sensor: str, hz: float) -> int:
        return 1

    def stop(self, id: int) -> None:
        pass


def test_the_line_follows_the_phone(pn_clock: FakeClock) -> None:
    register_python_module("Sensors", FakeSensors())
    screen = render(App())
    value = {"x": 5.0, "y": 5.0, "z": 0.0, "timestamp": 0.0}
    emit("Sensors", "reading", {"id": 1, "value": value})
    settle()
    line = screen.presented_style(screen.get_by_test_id("line"))
    assert line["transform"][0]["rotate"] == pytest.approx(45)
    screen.unmount()
    unregister_python_module("Sensors")
```

The [`pn_clock`](../testing.md) fixture is there because the loop never ends by itself, and without a fake
clock each step of the test waits for it.

## Next steps

- [Animate from a shared value](../motion.md) the way this page's level does.
- [Follow the device's position](location.md) with the same kind of loop.
- [`pythonnative.sensors`](../../api/sensors.md) has every class and field.
