# Device APIs

Clipboard, haptics, files, permissions, and the other device features that every
app has. Import nothing extra: each one is a class on `pythonnative`.

```python
import pythonnative as pn


async def copy_invite(code: str) -> None:
    pn.Clipboard.set_string(code)
    pn.Haptics.notification("success")
    await pn.Share.share(message=f"Join with {code}")
```

Reading a value is an ordinary call. Anything that waits for the system or shows UI
is a coroutine, so `await` it. A failure on the native side raises
[`NativeModuleError`][pythonnative.native_modules.NativeModuleError].

The camera, location, notifications, and other hardware features are
[capabilities](../guides/capabilities/index.md), which you turn on separately.

## Accessibility info

::: pythonnative.native_modules.accessibility_info
    options:
      show_root_heading: false
      show_root_toc_entry: false
      members_order: source
      filters: ["!^_"]

## App state

::: pythonnative.native_modules.app_state
    options:
      show_root_heading: false
      show_root_toc_entry: false
      members_order: source
      filters: ["!^_"]

## Battery

::: pythonnative.native_modules.battery
    options:
      show_root_heading: false
      show_root_toc_entry: false
      members_order: source
      filters: ["!^_"]

## Clipboard

::: pythonnative.native_modules.clipboard
    options:
      show_root_heading: false
      show_root_toc_entry: false
      members_order: source
      filters: ["!^_"]

## Device

::: pythonnative.native_modules.device
    options:
      show_root_heading: false
      show_root_toc_entry: false
      members_order: source
      filters: ["!^_"]

## Dimensions and pixel ratio

::: pythonnative.native_modules.dimensions
    options:
      show_root_heading: false
      show_root_toc_entry: false
      members_order: source
      filters: ["!^_"]

## File system

::: pythonnative.native_modules.file_system
    options:
      show_root_heading: false
      show_root_toc_entry: false
      members_order: source
      filters: ["!^_"]

## Haptics

::: pythonnative.native_modules.haptics
    options:
      show_root_heading: false
      show_root_toc_entry: false
      members_order: source
      filters: ["!^_"]

## Keyboard

::: pythonnative.native_modules.keyboard
    options:
      show_root_heading: false
      show_root_toc_entry: false
      members_order: source
      filters: ["!^_"]

## Linking

::: pythonnative.native_modules.linking
    options:
      show_root_heading: false
      show_root_toc_entry: false
      members_order: source
      filters: ["!^_"]

## Localization

::: pythonnative.native_modules.localization
    options:
      show_root_heading: false
      show_root_toc_entry: false
      members_order: source
      filters: ["!^_"]

## Network connectivity

::: pythonnative.native_modules.net_info
    options:
      show_root_heading: false
      show_root_toc_entry: false
      members_order: source
      filters: ["!^_"]

## Permissions

::: pythonnative.native_modules.permissions
    options:
      show_root_heading: false
      show_root_toc_entry: false
      members_order: source
      filters: ["!^_"]

## Secure storage

::: pythonnative.native_modules.secure_store
    options:
      show_root_heading: false
      show_root_toc_entry: false
      members_order: source
      filters: ["!^_"]

## Share

::: pythonnative.native_modules.share
    options:
      show_root_heading: false
      show_root_toc_entry: false
      members_order: source
      filters: ["!^_"]

## Writing your own

What these classes are built on. [Native modules](../guides/native-modules.md) shows
how to add one in Swift and Kotlin.

::: pythonnative.native_modules.registry
    options:
      show_root_heading: false
      show_root_toc_entry: false
      members_order: source
      filters: ["!^_"]

### Off-device implementations

What runs in tests and on a computer, where there's no device to ask.

::: pythonnative.native_modules.fallback
    options:
      show_root_heading: false
      show_root_toc_entry: false
      members_order: source
      filters: ["!^_"]

## See also

- [Native modules](../guides/native-modules.md): call your own Swift and Kotlin
- [Permissions](../guides/permissions.md): ask before you use a protected feature
