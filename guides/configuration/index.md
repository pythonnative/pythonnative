# Configuration

`pythonnative.toml`, at the root of your project, holds everything about your app that isn't Python
code: its name and ID, icon, permissions, packages, and signing. `pn init` writes one for you. Only
two keys are required:

```toml
[app]
id = "com.example.trailhead"
name = "trailhead"
```

A more complete file:

```toml
[app]
id = "com.example.trailhead"
name = "trailhead"
display_name = "Trailhead"
version = "1.2.0"
build = 7
orientation = "all"

[assets]
icon = "assets/icon.png"

[permissions]
camera = "Take photos of the trails you hike."

[plugins]
use = ["camera"]

[requirements]
packages = ["humanize"]

[ios]
development_team = "ABCDE12345"
```

Paths are relative to the project's root. After a change, restart `pn start`, and run `pn run`
again to build the change into your app.

!!! warning "Misspelled keys are ignored"
    A value that isn't allowed stops the command with an error that names the key. A key that
    PythonNative doesn't know, such as `orientaton`, has no effect and no message. If a setting
    doesn't seem to work, check its spelling and which table it's in.

## `[app]`

| Key | Default | Description |
| --- | --- | --- |
| `id` | Required | The app's ID on both platforms, such as `com.example.trailhead`. Use two or more lowercase segments; each starts with a letter. You can't change it after you publish. |
| `name` | Required | A short name for the project |
| `display_name` | `name` | The name under the icon |
| `version` | `"1.0.0"` | The version users see: one to four numbers with dots between them |
| `build` | `1` | A whole number that has to go up with every store upload |
| `orientation` | `"portrait"` | `"portrait"`, `"landscape"`, or `"all"` |
| `entry_point` | `"app/main.py"` | The file that defines `App` |
| `python_version` | `"3.13"` | The version of Python in the app: `"3.13"` or `"3.14"` |
| `url_schemes` | `[]` | URL schemes that open the app. `["trailhead"]` handles `trailhead://` links. |
| `associated_domains` | `[]` | Domains whose `https` links open the app, such as `["example.com"]`. `pn links` prints the files to put on the website. |

To handle the links, see [Deep links](navigation.md#deep-links).

## `[permissions]`

What the app may ask the user for, with the reason that iOS shows:

```toml
[permissions]
camera = "Take photos of the trails you hike."
notifications = true
```

[Permissions](permissions.md) lists every name and what each one adds to your app.

## `[assets]`

| Key | Description |
| --- | --- |
| `icon` | A 1024 by 1024 PNG. PythonNative makes the other sizes from it. |
| `splash` | An image to show in the middle of the screen while the app starts |

Resizing images needs Pillow: `pip install 'pythonnative[build]'`. Without it, debug builds use a
placeholder icon. After you replace an image without changing its path, run `pn run` with
`--rebuild`.

Images and fonts that your app shows go in `app/assets/` instead; see [Assets](assets.md).

## `[requirements]`

| Key | Default | Description |
| --- | --- | --- |
| `packages` | `[]` | Python packages to include in the app, written as for `pip`: `["httpx>=0.27", "humanize"]` |
| `extra_index_urls` | `[]` | More package indexes to search, after PyPI |

Leave `pythonnative` itself out; it's always included. Packages with compiled extensions need builds
for iOS and Android. `pn deps` tells you whether yours have them, and
[PyPI packages](pypi-packages.md) explains what to do if they don't.

## `[plugins]`

| Key | Default | Description |
| --- | --- | --- |
| `use` | `[]` | [Capabilities](capabilities/index.md) to include: `audio`, `background`, `biometrics`, `camera`, `location`, `maps`, `notifications`, `pickers`, `purchases`, `push`, `sensors`, and `video` |
| `paths` | `[]` | Directories in your project that contain [native plugins](native-plugins.md) |

An app contains only the capabilities it lists. Plugins in packages from `[requirements]` are found
without being listed.

A table named after a plugin sets its options:

```toml
[plugins]
use = ["maps", "background"]

[plugins.background]
tasks = ["sync"]
```

| Option | Type | Description |
| --- | --- | --- |
| `background.tasks` | List | Names of the [tasks](capabilities/background.md) the app can run in the background |
| `maps.android_api_key` | String | A Google Maps key, which you can set in the `GOOGLE_MAPS_API_KEY` environment variable instead |
| `notifications.android_icon` | Path | The icon for the status bar on Android |
| `push.google_services_file` | Path | Firebase's `google-services.json` |

The build stops if a plugin table has an unknown option, or if its plugin isn't in the build.

## `[ios]`

| Key | Default | Description |
| --- | --- | --- |
| `development_team` | None | Your Apple developer team's ID. Needed to run on an iPhone and to release. |
| `deployment_target` | `"13.0"` | The oldest version of iOS to support, 13.0 or later |
| `bundle_id` | `app.id` | An ID for iOS, if it differs |
| `privacy_manifest` | None | Your own [`PrivacyInfo.xcprivacy`](building-for-release.md#privacy-manifest) |
| `extra_info_plist` | `{}` | Keys to add to `Info.plist` as they are. They replace the ones that PythonNative writes. |

```toml
[ios.extra_info_plist]
NSLocalNetworkUsageDescription = "Find speakers on your network."
```

### `[ios.signing]`

| Key | Default | Description |
| --- | --- | --- |
| `export_method` | `"development"` | How `pn build ios` signs: `"development"`, `"ad-hoc"`, `"app-store"`, or `"enterprise"` |
| `provisioning_profile` | None | The name or UUID of a profile, to sign manually |

## `[android]`

| Key | Default | Description |
| --- | --- | --- |
| `min_sdk` | `24` | The oldest Android API level to support, 24 (Android 7) or later |
| `target_sdk` | `36` | The API level the app is made for. Release builds need 36 or later. |
| `compile_sdk` | `36` | The SDK to compile with |
| `application_id` | `app.id` | An ID for Android, if it differs |
| `abi_filters` | `["arm64-v8a", "x86_64"]` | Processor types to include: `arm64-v8a` for phones, and `x86_64` for emulators on Intel and AMD computers |
| `permissions` | `[]` | [Android permissions](permissions.md#add-an-android-permission-that-isnt-in-the-catalog) to add by their full name |

### `[android.signing]`

| Key | Default | Description |
| --- | --- | --- |
| `keystore` | None | The path to your keystore |
| `key_alias` | None | The key's name in the keystore |
| `store_password_env` | `PN_ANDROID_KEYSTORE_PASSWORD` | The environment variable that holds the keystore's password |
| `key_password_env` | `PN_ANDROID_KEY_PASSWORD` | The environment variable that holds the key's password |

The passwords themselves never go in the file. See
[Sign the Android app](building-for-release.md#sign-the-android-app).

## Check the file

`pn doctor` reads the file, along with your tools, and reports values that aren't allowed. `pn app-id
ios` and `pn app-id android` print the ID that a build will use, which is handy in scripts.

## Next steps

- [Permissions](permissions.md): what to declare, and how to ask while the app runs.
- [PyPI packages](pypi-packages.md): which packages work on a phone.
- [Building for release](building-for-release.md): signing, icons, and version numbers in use.
