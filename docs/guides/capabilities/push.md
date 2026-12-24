# Push notifications

Receive notifications and data that your server sends, through Apple's push service (APNs) on iOS and
Firebase Cloud Messaging (FCM) on Android.

Your app gets a token that names this device, and your server uses it to send. Everything the app does
is ask for permission, pass the token along, and listen:

```python title="app/main.py"
import pythonnative as pn
from pythonnative.native_modules import NativeModuleError
from pythonnative.notifications import Notifications
from pythonnative.push import Push, PushMessage


async def register(token: str) -> None:
    body = {"token": token, "platform": pn.Platform.OS}
    await pn.fetch("https://api.example.com/devices", method="POST", body=body)


def received(message: PushMessage) -> None:
    print(message.title, message.body, message.data)


Push.on_message(received)
Push.on_token(lambda token: pn.run_async(register(token)))


@pn.component
def App() -> pn.Node:
    async def enable() -> None:
        await Notifications.request_permission()
        try:
            token = await Push.get_device_token()
        except NativeModuleError as error:
            print("No push here:", error.code)
            return
        if token is not None:
            await register(token)

    pn.use_effect(enable, [])
    return pn.Text("Waiting for news", style=pn.style(margin=24))
```

This example asks as soon as it appears, to stay short. In your app, ask when the user
[does something that needs it](../permissions.md).

Tokens change, so send yours on every launch and whenever
[`on_token`][pythonnative.push.Push.on_token] runs.

## Set it up

```toml title="pythonnative.toml"
[plugins]
use = ["notifications", "push"]

[permissions]
notifications = true
remote_notifications = true

[plugins.push]
google_services_file = "google-services.json"
```

Push needs the [`notifications`](notifications.md) capability, which shows the messages and reports taps.
Each platform also needs an account:

- **iOS.** Turn on Push Notifications for your App ID in the Apple developer portal, and give your server
  an APNs key.
- **Android.** Add your app's ID to a Firebase project, download `google-services.json`, and name it in
  `google_services_file`. Without it the app runs, but `get_device_token` raises `not_configured`.

PythonNative Go can't receive your pushes, because a token belongs to your app's own ID. Use your own
build with `pn run ios` or `pn run android`.

## Know which callback runs

It depends on the kind of push and on what the app is doing:

| Push | App in the foreground | App in the background, or closed |
| --- | --- | --- |
| Visible: it has a title or body | `Push.on_message` and `Notifications.on_received` run, and it appears | The system shows it. Nothing runs until a tap |
| Silent: data only | `Push.on_message` runs | `Push.on_message` runs |
| Tapped | `Notifications.on_response` runs | The app opens, and `Notifications.on_response` runs |

So if your code has to react to a message no matter what, send it silently: with `content-available` on
APNs, or as a data message on FCM. The system decides whether to deliver one to a closed app, and iOS in
particular rations them.

[Open a screen from a tap](notifications.md#open-a-screen-from-a-tap) the same way you do for a local
notification.

## Handle a message with no screen open

A silent push can start your app without showing it. `App` never renders then, and only your entry module
and its imports run. That's why the example subscribes at the top level and not in an effect.

Keep the work short. iOS gives it about 5 seconds, so save what arrived and leave anything longer for a
[background task](background.md).

## Where it works

| | |
| --- | --- |
| iOS | A device, for real messages. On a simulator, `xcrun simctl push` delivers a payload from a file, tap and all |
| Android | Devices and emulators with Google Play services |
| Browser preview | `get_device_token` returns `None`, and no messages arrive |
| PythonNative Go | Not available |

FCM turns every value in `data` into a string, and APNs keeps numbers and lists as they were. Convert in
one place, such as `int(message.data["unread"])`, and both work. When someone taps a push that arrived in
the background on Android, the response has your `data` but an empty `title` and `body`.

## Handle errors

`get_device_token` raises [`NativeModuleError`][pythonnative.native_modules.NativeModuleError]:

| `code` | What happened |
| --- | --- |
| `not_configured` | Android: the build has no `google_services_file` |
| `apns` | iOS: Apple refused to register the device, or didn't answer in 30 seconds. Check the App ID and the signing identity |
| `fcm` | Android: Firebase couldn't issue a token. Check that the file matches your app's ID |

## Test it

In tests there's no token, so `get_device_token` returns `None`. Emit events to play the server's part:

```python
import pytest
from app import main

from pythonnative.native_modules.registry import emit
from pythonnative.testing import render, settle


def test_hears_a_message(capsys: pytest.CaptureFixture[str]) -> None:
    render(main.App())
    emit("Push", "message", {"title": "New reply", "body": "Hi!", "data": {"thread": "42"}})
    settle()
    assert "New reply Hi! {'thread': '42'}" in capsys.readouterr().out
```

`emit("Push", "token", "abc")` plays a new token the same way.

Before you ship, send a real push from your server to a real device on each platform. No simulator checks
your keys, and a release build uses Apple's production service instead of its sandbox.

## Next steps

- [Handle taps and schedule local notifications](notifications.md) with the capability push builds on.
- [Sign your app](../building-for-release.md) with an identity that allows push.
- [Do longer work](background.md) after a silent push.
- [`pythonnative.push`](../../api/push.md) has the full reference.
