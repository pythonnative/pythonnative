# Capabilities

A capability is a piece of the device your app opts into: the camera, maps, push, in-app purchases. Each one
is a Python module inside the `pythonnative` package, backed by native code that's compiled into your app only
if you list it.

Name it in `pythonnative.toml`, along with the reason for any permission it asks for:

```toml title="pythonnative.toml"
[plugins]
use = ["pickers", "camera"]

[permissions]
camera = "Take photos of your plants."
```

Then import it and go:

```python
import pythonnative as pn
from pythonnative.pickers import pick_images


@pn.component
def App() -> pn.Node:
    count, set_count = pn.use_state(0)

    async def choose() -> None:
        photos = await pick_images(limit=5)
        set_count(len(photos))

    return pn.Button(f"{count} photos chosen", on_press=choose)
```

After changing `use`, run `pn run ios` or `pn run android` again, because native code can't arrive through
Fast Refresh. The browser preview and [PythonNative Go](../devtools.md#pythonnative-go) need no rebuild.

## Pick a capability

| Capability | Use it to | `[permissions]` | Browser preview | Go |
| --- | --- | --- | --- | --- |
| [`audio`](audio.md) | Play sounds and record the microphone | `microphone`, to record | Yes | Yes |
| [`background`](background.md) | Run Python while the app is closed | None | By hand only | No |
| [`biometrics`](biometrics.md) | Ask for a face or a fingerprint | `face_id` | No | Yes |
| [`camera`](camera.md) | Take photos and video, and scan barcodes | `camera`, and `microphone` for sound | With a webcam | Yes |
| [`location`](location.md) | Find the device, or follow it | `location_when_in_use` | Yes | Yes |
| [`maps`](maps.md) | Show a native map with markers and lines | None. Android needs a Google Maps key | A plate with no tiles | iOS only |
| [`notifications`](notifications.md) | Schedule reminders and open screens from taps | `notifications` | No | Yes |
| [`pickers`](pickers.md) | Choose photos, videos, and documents | None | Yes | Yes |
| [`purchases`](purchases.md) | Sell upgrades and subscriptions | None | With a fake store | No |
| [`push`](push.md) | Receive messages from your server | `notifications` and `remote_notifications`. Android needs a Firebase file | No | No |
| [`sensors`](sensors.md) | Read motion, rotation, and air pressure | `motion` | On a phone | Yes |
| [`video`](video.md) | Play a video | None | Yes | Yes |

A "no" means that the call answers as if nothing happened, not that your app breaks. For example, asking for a
fingerprint in the preview returns `False`.

Two pairs are easy to mix up. To add a photo that's already on the phone, use `pickers`, which needs no
permission, and save `camera` for taking a new one. For a reminder that the app itself knows about, use
`notifications`. You need `push` only when a server decides.

Sharing, haptics, the clipboard, secure storage, and the battery aren't on this list because they're in every
app already. See [Native modules](../native-modules.md).

## Ask for permission at the right time

A line under `[permissions]` declares that your app may ask, and its text is what iOS shows in the prompt. The
prompt itself appears when your code first needs it, such as on the first `Location.get_current()`.

If you'd rather explain first, check where you stand:

```python
status = await pn.Permissions.check("camera")
if status in ("undetermined", "denied"):
    show_explanation()
```

`status` is `"granted"`, `"denied"`, `"blocked"`, or `"undetermined"`. Android says `"denied"` until you've
asked. Once it's `"blocked"`, only the system's settings can change it. [Permissions](../permissions.md) covers the rest.

If you forget a line that a capability needs, the build stops and tells you which one to add.

## When a capability isn't in the build

Importing a capability always works. Using it in an app that was built without it raises
[`NativeModuleError`][pythonnative.native_modules.NativeModuleError] with the code `plugin_not_enabled`, and
says what to do:

```text
NativeModuleError: Camera.take_photo: the 'camera' capability isn't in this build. Add 'camera' to
[plugins].use in pythonnative.toml and rebuild.
```

That's deliberate. An app that contains camera code has to explain itself to App Review, even if it never opens
the camera, so yours contains only what you listed.

## Test without a device

In tests a capability answers with its quiet "nothing happened" value: `None` for a photo, `False` for a
fingerprint, an empty list for a picker. To make something happen, register a fake with the methods you need:

```python
from collections.abc import Iterator

import pytest
from app.main import App

from pythonnative.native_modules.registry import (
    register_python_module,
    unregister_python_module,
)
from pythonnative.pickers import PickedFile
from pythonnative.testing import render, wait_for


class TwoPhotos:
    def pick_images(self, limit: int, quality: float) -> list[PickedFile]:
        return [PickedFile(f"/tmp/{n}.jpg", f"{n}.jpg", "image/jpeg", 1) for n in (1, 2)]


@pytest.fixture
def two_photos() -> Iterator[None]:
    register_python_module("Pickers", TwoPhotos())
    yield
    unregister_python_module("Pickers")


@pytest.mark.usefixtures("two_photos")
def test_counts_the_photos() -> None:
    screen = render(App())
    screen.press(screen.get_by_text("0 photos chosen"))
    assert wait_for(lambda: screen.get_by_text("2 photos chosen"))
```

The page for each capability ends with a test for its example. [Testing](../testing.md) explains the tools they
use.

## Next steps

- [Permissions](../permissions.md) lists every permission and how it maps to iOS and Android.
- [Field Notes](../../examples/fieldnotes.md) uses all of these but `push` in one app.
- [Native plugins](../native-plugins.md) shows how to write a capability of your own, in Swift and Kotlin.
