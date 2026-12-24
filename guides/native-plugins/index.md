# Native plugins

A native plugin is a folder of Swift and Kotlin with a manifest, `pn_plugin.json`, that tells the
build what to do with it. Use one to share a module or component between apps, or to add an iOS or
Android SDK, a permission, or an `Info.plist` key along with your code.

This page is about the package around the native code. For the code itself, start with
[Native modules](native-modules.md) or [Custom native components](custom-native-components.md). If
you're not sure what you need, see [this table](native-modules.md#which-of-these-do-you-need).

## Keep it in the app, or publish a package

A plugin that one app uses can stay in the app's project. List its folder:

```toml
[plugins]
paths = ["native/rating"]
```

A plugin that several apps use goes in a Python package. An app then gets the Python code, the
Swift, and the Kotlin by requiring it:

```toml
[requirements]
packages = ["star-rating"]
```

The folder is the same in both cases, so you can start in the app and move it later.

## Publish a component as a package

Here's the star rating from [Custom native components](custom-native-components.md) as a package:

```text
star-rating/
    pyproject.toml
    generate_contracts.py
    src/
        star_rating/
            __init__.py                 (RatingProps and Rating)
            native/
                __init__.py             (empty)
                pn_plugin.json
                schema.json             (generated)
                ios/
                    RatingPlugin.swift
                android/
                    com/example/rating/RatingPlugin.kt
```

`pyproject.toml` has two parts that matter to PythonNative:

```toml
[build-system]
requires = ["setuptools>=75"]
build-backend = "setuptools.build_meta"

[project]
name = "star-rating"
version = "0.1.0"
requires-python = ">=3.13"

[project.entry-points."pythonnative.plugins"]
star_rating = "star_rating.native"

[tool.setuptools.packages.find]
where = ["src"]

[tool.setuptools.package-data]
"star_rating.native" = ["*.json", "ios/**/*", "android/**/*"]
```

- `package-data` puts the native files in the wheel. Without it, setuptools leaves them out.
- The `pythonnative.plugins` entry point tells `pn start` that the app has native code of its own,
  so it doesn't try to run the app in PythonNative Go.

In `generate_contracts.py`, import `star_rating` instead of `app.rating`, and write to
`src/star_rating/native/schema.json`. Then build the wheel, and check that the native files are in
it:

```bash
python generate_contracts.py
uv build --wheel
unzip -l dist/star_rating-0.1.0-py3-none-any.whl
```

Before you publish, try the wheel in an app. A requirement can be a path:

```toml
[requirements]
packages = ["vendor/star_rating-0.1.0-py3-none-any.whl"]
```

```bash
pn run android --prepare-only
```

`--prepare-only` sets up the native project without compiling it. The output should include
"Bundled 1 native plugin(s) into the pythonnative module: rating." After that, `pn run` compiles
your code as part of the app.

The build reads the wheel as files and never imports it, so installing a plugin doesn't run any of
its Python on the build machine. That's also why everything the build needs has to be in the
manifest.

## Add an SDK, a permission, and a key

A plugin around a vendor's SDK usually needs more than source files. This one adds the SDK on both
platforms, asks the app for its key, and makes sure the app declares the camera permission:

```json
{
  "name": "scanner",
  "contracts": "schema.json",
  "options": {
    "sdk_key": {"type": "string", "required": true, "env": "SCANNER_KEY"}
  },
  "requires": {"permissions": ["camera"]},
  "ios": {
    "entry": "ScannerPlugin",
    "info_plist": {"ScannerKey": "${sdk_key}"},
    "dependencies": [
      {
        "url": "https://github.com/example/scanner-ios.git",
        "version": "3.2.0",
        "products": ["Scanner"]
      }
    ]
  },
  "android": {
    "entry": "com.example.scanner.ScannerPlugin",
    "manifest": {"application": "android/application.xml"},
    "dependencies": ["com.example:scanner:3.2.0"]
  }
}
```

`android/application.xml` goes inside `<application>` in the app's manifest:

```xml
<meta-data
    android:name="com.example.scanner.KEY"
    android:value="${sdk_key}" />
```

An app that uses the plugin sets the option in `pythonnative.toml`:

```toml
[permissions]
camera = "Scan the code on your ticket."

[plugins.scanner]
sdk_key = "pk_123"
```

If something is missing, the build stops and says what to add:

```text
Error: Plugin 'scanner' needs 'camera' declared under [permissions] in pythonnative.toml, with
the reason the system prompt shows.
Error: Plugin 'scanner' requires [plugins.scanner].sdk_key or set SCANNER_KEY.
```

!!! warning "An option isn't a secret"
    Anything in `Info.plist` or the Android manifest can be read out of the finished app. Use
    options for keys that are meant to be public, and keep secret ones on a server.

### Options

An option has a `type`, which is `string`, `integer`, `boolean`, `path`, or `list`. It can also have
a `default`, `required`, and `env`, the environment variable to read when the app doesn't set it. A
`path` is relative to the app's project, and the file has to exist.

`${sdk_key}` puts the value into the manifest or into an XML file. When a value is only a reference,
such as `"${tasks}"`, it keeps its type, so a list stays a list. `${app_id}` and `${display_name}`
are always there.

To do something only when an option is set, put it under `when`. This applies Google's Gradle plugin
if the app has a `google-services.json`:

```json
{
  "options": {"google_services_file": {"type": "path", "default": null}},
  "android": {
    "when": {
      "google_services_file": {
        "gradle_plugins": [{"id": "com.google.gms.google-services", "version": "4.4.2"}],
        "files": [{"from": "${google_services_file}", "to": "app/google-services.json"}]
      }
    }
  }
}
```

## Provide a permission { #permissions }

[`pn.Permissions`][pythonnative.Permissions] can ask for a permission only when a plugin in the
build knows how. If yours uses one that no capability covers, such as contacts, register it next to
your modules. Pick the name from the [permission catalog](permissions.md#permission-catalog), and
list it under `requires.permissions`:

=== "Swift"

    ```swift
    import Contacts

    public enum ContactsPlugin: PNPlugin {
        public static func register(into registry: PNRegistry) {
            PNPermissions.register("contacts", ContactsPermission())
        }
    }

    final class ContactsPermission: PNPermissionProvider {
        func check(_ done: @escaping (String) -> Void) {
            switch CNContactStore.authorizationStatus(for: .contacts) {
            case .notDetermined: done("undetermined")
            case .denied, .restricted: done("blocked")
            default: done("granted")
            }
        }

        func request(_ done: @escaping (String) -> Void) -> (() -> Void)? {
            CNContactStore().requestAccess(for: .contacts) { _, _ in
                DispatchQueue.main.async { self.check(done) }
            }
            return nil
        }
    }
    ```

=== "Kotlin"

    ```kotlin
    package com.example.contacts

    import com.pythonnative.runtime.bridge.PNPlugin
    import com.pythonnative.runtime.bridge.PNRegistry
    import com.pythonnative.runtime.modules.PNPermissions

    object ContactsPlugin : PNPlugin {
        override fun register(registry: PNRegistry) {
            PNPermissions.register("contacts", "android.permission.READ_CONTACTS")
        }
    }
    ```

Call `done` on the main thread, with one of the four statuses that `pn.Permissions` returns. iOS
shows a prompt only once, so after a refusal the status is `"blocked"`.

## Follow the app's lifecycle { #lifecycle-hooks }

Some SDKs have to know when the app starts, or when a link or notification arrives. Register a hook
and override the methods you need. The rest do nothing:

=== "Swift"

    ```swift
    public enum ScannerPlugin: PNPlugin {
        public static func register(into registry: PNRegistry) {
            registry.registerLifecycleHook(ScannerHook.shared)
        }
    }

    final class ScannerHook: PNAppLifecycleHook {
        static let shared = ScannerHook()

        func didEnterBackground() {
            // Release the scanner.
        }
    }
    ```

=== "Kotlin"

    ```kotlin
    object ScannerPlugin : PNPlugin {
        override fun register(registry: PNRegistry) {
            registry.registerLifecycleHook(ScannerHook)
        }
    }

    object ScannerHook : PNLifecycleHook {
        override fun onActivityPaused(activity: Activity) {
            // Release the scanner.
        }
    }
    ```

| When | iOS, `PNAppLifecycleHook` | Android, `PNLifecycleHook` |
| --- | --- | --- |
| The app starts | `didFinishLaunching` | `onApplicationCreate`, `onActivityCreated` |
| It comes to the front | `willEnterForeground` | `onActivityResumed` |
| It leaves the front | `didEnterBackground` | `onActivityPaused`, `onActivityStopped`, `onActivityDestroyed` |
| A link opens it | `openURL`, `continueUserActivity` | `onNewIntent` |
| A push notification arrives | `didReceiveRemoteNotification` | Use the SDK's own service |
| The device registers for push | `didRegisterForRemoteNotifications`, `didFailToRegisterForRemoteNotifications` | Use the SDK's own service |
| Another screen returns a result | Use the SDK's delegate | `onActivityResult`, `onRequestPermissionsResult` |
| A background transfer finishes | `handleEventsForBackgroundSession` | Use `WorkManager` |

On Android, a push or a scheduled job can start the app's process with no screen and no Python. If
your code needs Python there, call `PNHeadless.ensureStarted()` first. On iOS, Python starts
whenever the app does.

## Manifest reference

At the top level:

| Key | Meaning |
| --- | --- |
| `name` | Required. Letters, digits, and underscores, and unique in the app |
| `contracts` | The generated `schema.json` |
| `options` | What an app can set in `[plugins.<name>]` |
| `requires.permissions` | Names the app has to declare in `[permissions]` |
| `requires.plugins` | Other plugins that have to be in the build. They're checked, not added |
| `ios`, `android` | What each platform needs, below. At least one of them is required |
| `web.entry` | A JavaScript module for the [browser preview](browser-preview.md#plugins-in-the-preview) |

Under `ios`:

| Key | Meaning |
| --- | --- |
| `entry` | The Swift type that conforms to `PNPlugin` |
| `dependencies` | Swift packages, each with a `url`, an exact `version`, and `products` |
| `resources` | Patterns for files to copy into the app |
| `info_plist` | Keys to merge into `Info.plist` |
| `entitlements` | Keys to merge into the entitlements file |
| `privacy` | `accessed_api_types`, `collected_data_types`, and `tracking_domains` for the privacy manifest |
| `binary_targets` | `.xcframework` folders to link |
| `c_target` | C code to compile, with `sources` and `public_headers`. Swift imports it as `PNC_<name>` |
| `when` | Any of these, applied when an option is set |

Under `android`:

| Key | Meaning |
| --- | --- |
| `entry` | The full name of the Kotlin object that implements `PNPlugin` |
| `dependencies` | Maven coordinates with exact versions |
| `resources`, `assets` | Patterns for Android resources and assets |
| `permissions` | `<uses-permission>` names |
| `manifest` | XML files to insert: `root` before `<application>`, and `application` inside it |
| `gradle_plugins` | Gradle plugins, each with an `id` and a `version` |
| `cmake` | A `CMakeLists.txt` to build. Load the library with `System.loadLibrary` |
| `files` | Files to copy into the Gradle project, each with `from` and `to` |
| `when` | Any of these, applied when an option is set |

When several plugins set the same key, dictionaries and lists are merged. If two of them give one
key different values, the build fails and names both. The app's own `[ios].extra_info_plist` is
applied last, so it wins.

## Read a file you ship

List the files in the manifest, under `resources` for iOS and `assets` for Android:

```json
{
  "ios": {"resources": ["ios/resources/*.json"]},
  "android": {"assets": ["android/assets/*.json"]}
}
```

Each plugin gets a folder with its own name, so two plugins can both have a `labels.json`. On iOS,
the path inside the plugin is kept:

=== "Swift"

    ```swift
    let url = Bundle.module.url(
        forResource: "labels", withExtension: "json",
        subdirectory: "PluginResources/scanner/ios/resources")
    ```

=== "Kotlin"

    ```kotlin
    val text = PNBridge.context().assets.open("scanner/labels.json")
        .bufferedReader().use { it.readText() }
    ```

## Avoid name clashes

All plugins in an app are compiled together, along with the types generated from their contracts.
Two plugins that both declare a `Recording` dataclass don't compile. Use names that belong to your
plugin, such as `ScannerResult`, for dataclasses, Swift types, components, and modules.

## Next steps

- [Native contracts](native-contracts.md): test that `schema.json` still matches your Python code
  before each release.
- [Inbox extension](https://github.com/pythonnative/pythonnative/tree/main/examples/inbox-extension):
  read a complete package with resources and dependencies.
- [First-party capabilities](https://github.com/pythonnative/pythonnative/tree/main/src/pythonnative):
  see how `location`, `biometrics`, and the others use the same manifest.
- [Configuration](configuration.md): look up everything `pythonnative.toml` accepts.
