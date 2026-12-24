# Notifications

Schedule a notification for later, and open the right screen when someone taps it. These are local
notifications, which your app schedules on the device itself. To send them from a server, add
[push](push.md).

```python
import pythonnative as pn
from pythonnative.notifications import Notifications


@pn.component
def App() -> pn.Node:
    message, set_message = pn.use_state("")

    async def remind() -> None:
        if not await Notifications.request_permission():
            set_message("Turn on notifications in Settings to get reminders.")
            return
        await Notifications.schedule(
            "Water the ferns",
            "They like it before noon.",
            delay_seconds=60 * 60,
            identifier="ferns",
            data={"plant": "ferns"},
        )
        set_message("I'll remind you in an hour.")

    return pn.Column(
        pn.Button("Remind me", on_press=remind),
        pn.Text(message),
        style=pn.style(flex=1, gap=16, align_items="center", justify_content="center"),
    )
```

iOS shows its permission prompt only once, so ask when the user has just done something that needs it,
as here, and not at launch.

## Set it up

```toml title="pythonnative.toml"
[plugins]
use = ["notifications"]

[permissions]
notifications = true

[plugins.notifications]
android_icon = "assets/notification.png"  # Optional.
```

Android draws the small icon in the status bar from its transparency alone, so a full-color app icon
usually turns into a solid blob. Give `android_icon` a white picture on a transparent background.

## Schedule, replace, and cancel

A notification has an `identifier`, and there's at most one per identifier. Scheduling again with the
same one replaces it, which is what you want for "remind me about this plant." Use a different one for
each thing you might cancel on its own:

```python
await Notifications.schedule("Water the ferns", delay_seconds=3600, identifier="ferns")
await Notifications.cancel("ferns")
await Notifications.cancel_all()
```

`cancel` removes the notification whether it's waiting or already on screen. `schedule` returns `False`,
and schedules nothing, if the user hasn't allowed notifications.

There's no repeating schedule. For a daily reminder, schedule the next few when the app opens. For a
clock time, work out the delay:

```python
from datetime import datetime, timedelta


async def remind_tomorrow() -> None:
    now = datetime.now()
    morning = (now + timedelta(days=1)).replace(hour=8, minute=0, second=0)
    await Notifications.schedule(
        "Good morning", delay_seconds=(morning - now).total_seconds(), identifier="morning"
    )
```

## Open a screen from a tap

Put what you need to find the screen again in `data`. A tap can come while the app is running, or be the
reason it launched, and [`on_response`][pythonnative.notifications.Notifications.on_response] covers
both, because a tap waits until someone subscribes:

```python
import pythonnative as pn
from pythonnative.notifications import NotificationResponse, Notifications

navigation = pn.NavigationRef()


@pn.component
def Home() -> pn.Node:
    return pn.Text("Your plants")


@pn.component
def Plant(name: str) -> pn.Node:
    return pn.Text(f"All about {name}")


Root = pn.StackNavigator(pn.Screen(Home), pn.Screen(Plant))


def open_plant(response: NotificationResponse) -> None:
    plant = response.data.get("plant")
    if isinstance(plant, str):
        navigation.navigate(Plant(name=plant))


@pn.component
def PlantApp() -> pn.Node:
    pn.use_effect(lambda: Notifications.on_response(open_plant), [])
    return pn.NavigationContainer(Root, ref=navigation)
```

`on_response` returns a function that unsubscribes, and the lambda hands it to the effect as its cleanup.

Check `data` before you use it, as the example does. On Android, another app can start yours with any
`data` it likes, so treat it the way you'd treat a link from the web.

If you'd rather start on the right screen than flash the home screen first, read
[`Notifications.last_response()`][pythonnative.notifications.Notifications.last_response] during the first
render and build your initial navigation state from it. That claims the tap, so subscribe after you
read it, and `on_response` won't deliver it again.
[Field Notes](../../examples/fieldnotes.md#start-on-the-right-screen) does this.

## Know when one arrives

[`on_received`][pythonnative.notifications.Notifications.on_received] runs for each notification that
arrives while the app is in the foreground, and the notification still appears. While the app is in the
background, the system shows it without telling your code.

## Where it works

| | iOS | Android |
| --- | --- | --- |
| Permission | Asks the first time | Asks on Android 13 and later. Before that, notifications are on unless the user turns them off |
| Timing | On time | Close to it. The system may delay one to save power |
| After a restart | Still scheduled | Gone after a reboot or a force stop. Schedule again when the app opens |
| `Notifications.set_badge(3)` | Sets the number on the app's icon | Raises `unsupported`, because Android has no such call |
| `badge=3` on `schedule` | Sets the number when the notification arrives | A hint that some launchers use |

The browser preview has no notifications: `request_permission` and `schedule` return `False`.
PythonNative Go works like your own build, except that `android_icon` doesn't apply.

## Handle errors

Not having permission isn't an error: `request_permission` and `schedule` return `False`.
A negative `delay_seconds` or `badge` raises `ValueError`. `set_badge` raises
[`NativeModuleError`][pythonnative.native_modules.NativeModuleError] with the code `unsupported`
anywhere but iOS, so check `pn.Platform.OS == "ios"` first.

## Test it

In tests, permission is refused, which covers the unhappy path. For the rest, register a fake that
remembers what was scheduled:

```python
from collections.abc import Iterator

import pytest
from app.main import App

from pythonnative.native_modules.registry import (
    register_python_module,
    unregister_python_module,
)
from pythonnative.testing import render, wait_for


class FakeNotifications:
    def __init__(self) -> None:
        self.scheduled: list[str] = []

    def request_permission(self) -> bool:
        return True

    def schedule(self, title: str, **options: object) -> bool:
        self.scheduled.append(title)
        return True


@pytest.fixture
def fake() -> Iterator[FakeNotifications]:
    fake = FakeNotifications()
    register_python_module("Notifications", fake)
    yield fake
    unregister_python_module("Notifications")


def test_schedules_a_reminder(fake: FakeNotifications) -> None:
    screen = render(App())
    screen.press(screen.get_by_text("Remind me"))
    assert wait_for(lambda: screen.get_by_text("I'll remind you in an hour."))
    assert fake.scheduled == ["Water the ferns"]


def test_explains_a_refusal() -> None:
    screen = render(App())
    screen.press(screen.get_by_text("Remind me"))
    refusal = "Turn on notifications in Settings to get reminders."
    assert wait_for(lambda: screen.get_by_text(refusal))
```

To tap one, emit the event that the platform would:

```python
from pythonnative.native_modules.registry import emit

emit("Notifications", "response", {"identifier": "ferns", "data": {"plant": "ferns"}})
```

## Next steps

- [Send push notifications](push.md) from your server. Taps arrive through the same `on_response`.
- [Link to screens by URL](../navigation.md#deep-links), so a notification's `data` can hold a link.
- [Refresh in the background](background.md) without showing anything.
- [`pythonnative.notifications`](../../api/notifications.md) has every argument.
