# Biometrics

Ask for Face ID, Touch ID, or a fingerprint before showing something private.
[`Biometrics.authenticate`][pythonnative.biometrics.Biometrics.authenticate] shows the system's
prompt and returns `True` only if the person passed.

Not everyone can pass. The device may have no sensor, nobody may be enrolled, or a glove may be
in the way, so always offer a second way in. Your browser has no biometrics to offer, so this
lock goes straight to its PIN, which is 2468:

```python live="biometrics-lock" height="300" alt="A lock screen asking for a PIN"
import pythonnative as pn
from pythonnative.biometrics import Biometrics


@pn.component
def App() -> pn.Node:
    colors = pn.use_theme().colors
    unlocked, set_unlocked = pn.use_state(False)
    pin, set_pin = pn.use_state("")

    async def ask() -> None:
        if await Biometrics.authenticate("Unlock your journal"):
            set_unlocked(True)

    pn.use_effect(ask, [])

    def enter(value: str) -> None:
        set_pin(value)
        if value == "2468":
            set_unlocked(True)

    if unlocked:
        return pn.Column(
            pn.Icon("lock-open", size=36, color=colors.success),
            pn.Text("Dear diary...", style=pn.style(font_size=20, color=colors.text)),
            style=pn.style(flex=1, gap=16, align_items="center", justify_content="center"),
        )
    return pn.Column(
        pn.Icon("lock", size=36, color=colors.text_secondary),
        pn.TextInput(
            value=pin,
            on_change=enter,
            placeholder="PIN",
            secure=True,
            keyboard_type="number_pad",
            max_length=4,
            style=pn.style(width=120, height=44, text_align="center", color=colors.text),
        ),
        pn.Button("Use biometrics", on_press=ask),
        style=pn.style(flex=1, gap=16, align_items="center", justify_content="center"),
    )
```

## Set it up

```toml title="pythonnative.toml"
[plugins]
use = ["biometrics"]

[permissions]
face_id = "Unlock your journal."
```

iOS shows the `face_id` text the first time someone uses Face ID. Android has no text to show and
asks for no permission at run time.

## Offer biometrics only where they work

[`Biometrics.is_available`][pythonnative.biometrics.Biometrics.is_available] tells you whether
the device has a sensor and somebody enrolled. Use it to decide whether to show the option at all:

```python
pn.Button("Use biometrics", on_press=ask) if Biometrics.is_available() else None
```

It also decides something subtler on iOS. If you call `authenticate` when biometrics aren't
available, iOS asks for the device passcode instead, and Android returns `False` right away. To
treat both the same way, and never accept a passcode, check first:

```python
async def unlock() -> bool:
    return Biometrics.is_available() and await Biometrics.authenticate("Unlock your vault")
```

## Lock again when the app goes away

Someone who hands over an unlocked phone expects your app to have locked itself. Clear the state
when the app leaves the foreground:

```python
import pythonnative as pn


@pn.component
def Vault() -> pn.Node:
    unlocked, set_unlocked = pn.use_state(False)
    app_state = pn.use_app_state()

    def lock() -> None:
        if app_state == "background":
            set_unlocked(False)

    pn.use_effect(lock, [app_state])
    return pn.Text("Secrets" if unlocked else "Locked")
```

Lock on `"background"`, not `"inactive"`: iOS makes the app inactive while its own Face ID prompt
is up, so locking then would undo the unlock. You may also want to forgive a short trip. On Android, opening a
photo picker or the camera sends your app to the background too, so
[Field Notes](../../examples/fieldnotes.md) locks only after 30 seconds away.

!!! warning "This guards the screen, not the data"

    A pass is a `True` in your code, so it keeps out someone holding the phone, and nothing else.
    Keep tokens and keys in [`pn.SecureStore`][pythonnative.SecureStore], and check permissions
    that matter on your server.

## Where it works

| | |
| --- | --- |
| iOS | Face ID and Touch ID, with the device passcode as a fallback when biometrics aren't available. A simulator needs **Features > Face ID > Enrolled** first |
| Android | Fingerprint or face, whichever the device offers through `BiometricPrompt`. There's no passcode fallback |
| Browser preview | `is_available` and `authenticate` return `False` |
| PythonNative Go | The same as in your own build |

## Handle errors

A failed match, a cancel, and a device with no biometrics are all `False`, so there's usually
nothing to catch. On Android, `authenticate` raises
[`NativeModuleError`][pythonnative.native_modules.NativeModuleError] if the system can't show
the prompt at all.

## Test it

The stand-in for tests answers `False`, which covers your second way in. Register a fake to cover
the first:

```python
from collections.abc import Iterator

import pytest
from app.main import App

from pythonnative.native_modules.registry import (
    register_python_module,
    unregister_python_module,
)
from pythonnative.testing import render, wait_for


class Enrolled:
    def is_available(self) -> bool:
        return True

    def authenticate(self, reason: str) -> bool:
        return True


@pytest.fixture
def enrolled() -> Iterator[None]:
    register_python_module("Biometrics", Enrolled())
    yield
    unregister_python_module("Biometrics")


def test_a_match_unlocks(enrolled: None) -> None:
    result = render(App())
    assert wait_for(lambda: result.get_by_text("Dear diary..."))


def test_the_pin_unlocks() -> None:
    result = render(App())
    result.change_text(result.get_by_placeholder_text("PIN"), "2468")
    assert result.get_by_text("Dear diary...")
```

## Next steps

- [Keep secrets](../../api/storage.md) in the keychain with `pn.SecureStore`.
- [React to the app's state](../../concepts/lifecycle.md) in more ways than locking.
- [`pythonnative.biometrics`](../../api/biometrics.md) has the full signatures.
