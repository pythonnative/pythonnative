# Camera

Take a photo with the system's camera screen, or put a live preview in your own layout and take
pictures, record video, and scan barcodes from it.

If all you need is a photo, [`Camera.take_photo`][pythonnative.camera.Camera.take_photo] is the
whole job. The system's screen handles focus, flash, zoom, and retakes, and you get a file:

```python
import pythonnative as pn
from pythonnative.camera import Camera


@pn.component
def App() -> pn.Node:
    photo, set_photo = pn.use_state("")

    async def take() -> None:
        path = await Camera.take_photo(quality=0.8)
        if path is not None:
            set_photo(path)

    return pn.Column(
        pn.Image(photo, scale_type="cover", style=pn.style(flex=1)) if photo else None,
        pn.Button("Retake" if photo else "Take a photo", on_press=take),
        style=pn.style(flex=1, justify_content="center"),
    )
```

`None` means there's no photo: the user canceled, refused the permission, or has no camera, which
is always the case on an iOS simulator.

## Set it up

```toml title="pythonnative.toml"
[plugins]
use = ["camera"]

[permissions]
camera = "Take photos of your plants."
microphone = "Record sound with your videos."  # Only for video with sound.
```

The prompt appears by itself the first time you open the camera. Android asks for `camera` even for
the system's screen.

## Build your own capture screen

[`CameraView`][pythonnative.camera.CameraView] shows what the camera sees. Its children are drawn on
top, and its `ref` takes the picture:

```python
import pythonnative as pn
from pythonnative.camera import CameraError, CameraView


@pn.component
def Capture() -> pn.Node:
    camera = pn.use_ref()
    ready, set_ready = pn.use_state(False)
    problem, set_problem = pn.use_state("")

    async def shoot() -> None:
        photo = await camera.current.take_picture()
        print(photo.path, photo.width, photo.height)

    def failed(error: CameraError) -> None:
        if error.code == "permission_denied":
            set_problem("Allow the camera in Settings.")
        else:
            set_problem("There's no camera here.")

    if problem:
        return pn.Text(problem, style=pn.style(margin=24))
    return CameraView(
        pn.Button("Take picture", on_press=shoot, disabled=not ready),
        ref=camera,
        on_ready=lambda: set_ready(True),
        on_error=failed,
        style=pn.style(flex=1, justify_content="flex_end", align_items="center"),
    )
```

A preview has no size of its own, so without `flex` or a `height` you won't see it. It asks for the
permission when it first appears, and it never raises for a missing camera or a refusal. It calls
`on_error` instead, so handle that, or your simulator shows a blank placeholder.

`facing="front"` switches lenses, `flash` is `"off"`, `"on"`, `"auto"`, or `"torch"` to keep the
light on, and `zoom=2` magnifies. They're props, so changing the state behind them changes the
camera.

## Record video

Use the same `ref`. `start_recording` returns once frames are being written, and `stop_recording`
returns the file:

```python
async def record() -> None:
    await camera.current.start_recording(audio=True)
    set_recording(True)


async def stop() -> None:
    video = await camera.current.stop_recording()
    set_recording(False)
    print(video.path, video.duration)
```

With `audio=True`, the default, it also needs the microphone. If the user refuses that, it raises
`permission_denied` instead of quietly recording a silent video. To record without sound, pass
`audio=False`.

## Scan barcodes

Name the kinds you're looking for, and `on_barcode` gets each one that comes into view:

```python
import pythonnative as pn
from pythonnative.camera import Barcode, CameraView


@pn.component
def Scanner() -> pn.Node:
    code, set_code = pn.use_state("Point at a QR code")

    def scanned(barcode: Barcode) -> None:
        set_code(barcode.data)

    return pn.Column(
        CameraView(barcode_types=["qr"], on_barcode=scanned, style=pn.style(flex=1)),
        pn.Text(code, style=pn.style(margin=24)),
        style=pn.style(flex=1),
    )
```

A code that stays in the frame is reported once, and again only after it's been out of view for a
moment, so you don't need to filter repeats. The kinds are `aztec`, `codabar` (iOS 15.4 or later), `code128`, `code39`, `code93`,
`data_matrix`, `ean13`, `ean8`, `itf14`, `pdf417`, `qr`, `upc_a`, and `upc_e`.

## Keep the file

Pictures and videos land in the cache directory, which the system can clear whenever it runs short of
space. Move what you want to keep:

```python
import asyncio
import shutil


async def keep(path: str) -> str:
    target = pn.FileSystem.path("photos") / path.rsplit("/", 1)[-1]
    target.parent.mkdir(parents=True, exist_ok=True)
    await asyncio.to_thread(shutil.move, path, target)
    return str(target)
```

## Where it works

| | |
| --- | --- |
| iOS | Everything, on a device. A simulator has no camera: `take_photo` returns `None`, and `CameraView` reports `unavailable`. Videos are `.mov` |
| Android | Everything, on devices and on the emulator's virtual camera. Only one `CameraView` runs at a time, and the newest wins. Scanning pauses while you record, and some phones can't take a picture then either. Videos are `.mp4` |
| Browser preview | `CameraView` uses your webcam, on `localhost` or HTTPS. Scanning, zoom, and the torch depend on the browser. `take_photo` returns `None`, and paths are `blob:` URLs |
| PythonNative Go | The same as in your own build |

`allow_editing=True`, which shows a crop screen in `take_photo`, works only on iOS.

## Handle errors

`on_error` receives a [`CameraError`][pythonnative.camera.CameraError] when the preview can't run.
Its `code` is `unavailable`, `permission_denied`, or `capture_failed`. Everything else raises
[`NativeModuleError`][pythonnative.native_modules.NativeModuleError]:

| `code` | What happened |
| --- | --- |
| `busy` | The system's screen is already open, or another capture is in progress |
| `not_ready` | The preview hasn't started. Wait for `on_ready` |
| `not_recording` | You stopped a recording that wasn't running |
| `permission_denied` | The user refused the camera, or the microphone for a video |
| `capture_failed` | The system couldn't save the picture or video |

## Test it

In tests, `take_photo` returns `None`. Register a fake that hands back a file:

```python
from collections.abc import Iterator

import pytest
from app.main import App

from pythonnative.native_modules.registry import (
    register_python_module,
    unregister_python_module,
)
from pythonnative.testing import render, wait_for


class FakeCamera:
    def take_photo(self, quality: float, allow_editing: bool) -> str:
        return "/tmp/fern.jpg"


@pytest.fixture
def camera() -> Iterator[None]:
    register_python_module("Camera", FakeCamera())
    yield
    unregister_python_module("Camera")


def test_a_photo_replaces_the_prompt(camera: None) -> None:
    result = render(App())
    result.press(result.get_by_text("Take a photo"))
    assert wait_for(lambda: result.get_by_text("Retake"))


def test_canceling_changes_nothing() -> None:
    result = render(App())
    result.press(result.get_by_text("Take a photo"))
    assert result.get_by_text("Take a photo")
```

A `CameraView` renders in tests like any other view. Call its props to play the hardware's part,
as in `result.fire(view, "on_barcode", Barcode("qr", "hello"))`.

## Next steps

- [Choose an existing photo](pickers.md) instead of taking one, with no permission at all.
- [Ask for permissions](../permissions.md) before the camera opens, with your own explanation.
- [Upload the file](../networking.md) with progress.
- [`pythonnative.camera`](../../api/camera.md) lists every prop and method.
