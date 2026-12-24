# Video

Play a video from the web, from your app's assets, or from a file on the device.

```python
import pythonnative as pn
from pythonnative.video import Video


@pn.component
def App() -> pn.Node:
    return Video(
        "https://example.com/trail.mp4",
        controls=True,
        poster="images/trail.jpg",
        style=pn.style(width="100%", aspect_ratio=16 / 9),
    )
```

`controls=True` gives you the platform's own play button and scrubber. A video has no
size of its own, so set a height, a `flex`, or, as here, an `aspect_ratio`. The poster shows until the
first frame does.

## Set it up

```toml title="pythonnative.toml"
[plugins]
use = ["video"]
```

Video needs no permission.

## Choose a source

The source can be a URL, a path under `app/assets/` such as `"clips/intro.mp4"`, a
[`pn.asset`][pythonnative.asset], or the path of a file, such as one from the [camera](camera.md) or a
[picker](pickers.md). Give the component a new `source`, and it loads that instead.

`resize_mode` decides how the picture fits a view with a different shape: `"contain"` shows all of it with
bars, `"cover"` fills the view and crops, and `"stretch"` distorts.

## Loop a silent background video

```python
Video(
    "clips/waves.mp4",
    autoplay=True,
    loop=True,
    muted=True,
    resize_mode="cover",
    style=pn.style(position="absolute", top=0, right=0, bottom=0, left=0),
)
```

Mute a video that plays by itself. It's kinder to the user, and browsers refuse to autoplay with sound.

## Build your own controls

Leave out `controls`, and drive the player through a `ref`. Its events tell you what to draw:

```python
import pythonnative as pn
from pythonnative.video import Video


@pn.component
def Player(url: str) -> pn.Node:
    video = pn.use_ref()
    playing, set_playing = pn.use_state(False)
    position, set_position = pn.use_state(0.0)
    duration, set_duration = pn.use_state(0.0)

    def toggle() -> None:
        if playing:
            video.current.pause()
        else:
            video.current.play()
        set_playing(not playing)

    def progress(seconds: float, total: float) -> None:
        set_position(seconds)

    return pn.Column(
        Video(
            url,
            ref=video,
            on_ready=lambda info: set_duration(info.duration),
            on_progress=progress,
            on_end=lambda: set_playing(False),
            style=pn.style(width="100%", aspect_ratio=16 / 9),
        ),
        pn.Slider(
            value=position,
            max_value=max(duration, 1.0),
            on_change=lambda seconds: video.current.seek(seconds),
        ),
        pn.Button("Pause" if playing else "Play", on_press=toggle),
        style=pn.style(gap=12),
    )
```

| Call | What it does |
| --- | --- |
| `play()` | Starts or resumes. After the end, starts over |
| `pause()` | Pauses in place |
| `seek(seconds)` | Jumps, staying within the video |
| `await position()` | Asks for the exact position now |

| Event | When |
| --- | --- |
| `on_ready(info)` | The video loaded. [`VideoInfo`][pythonnative.video.VideoInfo] has `duration`, `width`, and `height`. A live stream's duration is 0 |
| `on_progress(position, duration)` | Every `progress_interval` seconds while playing, 0.25 by default |
| `on_buffering(waiting)` | Playback stalled for data, or picked up again |
| `on_end()` | It reached the end. A looping video never does |
| `on_error(message)` | It can't be played |

`volume` runs from 0 to 1, and `rate=1.5` plays faster.

## Where it works

| | |
| --- | --- |
| iOS | Devices and simulators. A video with sound plays even when the silent switch is on |
| Android | Devices and emulators |
| Browser preview | The browser's own player, so the formats depend on the browser. It can refuse to autoplay with sound |
| PythonNative Go | The same as in your own build |

A playing video pauses when the app goes to the background and picks up when it comes back. To keep sound
going in the background on iOS, use [`Sound`](audio.md#keep-playing-in-the-background) instead.

## Handle errors

A missing file, an unsupported format, or a dropped connection calls `on_error` with a message that's meant
for your logs. Show something of your own:

```python
import pythonnative as pn
from pythonnative.video import Video


@pn.component
def SafePlayer(url: str) -> pn.Node:
    failed, set_failed = pn.use_state(False)

    def report(message: str) -> None:
        print("Video failed:", message)
        set_failed(True)

    if failed:
        return pn.Text("This video can't be played.")
    return Video(url, controls=True, on_error=report, style=pn.style(height=220))
```

## Test it

A `Video` renders in tests but doesn't play. Call its events yourself:

```python
import pythonnative as pn
from pythonnative.testing import render
from pythonnative.video import Video, VideoInfo


@pn.component
def Length() -> pn.Node:
    seconds, set_seconds = pn.use_state(0.0)
    return pn.Column(
        Video("clips/intro.mp4", on_ready=lambda info: set_seconds(info.duration)),
        pn.Text(f"{seconds:.0f} seconds"),
    )


def test_shows_the_length() -> None:
    screen = render(Length())
    screen.fire(screen.get_by_type("Video"), "on_ready", VideoInfo(12, 1920, 1080))
    assert screen.get_by_text("12 seconds")
```

## Next steps

- [Play sound without a picture](audio.md), and choose how it mixes with other apps.
- [Bundle a clip](../assets.md) with your app.
- [Record a video](camera.md#record-video) to play here.
- [`pythonnative.video`](../../api/video.md) lists every prop and method.
