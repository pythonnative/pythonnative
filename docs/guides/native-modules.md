# Native modules

A native module lets Python call an iOS or Android API that isn't a view: the clipboard, the
battery, the speech engine. PythonNative comes with modules for the APIs most apps need, and you
can write your own in Swift and Kotlin.

## Which of these do you need?

You often don't need native code at all. Find what you're after, and start there:

| You want to | Use |
| --- | --- |
| Parse, compute, or call a web API with an existing Python library | [A PyPI package](pypi-packages.md) |
| Copy text, open a link, save a secret, or read the battery | [A built-in module](#use-a-built-in-module), on this page |
| Use the camera, location, notifications, maps, video, or purchases | [A capability](capabilities/index.md) |
| Call another iOS or Android API | [Your own module](#writing-your-own-native-module), on this page |
| Show a UIKit or Android view that PythonNative doesn't have | [A custom native component](custom-native-components.md) |
| Share native code between apps, or add an iOS or Android SDK | [A native plugin](native-plugins.md) |

## Use a built-in module

Built-in modules are classes on `pythonnative`. There's nothing to install or turn on:

```python
import pythonnative as pn


@pn.component
def InviteCode(code: str) -> pn.Node:
    copied, set_copied = pn.use_state(False)

    def copy() -> None:
        pn.Clipboard.set_string(code)
        pn.Haptics.notification("success")
        set_copied(True)

    async def share() -> None:
        await pn.Share.share(message=f"Join me with the code {code}")

    return pn.Column(
        pn.Button("Copied" if copied else "Copy the code", on_press=copy),
        pn.Button("Share", on_press=share),
    )
```

| Module | What it does | In a component |
| --- | --- | --- |
| [`AccessibilityInfo`][pythonnative.AccessibilityInfo] | Tells you if a screen reader or Reduce Motion is on | [`use_reduce_motion`][pythonnative.use_reduce_motion], [`use_screen_reader_enabled`][pythonnative.use_screen_reader_enabled] |
| [`AppState`][pythonnative.AppState] | Tells you when the app goes to the background | [`use_app_state`][pythonnative.use_app_state] |
| [`Battery`][pythonnative.Battery] | Charge level and charging state | |
| [`Clipboard`][pythonnative.Clipboard] | Copies and pastes text | |
| [`Device`][pythonnative.Device] | Model, OS version, and app version | |
| [`Dimensions`][pythonnative.Dimensions], [`PixelRatio`][pythonnative.PixelRatio] | Window size, display density, and font scale | [`use_window_dimensions`][pythonnative.use_window_dimensions] |
| [`FileSystem`][pythonnative.FileSystem] | The folder your app can write to | |
| [`Haptics`][pythonnative.Haptics] | Taps and vibrations | |
| [`Keyboard`][pythonnative.Keyboard] | Hides the keyboard, and reports its height | [`use_keyboard_height`][pythonnative.use_keyboard_height] |
| [`Linking`][pythonnative.Linking] | Opens a URL or Settings, and receives deep links | |
| [`Localization`][pythonnative.Localization] | Languages, region, time zone, and text direction | [`use_locales`][pythonnative.use_locales] |
| [`NetInfo`][pythonnative.NetInfo] | Whether the device is online, and over what | [`use_net_info`][pythonnative.use_net_info] |
| [`Permissions`][pythonnative.Permissions] | Checks and asks for permissions | |
| [`SecureStore`][pythonnative.SecureStore] | Keeps a token in the Keychain or Keystore | |
| [`Share`][pythonnative.Share] | The system share sheet | |

When there's a hook, use it in components. It gives you the current value and renders again when
that changes.

All of them follow the same two rules:

- **Reading a value is an ordinary call, and waiting is a coroutine.** `Battery.get_level()`
  returns a number. `Share.share()` waits for the user, so you `await` it.
- **A failure raises, and a "no" is a return value.** If the native side fails, you get a
  [`NativeModuleError`][pythonnative.sdk.NativeModuleError] with a `code`. If the user closes the
  share sheet on iOS, `Share.share()` returns `False`. (Android doesn't report it, so there you get
  `True`.)

### Save files

An app can only write inside its own folder. [`FileSystem`][pythonnative.FileSystem] knows where
that is, and `FileSystem.path()` gives you an ordinary `pathlib.Path` inside it:

```python
import json

import pythonnative as pn


def save(drafts: list[str]) -> None:
    pn.FileSystem.path("drafts.json").write_text(json.dumps(drafts))


def load() -> list[str]:
    file = pn.FileSystem.path("drafts.json")
    return json.loads(file.read_text()) if file.exists() else []
```

Anything in the standard library that takes a path works with it, including `sqlite3`. For
passwords and tokens, use [`SecureStore`][pythonnative.SecureStore], which encrypts them.

### Open links, and be opened by them

[`Linking.open_url`][pythonnative.native_modules.linking.Linking.open_url] opens a web page or another app. To let links
open your own app, list a scheme in `pythonnative.toml`:

```toml
[app]
url_schemes = ["myapp"]
```

Now `myapp://orders/42` opens your app.
[`Linking.get_initial_url`][pythonnative.native_modules.linking.Linking.get_initial_url] returns the link that started it,
and [`Linking.add_listener`][pythonnative.native_modules.linking.Linking.add_listener] calls you with the ones that arrive
later. If your app has a navigator, [let it handle the links](navigation.md#deep-links) instead.

### Ask for permission { #permissions-runtime }

```python
import pythonnative as pn


async def can_use_camera() -> bool:
    return await pn.Permissions.request("camera") == "granted"
```

When the user has already settled it, `request` answers without showing a prompt.

You also have to declare the permission in `pythonnative.toml`.
[Permissions](permissions.md) explains how, and what to do when someone says no.

### Follow the keyboard and the window { #keyboard-dimensions-and-pixel-ratio }

Inside a component, use the hooks. [`use_window_dimensions`][pythonnative.use_window_dimensions]
renders again when the device rotates or the window is resized, and
[`KeyboardAvoidingView`][pythonnative.KeyboardAvoidingView] keeps content above the keyboard for
you.

Outside components, call the modules:

```python
import pythonnative as pn

columns = 3 if pn.Dimensions.get("window").width >= 600 else 2
hairline = pn.PixelRatio.round_to_nearest_pixel(0.5)

unsubscribe = pn.Keyboard.add_listener(lambda event: print(event.visible, event.height))
pn.Keyboard.dismiss()
unsubscribe()
```

`add_listener` returns a function that stops it, here and on every other module that has one.

## Write your own module { #writing-your-own-native-module }

The rest of this page builds a module that reads text aloud, with `AVSpeechSynthesizer` on iOS and
`TextToSpeech` on Android. When it's done, using it looks like this:

```python
import pythonnative as pn

from app import speech


@pn.component
def ReadAloud(text: str) -> pn.Node:
    async def read() -> None:
        await speech.speak(text, rate=0.9)

    return pn.Row(
        pn.Button("Read aloud", on_press=read),
        pn.Button("Stop", on_press=speech.stop),
        style=pn.style(gap=12),
    )
```

You write a Python file that says what the module can do, one Swift file, and one Kotlin file. They
live in your app's project:

```text
myapp/
    pythonnative.toml
    generate_contracts.py
    app/
        speech.py
    native/
        speech/
            pn_plugin.json
            schema.json                 (generated)
            ios/
                SpeechPlugin.swift
            android/
                manifest.xml
                com/example/speech/SpeechPlugin.kt
```

### 1. Describe the module in Python

`app/speech.py` lists the native methods in a `Protocol`. Below it are the functions that the rest
of your app calls:

```python
from dataclasses import dataclass
from typing import Callable, Protocol

from pythonnative.sdk import native_module, plugin_module


@dataclass(frozen=True)
class SpokenWord:
    start: int
    end: int


class _SpeechService(Protocol):
    def is_speaking(self) -> bool: ...
    def stop(self) -> None: ...
    async def speak(self, text: str, rate: float = 1.0) -> bool: ...


class _Fallback:
    """Stands in for the native module in tests and in the browser preview."""

    def is_speaking(self) -> bool:
        return False

    def stop(self) -> None:
        pass

    def speak(self, text: str, rate: float = 1.0) -> bool:
        print(f"Speaking: {text}")
        return True


plugin_module(
    "Speech",
    _SpeechService,
    plugin="speech",
    events={"word": SpokenWord},
    fallback=_Fallback,
)

_speech = native_module("Speech")


async def speak(text: str, rate: float = 1.0) -> bool:
    """Read text aloud. Returns False if it was stopped before the end."""
    return bool(await _speech.call_async("speak", text=text, rate=rate))


def stop() -> None:
    _speech.call("stop")


def is_speaking() -> bool:
    return bool(_speech.call("is_speaking"))


def on_word(callback: Callable[[SpokenWord], None]) -> Callable[[], None]:
    """Call back as each word is spoken. Returns a function that unsubscribes."""
    return _speech.add_listener("word", callback)
```

- A plain method answers before it returns. Call it with `call`.
- An `async` method answers later. Call it with `call_async`.
- An event is something native code sends on its own. Subscribe with `add_listener`.

`_Fallback` takes the module's place in tests and in the browser preview, where there's no Swift or
Kotlin to call.

The annotations matter, because the Swift and Kotlin types are generated from them.
[Native contracts](native-contracts.md) lists the types you can use.

### 2. Generate the contract

The native build reads the module's description from `schema.json`. A short script,
`generate_contracts.py`, writes that file:

```python
import json
from pathlib import Path

import app.speech  # noqa: F401  (declares the module)
from pythonnative.sdk.schema import manifest

contracts = manifest()
contracts["components"] = {}
contracts["modules"] = {"Speech": contracts["modules"]["Speech"]}
Path("native/speech/schema.json").write_text(json.dumps(contracts, indent=2) + "\n")
```

`manifest()` returns every contract, PythonNative's own included, so the script keeps only yours.
Run it now, and again whenever you change the `Protocol`:

```bash
python generate_contracts.py
```

### 3. Write the native code

From the contract, the build generates a `SpeechImplementation` interface for your class to
implement, and a `SpeechModuleAdapter` that checks and converts the arguments. A small object with
a `register` method connects the two:

=== "Swift"

    ```swift
    // native/speech/ios/SpeechPlugin.swift
    import AVFoundation

    public enum SpeechPlugin: PNPlugin {
        public static func register(into registry: PNRegistry) {
            registry.registerModule(SpeechModuleAdapter<SpeechService>.self)
        }
    }

    final class SpeechService: NSObject, SpeechImplementation, AVSpeechSynthesizerDelegate {
        private let synthesizer = AVSpeechSynthesizer()
        private var completion: ((Result<Bool, Error>) -> Void)?

        override init() {
            super.init()
            synthesizer.delegate = self
        }

        func is_speaking() -> Bool { completion != nil }

        func stop() { synthesizer.stopSpeaking(at: .immediate) }

        func speak(
            text: String, rate: Double, completion: @escaping (Result<Bool, Error>) -> Void
        ) -> (() -> Void)? {
            guard self.completion == nil else {
                completion(.failure(NSError(domain: "busy", code: 0, userInfo: [
                    NSLocalizedDescriptionKey: "Already speaking",
                ])))
                return nil
            }
            self.completion = completion
            let utterance = AVSpeechUtterance(string: text)
            utterance.rate = AVSpeechUtteranceDefaultSpeechRate * Float(rate)
            synthesizer.speak(utterance)
            return { [weak self] in self?.synthesizer.stopSpeaking(at: .immediate) }
        }

        private func finish(_ completed: Bool) {
            completion?(.success(completed))
            completion = nil
        }

        func speechSynthesizer(
            _ synthesizer: AVSpeechSynthesizer, didFinish utterance: AVSpeechUtterance
        ) {
            finish(true)
        }

        func speechSynthesizer(
            _ synthesizer: AVSpeechSynthesizer, didCancel utterance: AVSpeechUtterance
        ) {
            finish(false)
        }

        func speechSynthesizer(
            _ synthesizer: AVSpeechSynthesizer, willSpeakRangeOfSpeechString range: NSRange,
            utterance: AVSpeechUtterance
        ) {
            let word = PNSpokenWord(start: Int64(range.location), end: Int64(range.upperBound))
            SpeechEvents.word(word)
        }
    }
    ```

=== "Kotlin"

    ```kotlin
    // native/speech/android/com/example/speech/SpeechPlugin.kt
    package com.example.speech

    import android.speech.tts.TextToSpeech
    import android.speech.tts.UtteranceProgressListener
    import com.pythonnative.generated.PNSpokenWord
    import com.pythonnative.generated.SpeechEvents
    import com.pythonnative.generated.SpeechImplementation
    import com.pythonnative.generated.SpeechModuleAdapter
    import com.pythonnative.runtime.PNBridge
    import com.pythonnative.runtime.bridge.MainThread
    import com.pythonnative.runtime.bridge.PNPlugin
    import com.pythonnative.runtime.bridge.PNRegistry
    import com.pythonnative.runtime.modules.PNModuleError

    object SpeechPlugin : PNPlugin {
        override fun register(registry: PNRegistry) {
            registry.registerModule { SpeechModuleAdapter(SpeechService()) }
        }
    }

    class SpeechService : SpeechImplementation {
        private var engine: TextToSpeech? = null
        private var ready = false
        private var text = ""
        private var rate = 1f
        private var completion: ((Result<Boolean>) -> Unit)? = null

        override fun is_speaking(): Boolean = completion != null

        override fun stop() {
            engine?.stop()
            finish(Result.success(false))
        }

        override fun speak(
            text: String, rate: Double, completion: (Result<Boolean>) -> Unit
        ): (() -> Unit)? {
            if (this.completion != null) {
                completion(Result.failure(PNModuleError("Already speaking", "busy")))
                return null
            }
            this.text = text
            this.rate = rate.toFloat()
            this.completion = completion
            if (engine == null) startEngine()
            if (ready) begin()
            return { stop() }
        }

        private fun begin() {
            engine?.setSpeechRate(rate)
            engine?.speak(text, TextToSpeech.QUEUE_FLUSH, null, "speech")
        }

        /** The speech engine is a separate service. It isn't ready until it calls back. */
        private fun startEngine() {
            engine = TextToSpeech(PNBridge.context()) { status ->
                MainThread.runOnMain {
                    ready = status == TextToSpeech.SUCCESS
                    if (ready) {
                        engine?.setOnUtteranceProgressListener(listener)
                        if (completion != null) begin()
                    } else {
                        engine = null
                        finish(Result.failure(PNModuleError("No speech engine", "unavailable")))
                    }
                }
            }
        }

        private fun finish(result: Result<Boolean>) {
            val done = completion ?: return
            completion = null
            done(result)
        }

        /** Android calls these on a thread of its own. */
        private val listener = object : UtteranceProgressListener() {
            override fun onStart(id: String) {}

            override fun onDone(id: String) = MainThread.runOnMain {
                finish(Result.success(true))
            }

            @Deprecated("Deprecated in Java")
            override fun onError(id: String) = MainThread.runOnMain {
                finish(Result.failure(PNModuleError("The text couldn't be spoken", "failed")))
            }

            override fun onRangeStart(id: String, start: Int, end: Int, frame: Int) {
                SpeechEvents.word(PNSpokenWord(start.toLong(), end.toLong()))
            }
        }
    }
    ```

A few things to know when you write your own:

- Methods run on the UI thread, so they can use UIKit and Android views directly. For the same
  reason they have to be quick. Do slow work on another queue or thread, and call `completion` when
  it's done.
- An async method can return a function that cancels the work. PythonNative calls it when the Python
  task is canceled, for example because its component unmounted.
- To fail, pass an error to `completion`, or throw one from a plain method. Python raises it as a
  [`NativeModuleError`][pythonnative.sdk.NativeModuleError]. Its `code` is the `NSError` domain in
  Swift, and the second argument of `PNModuleError` in Kotlin.
- Don't import `PythonNativeKit` in Swift. Your file is compiled as part of it.

### 4. Add it to the build

`native/speech/pn_plugin.json` names the objects that register the module:

```json
{
  "name": "speech",
  "contracts": "schema.json",
  "ios": {"entry": "SpeechPlugin"},
  "android": {
    "entry": "com.example.speech.SpeechPlugin",
    "manifest": {"root": "android/manifest.xml"}
  }
}
```

On Android, an app has to declare that it wants to see other apps' services, and the speech engine
is one. The `manifest` entry adds this XML, from `android/manifest.xml`, to the app's manifest:

```xml
<queries>
    <intent>
        <action android:name="android.intent.action.TTS_SERVICE" />
    </intent>
</queries>
```

Then add the folder to `pythonnative.toml`, and run the app:

```toml
[plugins]
paths = ["native/speech"]
```

```bash
pn run ios
pn run android
```

After you change the Swift or Kotlin, use `pn run` again. After you change the `Protocol`, run
`generate_contracts.py` first. If you forget, nothing warns you, and the new method fails when you
call it. [Native contracts](native-contracts.md#keep-schemajson-in-step) has a test that catches
this.

!!! note "PythonNative Go can't run your native code"
    PythonNative Go has only the native code it was built with. Once your project adds its own, use
    the project's own debug build, which `pn run` makes.

### 5. Test it

Code that uses the module runs in tests without a device, because the fallback answers. To check
what your app asked for, register your own stand-in. To check an event, send it yourself:

```python
import asyncio

from app import speech
from pythonnative.sdk import emit, register_python_module


class FakeSpeech:
    def __init__(self) -> None:
        self.said: list[str] = []

    def speak(self, text: str, rate: float = 1.0) -> bool:
        self.said.append(text)
        return True


def test_speaks_and_reports_words() -> None:
    fake = FakeSpeech()
    register_python_module("Speech", fake)
    words: list[speech.SpokenWord] = []
    unsubscribe = speech.on_word(words.append)

    assert asyncio.run(speech.speak("Hello"))
    emit("Speech", "word", {"start": 0, "end": 5})
    unsubscribe()

    assert fake.said == ["Hello"]
    assert words == [speech.SpokenWord(start=0, end=5)]
```

## Offer a stream of values

A sensor or a download produces values until someone stops it. Instead of asking callers to pair a
start with a stop, give them an `async for`.
[`event_stream`][pythonnative.sdk.event_stream] calls your start method, yields the values, and
calls your stop method when the loop ends for any reason:

```python
from collections.abc import AsyncIterator

from pythonnative.sdk import event_stream, native_module


def pressure(interval: float = 0.1) -> AsyncIterator[float]:
    return event_stream(
        native_module("Barometer"), "reading", start="start", stop="stop", interval=interval
    )
```

The native `start` method returns an integer id. Each event is a dict,
`{"id": id, "value": reading}`, and `stop` receives that `id`, so two loops at once don't mix up
their values. Declare the event's type as `dict[str, Any]`.

## Next steps

- [Native plugins](native-plugins.md): share the module between apps, or add an SDK or permission
  to it.
- [Custom native components](custom-native-components.md): do the same for a view.
- [Capabilities](capabilities/index.md): check that the feature you need isn't there already.
- [Device APIs](../api/native_modules.md): look up every method of the built-in modules.
