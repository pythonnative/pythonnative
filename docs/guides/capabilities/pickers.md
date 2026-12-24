# Pickers

Let someone choose photos, videos, or documents with the system's own picker. It runs outside your
app, which only ever sees what the user picked, so it needs no permission.

```python
import pythonnative as pn
from pythonnative.pickers import pick_images


@pn.component
def App() -> pn.Node:
    paths: list[str] = []
    photos, set_photos = pn.use_state(paths)

    async def add() -> None:
        picked = await pick_images(limit=5)
        set_photos([*photos, *(file.path for file in picked)])

    return pn.ScrollView(
        pn.Button("Add photos", on_press=add),
        *[
            pn.Image(path, scale_type="cover", style=pn.style(height=200, border_radius=12))
            for path in photos
        ],
        content_container_style=pn.style(padding=20, gap=12),
    )
```

An empty list means the user canceled. That's an ordinary answer, so code that loops over the result
needs no special case.

## Set it up

```toml title="pythonnative.toml"
[plugins]
use = ["pickers"]
```

There's nothing to add under `[permissions]`. Declare `photo_library` only if other code in your app
reads the library directly.

## Pick photos and videos

```python
async def choose_avatar() -> None:
    picked = await pick_images(quality=0.8)
    if picked:
        await upload_avatar(picked[0].path)


async def add_clips() -> None:
    for clip in await pick_videos(limit=3):
        await upload(clip.path, clip.mime_type)
```

Each function returns a list of [`PickedFile`][pythonnative.pickers.PickedFile], in the order chosen,
with a `path`, `name`, `mime_type`, and `size` in bytes. `limit` is 1 unless you say otherwise, and
`limit=0` means as many as the system allows.

`quality` decides what happens to a photo on the way in. Below 1, and by default it's 0.9, photos are
re-encoded as JPEG. That makes them smaller and turns an iPhone's HEIC files into something every server
can read. PNG and GIF files keep their transparency and animation, because they're left alone. With
`quality=1`, every photo arrives byte for byte.

## Pick documents

```python
async def attach() -> None:
    files = await pick_documents(types=["application/pdf", "image/*"], multiple=True)
    for file in files:
        print(file.name, file.mime_type, file.size)
```

`types` takes MIME types and the wildcards `image/*`, `video/*`, `audio/*`, `text/*`, and
`application/*`. Leave it out to offer every file. It's always a list, even for one type.

## Keep the file

You get a copy, in a cache directory that the system can clear when it runs short of space. Upload it or
move it before you rely on it:

```python
import asyncio
import shutil

import pythonnative as pn
from pythonnative.pickers import PickedFile


async def keep(file: PickedFile) -> str:
    target = pn.FileSystem.path("attachments") / file.name
    target.parent.mkdir(parents=True, exist_ok=True)
    await asyncio.to_thread(shutil.move, file.path, target)
    return str(target)
```

Two photos can share a name, so real code gives each file a name of its own, as
[Field Notes](../../examples/fieldnotes.md#move-files-in-before-you-rely-on-them) does.

## Where it works

| | |
| --- | --- |
| iOS | Everything, on devices and simulators. On iOS 13 the photo picker can choose only one item |
| Android | Everything. Versions without the system photo picker use the file browser, which can't enforce `limit`, so extra choices are dropped |
| Browser preview | Your computer's file dialog. `quality` is ignored, and `path` is a `blob:` URL that works in an `Image` but isn't a file |
| PythonNative Go | The same as in your own build |

A browser opens its dialog only in direct response to a press, so call a picker straight from `on_press`.

## Handle errors

Canceling never raises. These raise
[`NativeModuleError`][pythonnative.native_modules.NativeModuleError]:

| `code` | What happened |
| --- | --- |
| `busy` | A picker is already open |
| `pick_failed` | The chosen file couldn't be read, such as a cloud file while offline |
| `unavailable` | Android: no app on the device can open a picker |

## Test it

In tests every picker returns an empty list, as if the user canceled. Register a fake to choose something:

```python
from app.main import App

from pythonnative.native_modules.registry import (
    register_python_module,
    unregister_python_module,
)
from pythonnative.pickers import PickedFile
from pythonnative.testing import render, wait_for


class FakePickers:
    def pick_images(self, limit: int, quality: float) -> list[PickedFile]:
        return [PickedFile("/tmp/fern.jpg", "fern.jpg", "image/jpeg", 1024)]


def test_shows_the_chosen_photo() -> None:
    register_python_module("Pickers", FakePickers())
    result = render(App())
    result.press(result.get_by_text("Add photos"))
    assert wait_for(lambda: result.get_by_type("Image"))
    unregister_python_module("Pickers")
```

## Next steps

- [Take a new photo](camera.md) instead of choosing one.
- [Upload a file](../networking.md#uploads) with a progress bar.
- [Play the video](video.md) someone picked.
- [`pythonnative.pickers`](../../api/pickers.md) has the full signatures.
