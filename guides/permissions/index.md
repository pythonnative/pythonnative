# Permissions

Before your app can use the camera, the user's location, or other private data, the user has to
agree. You declare what the app may ask for in `pythonnative.toml`, and ask with
`pn.Permissions` or the capability itself when the moment comes.

```toml
[plugins]
use = ["camera"]

[permissions]
camera = "Take photos of the trails you hike."
```

```python
import pythonnative as pn
from pythonnative.camera import Camera


@pn.component
def PhotoButton() -> pn.Node:
    blocked, set_blocked = pn.use_state(False)

    async def take_photo() -> None:
        status = await pn.Permissions.request("camera")
        set_blocked(status == "blocked")
        if status == "granted":
            await Camera.take_photo()

    return pn.Column(
        pn.Button("Take a photo", on_press=take_photo),
        (
            pn.Button("Allow the camera in Settings", on_press=pn.Linking.open_settings)
            if blocked
            else None
        ),
    )
```

The two tables do different things. `[plugins].use` includes the code that can use the camera, and
`[permissions]` declares that the app may ask. A build that has the first without the second stops
with an error, because iOS closes an app that reaches for the camera without a declared reason.

## Declare what the app may ask for

| Value | Meaning |
| --- | --- |
| A string | Declare it, with this text as the reason in the iOS prompt |
| `true` | Declare it with a generic reason |
| `false` | Leave it out, as if the line weren't there |

Write a specific reason for everything that shows a prompt. Users decide by it, and App Review
rejects apps whose reasons are vague. Android shows its own text.

Declare only what you use. Both stores ask about permissions that don't fit the app.

## Ask while the app runs { #permissions-runtime }

[`Permissions.request`][pythonnative.Permissions] shows the system's prompt if the user hasn't
decided yet. `Permissions.check` returns the current status without a prompt. Both return one of:

| Status | Meaning |
| --- | --- |
| `"undetermined"` | The user hasn't been asked (iOS). Android reports `"denied"` until you ask, because it can't tell the two apart |
| `"granted"` | The app has access |
| `"denied"` | The user said no |
| `"blocked"` | The system won't show the prompt again. Only the user can change it, in Settings; [`Linking.open_settings`][pythonnative.Linking] takes them there. |

Ask when the user does something that needs the permission, not when the app starts. A prompt that
follows a tap on **Take a photo** explains itself.

### Which names you can ask for { #permission-providers }

A name works when a capability that handles it is in the build:

| Name | Capability |
| --- | --- |
| `camera` | [`camera`](capabilities/camera.md) |
| `microphone` | [`camera`](capabilities/camera.md) or [`audio`](capabilities/audio.md) |
| `photo_library` | [`pickers`](capabilities/pickers.md) |
| `location_when_in_use` | [`location`](capabilities/location.md) |
| `motion` | [`sensors`](capabilities/sensors.md) |
| `notifications` | [`notifications`](capabilities/notifications.md) |

Any other name raises [`NativeModuleError`][pythonnative.native_modules.NativeModuleError] with the
code `plugin_not_enabled`. A [native plugin](native-plugins.md#permissions) of your own can handle
more names.

In the browser preview and in tests, the answer is always `"undetermined"`. To test the others, see
[Fake a device feature](testing.md#fake-a-device-feature).

## Permission catalog

Each name in `[permissions]` adds these to your app:

| Name | For | iOS usage key | Android permission |
| --- | --- | --- | --- |
| `camera` | Taking photos and videos | `NSCameraUsageDescription` | `CAMERA` |
| `microphone` | Recording sound | `NSMicrophoneUsageDescription` | `RECORD_AUDIO` |
| `photo_library` | Reading photos and videos | `NSPhotoLibraryUsageDescription` | `READ_MEDIA_IMAGES`, `READ_MEDIA_VIDEO` |
| `photo_library_add` | Saving to the photo library | `NSPhotoLibraryAddUsageDescription` | None |
| `location_when_in_use` | Location while the app is open | `NSLocationWhenInUseUsageDescription` | `ACCESS_FINE_LOCATION`, `ACCESS_COARSE_LOCATION` |
| `location_always` | Location at any time | `NSLocationAlwaysAndWhenInUseUsageDescription`, `NSLocationWhenInUseUsageDescription` | The two above, and `ACCESS_BACKGROUND_LOCATION` |
| `motion` | Motion and fitness data | `NSMotionUsageDescription` | `ACTIVITY_RECOGNITION` |
| `face_id` | Face ID and fingerprints | `NSFaceIDUsageDescription` | `USE_BIOMETRIC` |
| `notifications` | Showing notifications | None | `POST_NOTIFICATIONS` |
| `remote_notifications` | Push notifications | None | `POST_NOTIFICATIONS` |
| `background_audio` | Playing sound in the background | None | `FOREGROUND_SERVICE` |
| `background_fetch` | Fetching in the background on iOS | None | None |
| `vibration` | Vibration, which every app already has | None | `VIBRATE` |
| `contacts` | Reading contacts | `NSContactsUsageDescription` | `READ_CONTACTS` |
| `calendars` | Calendar events | `NSCalendarsUsageDescription` | `READ_CALENDAR`, `WRITE_CALENDAR` |
| `reminders` | Reminders on iOS | `NSRemindersUsageDescription` | None |
| `bluetooth` | Bluetooth devices | `NSBluetoothAlwaysUsageDescription` | `BLUETOOTH_CONNECT`, `BLUETOOTH_SCAN` |
| `speech_recognition` | Speech recognition on iOS | `NSSpeechRecognitionUsageDescription` | None |

PythonNative has no capability for the last five. They're for native plugins, your own or from a
package.

`location_always`, `remote_notifications`, `background_audio`, and `background_fetch` also turn on
the matching iOS background mode. `remote_notifications` adds the push entitlement, too: production
in a release build for `app-store`, `ad-hoc`, or `enterprise`, and development in every other build.

Android apps always have `INTERNET`, `ACCESS_NETWORK_STATE`, and `VIBRATE`. The user isn't asked
about those.

## Add an Android permission that isn't in the catalog

List it by its full name:

```toml
[android]
permissions = ["com.android.alarm.permission.SET_ALARM"]
```

## Next steps

- [Capabilities](capabilities/index.md): which permission each device feature needs.
- [Building for release](building-for-release.md#privacy-manifest): declare to Apple what your app
  does with the data.
- [Native plugins](native-plugins.md#permissions): add a permission that PythonNative doesn't
  handle.
