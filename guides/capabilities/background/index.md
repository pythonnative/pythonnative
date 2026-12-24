# Background tasks

Run some of your Python periodically while the app isn't open, so that it has fresh content, or
has sent what was waiting, by the time someone comes back.

Declare the work with [`@background.task`][pythonnative.background.task], then ask the system to
schedule it. This app fetches a headline about once an hour and shows the latest one it saved:

```python title="app/main.py"
from datetime import timedelta

import pythonnative as pn
from pythonnative import background
from pythonnative.native_modules import NativeModuleError


async def load_headline() -> str:
    response = await pn.fetch("https://example.com/headline.txt")
    response.raise_for_status()
    return response.text()


@background.task("refresh", every=timedelta(hours=1), requires_network=True)
async def refresh() -> None:
    await pn.AsyncStorage.set_json("headline", await load_headline())


@pn.component
def App() -> pn.Node:
    headline, _ = pn.use_persisted_state("headline", "Nothing yet")

    def schedule() -> None:
        try:
            background.schedule("refresh")
        except NativeModuleError as error:
            print("No background refresh here:", error.code)

    pn.use_effect(schedule, [])
    return pn.Text(headline, style=pn.style(font_size=20, padding=24))
```

`every` is the shortest gap between runs, not a timer. The system picks the moment, based on the
battery, the network, and how often the app gets used, and it may skip a run altogether. Don't
use a background task for anything that has to happen at a set time. For that, schedule a
[notification](notifications.md).

## Set it up

```toml title="pythonnative.toml"
[plugins]
use = ["background"]

[plugins.background]
tasks = ["refresh"]
```

There's no permission to ask for. `tasks` lists the name of every task you schedule, spelled as in
your code. iOS only launches an app for names it was built with, so a missing one makes `schedule`
raise `unregistered_task` there. Android ignores the list.

## Declare tasks where they'll be found

When the system starts your app for a task there's no screen, and `App` never renders. All that
runs is your entry module and whatever it imports. So declare tasks at the top level of a module
that `app/main.py` imports, directly or through other modules, and don't rely on anything a
component sets up.

The function can be `async def` or `def`, and it takes no arguments. What it returns tells the
system how it went:

| Return | Meaning |
| --- | --- |
| `None` or `Result.SUCCESS` | Done. Run again after `every` |
| `Result.RETRY` | Try again soon. Android waits a little longer each time. iOS has no such thing and treats it as a failure |
| `Result.FAILURE`, or an exception | It didn't work. The task still runs again next period |

An exception also reaches the handler you gave [`pn.set_error_handler`][pythonnative.set_error_handler],
so your crash reporter hears about it.

## Say what the task needs

```python
@background.task(
    "backup",
    every=timedelta(days=1),
    requires_network=True,
    requires_charging=True,
)
async def backup() -> None:
    await upload_everything()
```

| Argument | Effect |
| --- | --- |
| `every` | At least 15 minutes, on both platforms. Less raises `ValueError` |
| `requires_network` | Waits for a connection. iOS honors it only together with `processing` or `requires_charging` |
| `requires_charging` | Waits for external power. On iOS this also turns on `processing` |
| `processing` | On iOS, asks for minutes of work instead of seconds, usually overnight while the phone is idle. Android ignores it |

You get about 30 seconds on iOS, or a few minutes with `processing`. On Android a run ends after 9
minutes.

## Clean up when time runs out

When the system takes the time back, your function is canceled at its next `await`. Save what you
have and let the cancellation continue:

```python
import asyncio


@background.task("upload", every=timedelta(minutes=30))
async def upload() -> None:
    try:
        await upload_pending()
    except asyncio.CancelledError:
        await save_progress()
        raise
```

Android tries a run that was cut short again. iOS waits for the next period.

## Turn a task on and off

A schedule outlives the app, so a setting that controls it calls one of these:

```python
def set_background_refresh(enabled: bool) -> None:
    if enabled:
        background.schedule("refresh")
    else:
        background.cancel("refresh")
```

Calling `schedule` on every launch is safe, because a task that hasn't changed keeps its place in
the queue. [`background.status()`][pythonnative.background.status] returns a
[`TaskStatus`][pythonnative.background.TaskStatus] for each task, with `scheduled`, `last_run`, and
`last_result`, which is handy for a "Last updated" line or a debug screen.

## Where it works

| | |
| --- | --- |
| iOS | A device only. A simulator refuses to schedule, and so does a phone with Background App Refresh turned off |
| Android | Devices and emulators. If the user force-stops the app, nothing runs until they open it again |
| Browser preview | Nothing runs by itself. `schedule`, `cancel`, `status`, and `run_now` work, so the screens around them do too |
| PythonNative Go | Use your own build. On iOS, Go wasn't built with your task names, so `schedule` raises `unregistered_task` |

## Handle errors

`schedule` raises [`NativeModuleError`][pythonnative.native_modules.NativeModuleError]:

| `code` | What happened |
| --- | --- |
| `unknown_task` | No `@background.task` has that name, probably because its module isn't imported |
| `unregistered_task` | iOS: the name isn't in `[plugins.background].tasks` |
| `unavailable` | iOS: the system won't schedule background work on this device |

`unavailable` is ordinary. Tell the user that the app refreshes while it's open, and carry on.

## Test it { #testing-it }

[`run_now`][pythonnative.background.run_now] calls the function right away, wherever you are, so a
test covers the work without a scheduler:

```python
import pytest
from app import main

import pythonnative as pn
from pythonnative import background
from pythonnative.testing import render, wait_for


def test_refresh_saves_the_headline(monkeypatch: pytest.MonkeyPatch) -> None:
    async def fake_headline() -> str:
        return "Ferns are thriving"

    monkeypatch.setattr(main, "load_headline", fake_headline)
    result = pn.run_blocking(background.run_now("refresh"))
    assert result is background.Result.SUCCESS

    screen = render(main.App())
    assert wait_for(lambda: screen.get_by_text("Ferns are thriving"))
```

That proves your function works, not that the system starts it. To check that part, force a run on
hardware.

**On Android**, find the job's number and run it:

```bash
adb shell dumpsys jobscheduler | grep com.example.app   # The number follows "JOB #u0a123/".
adb shell cmd jobscheduler run -f com.example.app 42
```

A forced run is ignored until the task's first period is up, and logs "Delaying execution." To check
that the task works with the app closed, press Home and run `adb shell am kill com.example.app`
first. Don't use `am force-stop`, which blocks every job until someone opens the app.

**On an iOS device**, launch from Xcode, pause after `schedule` has run, and enter this in the
debugger. It does nothing on a simulator:

```text
e -l objc -- (void)[[BGTaskScheduler sharedScheduler] _simulateLaunchForTaskWithIdentifier:@"refresh"]
```

## Next steps

- [Field Notes](../../examples/fieldnotes.md) syncs a database from a background task, and tells the
  user when it can't.
- [Fetch and send data](../networking.md) from inside a task.
- [Push notifications](push.md) let your server wake the app instead.
- [`pythonnative.background`](../../api/background.md) has the full reference.
