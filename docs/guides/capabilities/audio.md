# Audio

Play sounds and music with [`Sound`][pythonnative.audio.Sound], and record the microphone
with [`Recorder`][pythonnative.audio.Recorder].

This screen plays a rain loop. The effect loads the sound once, keeps it for as long as the
screen is mounted, and unloads it on the way out:

```python
import asyncio

import pythonnative as pn
from pythonnative.audio import Sound


@pn.component
def App() -> pn.Node:
    sound = pn.use_ref()
    ready, set_ready = pn.use_state(False)
    playing, set_playing = pn.use_state(False)

    async def load() -> None:
        async with await Sound.load("sounds/rain.mp3", looping=True) as rain:
            sound.current = rain
            set_ready(True)
            await asyncio.Event().wait()  # Hold it until the screen unmounts.

    pn.use_effect(load, [])

    def toggle() -> None:
        if playing:
            sound.current.pause()
        else:
            sound.current.play()
        set_playing(not playing)

    return pn.Button("Pause" if playing else "Play", on_press=toggle, disabled=not ready)
```

`"sounds/rain.mp3"` is a path under `app/assets/`. A source can also be an `https://` URL, a
file path, or a [`pn.asset`][pythonnative.asset].

## Set it up

```toml title="pythonnative.toml"
[plugins]
use = ["audio"]

[permissions]
microphone = "Record voice notes."  # Only if you record.
```

Playback needs no permission. If you call `Recorder.start` without the `microphone` line, it
raises `missing_usage_string`.

## Play a sound

A `Sound` stays loaded until you unload it, so load it once and play it as often as you like:

| Call | What it does |
| --- | --- |
| `play()`, `pause()` | Starts or resumes, and pauses in place |
| `stop()` | Pauses and rewinds. The sound stays loaded |
| `seek(seconds)` | Jumps to a position |
| `position`, `duration` | Where it is and how long it is, in seconds. `duration` is 0 for a live stream |
| `set_volume(0.5)`, `set_rate(1.5)`, `looping = True` | Changes how it plays. A faster rate keeps the pitch |
| `on_end(callback)` | Calls back each time it reaches the end. A looping sound never does |
| `unload()` | Frees the player. Any call after that raises `unloaded` |

At its end a sound rewinds, so `play()` starts it over. For a one-shot effect, let it clean up
after itself:

```python
async def chime() -> None:
    sound = await Sound.load("sounds/chime.mp3")
    sound.on_end(sound.unload)
    sound.play()
```

Nothing announces progress, so to move a scrubber, read `position` in an effect that runs while
the sound is playing:

```python
async def follow() -> None:
    while playing:
        set_position(sound.current.position)
        await asyncio.sleep(0.25)


pn.use_effect(follow, [playing])
```

## Record a voice note

`Recorder.start` asks for the microphone if it needs to, and returns once it's recording. `stop`
returns the finished file:

```python
import pythonnative as pn
from pythonnative.audio import Recorder
from pythonnative.native_modules import NativeModuleError


@pn.component
def VoiceNote() -> pn.Node:
    recorder = pn.use_ref()
    recording, set_recording = pn.use_state(False)
    message, set_message = pn.use_state("")

    async def start() -> None:
        try:
            recorder.current = await Recorder.start(quality="medium")
        except NativeModuleError as error:
            denied = error.code == "permission_denied"
            set_message("Allow the microphone in Settings." if denied else str(error))
        else:
            set_recording(True)

    async def stop() -> None:
        note = await recorder.current.stop()
        set_recording(False)
        set_message(f"Saved {note.duration:.0f} seconds to {note.path}")

    return pn.Column(
        pn.Button("Stop" if recording else "Record", on_press=stop if recording else start),
        pn.Text(message),
        style=pn.style(gap=12, padding=24),
    )
```

Recordings are mono AAC in an `.m4a` file. Without a `path`, the file goes in the cache
directory, which the system can clear, so move a recording you want to keep to
[`pn.FileSystem.path(...)`][pythonnative.FileSystem].

| `quality` | Sample rate | Bit rate |
| --- | --- | --- |
| `"low"` | 16 kHz | 32 kbps |
| `"medium"` | 22 kHz | 64 kbps |
| `"high"` (the default) | 44.1 kHz | 128 kbps |

`pause()` and `resume()` leave a gap out of the recording. `metering()` returns the current level
in dBFS, from -160 for silence to 0 for the loudest, which is what you'd draw a level meter from.

!!! warning "Stop the recorder yourself"

    Unmounting a component doesn't stop a recording it started. If the screen can close while
    recording, stop it in an effect's cleanup.

## Play over the silent switch, or alongside other apps

On iOS, sounds are muted by the silent switch by default and interrupt other apps' audio. Change
that with [`Audio.set_mode`][pythonnative.audio.Audio.set_mode] before you play:

```python
Audio.set_mode(category="playback")                          # A music or podcast app.
Audio.set_mode(category="playback", duck_others=True)        # Spoken directions.
Audio.set_mode(category="ambient", mix_with_others=True)     # Sound effects in a game.
```

Android has no silent switch for media, so `category` does nothing there. `mix_with_others` and
`duck_others` work on both.

## Keep playing in the background

Playback pauses when the app leaves the foreground, and it doesn't resume by itself. On iOS, this
line lets it carry on:

```toml title="pythonnative.toml"
[permissions]
background_audio = true
```

Android always pauses when the app leaves the foreground.

## Where it works

| | |
| --- | --- |
| iOS | Everything. A simulator plays sound, but recording there may never start and fails with `recording_failed` after 20 seconds |
| Android | Everything but playback in the background. `metering()` reports the peak since you last asked, where iOS reports an average |
| Browser preview | Playback and recording, through the browser. A browser can refuse to play before the first press, `set_mode` does nothing, and `Recording.path` is a `blob:` URL |
| PythonNative Go | The same as in your own build |

## Handle errors

Failures raise [`NativeModuleError`][pythonnative.native_modules.NativeModuleError] with one of
these codes. In the browser preview they carry a message but no code.

| `code` | What happened |
| --- | --- |
| `load_failed` | The source couldn't be read or decoded |
| `unloaded` | You used a `Sound` after `unload()` |
| `missing_usage_string` | You recorded without `microphone` under `[permissions]` |
| `permission_denied` | The user refused the microphone |
| `recording_failed` | A recording is already running, or the system couldn't start one or captured nothing |
| `stopped` | You used a `Recorder` after `stop()` |
| `invalid_mode` | iOS refused that combination in `set_mode` |

## Test it

In tests a sound loads instantly, remembers its settings, and has a duration of 0:

```python
from app.main import App

from pythonnative.testing import FakeClock, render, wait_for


def test_play_and_pause(pn_clock: FakeClock) -> None:
    screen = render(App())
    play = wait_for(lambda: screen.get_by_text("Play"))
    screen.press(play)
    screen.press(screen.get_by_text("Pause"))
    assert screen.get_by_text("Play")
```

The [`pn_clock`](../testing.md) fixture matters here. This screen's effect never finishes, and
without a fake clock each step of the test waits for it.

To end a sound, emit the event the platform would. IDs count up from 1 as sounds and recordings
start:

```python
from pythonnative.native_modules.registry import emit

emit("Audio", "sound_ended", {"id": 1})
```

## Next steps

- [Ask for permissions](../permissions.md) at a moment that makes sense to the user.
- [Bundle sound files](../assets.md) with your app.
- [Show a video](video.md), which has its own player.
- [`pythonnative.audio`](../../api/audio.md) has every method and argument.
